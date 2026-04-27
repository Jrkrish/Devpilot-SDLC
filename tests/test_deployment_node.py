"""
Tests for the Deployment Node – GitHub-Native Deployment Workflow.

Covers:
  - gather_deployment_info (DevOps Consultant)
  - generate_iac_scripts   (DevOps Engineer)
  - review_iac_scripts     (DevOps Lead)
  - review_router          (iteration logic)
  - finalize_deployment    (packaging)
  - Helper methods         (_get_srs, _get_hld)
  - DeploymentScripts model
  - End-to-end mocked flow
"""

import os
import sys
import pytest
from unittest.mock import Mock, MagicMock, patch

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from src.dev_pilot.nodes.deployment_node import DeploymentNode, DeploymentScripts


# ── Helpers ───────────────────────────────────────────────────────────────────

def _make_mock_llm(content="mock response", tool_calls=None):
    mock_llm = MagicMock()
    mock_response = MagicMock()
    mock_response.content = content
    mock_response.tool_calls = tool_calls or []
    mock_llm.invoke.return_value = mock_response
    mock_llm.bind_tools.return_value = mock_llm
    return mock_llm


def _make_sample_state(**overrides):
    state = {
        "project_name": "TodoAPI",
        "requirements": [
            "Build a REST API for managing todos",
            "Use PostgreSQL for persistence",
            "Support user authentication",
        ],
        "user_stories": [],
        "design_documents": {
            "functional": "Expose CRUD endpoints /todos and /users via REST.",
            "technical": "Stack: Python 3.11, FastAPI, PostgreSQL, Docker.",
        },
        "code_generated": (
            "# main.py\n"
            "from fastapi import FastAPI\n"
            "app = FastAPI()\n\n"
            "@app.get('/health')\n"
            "def health():\n"
            "    return {'status': 'ok'}\n"
        ),
        "deployment_plan": "",
        "deployment_scripts": "",
        "deployment_review_feedback": "",
        "deployment_iteration": 1,
        "deployment_status": "",
        "deployment_feedback": "",
    }
    state.update(overrides)
    return state


# ── DeploymentScripts model ───────────────────────────────────────────────────

class TestDeploymentScriptsModel:

    def test_valid_model(self):
        ds = DeploymentScripts(
            objective="Deploy FastAPI app via GitHub Actions",
            inputs_for_github_actions=["python 3.11", "pytest", "ghcr.io push"],
            inputs_for_containerization=["python:3.11-slim", "port 8000", "uvicorn"],
        )
        assert ds.objective == "Deploy FastAPI app via GitHub Actions"
        assert "python 3.11" in ds.inputs_for_github_actions
        assert "port 8000" in ds.inputs_for_containerization

    def test_model_rejects_missing_fields(self):
        with pytest.raises(Exception):
            DeploymentScripts(objective="Deploy")  # missing required lists


# ── DevOps Consultant ─────────────────────────────────────────────────────────

class TestGatherDeploymentInfo:

    def test_extracts_plan_from_tool_call(self):
        """Structured tool call → plan built from GitHub/Docker inputs."""
        tool_calls = [{
            "args": {
                "objective": "Deploy FastAPI app to GitHub Container Registry",
                "inputs_for_github_actions": ["python 3.11", "pytest", "docker build"],
                "inputs_for_containerization": ["python:3.11-slim", "port 8000", "uvicorn"],
            }
        }]
        mock_llm = _make_mock_llm(content="ignored", tool_calls=tool_calls)
        node = DeploymentNode(mock_llm)

        result = node.gather_deployment_info(_make_sample_state())

        assert "Deploy FastAPI app to GitHub Container Registry" in result["deployment_plan"]
        assert "python 3.11" in result["deployment_plan"]
        assert "port 8000" in result["deployment_plan"]
        assert result["deployment_iteration"] == 1

    def test_falls_back_to_content_when_no_tool_call(self):
        """No tool call → raw LLM content used as deployment plan."""
        mock_llm = _make_mock_llm(content="Deploy with GitHub Actions and Docker")
        node = DeploymentNode(mock_llm)

        result = node.gather_deployment_info(_make_sample_state())

        assert result["deployment_plan"] == "Deploy with GitHub Actions and Docker"
        assert result["deployment_iteration"] == 1

    def test_preserves_existing_state_fields(self):
        mock_llm = _make_mock_llm(content="plan")
        node = DeploymentNode(mock_llm)

        result = node.gather_deployment_info(_make_sample_state(project_name="TodoAPI"))

        assert result["project_name"] == "TodoAPI"
        assert result["code_generated"] != ""

    def test_llm_is_called_once(self):
        mock_llm = _make_mock_llm(content="plan")
        node = DeploymentNode(mock_llm)

        node.gather_deployment_info(_make_sample_state())

        mock_llm.invoke.assert_called_once()


# ── DevOps Engineer ───────────────────────────────────────────────────────────

class TestGenerateIacScripts:

    def _run_generate(self, node, state):
        with patch("src.dev_pilot.nodes.deployment_node.os.makedirs"):
            with patch("builtins.open", create=True) as mock_open:
                mock_open.return_value.__enter__ = Mock(return_value=Mock())
                mock_open.return_value.__exit__ = Mock(return_value=False)
                return node.generate_iac_scripts(state)

    def test_generates_scripts_first_iteration(self):
        mock_llm = _make_mock_llm(
            content="### ci.yml\n```yaml\non: push\n```\n### Dockerfile\n```\nFROM python:3.11-slim\n```"
        )
        node = DeploymentNode(mock_llm)
        state = _make_sample_state(deployment_plan="Deploy via GitHub Actions", deployment_iteration=1)

        result = self._run_generate(node, state)

        assert "ci.yml" in result["deployment_scripts"]
        assert "Dockerfile" in result["deployment_scripts"]
        mock_llm.invoke.assert_called_once()

    def test_includes_revision_context_on_iteration_2(self):
        """Iteration 2: prompt must contain previous scripts AND feedback."""
        mock_llm = _make_mock_llm(content="# revised deploy files")
        node = DeploymentNode(mock_llm)
        state = _make_sample_state(
            deployment_plan="Deploy via GitHub Actions",
            deployment_iteration=2,
            deployment_scripts="# old ci.yml",
            deployment_review_feedback="Missing non-root user in Dockerfile",
        )

        self._run_generate(node, state)

        prompt = mock_llm.invoke.call_args[0][0]
        assert "Missing non-root user" in prompt
        assert "old ci.yml" in prompt

    def test_no_revision_context_on_first_iteration(self):
        """Iteration 1: prompt must NOT contain Previous Scripts section."""
        mock_llm = _make_mock_llm(content="# fresh deploy files")
        node = DeploymentNode(mock_llm)
        state = _make_sample_state(deployment_plan="plan", deployment_iteration=1)

        self._run_generate(node, state)

        prompt = mock_llm.invoke.call_args[0][0]
        assert "Previous Deployment Files" not in prompt

    def test_output_filename_uses_iteration(self):
        """Output file should be GitHub_Deploy_v0.{iteration}.md."""
        mock_llm = _make_mock_llm(content="scripts")
        node = DeploymentNode(mock_llm)
        state = _make_sample_state(deployment_iteration=2, deployment_plan="plan")

        with patch("src.dev_pilot.nodes.deployment_node.os.makedirs"):
            with patch("builtins.open", create=True) as mock_open:
                ctx = Mock()
                mock_open.return_value.__enter__ = Mock(return_value=ctx)
                mock_open.return_value.__exit__ = Mock(return_value=False)
                node.generate_iac_scripts(state)

        opened_path = mock_open.call_args[0][0]
        assert "GitHub_Deploy_v0.2.md" in opened_path


# ── DevOps Lead ───────────────────────────────────────────────────────────────

class TestReviewIacScripts:

    def test_returns_feedback_and_increments_iteration(self):
        mock_llm = _make_mock_llm(content="Coverage: 90%. Missing: healthcheck in docker-compose.")
        node = DeploymentNode(mock_llm)
        state = _make_sample_state(deployment_scripts="# deploy files", deployment_iteration=1)

        result = node.review_iac_scripts(state)

        assert "Coverage: 90%" in result["deployment_review_feedback"]
        assert "docker-compose" in result["deployment_review_feedback"]
        assert result["deployment_iteration"] == 2

    def test_each_call_increments_by_one(self):
        mock_llm = _make_mock_llm(content="feedback")
        node = DeploymentNode(mock_llm)

        for start, expected in [(2, 3), (3, 4)]:
            state = _make_sample_state(deployment_iteration=start)
            result = node.review_iac_scripts(state)
            assert result["deployment_iteration"] == expected

    def test_reviewer_receives_all_artifacts(self):
        """Reviewer prompt must include SRS, HLD, Code, and generated scripts."""
        mock_llm = _make_mock_llm(content="review")
        node = DeploymentNode(mock_llm)
        state = _make_sample_state(
            deployment_scripts="# ci.yml content here",
            deployment_iteration=1,
        )

        node.review_iac_scripts(state)

        prompt = mock_llm.invoke.call_args[0][0]
        assert "TodoAPI" in prompt or "todos" in prompt.lower() or "REST API" in prompt
        assert "ci.yml content here" in prompt


# ── review_router ─────────────────────────────────────────────────────────────

class TestReviewRouter:

    def test_approved_after_max_iterations(self):
        """MAX_ITERATIONS=3, so iteration 4 → approved."""
        node = DeploymentNode(_make_mock_llm())
        assert node.review_router(_make_sample_state(deployment_iteration=4)) == "approved"

    def test_enhance_within_max_iterations(self):
        node = DeploymentNode(_make_mock_llm())
        for i in [1, 2, 3]:
            assert node.review_router(_make_sample_state(deployment_iteration=i)) == "enhance"

    def test_boundary_exactly_at_max_is_still_enhance(self):
        node = DeploymentNode(_make_mock_llm())
        node.MAX_ITERATIONS = 3
        assert node.review_router(_make_sample_state(deployment_iteration=3)) == "enhance"
        assert node.review_router(_make_sample_state(deployment_iteration=4)) == "approved"


# ── finalize_deployment ───────────────────────────────────────────────────────

class TestFinalizeDeployment:

    def test_sets_success_status(self):
        node = DeploymentNode(_make_mock_llm())
        result = node.finalize_deployment(_make_sample_state(
            deployment_scripts="# final files",
            deployment_review_feedback="All good",
            deployment_iteration=4,
        ))
        assert result["deployment_status"] == "success"

    def test_packages_scripts_and_review(self):
        node = DeploymentNode(_make_mock_llm())
        result = node.finalize_deployment(_make_sample_state(
            deployment_scripts="on: push\njobs: build",
            deployment_review_feedback="98% aligned",
            deployment_iteration=4,
        ))
        assert "on: push" in result["deployment_feedback"]
        assert "98% aligned" in result["deployment_feedback"]

    def test_version_label_is_correct(self):
        """iteration 4 → last completed iteration = 3 → label v0.3."""
        node = DeploymentNode(_make_mock_llm())
        result = node.finalize_deployment(_make_sample_state(deployment_iteration=4))
        assert "v0.3" in result["deployment_feedback"]

    def test_final_section_heading_present(self):
        node = DeploymentNode(_make_mock_llm())
        result = node.finalize_deployment(_make_sample_state(deployment_iteration=4))
        assert "GitHub Deployment Files" in result["deployment_feedback"]
        assert "DevOps Lead Review" in result["deployment_feedback"]


# ── Helpers ───────────────────────────────────────────────────────────────────

class TestHelpers:

    def test_get_srs_includes_requirements(self):
        node = DeploymentNode(_make_mock_llm())
        srs = node._get_srs(_make_sample_state())
        assert "REST API" in srs
        assert "PostgreSQL" in srs

    def test_get_hld_dict(self):
        node = DeploymentNode(_make_mock_llm())
        hld = node._get_hld(_make_sample_state())
        assert "CRUD endpoints" in hld
        assert "FastAPI" in hld

    def test_get_hld_string_fallback(self):
        node = DeploymentNode(_make_mock_llm())
        hld = node._get_hld(_make_sample_state(design_documents="Simple HLD"))
        assert "Simple HLD" in hld

    def test_get_srs_empty_requirements(self):
        node = DeploymentNode(_make_mock_llm())
        srs = node._get_srs(_make_sample_state(requirements=[], user_stories=[]))
        assert "Requirements:" in srs


# ── End-to-end mocked flow ────────────────────────────────────────────────────

class TestEndToEndFlow:

    def _run_generate(self, node, state):
        with patch("src.dev_pilot.nodes.deployment_node.os.makedirs"):
            with patch("builtins.open", create=True) as mock_open:
                mock_open.return_value.__enter__ = Mock(return_value=Mock())
                mock_open.return_value.__exit__ = Mock(return_value=False)
                return node.generate_iac_scripts(state)

    def test_full_three_iteration_workflow(self):
        """Simulates: gather → generate → review → ×3 → finalize."""
        mock_llm = _make_mock_llm()
        node = DeploymentNode(mock_llm)
        state = _make_sample_state()

        # 1. Consultant
        mock_llm.invoke.return_value = MagicMock(
            content="Deploy via GitHub Actions + Docker", tool_calls=[]
        )
        state = node.gather_deployment_info(state)
        assert state["deployment_iteration"] == 1

        # 2. Engineer iteration 1
        mock_llm.invoke.return_value = MagicMock(content="# ci.yml v1\n# Dockerfile v1")
        state = self._run_generate(node, state)
        assert "ci.yml v1" in state["deployment_scripts"]

        # 3. Lead review 1 → iteration becomes 2
        mock_llm.invoke.return_value = MagicMock(content="Missing non-root user")
        state = node.review_iac_scripts(state)
        assert state["deployment_iteration"] == 2
        assert node.review_router(state) == "enhance"

        # 4. Engineer iteration 2
        mock_llm.invoke.return_value = MagicMock(content="# ci.yml v2\nUSER appuser")
        state = self._run_generate(node, state)
        assert "appuser" in state["deployment_scripts"]

        # 5. Lead review 2 → iteration becomes 3
        mock_llm.invoke.return_value = MagicMock(content="Missing healthcheck in docker-compose")
        state = node.review_iac_scripts(state)
        assert state["deployment_iteration"] == 3
        assert node.review_router(state) == "enhance"

        # 6. Engineer iteration 3
        mock_llm.invoke.return_value = MagicMock(content="# ci.yml v3\nhealthcheck: test curl")
        state = self._run_generate(node, state)
        assert "healthcheck" in state["deployment_scripts"]

        # 7. Lead review 3 → iteration becomes 4
        mock_llm.invoke.return_value = MagicMock(content="All aligned. Coverage 97%")
        state = node.review_iac_scripts(state)
        assert state["deployment_iteration"] == 4
        assert node.review_router(state) == "approved"

        # 8. Finalize
        state = node.finalize_deployment(state)
        assert state["deployment_status"] == "success"
        assert "ci.yml v3" in state["deployment_feedback"]
        assert "Coverage 97%" in state["deployment_feedback"]
        assert "v0.3" in state["deployment_feedback"]
