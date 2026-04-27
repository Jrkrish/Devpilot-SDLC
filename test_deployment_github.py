"""
Live integration test for the GitHub-Native Deployment Node.

Runs the full 3-agent LangGraph workflow:
  Agent 1 – DevOps Consultant  : analyzes SRS + HLD + Code
  Agent 2 – DevOps Engineer    : generates GitHub Actions + Dockerfile + docker-compose
  Agent 3 – DevOps Lead        : reviews and gives feedback (up to 3 iterations)

Usage:
  python test_deployment_github.py

Requires:
  GROQ_API_KEY set in .env  (or as environment variable)
"""

import os
import sys
import textwrap
from datetime import datetime

# ── Load .env ─────────────────────────────────────────────────────────────────
try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

# ── Path setup ────────────────────────────────────────────────────────────────
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

# ── Sample project artifacts ──────────────────────────────────────────────────

SRS = """
## Software Requirements Specification – TodoAPI

### Functional Requirements
1. Users can register and log in (JWT-based auth).
2. Authenticated users can create, read, update, and delete their own todos.
3. Each todo has: id, title, description, status (pending/done), created_at.
4. Todos are paginated (max 20 per page).

### Non-Functional Requirements
- REST API accessible over HTTPS.
- Response time < 200ms for read operations.
- 99.9% uptime target.

### Stack
- Language: Python 3.11
- Framework: FastAPI
- Database: PostgreSQL 15
- Auth: JWT (python-jose)
- Container: Docker
"""

HLD = """
## High Level Design – TodoAPI

### Architecture
Single-container deployment.
  App (FastAPI) ──► PostgreSQL (separate container via docker-compose)

### API Endpoints
  POST /auth/register    – create user
  POST /auth/login       – returns JWT
  GET  /todos            – list todos (paginated, auth required)
  POST /todos            – create todo (auth required)
  PUT  /todos/{id}       – update todo (auth required)
  DELETE /todos/{id}     – delete todo (auth required)
  GET  /health           – health check (public)

### Data Model
  users  (id, email, hashed_password, created_at)
  todos  (id, user_id FK, title, description, status, created_at)

### Deployment Target
GitHub Container Registry (ghcr.io) via GitHub Actions.
Branch strategy: push to main triggers CI then deploy.
"""

CODE = """
# main.py
from fastapi import FastAPI, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from pydantic import BaseModel
from typing import Optional, List
import uvicorn

app = FastAPI(title="TodoAPI", version="1.0.0")
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login")

class TodoCreate(BaseModel):
    title: str
    description: Optional[str] = ""

class TodoResponse(BaseModel):
    id: int
    title: str
    description: str
    status: str

@app.get("/health")
def health():
    return {"status": "ok", "version": "1.0.0"}

@app.get("/todos", response_model=List[TodoResponse])
def list_todos(token: str = Depends(oauth2_scheme)):
    return []

@app.post("/todos", response_model=TodoResponse, status_code=201)
def create_todo(todo: TodoCreate, token: str = Depends(oauth2_scheme)):
    return {"id": 1, "title": todo.title, "description": todo.description, "status": "pending"}

if __name__ == "__main__":
    uvicorn.run(app, host="0.0.0.0", port=8000)

# requirements.txt
# fastapi==0.111.0
# uvicorn[standard]==0.30.0
# python-jose[cryptography]==3.3.0
# passlib[bcrypt]==1.7.4
# psycopg2-binary==2.9.9
# pydantic==2.7.0
"""


# ── Helpers ───────────────────────────────────────────────────────────────────

def banner(title: str):
    width = 70
    print("\n" + "-" * width)
    print(f"  {title}")
    print("-" * width)

def section(label: str, content: str, max_lines: int = 30):
    print(f"\n.... {label}")
    lines = content.strip().splitlines()
    if len(lines) <= max_lines:
        print(content.strip())
    else:
        print("\n".join(lines[:max_lines]))
        print(f"  ... [{len(lines) - max_lines} more lines] ...")

def check(label: str, passed: bool):
    icon = "[OK]" if passed else "[FAIL]"
    print(f"  [{icon}] {label}")
    return passed


# ── Main test ─────────────────────────────────────────────────────────────────

def run_test():
    banner("DevPilot - GitHub Deployment Node - Live Integration Test")
    print(f"  Started : {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    # ── Check API key ──────────────────────────────────────────────────────
    api_key = os.getenv("GROQ_API_KEY")
    if not api_key:
        print("\n  [[FAIL]] GROQ_API_KEY not found in environment / .env")
        print("      Set it and retry:  GROQ_API_KEY=gsk_... python test_deployment_github.py")
        sys.exit(1)
    print(f"  [[OK]] GROQ_API_KEY found ({api_key[:8]}...)")

    # ── Build LLM ─────────────────────────────────────────────────────────
    try:
        from langchain_groq import ChatGroq
        llm = ChatGroq(
            api_key=api_key,
            model="llama-3.1-8b-instant",
            temperature=0,
            max_retries=3,
            timeout=60,
        )
        print("  [[OK]] Groq LLM initialised (llama-3.1-8b-instant)")
    except Exception as exc:
        print(f"\n  [[FAIL]] Failed to initialise Groq LLM: {exc}")
        sys.exit(1)

    # ── Import node ────────────────────────────────────────────────────────
    try:
        from src.dev_pilot.nodes.deployment_node import DeploymentNode
        node = DeploymentNode(llm)
        print("  [[OK]] DeploymentNode imported")
    except Exception as exc:
        print(f"\n  [[FAIL]] Failed to import DeploymentNode: {exc}")
        sys.exit(1)

    # ── Build initial state ────────────────────────────────────────────────
    state = {
        "project_name": "TodoAPI",
        "requirements": [
            "JWT-based user auth",
            "CRUD todos per user",
            "PostgreSQL persistence",
            "Paginated listing",
        ],
        "user_stories": [],
        "design_documents": {
            "functional": HLD,
            "technical": HLD,
        },
        "code_generated": CODE,
        "deployment_plan": "",
        "deployment_scripts": "",
        "deployment_review_feedback": "",
        "deployment_iteration": 1,
        "deployment_status": "",
        "deployment_feedback": "",
    }

    results = {}

    # ════════════════════════════════════════════════════════════════════════
    # AGENT 1 – DevOps Consultant
    # ════════════════════════════════════════════════════════════════════════
    banner("Agent 1 – DevOps Consultant (gathering GitHub deployment context)")
    try:
        state = node.gather_deployment_info(state)
        plan = state.get("deployment_plan", "")
        results["consultant_ok"] = bool(plan)
        section("Deployment Plan", plan, max_lines=25)
        check("Plan extracted", bool(plan))
        check("Iteration remains 1", state["deployment_iteration"] == 1)
        check("GitHub/Docker keywords present",
              any(kw in plan.lower() for kw in ["github", "docker", "actions", "container", "image"]))
    except Exception as exc:
        print(f"\n  [[FAIL]] Consultant failed: {exc}")
        results["consultant_ok"] = False

    # ════════════════════════════════════════════════════════════════════════
    # AGENT 2 + AGENT 3  (loop up to MAX_ITERATIONS)
    # ════════════════════════════════════════════════════════════════════════
    results["engineer_iterations"] = []
    results["lead_iterations"] = []

    while True:
        iteration = state.get("deployment_iteration", 1)

        # ── Agent 2: DevOps Engineer ───────────────────────────────────────
        banner(f"Agent 2 – DevOps Engineer (generating files, iteration {iteration})")
        try:
            state = node.generate_iac_scripts(state)
            scripts = state.get("deployment_scripts", "")
            results["engineer_iterations"].append(bool(scripts))

            section(f"Generated Deployment Files (v0.{iteration})", scripts, max_lines=40)

            has_ci     = "ci.yml" in scripts or "on:" in scripts or "workflow" in scripts.lower()
            has_docker = "dockerfile" in scripts.lower() or "FROM " in scripts
            has_compose = "docker-compose" in scripts.lower() or "services:" in scripts
            has_readme  = "readme" in scripts.lower() or "## " in scripts

            check("CI workflow present",     has_ci)
            check("Dockerfile present",      has_docker)
            check("docker-compose present",  has_compose)
            check("README section present",  has_readme)
            check("No hardcoded secrets",    "ghp_" not in scripts and "hf_" not in scripts)

            output_file = f"output/GitHub_Deploy_v0.{iteration}.md"
            check(f"File saved: {output_file}", os.path.exists(output_file))

        except Exception as exc:
            print(f"\n  [[FAIL]] Engineer failed: {exc}")
            results["engineer_iterations"].append(False)
            break

        # ── Agent 3: DevOps Lead ───────────────────────────────────────────
        banner(f"Agent 3 – DevOps Lead (reviewing iteration {iteration})")
        try:
            state = node.review_iac_scripts(state)
            feedback = state.get("deployment_review_feedback", "")
            results["lead_iterations"].append(bool(feedback))

            section(f"Review Feedback (iteration {iteration})", feedback, max_lines=30)

            check("Feedback received",      bool(feedback))
            check("Alignments mentioned",
                  "alignment" in feedback.lower() or "align" in feedback.lower() or "match" in feedback.lower())
            check("Iteration incremented",  state["deployment_iteration"] == iteration + 1)

        except Exception as exc:
            print(f"\n  [[FAIL]] Lead review failed: {exc}")
            results["lead_iterations"].append(False)
            break

        # ── Router decision ────────────────────────────────────────────────
        decision = node.review_router(state)
        print(f"\n  [->] Router decision: {decision.upper()}")
        if decision == "approved":
            break

    # ════════════════════════════════════════════════════════════════════════
    # Finalize
    # ════════════════════════════════════════════════════════════════════════
    banner("Finalize – packaging deployment feedback")
    try:
        state = node.finalize_deployment(state)
        results["finalize_ok"] = state.get("deployment_status") == "success"

        check("deployment_status == success",  results["finalize_ok"])
        check("deployment_feedback populated", bool(state.get("deployment_feedback")))
        check("GitHub Deployment Files heading",
              "GitHub Deployment Files" in state.get("deployment_feedback", ""))
        check("DevOps Lead Review heading",
              "DevOps Lead Review" in state.get("deployment_feedback", ""))
    except Exception as exc:
        print(f"\n  [[FAIL]] Finalize failed: {exc}")
        results["finalize_ok"] = False

    # ════════════════════════════════════════════════════════════════════════
    # Summary
    # ════════════════════════════════════════════════════════════════════════
    banner("Test Summary")

    all_checks = [
        results.get("consultant_ok", False),
        all(results.get("engineer_iterations", [False])),
        all(results.get("lead_iterations", [False])),
        results.get("finalize_ok", False),
    ]

    check("Consultant extracted plan",           results.get("consultant_ok", False))
    check(f"Engineer ran {len(results.get('engineer_iterations', []))} iteration(s)",
          all(results.get("engineer_iterations", [False])))
    check(f"Lead reviewed {len(results.get('lead_iterations', []))} iteration(s)",
          all(results.get("lead_iterations", [False])))
    check("Workflow finalized successfully",      results.get("finalize_ok", False))

    print()
    if all(all_checks):
        print("  [OK]  ALL CHECKS PASSED — GitHub deployment node works end-to-end.")
    else:
        failed = sum(1 for c in all_checks if not c)
        print(f"  [FAIL]  {failed}/{len(all_checks)} checks FAILED — see output above.")

    print(f"\n  Finished: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print()
    return all(all_checks)


if __name__ == "__main__":
    ok = run_test()
    sys.exit(0 if ok else 1)
