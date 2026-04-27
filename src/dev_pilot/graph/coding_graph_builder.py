"""
Coding Phase — LangGraph Workflow Builder

Implements the multi-agent Code Generation workflow as a LangGraph StateGraph,
mirroring the Coding notebook:

    1. Seek Clarification (Senior Software Consultant) — gathers info from SRS + HLD
    2. Clarified — concludes clarification, extracts structured code requirements
    3. Generate Code (Senior Developer) — generates production-ready code
    4. Review Code (Senior Software Developer) — reviews code against SRS + HLD
    5. Debug Code (Senior Software Developer) — revises code based on review
    6. Conditional loop: if ENHANCE → Debug Code → Review Code; if SATISFIED → END

Flow Diagram:
    START → Seek Clarification → (clarified?)
        → yes → Clarified → Generate Code → Review Code
            → (reviewed?) → satisfied → END
                          → enhance   → Debug Code → Review Code (loop)
        → no  → END (needs user input)

Automated Flow (for API):
    START → Extract Requirements → Generate Code → Review Code
                                        ↑              ↓
                                        └── enhance ───┘
                                              ↓ satisfied
                                             END
"""

import json
import os
import re as _re
import logging
from typing import Any, Dict, List, Optional, Annotated
from datetime import datetime

from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph.message import add_messages
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage, ToolMessage
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Mermaid post-processing sanitizer (shared with HLD/Testing)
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


class CodingState(TypedDict):
    """State schema for Coding workflow."""
    messages: Annotated[list, add_messages]    # Conversation history
    srs: str                                    # Software Requirement Specification
    hld: str                                    # High-Level Design document
    code_format: str                            # Expected code output format instructions
    iteration: int                              # Current review iteration
    max_iteration: int                          # Maximum review iterations
    gathered_requirements: Optional[str]         # JSON string of gathered coding requirements
    current_code: Optional[str]                 # Current generated code (markdown with code blocks)
    review_feedback: Optional[str]              # Latest code review feedback
    phase: str                                  # Current phase
    is_clarified: bool                          # Whether requirements gathering is done
    is_complete: bool                           # Whether workflow is finished
    artifacts: dict                             # Artifact storage config


# =====================================================
# TOOL SCHEMAS (for interactive mode)
# =====================================================

class CodeRequirements(BaseModel):
    """Structured output from Dev Clarification after gathering information."""
    tech_stack: str = Field(description="Full technology stack — UI, APIs, Middleware, Database")
    microservice_list: str = Field(description="List of microservices/modules and their functionality")
    api_design: str = Field(description="API endpoints, data contracts, communication patterns")
    data_model: str = Field(description="Key data models, database schema, relationships")
    integration_points: str = Field(description="How services communicate, external integrations")
    security_requirements: str = Field(description="Auth strategy, encryption, access control")
    deployment_context: str = Field(description="Target environment, containerization, CI/CD")
    coding_standards: str = Field(description="Language-specific conventions, patterns, best practices")
    project_structure: str = Field(description="Directory layout, module organization")
    others: str = Field(description="Any additional coding context or constraints")


# =====================================================
# OUTPUT FORMAT TEMPLATE
# =====================================================

DEFAULT_CODE_FORMAT = """
## Code Output Format

Output ONLY code files. For EACH file use this exact structure:

**path/to/filename.ext**
```language
<complete, runnable code>
```

RULES:
- Output ONLY code blocks with file paths — NO explanations, NO setup docs, NO architecture summaries
- Every file must be COMPLETE: all imports, all functions, all logic — no stubs, no TODOs
- Strings: use proper escaping. In JS/TS NEVER use raw backslash-u inside template literals — use unicode escape in regular strings or String.fromCharCode()
- Use double-quoted JSON, escape special chars correctly
- Include a single entry point file (index.ts, main.py, App.java, etc.)
- Use port 8080 as default unless otherwise specified
- Include ONE dependency file (package.json / requirements.txt) listing exact versions if needed
- Do NOT output Mermaid diagrams, architecture docs, or deployment guides
- Do NOT use placeholder comments like "// ... rest of code" or "# implement here"
"""


# =====================================================
# PROMPT TEMPLATES
# =====================================================

DEV_CLARIFICATION_PROMPT = """
** Role: ** You are a Senior Software Consultant who is expert in consulting with user, and gathering information.
** Goal: ** You are tasked to gather information from user that helps a software developer \
build a codebase based on the Requirement and HLD. You may leverage tools. You don't write code.

** Inputs: **
You will receive the following **pre-requisites** or **inputs**:
1. Software Requirements Specification
2. High Level Design

** Instructions to be followed: **
1. Critical step: Must go through SRS and HLD, ensure you have analyzed entire input artifacts.
    a. If you are 100% clear then you must evaluate your understanding with user and get their confirmation. Then call the tool.
    b. If you are not 100% clear, then identify missing or ambiguous information.
2. Seek additional clarification from user, by asking straightforward questions clearly.
3. Verify your understanding with the user and seek confirmation before calling the relevant tool.

IMP: You must proceed only after validating your understanding with user or getting user confirmation.
"""

GENERATE_CODE_PROMPT = """
** Role: ** Senior Software Developer.

** Task: ** Generate clean, runnable code files based on the inputs below.
Output ONLY code — no prose, no architecture summaries, no markdown headings outside code blocks.

** Inputs: **
1. Requirements: __REQS__
2. SRS: __SRS__
3. HLD: __HLD__

** Rules: **
- Output ONLY fenced code blocks with file paths — nothing else
- Every file must compile/run without errors on the first try
- All imports must be valid — no missing modules
- All string literals must be properly closed and escaped
- In JavaScript/TypeScript: never write raw unicode escapes in template literals — use String.fromCharCode() or double-escaped strings
- No TODO, no placeholder, no stub functions — every function must have a real implementation
- Include proper error handling
- Include ONE dependency file (package.json / requirements.txt) listing exact versions
- Keep output focused: only files needed to run the application

** Expected Output Format: **
__CODE_FORMAT__
"""

REVIEW_CODE_PROMPT = """
** Role: ** Code reviewer focused on RUNNABILITY — not style or architecture.

** Task: ** Check if the code will compile and run without errors.
Do NOT review architecture, documentation, or design patterns.

** Inputs: **
1. SRS: __SRS__
2. HLD: __HLD__
3. Code: __CODE__

** Check ONLY: **
1. Syntax — Will every file parse without errors? Unterminated strings? Bad escapes?
2. Imports — Are all imports/requires valid? No missing modules?
3. Runtime — Will code crash on execution? Missing variables? Undefined functions?
4. Completeness — Are there TODO/placeholder/stub functions that would fail?
5. Entry point — Is there a clear entry point that will execute successfully?

Do NOT comment on: style, naming, docs, architecture, security, performance, test coverage.

** Output: **
If ALL files will compile and run without errors -> say SATISFIED
If ANY file has a syntax error, missing import, or would crash -> say ENHANCE with ONLY the specific errors:
  1. filename:line — exact error description
  2. filename:line — exact error description

Be brief. No generic feedback. Max 10 items.
"""

DEBUG_CODE_PROMPT = """
** Role: ** Developer fixing specific bugs.

** Task: ** Fix ONLY the specific errors listed in the review. Do not rewrite or restructure.

** Inputs: **
1. Errors to fix: __REVIEW__
2. Current code: __CODE__
3. SRS: __SRS__
4. HLD: __HLD__

** Rules: **
- Fix ONLY the listed errors — do not change anything else
- Output the COMPLETE file for any file you modify (do not output diffs or abbreviations)
- For files with no errors, output them unchanged
- Ensure all string literals are properly escaped and terminated
- Ensure all imports exist
- Output ONLY code blocks — no explanations

** Expected Output Format: **
__CODE_FORMAT__
"""


# =====================================================
# NODE IMPLEMENTATIONS
# =====================================================

class CodingNodes:
    """All node functions for the Coding LangGraph workflow."""

    def __init__(self, llm):
        self.llm = llm
        # bind_tools on RunnableWithFallbacks can trigger NameError ('BaseTool')
        # in Python 3.9 due to typing.get_type_hints() forward-ref resolution.
        try:
            self.llm_with_tool = llm.bind_tools([CodeRequirements])
        except (NameError, AttributeError, TypeError) as e:
            logger.warning(f"bind_tools on wrapper failed ({e}), unwrapping primary runnable")
            primary = getattr(llm, 'runnable', llm)
            try:
                self.llm_with_tool = primary.bind_tools([CodeRequirements])
            except Exception:
                logger.warning("bind_tools not supported on primary LLM, using raw LLM")
                self.llm_with_tool = primary

    # ---- Node: Seek Clarification (interactive mode) ----

    def seek_clarification(self, state: CodingState) -> dict:
        """
        Dev Consultant node — gathers coding requirements from user (interactive mode).
        """
        srs = state.get("srs", "")
        hld = state.get("hld", "")

        prompt_messages = [
            SystemMessage(content=DEV_CLARIFICATION_PROMPT),
            HumanMessage(content=f"SRS:\n{srs}\n\nHLD:\n{hld}")
        ] + state.get("messages", [])

        response = self.llm_with_tool.invoke(prompt_messages)

        return {"messages": [response]}

    # ---- Node: Conclude Clarification ----

    def conclude_clarification(self, state: CodingState) -> dict:
        """Extract structured requirements from the tool-call arguments."""
        messages = state.get("messages", [])
        last_msg = messages[-1] if messages else None

        gathered = "{}"
        if isinstance(last_msg, AIMessage) and last_msg.tool_calls:
            tool_args = last_msg.tool_calls[0].get("args", {})
            gathered = json.dumps(tool_args, indent=2)

        return {
            "messages": [
                ToolMessage(
                    content="Clarified and proceeding to code generation",
                    tool_call_id=last_msg.tool_calls[0]["id"] if last_msg and last_msg.tool_calls else "auto",
                )
            ],
            "gathered_requirements": gathered,
            "is_clarified": True,
            "phase": "generate_code",
        }

    # ---- Node: Extract Requirements Automatically ----

    def extract_requirements_auto(self, state: CodingState) -> dict:
        """
        Automated requirement extraction — lightweight pass that extracts key info
        from SRS + HLD without a full LLM call when the SRS is already detailed.
        Falls back to LLM for short/vague inputs.
        """
        srs = state.get("srs", "")
        hld = state.get("hld", "")

        combined = f"{srs}\n\n{hld}".strip()

        # If SRS is detailed enough (>500 chars), skip the expensive LLM extraction
        # and pass it straight through as the requirements context
        if len(combined) > 500:
            gathered = json.dumps({
                "raw_srs": srs[:8000],
                "raw_hld": hld[:8000],
                "note": "Requirements extracted directly from SRS+HLD"
            })
            logger.info(f"Auto-extracted coding requirements from SRS+HLD (length={len(gathered)}, no LLM call)")
            return {
                "gathered_requirements": gathered,
                "is_clarified": True,
                "phase": "generate_code",
            }

        # Short/vague input — use LLM to extract structured requirements
        extract_prompt = """You are a Senior Software Consultant. Analyze the SRS and HLD and extract
a concise JSON with these fields: tech_stack, microservice_list, api_design, data_model,
integration_points, project_structure. Be brief. Return ONLY valid JSON."""

        response = self.llm.invoke([
            SystemMessage(content=extract_prompt),
            HumanMessage(content=f"SRS:\n{srs}\n\nHLD:\n{hld}")
        ])

        gathered = response.content

        # Clean up JSON if wrapped in markdown code blocks
        content = gathered.strip()
        if content.startswith("```json"):
            content = content[7:]
        elif content.startswith("```"):
            content = content[3:]
        if content.endswith("```"):
            content = content[:-3]
        content = content.strip()

        # Validate JSON
        try:
            json.loads(content)
            gathered = content
        except json.JSONDecodeError:
            gathered = json.dumps({"raw_requirements": content})

        logger.info(f"Auto-extracted coding requirements (length={len(gathered)})")

        return {
            "messages": [response],
            "gathered_requirements": gathered,
            "is_clarified": True,
            "phase": "generate_code",
        }

    # ---- Node: Generate Code ----

    def generate_code(self, state: CodingState) -> dict:
        """
        Senior Developer node — generates/revises the codebase.
        On first run: generates from scratch using SRS + HLD + requirements.
        On subsequent runs: called from debug_code path (this node only does initial gen).
        """
        srs = state.get("srs", "")
        hld = state.get("hld", "")
        gathered_reqs = state.get("gathered_requirements", "")
        code_format = state.get("code_format", DEFAULT_CODE_FORMAT)
        iteration = state.get("iteration", 1)

        logger.info(f"💻 Generating Code — iteration {iteration}")

        prompt = (GENERATE_CODE_PROMPT
                  .replace("__REQS__", gathered_reqs)
                  .replace("__SRS__", srs)
                  .replace("__HLD__", hld)
                  .replace("__CODE_FORMAT__", code_format))

        prompt_messages = [
            SystemMessage(content=prompt),
            HumanMessage(content="Generate the code files now. Output ONLY fenced code blocks.")
        ]

        response = self.llm.invoke(prompt_messages)
        code_content = sanitize_mermaid(response.content)

        # Save artifact
        output_dir = state.get("artifacts", {}).get("output_dir", "output")
        os.makedirs(output_dir, exist_ok=True)
        file_name = os.path.join(output_dir, f"code_v{iteration}.md")
        try:
            with open(file_name, "w", encoding="utf-8") as f:
                f.write(code_content)
            logger.info(f"Code saved to: {file_name}")
        except Exception as e:
            logger.warning(f"Could not save code artifact: {e}")

        return {
            "messages": [response],
            "current_code": code_content,
            "phase": "review",
        }

    # ---- Node: Review Code ----

    def review_code(self, state: CodingState) -> dict:
        """
        Code Reviewer node — reviews code against SRS + HLD and coding standards.
        """
        srs = state.get("srs", "")
        hld = state.get("hld", "")
        current_code = state.get("current_code", "")
        iteration = state.get("iteration", 1)

        logger.info(f"🔍 Reviewing Code — iteration {iteration}")

        prompt = (REVIEW_CODE_PROMPT
                  .replace("__SRS__", srs)
                  .replace("__HLD__", hld)
                  .replace("__CODE__", current_code))

        response = self.llm.invoke([
            SystemMessage(content=prompt),
            HumanMessage(content="Check for syntax errors, missing imports, and runtime crashes only. Be brief.")
        ])

        review_content = response.content
        new_iteration = iteration + 1

        return {
            "messages": [response],
            "review_feedback": review_content,
            "iteration": new_iteration,
            "phase": "review_complete",
        }

    # ---- Node: Debug Code (Revise based on review) ----

    def debug_code(self, state: CodingState) -> dict:
        """
        Developer node — revises code to incorporate ALL review feedback.
        Outputs the COMPLETE updated codebase.
        """
        srs = state.get("srs", "")
        hld = state.get("hld", "")
        current_code = state.get("current_code", "")
        review_feedback = state.get("review_feedback", "")
        code_format = state.get("code_format", DEFAULT_CODE_FORMAT)
        iteration = state.get("iteration", 1)

        logger.info(f"🔧 Debug/Revise Code — iteration {iteration}")

        prompt = (DEBUG_CODE_PROMPT
                  .replace("__REVIEW__", review_feedback)
                  .replace("__CODE__", current_code)
                  .replace("__SRS__", srs)
                  .replace("__HLD__", hld)
                  .replace("__CODE_FORMAT__", code_format))

        prompt_messages = [
            SystemMessage(content=prompt),
            HumanMessage(content="Fix the listed errors. Output ONLY the corrected code blocks.")
        ]

        response = self.llm.invoke(prompt_messages)
        code_content = sanitize_mermaid(response.content)

        # Save artifact
        output_dir = state.get("artifacts", {}).get("output_dir", "output")
        os.makedirs(output_dir, exist_ok=True)
        file_name = os.path.join(output_dir, f"code_v{iteration}.md")
        try:
            with open(file_name, "w", encoding="utf-8") as f:
                f.write(code_content)
            logger.info(f"Revised code saved to: {file_name}")
        except Exception as e:
            logger.warning(f"Could not save revised code artifact: {e}")

        return {
            "messages": [response],
            "current_code": code_content,
            "phase": "review",
        }


# =====================================================
# CONDITIONAL EDGE FUNCTIONS
# =====================================================

def is_clarified(state: CodingState) -> str:
    """Check if the Dev Consultant has gathered all requirements."""
    messages = state.get("messages", [])
    if not messages:
        return "no"
    last_message = messages[-1]
    if isinstance(last_message, AIMessage) and last_message.tool_calls:
        return "yes"
    return "no"


def is_reviewed(state: CodingState) -> str:
    """
    Check if the review is satisfactory or needs enhancement.
    Routes to 'satisfied' (complete) or 'enhance' (debug/revise).
    """
    max_iteration = state.get("max_iteration", 3)
    iteration = state.get("iteration", 1)
    review_feedback = state.get("review_feedback", "")

    if "satisfied" in review_feedback.lower():
        logger.info("✅ Code Review: SATISFIED — code approved")
        return "satisfied"
    elif iteration > max_iteration:
        logger.warning(f"⚠️ Max iterations ({max_iteration}) reached, completing with current code")
        return "satisfied"
    else:
        logger.info(f"🔄 Code Review: ENHANCE — revision needed (iteration {iteration}/{max_iteration})")
        return "enhance"


# =====================================================
# GRAPH BUILDER
# =====================================================

class CodingGraphBuilder:
    """
    Builds the LangGraph StateGraph for the Coding workflow.

    Interactive flow:
        START → Seek Clarification → (clarified?)
            → yes → Clarified → Generate Code → Review Code
                → (reviewed?) → satisfied → END
                              → enhance  → Debug Code → Review Code (loop)
            → no  → END

    Automated flow:
        START → Extract Requirements → Generate Code → Review Code
                                            ↑              ↓
                                            └── enhance ───┘
                                                  ↓ satisfied
                                                 END
    """

    def __init__(self, llm):
        self.llm = llm
        self.nodes = CodingNodes(llm)
        self.memory = MemorySaver()

    def build(self) -> StateGraph:
        """Build interactive coding workflow with clarification loop."""
        workflow = StateGraph(CodingState)

        workflow.add_node("Seek Clarification", self.nodes.seek_clarification)
        workflow.add_node("Clarified", self.nodes.conclude_clarification)
        workflow.add_node("Generate Code", self.nodes.generate_code)
        workflow.add_node("Review Code", self.nodes.review_code)
        workflow.add_node("Debug Code", self.nodes.debug_code)

        workflow.add_edge(START, "Seek Clarification")
        workflow.add_conditional_edges(
            "Seek Clarification",
            is_clarified,
            {"yes": "Clarified", "no": END}
        )
        workflow.add_edge("Clarified", "Generate Code")
        workflow.add_edge("Generate Code", "Review Code")
        workflow.add_conditional_edges(
            "Review Code",
            is_reviewed,
            {"satisfied": END, "enhance": "Debug Code"}
        )
        workflow.add_edge("Debug Code", "Review Code")

        graph = workflow.compile(checkpointer=self.memory)
        logger.info("Coding workflow graph compiled (interactive)")
        return graph

    def build_automated(self) -> StateGraph:
        """
        Build fully automated coding graph — no user interaction.
        Goes: Extract Requirements → Generate Code → Review → Debug → loop/END
        """
        workflow = StateGraph(CodingState)

        workflow.add_node("Extract Requirements", self.nodes.extract_requirements_auto)
        workflow.add_node("Generate Code", self.nodes.generate_code)
        workflow.add_node("Review Code", self.nodes.review_code)
        workflow.add_node("Debug Code", self.nodes.debug_code)

        workflow.add_edge(START, "Extract Requirements")
        workflow.add_edge("Extract Requirements", "Generate Code")
        workflow.add_edge("Generate Code", "Review Code")
        workflow.add_conditional_edges(
            "Review Code",
            is_reviewed,
            {"satisfied": END, "enhance": "Debug Code"}
        )
        workflow.add_edge("Debug Code", "Review Code")

        graph = workflow.compile(checkpointer=self.memory)
        logger.info("Coding automated workflow graph compiled (no clarification loop)")
        return graph

    def build_with_interrupt(self) -> StateGraph:
        """Build coding graph with HITL interrupt after clarification."""
        workflow = StateGraph(CodingState)

        workflow.add_node("Seek Clarification", self.nodes.seek_clarification)
        workflow.add_node("Clarified", self.nodes.conclude_clarification)
        workflow.add_node("Generate Code", self.nodes.generate_code)
        workflow.add_node("Review Code", self.nodes.review_code)
        workflow.add_node("Debug Code", self.nodes.debug_code)

        workflow.add_edge(START, "Seek Clarification")
        workflow.add_conditional_edges(
            "Seek Clarification",
            is_clarified,
            {"yes": "Clarified", "no": END}
        )
        workflow.add_edge("Clarified", "Generate Code")
        workflow.add_edge("Generate Code", "Review Code")
        workflow.add_conditional_edges(
            "Review Code",
            is_reviewed,
            {"satisfied": END, "enhance": "Debug Code"}
        )
        workflow.add_edge("Debug Code", "Review Code")

        graph = workflow.compile(
            checkpointer=self.memory,
            interrupt_after=["Seek Clarification"]
        )
        logger.info("Coding workflow graph compiled with HITL interrupt")
        return graph


# =====================================================
# CODING GRAPH EXECUTOR
# =====================================================

class CodingGraphExecutor:
    """
    Executor for the Coding workflow graph.
    Manages sessions, streaming, and state persistence.
    """

    def __init__(self, llm, graph=None):
        self.llm = llm
        if graph is None:
            builder = CodingGraphBuilder(llm=llm)
            self.graph = builder.build_with_interrupt()
        else:
            self.graph = graph
        self._sessions: Dict[str, dict] = {}

    def _get_thread(self, session_id: str) -> dict:
        return {"configurable": {"thread_id": session_id}}

    def start_coding_workflow(
        self,
        session_id: str,
        srs: str,
        hld: str,
        code_format: str = None,
        max_iterations: int = 2,
        user_message: str = "Analyze the SRS and HLD to generate a complete production-ready codebase"
    ) -> dict:
        """
        Start a new Coding workflow session.

        Args:
            session_id: Unique session identifier
            srs: Software Requirement Specification content
            hld: High-Level Design document content
            code_format: Optional code output format instructions
            max_iterations: Maximum review-debug iterations
            user_message: Initial user message

        Returns:
            Dict with session state and results
        """
        logger.info(f"Starting Coding workflow: session={session_id}")

        thread = self._get_thread(session_id)

        initial_state = {
            "messages": [HumanMessage(content=user_message)],
            "srs": srs,
            "hld": hld,
            "code_format": code_format or DEFAULT_CODE_FORMAT,
            "iteration": 1,
            "max_iteration": max_iterations,
            "gathered_requirements": None,
            "current_code": None,
            "review_feedback": None,
            "phase": "extract_requirements",
            "is_clarified": False,
            "is_complete": False,
            "artifacts": {"output_dir": f"output/code_{session_id}"},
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
        logger.info(f"Continuing Coding workflow: session={session_id}")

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
        """Get the current state of a coding workflow session."""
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
        current_code = state_values.get("current_code")
        iteration = state_values.get("iteration", 1)

        next_tasks = graph_state.next if graph_state else ()
        needs_input = len(next_tasks) > 0

        if current_code and "satisfied" in (state_values.get("review_feedback", "") or "").lower():
            status = "completed"
        elif current_code and iteration > state_values.get("max_iteration", 3):
            status = "completed_max_iterations"
        elif needs_input:
            status = "awaiting_user_input"
        elif is_clarified and not current_code:
            status = "generating_code"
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
            "current_code": current_code,
            "review_feedback": state_values.get("review_feedback"),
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

    for key in ["current_code", "gathered_requirements", "review_feedback", "phase", "is_clarified"]:
        if key in data:
            value = data[key]
            if isinstance(value, str) and len(value) > 300:
                result[key] = value[:300] + "..."
            else:
                result[key] = value

    return result
