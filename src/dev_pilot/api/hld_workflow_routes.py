"""
HLD Design Workflow API Routes

Exposes the LangGraph-based HLD design workflow as REST endpoints.
Mirrors the notebook's interactive flow:
    1. Start workflow → Lead Architect analyzes SRS
    2. User provides clarifications → continues analysis
    3. Auto-generates HLD → reviews → iterates until satisfied

Endpoints:
    POST /api/v1/hld-workflow/start        — Start new HLD workflow from SRS
    POST /api/v1/hld-workflow/{id}/continue — Continue with user clarification
    GET  /api/v1/hld-workflow/{id}/state    — Get current workflow state
    GET  /api/v1/hld-workflow/{id}/hld      — Get the generated HLD document
    GET  /api/v1/hld-workflow/{id}/graph    — Get the workflow graph visualization
    POST /api/v1/hld-workflow/{id}/run-full — Run full automated workflow (no interaction)
"""

import uuid
import logging
from typing import Optional, Dict, Any

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel, Field

from src.dev_pilot.graph.hld_graph_builder import (
    HLDGraphBuilder,
    HLDGraphExecutor,
    DEFAULT_HLD_FORMAT,
)

logger = logging.getLogger(__name__)

router = APIRouter(
    prefix="/api/v1/hld-workflow",
    tags=["HLD Design Workflow"],
)

# In-memory store of HLD executors per session
_hld_executors: Dict[str, HLDGraphExecutor] = {}


def _get_llm(request: Request):
    """Get the LLM from app state (initialized in lifespan)."""
    llm = getattr(request.app.state, "llm", None)
    if llm is None:
        raise HTTPException(status_code=500, detail="LLM not initialized")
    return llm


def _get_executor(session_id: str) -> HLDGraphExecutor:
    """Get or raise for an existing session executor."""
    executor = _hld_executors.get(session_id)
    if executor is None:
        raise HTTPException(status_code=404, detail=f"Session '{session_id}' not found")
    return executor


# =====================================================
# REQUEST / RESPONSE MODELS
# =====================================================

class StartHLDWorkflowRequest(BaseModel):
    """Request to start a new HLD design workflow."""
    srs: str = Field(..., description="Software Requirement Specification (full text or markdown)")
    hld_format: Optional[str] = Field(None, description="Custom HLD format template. Uses default if not provided.")
    max_iterations: int = Field(default=2, ge=1, le=5, description="Maximum review-revise iterations")
    user_message: str = Field(
        default="Please analyze the SRS and gather requirements for High Level Design",
        description="Initial message to the Lead Architect"
    )


class ContinueHLDWorkflowRequest(BaseModel):
    """Request to continue HLD workflow with user input."""
    user_message: str = Field(..., description="User's clarification or response")


class RunFullHLDWorkflowRequest(BaseModel):
    """Request to run the full automated HLD workflow."""
    srs: str = Field(..., description="Software Requirement Specification")
    hld_format: Optional[str] = Field(None, description="Custom HLD format template")
    max_iterations: int = Field(default=2, ge=1, le=5, description="Maximum review-revise iterations")


class HLDWorkflowResponse(BaseModel):
    """Response from HLD workflow operations."""
    session_id: str
    status: str
    phase: str
    iteration: int
    is_clarified: bool
    needs_input: bool
    last_message: Optional[str] = None
    gathered_requirements: Optional[str] = None
    current_hld: Optional[str] = None
    review_feedback: Optional[str] = None
    next_nodes: list = []
    outputs: list = []


# =====================================================
# ENDPOINTS
# =====================================================

@router.post("/start", response_model=HLDWorkflowResponse)
async def start_hld_workflow(request_body: StartHLDWorkflowRequest, request: Request):
    """
    Start a new HLD design workflow.
    
    The Lead Architect agent will analyze the SRS and either:
    - Extract all requirements (if SRS is complete) and proceed to HLD generation
    - Ask clarification questions (pauses for user input)
    
    This mirrors Cell 16 of the HLD notebook.
    """
    llm = _get_llm(request)
    
    session_id = f"hld-{uuid.uuid4().hex[:8]}"
    
    # Create a new executor for this session
    executor = HLDGraphExecutor(llm=llm)
    _hld_executors[session_id] = executor
    
    logger.info(f"Starting HLD workflow: session={session_id}")
    
    try:
        result = executor.start_design_workflow(
            session_id=session_id,
            srs=request_body.srs,
            hld_format=request_body.hld_format,
            max_iterations=request_body.max_iterations,
            user_message=request_body.user_message,
        )
        
        return HLDWorkflowResponse(**result)
    
    except Exception as e:
        logger.error(f"Failed to start HLD workflow: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/{session_id}/continue", response_model=HLDWorkflowResponse)
async def continue_hld_workflow(session_id: str, request_body: ContinueHLDWorkflowRequest, request: Request):
    """
    Continue an existing HLD workflow with user clarification.
    
    Send the user's response to the Lead Architect's questions.
    The workflow will:
    1. Process the clarification
    2. If fully clarified → proceed to HLD generation and review
    3. If more questions → pause again for user input
    
    This mirrors the interactive while-loop in Cell 16 of the notebook.
    """
    executor = _get_executor(session_id)
    
    logger.info(f"Continuing HLD workflow: session={session_id}")
    
    try:
        result = executor.continue_workflow(
            session_id=session_id,
            user_message=request_body.user_message,
        )
        
        return HLDWorkflowResponse(**result)
    
    except Exception as e:
        logger.error(f"Failed to continue HLD workflow: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{session_id}/state")
async def get_hld_workflow_state(session_id: str):
    """
    Get the current state of an HLD workflow session.
    
    Returns the full session state including:
    - Current phase
    - Gathered requirements
    - HLD document (if generated)
    - Review feedback (if reviewed)
    """
    executor = _get_executor(session_id)
    
    session = executor.get_session_state(session_id)
    if session is None:
        raise HTTPException(status_code=404, detail=f"No state found for session '{session_id}'")
    
    state = session.get("state", {})
    
    return {
        "session_id": session_id,
        "phase": state.get("phase", "unknown"),
        "iteration": state.get("iteration", 0),
        "is_clarified": state.get("is_clarified", False),
        "is_complete": state.get("is_complete", False),
        "gathered_requirements": state.get("gathered_requirements"),
        "current_hld": state.get("current_hld"),
        "review_feedback": state.get("review_feedback"),
        "artifacts": state.get("artifacts", {}),
    }


@router.get("/{session_id}/hld")
async def get_hld_document(session_id: str):
    """
    Get the generated HLD document content.
    
    Returns the latest HLD markdown document if it has been generated.
    """
    executor = _get_executor(session_id)
    
    session = executor.get_session_state(session_id)
    if session is None:
        raise HTTPException(status_code=404, detail=f"Session '{session_id}' not found")
    
    state = session.get("state", {})
    hld = state.get("current_hld")
    
    if not hld:
        raise HTTPException(status_code=404, detail="HLD not yet generated")
    
    return {
        "session_id": session_id,
        "iteration": state.get("iteration", 0),
        "hld_content": hld,
        "review_feedback": state.get("review_feedback"),
        "gathered_requirements": state.get("gathered_requirements"),
    }


@router.post("/{session_id}/run-full", response_model=HLDWorkflowResponse)
async def run_full_hld_workflow(request_body: RunFullHLDWorkflowRequest, request: Request):
    """
    Run the full automated HLD workflow without user interaction.
    
    This is the non-interactive version that:
    1. Auto-gathers requirements from SRS
    2. Generates HLD
    3. Reviews and iterates until satisfied or max iterations
    
    Useful for batch processing or when SRS is comprehensive enough.
    """
    llm = _get_llm(request)
    
    session_id = f"hld-auto-{uuid.uuid4().hex[:8]}"
    
    # Build the automated graph (skips clarification, goes direct)
    builder = HLDGraphBuilder(llm=llm)
    graph = builder.build_automated()
    executor = HLDGraphExecutor(llm=llm, graph=graph)
    _hld_executors[session_id] = executor
    
    logger.info(f"Running full automated HLD workflow: session={session_id}")
    
    try:
        result = executor.start_design_workflow(
            session_id=session_id,
            srs=request_body.srs,
            hld_format=request_body.hld_format,
            max_iterations=request_body.max_iterations,
            user_message="Analyze the SRS completely and generate HLD. Proceed without asking clarifications.",
        )
        
        return HLDWorkflowResponse(**result)
    
    except Exception as e:
        logger.error(f"Failed to run full HLD workflow: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/{session_id}/graph")
async def get_hld_workflow_graph(session_id: str):
    """
    Get the workflow graph visualization data.
    
    Returns the Mermaid diagram of the HLD workflow graph.
    """
    executor = _get_executor(session_id)
    
    try:
        mermaid_str = executor.graph.get_graph().draw_mermaid()
        return {
            "session_id": session_id,
            "graph_type": "mermaid",
            "graph": mermaid_str,
        }
    except Exception as e:
        logger.error(f"Failed to get graph visualization: {e}")
        return {
            "session_id": session_id,
            "graph_type": "text",
            "graph": "START → Seek Clarification → [Clarified?] → Generate HLD → Review and Feedback → [Reviewed?] → END",
        }


@router.get("/sessions")
async def list_hld_sessions():
    """List all active HLD workflow sessions."""
    sessions = []
    for sid, executor in _hld_executors.items():
        session = executor.get_session_state(sid)
        state = session.get("state", {}) if session else {}
        sessions.append({
            "session_id": sid,
            "phase": state.get("phase", "unknown"),
            "iteration": state.get("iteration", 0),
            "is_clarified": state.get("is_clarified", False),
            "has_hld": state.get("current_hld") is not None,
        })
    
    return {"sessions": sessions, "total": len(sessions)}
