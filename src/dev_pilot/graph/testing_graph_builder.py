"""
Testing Phase — LangGraph Workflow Builder

Implements the multi-agent Regression Test Case (RTC) generation workflow
as a LangGraph StateGraph, mirroring the Testing v1.0 notebook:

    1. Gather Information (Test Lead) — extracts testing requirements from SRS + HLD
    2. Generate RTC (Tester) — creates regression test cases
    3. Review RTC (Senior Tester / Approver) — reviews and critiques
    4. Conditional loop: if ENHANCE → back to Generate RTC; if APPROVED → END

Flow Diagram:
    START → Extract Test Requirements → Generate RTC → Review RTC
                                            ↑              ↓
                                            └── enhance ───┘
                                                  ↓ approved
                                                 END
"""

import asyncio
import concurrent.futures
import json
import os
import re as _re
import logging
import sys
from typing import Any, Dict, List, Optional, Annotated
from datetime import datetime

from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph.message import add_messages
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage, ToolMessage
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


def _run_async(coro):
    """Run an async coroutine from a sync context (handles nested event loops)."""
    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(coro)
    # Already inside an event loop (e.g. uvicorn) — spin up a worker thread
    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
        return pool.submit(asyncio.run, coro).result(timeout=180)


# ---------------------------------------------------------------------------
# Mermaid post-processing sanitizer (shared with HLD)
# ---------------------------------------------------------------------------

def sanitize_mermaid(text: str) -> str:
    """Fix common LLM-generated Mermaid syntax errors inside ```mermaid blocks."""

    def _fix_block(m: _re.Match) -> str:
        code = m.group(1)
        code = _re.sub(r'\|>\s', '| ', code)
        code = _re.sub(r'\|>\s*$', '|', code, flags=_re.MULTILINE)
        if code.strip().startswith('graph'):
            code = _re.sub(r'\["([^"]+)"\]', r'[\1]', code)
        return f'```mermaid\n{code}```'

    return _re.sub(r'```mermaid\n([\s\S]*?)```', _fix_block, text)


# =====================================================
# STATE SCHEMA
# =====================================================

from typing_extensions import TypedDict


class TestingState(TypedDict):
    """State schema for Testing workflow."""
    messages: Annotated[list, add_messages]    # Conversation history
    srs: str                                    # Software Requirement Specification
    hld: str                                    # High-Level Design document
    rtc_format: str                             # Expected RTC format template
    iteration: int                              # Current review iteration
    max_iteration: int                          # Maximum review iterations
    gathered_requirements: Optional[str]         # JSON string of gathered testing requirements
    current_rtc: Optional[str]                  # Current Regression Test Cases document
    review_feedback: Optional[str]              # Latest review feedback
    generated_code: Optional[str]               # Generated code from coding phase (if available)
    test_script: Optional[str]                  # Generated pytest test script
    execution_results: Optional[str]            # Real sandbox test execution results
    quality_conclusion: Optional[str]           # Final quality review conclusion
    phase: str                                  # Current phase
    is_clarified: bool                          # Whether requirements gathering is done
    is_complete: bool                           # Whether workflow is finished
    artifacts: dict                             # Artifact storage config


# =====================================================
# TOOL SCHEMAS (for interactive mode)
# =====================================================

class RegressionTestRequirements(BaseModel):
    """Structured output from Test Lead after gathering information."""
    requirements: str = Field(description="Key requirements for regression testing")
    additional_features: str = Field(description="Additional features to test")
    business_domain: str = Field(description="Business domain context")
    architecture_style: str = Field(description="Architecture style (monolith, microservices, etc.)")
    technology_choice: str = Field(description="Technology stack being tested")
    architecture_decisions: str = Field(description="Key architecture decisions affecting testing")
    known_issues: str = Field(description="Known issues or risk areas")
    test_scope: str = Field(description="Scope of regression testing")
    priority_areas: str = Field(description="High-priority areas for testing")
    others: str = Field(description="Any other relevant testing information")


# =====================================================
# OUTPUT FORMAT TEMPLATE
# =====================================================

DEFAULT_RTC_FORMAT = """
# Regression Test Cases Document

## 1. Test Objective & Scope
- Purpose of regression testing
- In-Scope / Out-of-Scope features
- Test environment prerequisites

## 2. Test Cases

For EACH test case use the following format:

- **Test Case ID**: [Unique ID, e.g., TC_UI_01, TC_API_01, TC_INT_01]
- **Title**: [Short descriptive title, e.g., "Verify Login with Valid Credentials"]
- **Description**: [Brief objective of the test case]
- **Preconditions**: [List any setup required before executing the test]
- **Test Steps**:
    1. [Step 1: e.g., Navigate to the login page]
    2. [Step 2: e.g., Enter valid username]
    3. [Step 3: e.g., Enter valid password]
    4. [Step 4: e.g., Click the "Login" button]
- **Test Data**: [List required input values, e.g., Username: user@example.com; Password: Pass123]
- **Expected Result**: [Describe the anticipated outcome, e.g., "User is redirected to the dashboard"]
- **Remarks**: [Any additional notes, dependencies, or known issues]

### Categories to cover:
- **UI / Functional** test cases (TC_UI_XXX) — cover all user-facing features
- **API** test cases (TC_API_XXX) — cover all endpoints
- **Integration** test cases (TC_INT_XXX) — cover service-to-service interactions
- **Edge / Boundary** test cases (TC_EDGE_XXX) — boundary values, error handling
- **Negative** test cases (TC_NEG_XXX) — invalid inputs, error scenarios

## 3. Requirements Traceability Matrix

| Requirement ID | Requirement Description | Test Case IDs | Priority |
|---|---|---|---|

## 4. Test Summary
- Total number of test cases
- Breakdown by category
- Coverage notes
"""



# =====================================================
# PROMPT TEMPLATES
# =====================================================

TEST_LEAD_PROMPT = """
-- Role --
You are a **Regression Test Lead**.

-- Task --
Collect information from the provided SRS and HLD documents that helps to develop
comprehensive regression test cases for the software or application.

You will receive the following inputs:
1. Requirement document (SRS) — contains use case requirements, personas,
   non-functional requirements, use case interaction diagrams and others.
2. High level design (HLD) — contains design, best practices, guidelines and others.

-- Inputs --
SRS Document:
__SRS__

HLD Document:
__HLD__

-- Steps --
1. Identify all testable requirements, features, and modules from the SRS.
2. Study the HLD for architecture style, technology choices, integration points.
3. Identify any missing or unclear details that would affect test case design.
4. Produce a structured summary of testing requirements covering:
   - requirements: Key functional & non-functional requirements for testing
   - additional_features: Extra features to test beyond core requirements
   - business_domain: Business domain context
   - architecture_style: Architecture style (monolith, microservices, etc.)
   - technology_choice: Technology stack being tested
   - architecture_decisions: Key decisions affecting testing
   - known_issues: Known issues or risk areas
   - test_scope: In-scope and out-of-scope areas
   - priority_areas: High-priority test areas

-- Output --
IMPORTANT: You are in AUTOMATED mode. Do NOT ask questions.
Extract ALL testing requirements directly from the SRS and HLD documents.
Produce a comprehensive structured analysis.
"""

TESTER_PROMPT = """
-- Role --
You are a **Tester**. You need to build test cases for regression testing.

-- Task --
As a software tester, generate test cases for regression testing based on
the analysis provided by the Test Lead.

-- Deliverables --
For EACH test case, use this EXACT format:

- **Test Case ID**: [Unique ID, e.g., TC_UI_01]
- **Title**: [Short Title, e.g., "Verify Login with Valid Credentials"]
- **Description**: [Brief objective of the test case]
- **Preconditions**: [List any setup required before executing the test]
- **Test Steps**:
    1. [Step 1: Navigate to the login page]
    2. [Step 2: Enter valid username]
    3. [Step 3: Enter valid password]
    4. [Step 4: Click the "Login" button]
- **Test Data**: [List required input values, e.g., Username: user@example.com; Password: Pass123]
- **Expected Result**: [Describe the anticipated outcome, e.g., "User is redirected to the dashboard"]
- **Remarks**: [Any additional notes]

-- IMPORTANT --
- You MUST self-critique by validating generated deliverables with the provided SRS, HLD and
  additional information from the Test Lead.
- Your deliverables must match more than 95% with SRS, HLD, and the Test Lead analysis.
- Cover these categories: UI/Functional (TC_UI_XXX), API (TC_API_XXX),
  Integration (TC_INT_XXX), Edge/Boundary (TC_EDGE_XXX), Negative (TC_NEG_XXX).
- Include a Requirements Traceability Matrix at the end.
- DO NOT generate quality dashboards, security audit reports, performance metrics, or
  execution summaries. Focus ONLY on regression test cases.

-- Inputs --
Test Lead Analysis: __TEST_REQS__
SRS Document: __SRS__
HLD Document: __HLD__

-- Expected Output Format --
__RTC_FORMAT__
"""


TESTER_REVISION_PROMPT = """
-- Role --
You are a **Tester** — revising regression test cases based on review feedback.

-- Task --
Incorporate the review feedback into the PREVIOUS version of regression test cases.
Ensure NO existing test cases or sections are lost during revision.

-- CRITICAL RULES --
1. Address EVERY point in the review feedback
2. ADD new test cases where gaps were identified
3. IMPROVE existing test cases where critique was given
4. NEVER remove existing test cases unless explicitly asked
5. Self-critique against SRS + HLD after revision — target >95% match
6. DO NOT generate quality dashboards, security audit reports, performance metrics, or
   execution summaries. Focus ONLY on regression test cases.

-- Inputs --
Review Feedback:
__REVIEW__

Previous RTC Document:
__RTC__

SRS Document: __SRS__
HLD Document: __HLD__

-- Expected Output --
__RTC_FORMAT__
"""

REVIEWER_PROMPT = """
-- Role --
You are a **Senior Tester** (Critic / Reviewer).

-- Task --
Analyze the provided SRS, HLD and Regression Test Cases (RTC) document.
Ensure the test cases are complete and aligned with the requirements.

-- Highlight Your Findings as Below --
1. **Alignments**: Which requirements and design elements are properly covered by test cases
2. **Mismatches**: Which requirements or features are NOT covered or inadequately tested
3. **% of Match**: Overall percentage match between SRS, HLD and the RTC document

-- Scoring --
Calculate the alignment score (0-100%):
- If score >= 90%, your FIRST LINE must be: "SATISFIED — [reason]"
- If score < 90%, your FIRST LINE must be: "ENHANCE — [specific gaps to address]"

After the verdict line, provide your detailed analysis of Alignments, Mismatches, and recommendations.

-- Inputs --
RTC Document:
__RTC__

SRS Document: __SRS__
HLD Document: __HLD__
"""


GENERATE_TEST_SCRIPT_PROMPT = """
-- Role --
You are an **Automated Test Script Generator**.

-- Task --
Convert the provided Regression Test Cases (RTC) into an **executable Python pytest test file**.
Each test case in the RTC MUST become one or more real pytest test functions.

-- Rules --
1. Output ONLY valid Python code — no markdown fences, no explanations outside comments.
2. Use `pytest` as the test framework. Do NOT import unittest.
3. Each RTC test case (TC_XXX_XX) → one test function named `test_tc_xxx_xx_<short_title>`.
4. If generated application code is provided, import and test it directly.
5. Otherwise write **specification-based tests** (expected shapes/constants from SRS).
6. For Edge/Boundary tests, use `@pytest.mark.parametrize`.
7. For Negative tests, use `pytest.raises`.
8. Add a docstring to each test: Test Case ID, Title, Expected Result.
9. All tests must be self-contained and runnable with `pytest -v`.

-- GENERATED APPLICATION CODE (if available) --
__GENERATED_CODE__

-- RTC Document --
__RTC__

-- SRS Document --
__SRS__

-- HLD Document --
__HLD__

-- Output --
Output ONLY the Python test file. Nothing else. No markdown.
"""


GENERATE_BROWSER_TEST_PROMPT = """
-- Role --
You are a **Browser Automation Test Generator** using Playwright.

-- Task --
Generate a complete **pytest + playwright** test file that opens a real Chromium browser
and performs automated UI testing of the web application at: __PREVIEW_URL__

-- CRITICAL OUTPUT RULES --
1. Output ONLY valid Python code — no markdown fences, no explanations outside of comments.
2. First two lines MUST be:
      import re, pytest
      from playwright.sync_api import Page, expect
3. Third line: BASE_URL = "__PREVIEW_URL__"
4. Every test function signature: def test_<name>(page: Page):
5. Every test MUST call page.goto(BASE_URL) as its first statement.

-- PLAYWRIGHT RULES --
6. Use `expect(locator)` assertions — NOT Python `assert` on page.content() strings.
   Good:  expect(page.locator("h1")).to_be_visible()
   Bad:   assert "Hello" in page.content()
7. Preferred locators (in order): get_by_role(), get_by_text(), get_by_label(),
   get_by_placeholder(), locator("css-selector")
8. For clicks: page.get_by_role("button", name="Submit").click()
9. For inputs: page.get_by_label("Username").fill("test@example.com")
10. For navigation/waiting: page.wait_for_load_state("networkidle")
11. Take a screenshot at the end of each test:
      page.screenshot(path=f"screenshot_<test_name>.png")
12. For tests that check dynamic state, add page.wait_for_timeout(500) after interactions.

-- TEST COVERAGE (derive from RTC below) --
13. At minimum generate tests for:
    - Page loads without error (status 200, no JS console errors)
    - Key UI elements are visible (headings, buttons, inputs, nav)
    - Core user flows from the RTC (form submit, navigation, display of data)
    - Edge cases: empty inputs, invalid data (if applicable)
14. Each test function must have a docstring with: TC ID | Title | Expected Result.
15. Name tests: test_tc_<id>_<short_title>(page: Page)

-- RTC Document --
__RTC__

-- SRS Document --
__SRS__

-- HLD Document --
__HLD__

-- Output --
Output ONLY the Python test file. No markdown. No explanation text.
"""


QUALITY_CONCLUSION_PROMPT = """
-- Role --
You are a **Quality Assurance Lead** writing the final quality review.

-- Task --
Based on the test case document, the execution results, and the reviewer feedback,
produce a comprehensive Quality Conclusion.

-- Output Format --
## Quality Review Conclusion

### Overall Verdict
[APPROVED / CONDITIONALLY APPROVED / REJECTED]

### Test Coverage Assessment
- Requirements coverage: X%
- Test cases executed: X / X
- Pass rate: X%
- Critical failures: X

### Key Findings
1. [Finding 1]
2. [Finding 2]
...

### Risk Assessment
| Risk Area | Severity | Impact | Mitigation |
|---|---|---|---|
| ... | High/Medium/Low | ... | ... |

### Recommendations
1. [Recommendation 1]
2. [Recommendation 2]
...

### Sign-Off
- Test Lead: Auto-approved
- Reviewer: [SATISFIED/ENHANCED based on review feedback]
- Execution Engine: [X% pass rate]
- **Final Status**: [APPROVED / CONDITIONALLY APPROVED / REJECTED]

-- Inputs --
RTC Document:
__RTC__

Execution Results:
__EXECUTION__

Review Feedback:
__REVIEW__

SRS Document: __SRS__
HLD Document: __HLD__
"""


# =====================================================
# NODE IMPLEMENTATIONS
# =====================================================

class TestingNodes:
    """All node functions for the Testing LangGraph workflow."""

    def __init__(self, llm):
        self.llm = llm
        # bind_tools on RunnableWithFallbacks can trigger NameError ('BaseTool')
        # in Python 3.9 due to typing.get_type_hints() forward-ref resolution.
        try:
            self.llm_with_tool = llm.bind_tools([RegressionTestRequirements])
        except (NameError, AttributeError, TypeError) as e:
            logger.warning(f"bind_tools on wrapper failed ({e}), unwrapping primary runnable")
            primary = getattr(llm, 'runnable', llm)
            try:
                self.llm_with_tool = primary.bind_tools([RegressionTestRequirements])
            except Exception:
                logger.warning("bind_tools not supported on primary LLM, using raw LLM")
                self.llm_with_tool = primary

    # ---- Node: Seek Clarification (interactive mode) ----

    def seek_clarification(self, state: TestingState) -> dict:
        """
        Test Lead node — gathers testing requirements from user (interactive mode).
        Calls RegressionTestRequirements tool when all info is collected.
        """
        srs = state.get("srs", "")
        hld = state.get("hld", "")

        prompt = TEST_LEAD_PROMPT.replace("__SRS__", srs).replace("__HLD__", hld)

        messages = [SystemMessage(content=prompt)] + state.get("messages", [])
        response = self.llm_with_tool.invoke(messages)

        return {"messages": [response]}

    # ---- Node: Conclude Clarification (extract tool call args) ----

    def conclude_clarification(self, state: TestingState) -> dict:
        """
        Extract structured requirements from the tool-call arguments.
        """
        messages = state.get("messages", [])
        last_msg = messages[-1] if messages else None

        gathered = "{}"
        if isinstance(last_msg, AIMessage) and last_msg.tool_calls:
            tool_args = last_msg.tool_calls[0].get("args", {})
            gathered = json.dumps(tool_args, indent=2)

        return {
            "messages": [
                ToolMessage(
                    content="Requirements gathered — proceeding to test case generation",
                    tool_call_id=last_msg.tool_calls[0]["id"] if last_msg and last_msg.tool_calls else "auto",
                )
            ],
            "gathered_requirements": gathered,
            "is_clarified": True,
            "phase": "generate_rtc",
        }

    # ---- Node: Extract Requirements Automatically ----

    def extract_requirements_auto(self, state: TestingState) -> dict:
        """
        Automated requirement extraction — no tool binding, no user interaction.
        Reads SRS + HLD → produces structured testing requirements via LLM.
        """
        srs = state.get("srs", "")
        hld = state.get("hld", "")

        prompt = TEST_LEAD_PROMPT.replace("__SRS__", srs).replace("__HLD__", hld)

        response = self.llm.invoke([
            SystemMessage(content=prompt),
            HumanMessage(content=f"SRS:\n{srs}\n\nHLD:\n{hld}")
        ])

        gathered = response.content

        return {
            "messages": [response],
            "gathered_requirements": gathered,
            "is_clarified": True,
            "phase": "generate_rtc",
        }

    # ---- Node: Generate RTC ----

    def generate_rtc(self, state: TestingState) -> dict:
        """
        Tester node — generates/revises regression test cases.
        """
        srs = state.get("srs", "")
        hld = state.get("hld", "")
        gathered_reqs = state.get("gathered_requirements", "")
        rtc_format = state.get("rtc_format", DEFAULT_RTC_FORMAT)
        current_rtc = state.get("current_rtc")
        review_feedback = state.get("review_feedback")
        iteration = state.get("iteration", 1)

        logger.info(f"🧪 Generating RTC — iteration {iteration}")

        if current_rtc and review_feedback:
            # Revision mode — incorporate feedback
            prompt = (TESTER_REVISION_PROMPT
                      .replace("__REVIEW__", review_feedback)
                      .replace("__RTC__", current_rtc)
                      .replace("__SRS__", srs)
                      .replace("__HLD__", hld)
                      .replace("__RTC_FORMAT__", rtc_format))
            prompt_messages = [
                SystemMessage(content=prompt),
                HumanMessage(content=f"Revise the RTC based on the review feedback above. "
                           f"This is revision iteration {iteration}.")
            ]
        else:
            # Initial generation
            prompt = (TESTER_PROMPT
                      .replace("__TEST_REQS__", gathered_reqs)
                      .replace("__SRS__", srs)
                      .replace("__HLD__", hld)
                      .replace("__RTC_FORMAT__", rtc_format))
            prompt_messages = [
                SystemMessage(content=prompt),
                HumanMessage(content=f"Generate comprehensive regression test cases.\n\nSRS:\n{srs[:2000]}")
            ]

        response = self.llm.invoke(prompt_messages)
        rtc_content = sanitize_mermaid(response.content)

        # Save artifact
        output_dir = state.get("artifacts", {}).get("output_dir", "output")
        os.makedirs(output_dir, exist_ok=True)
        file_name = os.path.join(output_dir, f"rtc_v{iteration}.md")
        try:
            with open(file_name, "w", encoding="utf-8") as f:
                f.write(rtc_content)
            logger.info(f"RTC saved to: {file_name}")
        except Exception as e:
            logger.warning(f"Could not save RTC artifact: {e}")

        return {
            "messages": [response],
            "current_rtc": rtc_content,
            "phase": "review",
        }

    # ---- Node: Review RTC ----

    def review_rtc(self, state: TestingState) -> dict:
        """
        Senior Tester / Quality Reviewer node — reviews RTC and provides feedback.
        """
        srs = state.get("srs", "")
        hld = state.get("hld", "")
        current_rtc = state.get("current_rtc", "")
        iteration = state.get("iteration", 1)

        logger.info(f"📋 Reviewing RTC — iteration {iteration}")

        prompt = (REVIEWER_PROMPT
                  .replace("__RTC__", current_rtc)
                  .replace("__SRS__", srs)
                  .replace("__HLD__", hld))

        response = self.llm.invoke([
            SystemMessage(content=prompt),
            HumanMessage(content="Review the RTC document thoroughly against the SRS and HLD.")
        ])

        review_content = response.content
        new_iteration = iteration + 1

        return {
            "messages": [response],
            "review_feedback": review_content,
            "iteration": new_iteration,
            "phase": "review_complete",
        }

    # ---- Helpers: generated-code file parsing ----

    @staticmethod
    def _parse_code_into_files(generated_code: str) -> List[Dict[str, Any]]:
        """
        Convert a generated_code string (single file or multi-file with separators)
        into a list of {filename, code} dicts.
        """
        import re as _re2
        if not generated_code or generated_code.startswith("No application"):
            return []

        # Try common multi-file separator patterns:
        #   ### filename.ext  |  --- filename.ext ---  |  # File: filename.ext
        header = _re2.compile(
            r'(?:^|\n)(?:#{1,3}\s*(?:[Ff]ile[:\s]+)?|---\s*)([^\s\n<>/\\]+\.[a-zA-Z]{1,10})\s*(?:---\s*)?(?=\n)',
            _re2.MULTILINE,
        )
        matches = list(header.finditer(generated_code))
        if len(matches) >= 2:
            files = []
            for i, m in enumerate(matches):
                fname = m.group(1).strip()
                start = m.end()
                end = matches[i + 1].start() if i + 1 < len(matches) else len(generated_code)
                code = generated_code[start:end].strip()
                # Strip leftover markdown fences
                code = _re2.sub(r'^```[a-zA-Z]*\n?', '', code)
                code = _re2.sub(r'\n?```$', '', code).strip()
                files.append({"filename": fname, "code": code})
            return files

        # Single-file: guess filename from content
        stripped = generated_code.strip()
        if stripped.lower().startswith("<!doctype") or "<html" in stripped[:200].lower():
            return [{"filename": "index.html", "code": stripped}]
        if stripped.startswith("def ") or stripped.startswith("import ") or stripped.startswith("from ") or stripped.startswith("class "):
            return [{"filename": "main.py", "code": stripped}]
        return [{"filename": "index.html", "code": stripped}]

    @staticmethod
    def _is_web_code(generated_code: str) -> bool:
        """Return True if the generated code looks like a web project (HTML/CSS/JS)."""
        if not generated_code or generated_code.startswith("No application"):
            return False
        sample = generated_code[:500].lower()
        return (
            "<!doctype html" in sample
            or "<html" in sample
            or ("<body" in sample and "<head" in sample)
        )

    # ---- Node: Execute Tests (real sandbox) ----

    def execute_tests(self, state: TestingState) -> dict:
        """
        Automated Test Execution Engine:
        1. If the generated code is a web project, host it on a free localhost port
           (never 8080) and run HTTP-based tests against that live preview URL.
        2. Otherwise run specification-based / import-based pytest tests via SandboxRunner.
        """
        srs = state.get("srs", "")
        hld = state.get("hld", "")
        current_rtc = state.get("current_rtc", "")
        generated_code = state.get("generated_code") or "No application code available — write specification-based tests."

        logger.info("⚙️ Generating executable pytest test script from RTC")

        # Decide whether to spin up a live preview server
        preview_server: Optional[Dict] = None
        preview_url = "N/A"
        if self._is_web_code(generated_code):
            try:
                from src.dev_pilot.execution.sandbox_runner import SandboxRunner as _SR
                web_files = self._parse_code_into_files(generated_code)
                if web_files:
                    preview_server = _SR.start_preview_server(web_files, language="html")
                    preview_url = preview_server["url"]
                    logger.info(f"🌐 Preview server started: {preview_url}")
            except Exception as _pe:
                logger.warning(f"Could not start preview server: {_pe}")
                preview_url = "N/A"

        # --- Step 1: LLM generates the test file ---
        # For web previews: generate browser (Playwright) tests.
        # For everything else: generate specification-based pytest tests.
        if preview_url != "N/A":
            active_prompt = (GENERATE_BROWSER_TEST_PROMPT
                             .replace("__PREVIEW_URL__", preview_url)
                             .replace("__RTC__", current_rtc)
                             .replace("__SRS__", srs)
                             .replace("__HLD__", hld))
        else:
            active_prompt = (GENERATE_TEST_SCRIPT_PROMPT
                             .replace("__RTC__", current_rtc)
                             .replace("__SRS__", srs)
                             .replace("__HLD__", hld)
                             .replace("__GENERATED_CODE__", generated_code))
        prompt = active_prompt

        response = self.llm.invoke([
            SystemMessage(content=prompt),
            HumanMessage(content="Generate the complete pytest test file. Output ONLY Python code, "
                         "no markdown fences. Every RTC test case must have a corresponding test function.")
        ])

        test_script = response.content.strip()

        # Strip any markdown fences the LLM may have added
        if test_script.startswith("```"):
            lines = test_script.split("\n")
            # Remove first and last fence lines
            if lines[0].startswith("```"):
                lines = lines[1:]
            if lines and lines[-1].strip() == "```":
                lines = lines[:-1]
            test_script = "\n".join(lines)

        # Save test script artifact
        output_dir = state.get("artifacts", {}).get("output_dir", "output")
        os.makedirs(output_dir, exist_ok=True)
        script_path = os.path.join(output_dir, "test_rtc.py")
        try:
            with open(script_path, "w", encoding="utf-8") as f:
                f.write(test_script)
            logger.info(f"Test script saved to: {script_path}")
        except Exception as e:
            logger.warning(f"Could not save test script: {e}")

        # --- Step 2: Execute tests ---
        execution_report = ""
        try:
            if preview_url != "N/A":
                # Browser-based: open headed Chromium, test the live preview
                logger.info(f"🌐 Running Playwright browser tests against {preview_url}")
                execution_report = self._run_browser_tests_locally(
                    test_script, preview_url, output_dir
                )
            else:
                # No live preview: run specification-based tests in sandbox
                logger.info("🚀 Running specification-based tests via SandboxRunner")
                execution_report = self._run_tests_in_sandbox(test_script, output_dir)
        finally:
            # Always stop the preview server even if tests crash
            if preview_server is not None:
                try:
                    from src.dev_pilot.execution.sandbox_runner import SandboxRunner as _SR2
                    _SR2.stop_preview_server(preview_server)
                    logger.info("🛑 Preview server stopped")
                except Exception as _se:
                    logger.warning(f"Could not stop preview server: {_se}")

        # Save execution results
        try:
            with open(os.path.join(output_dir, "execution_results.md"), "w", encoding="utf-8") as f:
                f.write(execution_report)
            logger.info("Execution results saved")
        except Exception as e:
            logger.warning(f"Could not save execution results: {e}")

        return {
            "messages": [response],
            "test_script": test_script,
            "execution_results": execution_report,
            "phase": "execution_complete",
        }

    # ------------------------------------------------------------------
    # Browser-based test runner (Playwright headed — runs on host)
    # ------------------------------------------------------------------

    def _run_browser_tests_locally(
        self, test_script: str, preview_url: str, output_dir: str
    ) -> str:
        """
        Run playwright browser tests on the host machine against the live preview URL.

        Steps:
          1. pip-install playwright + pytest-playwright (if not present)
          2. playwright install chromium (download browser if needed)
          3. pytest --headed --browser chromium  (visible browser window)
          4. Parse output → structured execution report
        """
        import subprocess
        import tempfile

        tmpdir = tempfile.mkdtemp(prefix="devpilot_browser_")
        script_path = os.path.join(tmpdir, "test_browser.py")

        # Write the generated test script
        with open(script_path, "w", encoding="utf-8") as fh:
            fh.write(test_script)

        # conftest.py — slow down Playwright so the tester can watch
        conftest = os.path.join(tmpdir, "conftest.py")
        with open(conftest, "w", encoding="utf-8") as fh:
            fh.write(
                "import pytest\n\n"
                "@pytest.fixture(scope='session')\n"
                "def browser_type_launch_args(browser_type_launch_args):\n"
                "    return {**browser_type_launch_args, 'slow_mo': 800, 'headless': False}\n\n"
                "@pytest.fixture(scope='session')\n"
                "def browser_context_args(browser_context_args):\n"
                "    return {**browser_context_args, 'viewport': {'width': 1280, 'height': 800}}\n"
            )

        # ---- 1. Install playwright + pytest-playwright ----
        logger.info("[Browser] Installing playwright + pytest-playwright …")
        pip_result = subprocess.run(
            [sys.executable, "-m", "pip", "install", "-q",
             "playwright", "pytest-playwright"],
            capture_output=True, text=True, timeout=120,
        )
        if pip_result.returncode != 0:
            logger.warning(f"[Browser] pip install warning: {pip_result.stderr[:300]}")

        # ---- 2. Install Chromium browser ----
        logger.info("[Browser] Installing Chromium (playwright install chromium) …")
        bwr_result = subprocess.run(
            [sys.executable, "-m", "playwright", "install", "chromium"],
            capture_output=True, text=True, timeout=300,
        )
        if bwr_result.returncode != 0:
            logger.warning(f"[Browser] Browser install warning: {bwr_result.stderr[:300]}")

        # ---- 3. Run pytest with headed browser ----
        logger.info(f"[Browser] Launching headed Chromium → {preview_url}")
        screenshots_dir = os.path.join(output_dir, "browser_screenshots")
        os.makedirs(screenshots_dir, exist_ok=True)

        pytest_cmd = [
            sys.executable, "-m", "pytest", script_path,
            "-v", "--tb=short", "--no-header",
            "--headed",
            "--browser", "chromium",
            "--screenshot", "on",           # capture screenshots for every test
            "--output", screenshots_dir,
        ]

        run_result = subprocess.run(
            pytest_cmd,
            capture_output=True, text=True,
            timeout=300, cwd=tmpdir,
        )

        stdout = run_result.stdout or ""
        stderr = run_result.stderr or ""
        exec_status = "success" if run_result.returncode == 0 else "failure"

        logger.info(f"[Browser] pytest exit code: {run_result.returncode}")

        # Copy generated screenshots into output_dir for reference
        _shots = [f for f in os.listdir(screenshots_dir) if f.endswith(".png")]
        if _shots:
            logger.info(f"[Browser] Screenshots saved: {_shots}")

        return self._format_execution_report(
            stdout, stderr, "browser-playwright-headed", exec_status, test_script,
            preview_url=preview_url,
        )

    def _run_tests_in_sandbox(
        self, test_script: str, output_dir: str, preview_url: str = "N/A"
    ) -> str:
        """
        Execute the pytest script via SandboxRunner and format results.

        If *preview_url* is set (not "N/A"), the test script makes real HTTP
        requests to the live preview server hosted on that URL.  We install
        ``requests`` in the sandbox before running pytest so the imports work.
        """
        try:
            from src.dev_pilot.execution.sandbox_runner import SandboxRunner

            runner = SandboxRunner(project_name="rtc_test_execution")

            # On Linux, Docker uses --network host so localhost works fine.
            # On Windows/Mac, Docker runs in a VM; use host.docker.internal instead.
            sandbox_preview_url = preview_url
            if preview_url != "N/A" and os.name == "nt":
                # Windows: replace localhost with host.docker.internal for Docker containers
                sandbox_preview_url = preview_url.replace("localhost", "host.docker.internal")

            # Replace localhost in the test_script with the correct host address for the sandbox
            sandbox_test_script = (
                test_script.replace("localhost", "host.docker.internal")
                if preview_url != "N/A" and os.name == "nt"
                else test_script
            )

            # Install 'requests' when tests will hit a live HTTP server
            install_requests = (
                "subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'requests'],\n"
                "               capture_output=True)\n"
                if preview_url != "N/A" else ""
            )

            # Build the test runner wrapper that invokes pytest with verbose output
            runner_code = (
                "import subprocess, sys, os\n"
                "# Write the test file\n"
                "with open('test_rtc.py', 'w') as f:\n"
                "    f.write(open('test_rtc_source.py').read())\n"
                "# Install pytest (and requests for live-preview tests)\n"
                "subprocess.run([sys.executable, '-m', 'pip', 'install', '-q', 'pytest'],\n"
                "               capture_output=True)\n"
                + install_requests +
                "# Run pytest\n"
                "result = subprocess.run(\n"
                "    [sys.executable, '-m', 'pytest', 'test_rtc.py', '-v', '--tb=short', '--no-header', '-q'],\n"
                "    capture_output=True, text=True, timeout=60\n"
                ")\n"
                "print(result.stdout)\n"
                "if result.stderr:\n"
                "    print('STDERR:', result.stderr[-2000:])\n"
                "print(f'EXIT_CODE:{result.returncode}')\n"
            )

            files = [
                {"filename": "test_rtc_source.py", "code": sandbox_test_script},
                {"filename": "main.py", "code": runner_code},
            ]

            sandbox_result = _run_async(
                runner.execute(files=files, language="python", entry_point="main.py")
            )

            stdout = sandbox_result.get("logs", {}).get("stdout", "") or sandbox_result.get("preview", {}).get("content", "") or ""
            stderr = sandbox_result.get("logs", {}).get("stderr", "")
            exec_type = sandbox_result.get("execution_type", "unknown")
            exec_status = sandbox_result.get("execution_status", "unknown")

            logger.info(f"Sandbox execution: type={exec_type}, status={exec_status}")

            return self._format_execution_report(
                stdout, stderr, exec_type, exec_status, test_script,
                preview_url=preview_url,
            )

        except Exception as e:
            logger.error(f"Sandbox execution failed: {e}", exc_info=True)
            return self._format_execution_report(
                stdout="",
                stderr=str(e),
                exec_type="error",
                exec_status="failure",
                test_script=test_script,
                preview_url=preview_url,
            )

    def _format_execution_report(
        self,
        stdout: str,
        stderr: str,
        exec_type: str,
        exec_status: str,
        test_script: str,
        preview_url: str = "N/A",
    ) -> str:
        """Format raw sandbox output into a structured execution report."""
        import re

        # Parse pytest output for pass/fail counts
        passed = len(re.findall(r'PASSED', stdout))
        failed = len(re.findall(r'FAILED', stdout))
        errors = len(re.findall(r'ERROR', stdout))
        # Also try the summary line: "X passed, Y failed"
        summary_match = re.search(
            r'(\d+)\s+passed(?:.*?(\d+)\s+failed)?(?:.*?(\d+)\s+error)?', stdout
        )
        if summary_match:
            passed = int(summary_match.group(1))
            failed = int(summary_match.group(2) or 0)
            errors = int(summary_match.group(3) or 0)

        total = passed + failed + errors
        pass_rate = f"{(passed / total * 100):.1f}%" if total > 0 else "N/A"

        # Extract individual test results
        test_lines = []
        for line in stdout.split("\n"):
            line = line.strip()
            if "PASSED" in line or "FAILED" in line or "ERROR" in line:
                # Typical pytest -v line: test_rtc.py::test_name PASSED
                parts = line.rsplit(" ", 1)
                if len(parts) == 2:
                    test_name = parts[0].replace("test_rtc.py::", "").strip()
                    status = parts[1].strip()
                    test_lines.append(f"| {test_name} | {status} |")

        test_table = "\n".join(test_lines) if test_lines else "| (no individual results parsed) | — |"

        # Extract exit code
        exit_code_match = re.search(r'EXIT_CODE:(\d+)', stdout)
        exit_code = exit_code_match.group(1) if exit_code_match else "unknown"

        preview_line = (
            f"\n**Tested Against**: Live preview at `{preview_url}` (HTTP tests)"
            if preview_url != "N/A"
            else "\n**Test Mode**: Specification-based / import-based"
        )

        # Build the report
        report = f"""## Test Execution Report

**Environment**: Real sandbox execution via SandboxRunner ({exec_type})
**Execution Status**: {exec_status}
**Exit Code**: {exit_code}
**Execution Date**: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}{preview_line}

### Execution Summary
- **Total Tests**: {total}
- **Passed**: {passed} ({pass_rate})
- **Failed**: {failed}
- **Errors**: {errors}

### Individual Test Results

| Test Function | Status |
|---|---|
{test_table}

### Raw Pytest Output
```
{stdout.strip() if stdout.strip() else '(no stdout captured)'}
```
"""
        if stderr and stderr.strip():
            report += f"""
### Stderr
```
{stderr.strip()[:3000]}
```
"""

        return report

    # ---- Node: Quality Conclusion ----

    def quality_conclusion(self, state: TestingState) -> dict:
        """
        QA Lead node — produces the final quality review conclusion
        based on execution results, review feedback, and test coverage.
        """
        srs = state.get("srs", "")
        hld = state.get("hld", "")
        current_rtc = state.get("current_rtc", "")
        execution_results = state.get("execution_results", "")
        review_feedback = state.get("review_feedback", "")

        logger.info("📊 Generating quality conclusion")

        prompt = (QUALITY_CONCLUSION_PROMPT
                  .replace("__RTC__", current_rtc)
                  .replace("__EXECUTION__", execution_results)
                  .replace("__REVIEW__", review_feedback)
                  .replace("__SRS__", srs)
                  .replace("__HLD__", hld))

        response = self.llm.invoke([
            SystemMessage(content=prompt),
            HumanMessage(content="Produce the final quality conclusion with verdict, "
                         "risk assessment, and sign-off.")
        ])

        conclusion_content = sanitize_mermaid(response.content)

        # Save artifact
        output_dir = state.get("artifacts", {}).get("output_dir", "output")
        os.makedirs(output_dir, exist_ok=True)
        try:
            with open(os.path.join(output_dir, "quality_conclusion.md"), "w", encoding="utf-8") as f:
                f.write(conclusion_content)
            logger.info("Quality conclusion saved")
        except Exception as e:
            logger.warning(f"Could not save quality conclusion: {e}")

        return {
            "messages": [response],
            "quality_conclusion": conclusion_content,
            "phase": "complete",
            "is_complete": True,
        }


# =====================================================
# CONDITIONAL EDGE FUNCTIONS
# =====================================================

def is_clarified(state: TestingState) -> str:
    """Check if the Test Lead has gathered all requirements."""
    messages = state.get("messages", [])
    if not messages:
        return "no"
    last_message = messages[-1]
    if isinstance(last_message, AIMessage) and last_message.tool_calls:
        return "yes"
    return "no"


def is_approved(state: TestingState) -> str:
    """
    Check if the review is satisfactory or needs enhancement.
    Routes to 'approved' (complete) or 'enhance' (regenerate).
    """
    max_iteration = state.get("max_iteration", 3)
    iteration = state.get("iteration", 1)
    review_feedback = state.get("review_feedback", "")

    if "satisfied" in review_feedback.lower():
        logger.info("✅ RTC Review: SATISFIED — test cases approved")
        return "approved"
    elif iteration > max_iteration:
        logger.warning(f"⚠️ Max iterations ({max_iteration}) reached, completing with current RTC")
        return "approved"
    else:
        logger.info(f"🔄 RTC Review: ENHANCE — revision needed (iteration {iteration}/{max_iteration})")
        return "enhance"


# =====================================================
# GRAPH BUILDER
# =====================================================

class TestingGraphBuilder:
    """
    Builds the LangGraph StateGraph for the Testing workflow.

    Automated flow:
        START → Extract Test Requirements → Generate RTC → Review RTC
                                                ↑              ↓
                                                └── enhance ───┘
                                                      ↓ approved
                                               Execute Tests
                                                      ↓
                                             Quality Conclusion
                                                      ↓
                                                     END
    """

    def __init__(self, llm):
        self.llm = llm
        self.nodes = TestingNodes(llm)
        self.memory = MemorySaver()

    def build(self) -> StateGraph:
        """Build interactive testing workflow with clarification loop."""
        workflow = StateGraph(TestingState)

        workflow.add_node("Seek Clarification", self.nodes.seek_clarification)
        workflow.add_node("Clarified", self.nodes.conclude_clarification)
        workflow.add_node("Generate RTC", self.nodes.generate_rtc)
        workflow.add_node("Review RTC", self.nodes.review_rtc)
        workflow.add_node("Execute Tests", self.nodes.execute_tests)
        workflow.add_node("Quality Conclusion", self.nodes.quality_conclusion)

        workflow.add_edge(START, "Seek Clarification")
        workflow.add_conditional_edges(
            "Seek Clarification",
            is_clarified,
            {"yes": "Clarified", "no": END}
        )
        workflow.add_edge("Clarified", "Generate RTC")
        workflow.add_edge("Generate RTC", "Review RTC")
        workflow.add_conditional_edges(
            "Review RTC",
            is_approved,
            {"approved": "Execute Tests", "enhance": "Generate RTC"}
        )
        workflow.add_edge("Execute Tests", "Quality Conclusion")
        workflow.add_edge("Quality Conclusion", END)

        graph = workflow.compile(checkpointer=self.memory)
        logger.info("Testing workflow graph compiled (interactive)")
        return graph

    def build_automated(self) -> StateGraph:
        """
        Build fully automated testing graph — no user interaction.
        Goes: Extract Requirements → Generate RTC → Review → loop → Execute → Conclusion → END
        """
        workflow = StateGraph(TestingState)

        workflow.add_node("Extract Test Requirements", self.nodes.extract_requirements_auto)
        workflow.add_node("Generate RTC", self.nodes.generate_rtc)
        workflow.add_node("Review RTC", self.nodes.review_rtc)
        workflow.add_node("Execute Tests", self.nodes.execute_tests)
        workflow.add_node("Quality Conclusion", self.nodes.quality_conclusion)

        workflow.add_edge(START, "Extract Test Requirements")
        workflow.add_edge("Extract Test Requirements", "Generate RTC")
        workflow.add_edge("Generate RTC", "Review RTC")
        workflow.add_conditional_edges(
            "Review RTC",
            is_approved,
            {"approved": "Execute Tests", "enhance": "Generate RTC"}
        )
        workflow.add_edge("Execute Tests", "Quality Conclusion")
        workflow.add_edge("Quality Conclusion", END)

        graph = workflow.compile(checkpointer=self.memory)
        logger.info("Testing automated workflow graph compiled (no clarification loop)")
        return graph

    def build_with_interrupt(self) -> StateGraph:
        """Build testing graph with HITL interrupt after clarification."""
        workflow = StateGraph(TestingState)

        workflow.add_node("Seek Clarification", self.nodes.seek_clarification)
        workflow.add_node("Clarified", self.nodes.conclude_clarification)
        workflow.add_node("Generate RTC", self.nodes.generate_rtc)
        workflow.add_node("Review RTC", self.nodes.review_rtc)
        workflow.add_node("Execute Tests", self.nodes.execute_tests)
        workflow.add_node("Quality Conclusion", self.nodes.quality_conclusion)

        workflow.add_edge(START, "Seek Clarification")
        workflow.add_conditional_edges(
            "Seek Clarification",
            is_clarified,
            {"yes": "Clarified", "no": END}
        )
        workflow.add_edge("Clarified", "Generate RTC")
        workflow.add_edge("Generate RTC", "Review RTC")
        workflow.add_conditional_edges(
            "Review RTC",
            is_approved,
            {"approved": "Execute Tests", "enhance": "Generate RTC"}
        )
        workflow.add_edge("Execute Tests", "Quality Conclusion")
        workflow.add_edge("Quality Conclusion", END)

        graph = workflow.compile(
            checkpointer=self.memory,
            interrupt_after=["Seek Clarification"]
        )
        logger.info("Testing workflow graph compiled with HITL interrupt")
        return graph


# =====================================================
# TESTING GRAPH EXECUTOR
# =====================================================

class TestingGraphExecutor:
    """
    Executor for the Testing workflow graph.
    Manages sessions, streaming, and state persistence.
    """

    def __init__(self, llm, graph=None):
        self.llm = llm
        if graph is None:
            builder = TestingGraphBuilder(llm=llm)
            self.graph = builder.build_with_interrupt()
        else:
            self.graph = graph
        self._sessions: Dict[str, dict] = {}

    def _get_thread(self, session_id: str) -> dict:
        return {"configurable": {"thread_id": session_id}}

    def start_testing_workflow(
        self,
        session_id: str,
        srs: str,
        hld: str,
        rtc_format: str = None,
        max_iterations: int = 3,
        generated_code: str = None,
        user_message: str = "Analyze the SRS and HLD to generate comprehensive regression test cases"
    ) -> dict:
        """
        Start a new Testing workflow session.

        Args:
            session_id: Unique session identifier
            srs: Software Requirement Specification content
            hld: High-Level Design document content
            rtc_format: Optional RTC format template
            max_iterations: Maximum review-revise iterations
            generated_code: Optional generated code from coding phase
            user_message: Initial user message

        Returns:
            Dict with session state and results
        """
        logger.info(f"Starting Testing workflow: session={session_id}")

        thread = self._get_thread(session_id)

        initial_state = {
            "messages": [HumanMessage(content=user_message)],
            "srs": srs,
            "hld": hld,
            "rtc_format": rtc_format or DEFAULT_RTC_FORMAT,
            "iteration": 1,
            "max_iteration": max_iterations,
            "gathered_requirements": None,
            "current_rtc": None,
            "review_feedback": None,
            "generated_code": generated_code,
            "test_script": None,
            "execution_results": None,
            "quality_conclusion": None,
            "phase": "extract_requirements",
            "is_clarified": False,
            "is_complete": False,
            "artifacts": {"output_dir": f"output/rtc_{session_id}"},
        }

        # Stream the graph
        state = None
        outputs = []
        for output in self.graph.stream(
            initial_state,
            config=thread,
            stream_mode="updates"
        ):
            state = output
            outputs.append(output)
            for key, value in output.items():
                logger.info(f"Result from node: {key}")

        current_state = self.graph.get_state(thread)

        self._sessions[session_id] = {
            "thread": thread,
            "state": current_state.values if current_state else initial_state,
            "outputs": outputs,
        }

        return self._format_response(session_id, current_state, outputs)

    def continue_workflow(self, session_id: str, user_message: str) -> dict:
        """Continue an existing workflow with user input."""
        logger.info(f"Continuing Testing workflow: session={session_id}")

        thread = self._get_thread(session_id)

        self.graph.update_state(
            thread,
            {"messages": [HumanMessage(content=user_message)]},
            as_node="Seek Clarification"
        )

        state = None
        outputs = []
        for output in self.graph.stream(
            None,
            config=thread,
            stream_mode="updates"
        ):
            state = output
            outputs.append(output)
            for key, value in output.items():
                logger.info(f"Result from node: {key}")

        current_state = self.graph.get_state(thread)

        self._sessions[session_id] = {
            "thread": thread,
            "state": current_state.values if current_state else {},
            "outputs": outputs,
        }

        return self._format_response(session_id, current_state, outputs)

    def get_session_state(self, session_id: str) -> dict:
        """Get the current state of a testing workflow session."""
        if session_id in self._sessions:
            return self._sessions[session_id]
        return None

    def _format_response(self, session_id: str, graph_state, outputs: list) -> dict:
        """Format the graph execution result for API response."""
        state_values = graph_state.values if graph_state else {}

        last_ai_message = None
        messages = state_values.get("messages", [])
        for msg in reversed(messages):
            if isinstance(msg, AIMessage):
                last_ai_message = msg.content
                break

        phase = state_values.get("phase", "unknown")
        is_clarified = state_values.get("is_clarified", False)
        current_rtc = state_values.get("current_rtc")
        iteration = state_values.get("iteration", 1)

        next_tasks = graph_state.next if graph_state else ()
        needs_input = len(next_tasks) > 0

        if current_rtc and "satisfied" in (state_values.get("review_feedback", "") or "").lower():
            status = "completed"
        elif current_rtc and iteration > state_values.get("max_iteration", 3):
            status = "completed_max_iterations"
        elif needs_input:
            status = "awaiting_user_input"
        elif is_clarified and not current_rtc:
            status = "generating_rtc"
        else:
            status = "in_progress"

        return {
            "session_id": session_id,
            "status": status,
            "phase": phase,
            "iteration": iteration,
            "is_clarified": is_clarified,
            "needs_input": needs_input,
            "next_nodes": list(next_tasks) if next_tasks else [],
            "last_message": last_ai_message,
            "gathered_requirements": state_values.get("gathered_requirements"),
            "current_rtc": current_rtc,
            "review_feedback": state_values.get("review_feedback"),
            "test_script": state_values.get("test_script"),
            "execution_results": state_values.get("execution_results"),
            "quality_conclusion": state_values.get("quality_conclusion"),
            "artifacts": state_values.get("artifacts", {}),
            "outputs": [
                {node: _extract_message_content(data)}
                for output in outputs
                for node, data in output.items()
            ]
        }


def _extract_message_content(data: dict) -> dict:
    """Extract readable content from node output data."""
    result = {}
    if "messages" in data:
        for msg in data["messages"]:
            if isinstance(msg, AIMessage):
                result["ai_message"] = msg.content[:500] + "..." if len(msg.content) > 500 else msg.content
                if msg.tool_calls:
                    result["tool_calls"] = [
                        {"name": tc.get("name", "unknown"), "args": tc.get("args", {})}
                        for tc in msg.tool_calls
                    ]
            elif isinstance(msg, ToolMessage):
                result["tool_response"] = msg.content

    for key in ["current_rtc", "gathered_requirements", "review_feedback",
                 "test_script", "execution_results", "quality_conclusion",
                 "phase", "is_clarified"]:
        if key in data:
            value = data[key]
            if isinstance(value, str) and len(value) > 300:
                result[key] = value[:300] + "..."
            else:
                result[key] = value

    return result
