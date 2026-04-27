"""
Deployment Node – GitHub-Native Deployment Workflow
Based on Deployment v1.0 notebook (multi-agent LangGraph pattern).

Replaces Terraform/Ansible (AWS) with GitHub-native tooling suitable for
small/medium projects:
  - GitHub Actions CI workflow  (.github/workflows/ci.yml)
  - GitHub Actions Deploy workflow (.github/workflows/deploy.yml)
  - Dockerfile
  - docker-compose.yml

Agents (same 3-agent structure as the notebook):
  1. DevOps Consultant  – Analyzes SRS, HLD, Code → extracts GitHub deployment context
  2. DevOps Engineer    – Generates all deployment files (iteratively refined)
  3. DevOps Lead        – Reviews generated files against SRS/HLD/Code
"""

import os
from typing import List
from loguru import logger
from pydantic import BaseModel, Field
from langchain_core.messages import SystemMessage, HumanMessage
from src.dev_pilot.state.sdlc_state import SDLCState
from src.dev_pilot.utils.Utility import Utility


# ── Structured output for information gathering ──────────────────────────────

class DeploymentScripts(BaseModel):
    """Structured deployment context extracted by the DevOps Consultant."""
    objective: str = Field(
        ..., description="What the deployment achieves for this project"
    )
    inputs_for_github_actions: List[str] = Field(
        ...,
        description=(
            "Information needed to write GitHub Actions workflows: "
            "runtime, test commands, build steps, env vars, branch strategy, etc."
        ),
    )
    inputs_for_containerization: List[str] = Field(
        ...,
        description=(
            "Information needed to write Dockerfile and docker-compose: "
            "base image, ports, volumes, environment variables, dependencies, etc."
        ),
    )


# ── Prompts ───────────────────────────────────────────────────────────────────

CONSULTANT_PROMPT = """
Role: DevOps Consultant
Task: Analyze the provided project artifacts and extract ALL information needed to
generate GitHub Actions CI/CD workflows and Docker containerization files.

Input Artifacts:
1. Software Requirements Specification (SRS):
{srs}

2. High Level Design (HLD):
{hld}

3. Generated Code:
{code}

You MUST identify:
- The deployment objective (what we are deploying and where it should run)
- All inputs required for GitHub Actions workflows
  (runtime version, test framework, build commands, secrets needed, deployment branch, etc.)
- All inputs required for Dockerization
  (base image, exposed ports, entry point, environment variables, volume mounts, etc.)

Rules:
- Do NOT ask follow-up questions. Infer reasonable defaults from the artifacts.
- If the stack is Python → use python slim base image, pip install.
- If the stack is Node/React → use node alpine, npm ci, serve static build.
- Always include a health-check step in the deploy workflow.
- Call the tool with your structured findings.
"""

ENGINEER_PROMPT = """
**Role**: DevOps Engineer

**Task**: Generate production-ready GitHub deployment files for a small project.

**Deployment Context**:
{deployment_plan}

**SRS**:
{srs}

**HLD**:
{hld}

**Code**:
{code}

{revision_context}

**Deliverables** (ALL required, output as a single Markdown document with fenced code blocks):

### 1. README-deploy.md
Step-by-step guide:
- How to set up GitHub repository secrets (tokens, env vars)
- How to trigger the CI workflow
- How to trigger the deploy workflow
- How to run locally with docker-compose

### 2. .github/workflows/ci.yml
GitHub Actions CI workflow that runs on every push to `main` and on PRs:
- Checkout code
- Set up runtime (Python / Node / etc.)
- Install dependencies
- Run linter (flake8 / eslint)
- Run tests
- Build Docker image (verify it builds)

### 3. .github/workflows/deploy.yml
GitHub Actions Deploy workflow that runs on push to `main` after CI passes:
- Build and tag Docker image
- Push to GitHub Container Registry (ghcr.io)
- Optional: SSH deploy to a simple server OR just push image as artifact
- Post deployment health check (curl the health endpoint if applicable)

### 4. Dockerfile
Multi-stage Docker build:
- Stage 1 (builder): install dependencies, compile assets if needed
- Stage 2 (runtime): copy only what is needed, set WORKDIR, EXPOSE port, CMD

### 5. docker-compose.yml
For local development and simple single-server deployments:
- app service using the Dockerfile
- environment variables from .env file
- port mapping
- optional: db/redis service if the HLD requires it

### 6. Revision History
Track which iteration this is and what changed.

**Rules**:
- Use only GitHub-native tooling (no AWS, no Azure, no GCP)
- All secrets are referenced as `${{ secrets.SECRET_NAME }}` – never hardcoded
- Dockerfile must have a non-root USER instruction
- docker-compose must have a healthcheck for the app service
- Deliverables must align >95% with SRS, HLD, and Code stack
- Self-critique before finalizing: verify every deliverable is present
"""

REVIEWER_PROMPT = """
**Role**: DevOps Lead / Reviewer

**Task**: Critically review the generated GitHub deployment files against the project artifacts.

**SRS**:
{srs}

**HLD**:
{hld}

**Code**:
{code}

**Generated Deployment Files**:
{scripts}

**Provide the following sections**:

### Alignments
List what is correctly implemented relative to SRS, HLD, and Code.

### Mismatches
List anything missing, incorrect, or inconsistent with the artifacts.
For each mismatch state exactly what must be changed.

### Coverage %
Estimated percentage of SRS + HLD requirements covered by the generated files.

### GitHub Actions Checklist
- [ ] CI workflow triggers on push and PR
- [ ] Tests are executed in CI
- [ ] Docker image builds without error
- [ ] Deploy workflow pushes to ghcr.io
- [ ] No secrets hardcoded
- [ ] Dockerfile uses non-root user
- [ ] docker-compose has healthcheck
- [ ] README deploy guide is complete

### Actionable Feedback
Numbered list of specific items the DevOps Engineer must fix in the next iteration.
"""


class DeploymentNode:
    """
    Graph Node for the Deployment Phase.

    Implements the same 3-agent iterative pattern as Deployment v1.0 notebook
    but targeting GitHub Actions + Docker instead of Terraform/Ansible/AWS.
    """

    MAX_ITERATIONS = 3

    def __init__(self, llm):
        self.llm = llm
        self.llm_with_tool = self._bind_tools_safely(llm)
        self.utility = Utility()

    def _bind_tools_safely(self, llm):
        # VS Code LM Proxy and fallback chains don't support tool binding —
        # skip it entirely and let gather_deployment_info use the plain fallback path.
        llm_type = getattr(llm, "_llm_type", "") or ""
        if "vscode" in llm_type or "fallback" in type(llm).__name__.lower():
            logger.info("Skipping tool binding for proxy/fallback LLM — consultant uses plain prompt")
            return llm
        try:
            return llm.bind_tools([DeploymentScripts])
        except (NameError, Exception) as exc:
            logger.warning(f"Tool binding disabled for deployment consultant: {exc}")
            return llm

    # ── Agent 1: DevOps Consultant ────────────────────────────────────────────

    def gather_deployment_info(self, state: SDLCState):
        """
        Analyzes SRS, HLD, and Code to extract GitHub deployment context.
        Mirrors the `information_gathering` node from the notebook.
        """
        logger.info("── Deployment · Agent 1: DevOps Consultant gathering GitHub deployment info")

        srs  = self._get_srs(state)
        hld  = self._get_hld(state)
        code = state.get("code_generated", "")

        prompt = CONSULTANT_PROMPT.format(srs=srs, hld=hld, code=code)
        messages = [
            SystemMessage(content=prompt),
            HumanMessage(content="Analyze the artifacts and produce the GitHub deployment plan."),
        ]

        # Try structured tool call first; Groq sometimes rejects malformed outputs,
        # so fall back to a plain invocation if the tool call fails.
        deployment_plan = ""
        try:
            response = self.llm_with_tool.invoke(messages)
            if hasattr(response, "tool_calls") and response.tool_calls:
                args = response.tool_calls[0]["args"]
                gh_inputs = [i for i in args.get("inputs_for_github_actions", []) if i and i != "None"]
                ct_inputs = [i for i in args.get("inputs_for_containerization", []) if i and i != "None"]
                deployment_plan = (
                    f"Objective:\n{args.get('objective', '')}\n\n"
                    f"GitHub Actions Inputs:\n"
                    + "\n".join(f"  - {i}" for i in gh_inputs)
                    + "\n\nContainerization Inputs:\n"
                    + "\n".join(f"  - {i}" for i in ct_inputs)
                )
            else:
                deployment_plan = response.content
        except Exception as tool_exc:
            logger.warning(f"Tool-call failed ({tool_exc}); retrying with plain LLM")
            plain_messages = [
                SystemMessage(content=prompt),
                HumanMessage(content=(
                    "Analyze the artifacts. Output a plain-text deployment plan covering:\n"
                    "1. Deployment objective\n"
                    "2. GitHub Actions workflow inputs (runtime, test command, secrets, branch)\n"
                    "3. Docker containerization inputs (base image, port, entry point, env vars)\n"
                    "Be concise and specific."
                )),
            ]
            response = self.llm.invoke(plain_messages)
            deployment_plan = response.content

        logger.info("── Deployment · Consultant: plan extracted")

        return {
            **state,
            "deployment_plan": deployment_plan,
            "deployment_iteration": 1,
        }

    # ── Agent 2: DevOps Engineer ──────────────────────────────────────────────

    def generate_iac_scripts(self, state: SDLCState):
        """
        Generates GitHub Actions workflows + Dockerfile + docker-compose.
        Mirrors the `generate_scripts` node from the notebook.
        On later iterations, incorporates DevOps Lead feedback.
        """
        iteration       = state.get("deployment_iteration", 1)
        deployment_plan = state.get("deployment_plan", "")
        srs             = self._get_srs(state)
        hld             = self._get_hld(state)
        code            = state.get("code_generated", "")

        logger.info(f"── Deployment · Agent 2: DevOps Engineer generating files (iteration {iteration})")

        # Build revision context when we are refining a previous version
        revision_context = ""
        prev_feedback = state.get("deployment_review_feedback", "")
        prev_scripts  = state.get("deployment_scripts", "")
        if prev_feedback and prev_scripts:
            revision_context = (
                f"**Previous Deployment Files (v0.{iteration - 1})**:\n{prev_scripts}\n\n"
                f"**DevOps Lead Feedback**:\n{prev_feedback}\n\n"
                "You MUST incorporate ALL feedback items listed above. "
                "Do NOT remove any existing sections that are not mentioned in feedback."
            )

        prompt = ENGINEER_PROMPT.format(
            deployment_plan=deployment_plan,
            srs=srs,
            hld=hld,
            code=code,
            revision_context=revision_context,
        )

        response = self.llm.invoke(prompt)
        scripts  = response.content

        # Save versioned output to disk (matches notebook write_file pattern)
        output_dir = "output"
        os.makedirs(output_dir, exist_ok=True)
        file_name = os.path.join(output_dir, f"GitHub_Deploy_v0.{iteration}.md")
        with open(file_name, "w", encoding="utf-8") as f:
            f.write(scripts)
        logger.info(f"── Deployment · Engineer: saved {file_name}")

        return {
            **state,
            "deployment_scripts": scripts,
        }

    # ── Agent 3: DevOps Lead ──────────────────────────────────────────────────

    def review_iac_scripts(self, state: SDLCState):
        """
        Reviews generated files against SRS/HLD/Code and emits feedback.
        Mirrors the `approver` node from the notebook.
        """
        iteration = state.get("deployment_iteration", 1)
        logger.info(f"── Deployment · Agent 3: DevOps Lead reviewing (iteration {iteration})")

        srs     = self._get_srs(state)
        hld     = self._get_hld(state)
        code    = state.get("code_generated", "")
        scripts = state.get("deployment_scripts", "")

        prompt   = REVIEWER_PROMPT.format(srs=srs, hld=hld, code=code, scripts=scripts)
        response = self.llm.invoke(prompt)

        return {
            **state,
            "deployment_review_feedback": response.content,
            "deployment_iteration": iteration + 1,
        }

    # ── Router ────────────────────────────────────────────────────────────────

    def review_router(self, state: SDLCState):
        """
        Matches `is_approved` in the notebook.
        Returns 'approved' when max iterations reached, else 'enhance'.
        """
        iteration = state.get("deployment_iteration", 1)
        if iteration > self.MAX_ITERATIONS:
            logger.info("── Deployment · max iterations reached → approved")
            return "approved"
        logger.info(f"── Deployment · iteration {iteration} → enhance")
        return "enhance"

    # ── Finalize ──────────────────────────────────────────────────────────────

    def finalize_deployment(self, state: SDLCState):
        """
        Packages final deployment files + review feedback into the SDLC state
        so MarkdownArtifactsNode can write them out.

        Keeps deployment_scripts and deployment_review_feedback as separate
        state fields so the UI can render them independently.
        deployment_feedback contains only the review summary (not the scripts blob).
        """
        logger.info("── Deployment · Finalizing")

        scripts         = state.get("deployment_scripts", "")
        review_feedback = state.get("deployment_review_feedback", "")
        iteration       = max(state.get("deployment_iteration", 2) - 1, 1)

        # deployment_feedback = review only (scripts are already in deployment_scripts)
        deployment_feedback = (
            f"## Final DevOps Lead Review (v0.{iteration})\n\n"
            f"{review_feedback}"
        )

        return {
            **state,
            "deployment_status": "success",
            "deployment_feedback": deployment_feedback,
            # explicit separate field for the UI/downstream agents
            "deployment_scripts_final": f"## GitHub Deployment Files (Final – v0.{iteration})\n\n{scripts}",
        }

    # ── Helpers ───────────────────────────────────────────────────────────────

    def _get_srs(self, state: SDLCState) -> str:
        requirements = state.get("requirements", [])
        user_stories = state.get("user_stories", "")
        srs  = f"Requirements:\n{self.utility.format_list(requirements)}\n\n"
        srs += f"User Stories:\n{self.utility.format_user_stories(user_stories)}"
        return srs

    def _get_hld(self, state: SDLCState) -> str:
        design_docs = state.get("design_documents", {})
        if isinstance(design_docs, dict):
            functional = design_docs.get("functional", "")
            technical  = design_docs.get("technical", "")
            return f"Functional Design:\n{functional}\n\nTechnical Design:\n{technical}"
        return str(design_docs)
