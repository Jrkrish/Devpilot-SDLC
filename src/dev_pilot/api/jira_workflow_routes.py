"""
Jira SDLC Workflow API Routes

FastAPI routes for the Jira-centric SDLC workflow.
"""

from fastapi import APIRouter, HTTPException, BackgroundTasks
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any
from loguru import logger

from src.dev_pilot.orchestration.jira_sdlc_orchestrator import (
    JiraSDLCOrchestrator,
    jira_orchestrator,
    SDLCPhase,
    PhaseStatus
)
from src.dev_pilot.integrations.jira_workflow_service import JiraWorkflowService, IssueType


router = APIRouter(prefix="/api/v1/jira-workflow", tags=["Jira SDLC Workflow"])


# ==================== Request/Response Models ====================

class StartFromEpicRequest(BaseModel):
    """Request to start workflow from existing Epic"""
    epic_key: str = Field(..., description="Jira Epic key (e.g., 'WD-1')")


class StartFromRequirementsRequest(BaseModel):
    """Request to start workflow from requirements"""
    project_name: str = Field(..., description="Name of the project")
    requirements: str = Field(..., description="Project requirements text")


class ExecutePhaseRequest(BaseModel):
    """Request to execute next phase"""
    execution_id: str = Field(..., description="Workflow execution ID")
    epic_key: Optional[str] = Field(None, description="Epic key for execution recovery after server restart")


class WorkflowStatusResponse(BaseModel):
    """Workflow status response"""
    execution_id: str
    epic_key: str
    project_name: str
    current_phase: str
    phase_results: Dict[str, Any]
    started_at: str
    completed_at: Optional[str]


class PhaseResultResponse(BaseModel):
    """Phase execution result"""
    phase: str
    status: str
    jira_issues: List[str]
    error: Optional[str]


class JiraIssueResponse(BaseModel):
    """Jira issue details"""
    key: str
    summary: str
    description: Optional[str]
    status: str
    issue_type: str


# ==================== Workflow Endpoints ====================

@router.post("/start/from-epic", response_model=WorkflowStatusResponse)
async def start_workflow_from_epic(request: StartFromEpicRequest):
    """
    Start a new SDLC workflow from an existing Jira Epic.
    
    The Epic's description will be used as the requirements.
    """
    try:
        execution = await jira_orchestrator.start_workflow_from_epic(request.epic_key)
        return WorkflowStatusResponse(
            execution_id=execution.execution_id,
            epic_key=execution.epic_key,
            project_name=execution.project_name,
            current_phase=execution.current_phase.value,
            phase_results={
                k: {
                    "status": v.status.value,
                    "jira_issues": v.jira_issues
                } for k, v in execution.phase_results.items()
            },
            started_at=execution.started_at.isoformat(),
            completed_at=execution.completed_at.isoformat() if execution.completed_at else None
        )
    except Exception as e:
        logger.error(f"Failed to start workflow: {e}")
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/start/from-requirements", response_model=WorkflowStatusResponse)
async def start_workflow_from_requirements(request: StartFromRequirementsRequest):
    """
    Start a new SDLC workflow by creating an Epic from requirements.
    
    Creates a new Epic in Jira and starts the workflow.
    """
    try:
        execution = await jira_orchestrator.start_workflow_from_requirements(
            project_name=request.project_name,
            requirements=request.requirements
        )
        return WorkflowStatusResponse(
            execution_id=execution.execution_id,
            epic_key=execution.epic_key,
            project_name=execution.project_name,
            current_phase=execution.current_phase.value,
            phase_results={
                k: {
                    "status": v.status.value,
                    "jira_issues": v.jira_issues
                } for k, v in execution.phase_results.items()
            },
            started_at=execution.started_at.isoformat(),
            completed_at=execution.completed_at.isoformat() if execution.completed_at else None
        )
    except Exception as e:
        logger.error(f"Failed to start workflow: {e}")
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/execute-next-phase", response_model=PhaseResultResponse)
async def execute_next_phase(request: ExecutePhaseRequest):
    """
    Execute the next phase in the workflow.
    
    Advances the workflow by one phase and returns the result.
    """
    try:
        result = await jira_orchestrator.execute_next_phase(request.execution_id)
        return PhaseResultResponse(
            phase=result.phase.value,
            status=result.status.value,
            jira_issues=result.jira_issues,
            error=result.error
        )
    except Exception as e:
        logger.error(f"Failed to execute phase: {e}")
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/execute-all", response_model=WorkflowStatusResponse)
async def execute_all_phases(request: ExecutePhaseRequest):
    """
    Execute all remaining phases in the workflow.
    
    Runs the entire workflow to completion.
    """
    try:
        execution = await jira_orchestrator.execute_all_phases(request.execution_id)
        return WorkflowStatusResponse(
            execution_id=execution.execution_id,
            epic_key=execution.epic_key,
            project_name=execution.project_name,
            current_phase=execution.current_phase.value,
            phase_results={
                k: {
                    "status": v.status.value,
                    "jira_issues": v.jira_issues
                } for k, v in execution.phase_results.items()
            },
            started_at=execution.started_at.isoformat(),
            completed_at=execution.completed_at.isoformat() if execution.completed_at else None
        )
    except Exception as e:
        logger.error(f"Failed to execute all phases: {e}")
        raise HTTPException(status_code=400, detail=str(e))


@router.get("/status/{execution_id}", response_model=WorkflowStatusResponse)
async def get_workflow_status(execution_id: str):
    """
    Get the current status of a workflow execution.
    """
    execution = jira_orchestrator.get_execution(execution_id)
    if not execution:
        raise HTTPException(status_code=404, detail="Execution not found")
    
    return WorkflowStatusResponse(
        execution_id=execution.execution_id,
        epic_key=execution.epic_key,
        project_name=execution.project_name,
        current_phase=execution.current_phase.value,
        phase_results={
            k: {
                "status": v.status.value,
                "jira_issues": v.jira_issues
            } for k, v in execution.phase_results.items()
        },
        started_at=execution.started_at.isoformat(),
        completed_at=execution.completed_at.isoformat() if execution.completed_at else None
    )


# ==================== HITL (Human-in-the-Loop) Endpoints ====================

class GeneratedStory(BaseModel):
    """A generated user story for review"""
    id: str
    title: str
    description: str
    acceptance_criteria: str
    story_points: Optional[int] = None


class GenerateStoriesResponse(BaseModel):
    """Response with generated stories for review"""
    execution_id: str
    epic_key: str
    stories: List[GeneratedStory]


class PushStoriesRequest(BaseModel):
    """Request to push reviewed stories to Jira"""
    execution_id: str
    stories: List[GeneratedStory]
    epic_key: Optional[str] = None


class PushStoriesResponse(BaseModel):
    """Response after pushing stories to Jira"""
    success: bool
    created_issues: List[str]
    message: str


@router.post("/generate-stories", response_model=GenerateStoriesResponse)
async def generate_stories_for_review(request: ExecutePhaseRequest):
    """
    Generate user stories using AI but don't push to Jira yet.
    Returns stories for human review before proceeding.
    """
    try:
        stories = await jira_orchestrator.generate_stories_preview(
            request.execution_id, 
            epic_key=request.epic_key
        )
        
        # Helper to normalize acceptance_criteria (can be list or string from LLM)
        def normalize_acceptance_criteria(ac):
            if isinstance(ac, list):
                return "\n".join([f"- {item}" if not item.startswith("-") else item for item in ac])
            return ac or ""
        
        execution = jira_orchestrator.get_execution(request.execution_id)
        return GenerateStoriesResponse(
            execution_id=request.execution_id,
            epic_key=execution.epic_key if execution else (request.epic_key or ''),
            stories=[
                GeneratedStory(
                    id=f"story-{i}",
                    title=s.get("title", ""),
                    description=s.get("description", ""),
                    acceptance_criteria=normalize_acceptance_criteria(s.get("acceptance_criteria")),
                    story_points=s.get("story_points")
                )
                for i, s in enumerate(stories)
            ]
        )
    except Exception as e:
        logger.error(f"Failed to generate stories: {e}")
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/push-stories", response_model=PushStoriesResponse)
async def push_stories_to_jira(request: PushStoriesRequest):
    """
    Push reviewed/edited stories to Jira.
    Call this after user has reviewed the generated stories.
    """
    try:
        # Convert back to dict format
        stories = [
            {
                "title": s.title,
                "description": s.description,
                "acceptance_criteria": s.acceptance_criteria,
                "story_points": s.story_points
            }
            for s in request.stories
        ]
        
        created_issues = await jira_orchestrator.push_stories_to_jira(
            request.execution_id,
            stories,
            epic_key=request.epic_key
        )
        
        if not created_issues:
            # Surface the actual Jira error to the user
            exec_obj = jira_orchestrator._executions.get(request.execution_id)
            error_detail = "Failed to create stories in Jira."
            if exec_obj:
                phase_res = exec_obj.phase_results.get("user_stories")
                if phase_res and hasattr(phase_res, "output_data"):
                    jira_err = phase_res.output_data.get("error", "")
                    if jira_err:
                        error_detail = f"Jira API error: {jira_err}"
            raise HTTPException(
                status_code=400,
                detail=error_detail
            )
        
        return PushStoriesResponse(
            success=True,
            created_issues=created_issues,
            message=f"Successfully created {len(created_issues)} stories in Jira"
        )
    except Exception as e:
        logger.error(f"Failed to push stories: {e}")
        raise HTTPException(status_code=400, detail=str(e))


# ==================== Design HITL Endpoints ====================

class GeneratedDesignDoc(BaseModel):
    """A generated design document for review"""
    id: str
    title: str
    type: str  # 'functional' or 'technical'
    content: str


class DesignCompilationSummary(BaseModel):
    """Summary of the advanced design compilation attached to design responses."""
    design_id: Optional[str] = None
    functional_preview: Optional[str] = None
    technical_preview: Optional[str] = None
    diagram_preview: Optional[str] = None
    consistency_score: Optional[float] = None
    stats: Optional[Dict[str, Any]] = None


class HLDWorkflowResult(BaseModel):
    """Result from the multi-agent HLD design workflow."""
    hld_document: Optional[str] = None
    gathered_requirements: Optional[str] = None
    review_feedback: Optional[str] = None
    iteration: int = 1
    status: str = "unknown"


class GenerateDesignResponse(BaseModel):
    """Response with generated design documents for review"""
    execution_id: str
    documents: List[GeneratedDesignDoc]
    compilation: Optional[DesignCompilationSummary] = None  # kept for backwards compat
    hld: Optional[HLDWorkflowResult] = None


class PushDesignRequest(BaseModel):
    """Request to push reviewed design documents to Jira"""
    execution_id: str
    documents: List[GeneratedDesignDoc]
    epic_key: Optional[str] = None


class PushDesignResponse(BaseModel):
    """Response after pushing design to Jira"""
    success: bool
    created_issues: List[str]
    message: str


@router.post("/generate-design", response_model=GenerateDesignResponse)
async def generate_design_for_review(request: ExecutePhaseRequest):
    """
    Generate High-Level Design (HLD) using multi-agent LangGraph workflow.
    
    Pipeline:  Lead Architect → Software Architect → Design Authority Review Board
    Uses the same LLM that powers all other SDLC phases (jira_orchestrator.llm).
    """
    try:
        # Generate legacy docs (kept for Jira push compatibility)
        documents = await jira_orchestrator.generate_design_preview(
            request.execution_id,
            epic_key=request.epic_key
        )

        legacy_docs = [
            GeneratedDesignDoc(
                id=d.get("id", f"design-{i}"),
                title=d.get("title", ""),
                type=d.get("type", "functional"),
                content=d.get("content", "")
            )
            for i, d in enumerate(documents)
        ]

        # ── HLD Multi-Agent Workflow (primary design output) ──
        hld_result = None
        try:
            from src.dev_pilot.graph.hld_graph_builder import HLDGraphBuilder, HLDGraphExecutor
            import uuid as _uuid

            # Use the orchestrator's design-specific LLM (Gemini 3.1 Pro Preview with fallback)
            hld_llm = getattr(jira_orchestrator, 'design_llm', None) or jira_orchestrator.llm
            if not hld_llm:
                raise RuntimeError("LLM not initialised on orchestrator")
            logger.info(f"HLD using design LLM: {type(hld_llm).__name__}")

            # ── Gather SRS content from execution context ──
            exec_obj = jira_orchestrator._executions.get(request.execution_id)
            hld_srs = ""
            hld_requirements = ""
            project_name = request.execution_id

            if exec_obj:
                exec_ctx = exec_obj.context or {}
                project_name = exec_obj.project_name or request.execution_id
                hld_srs = exec_ctx.get("srs_document", "") or ""
                hld_requirements = exec_ctx.get("requirements", "") or exec_ctx.get("epic", {}).get("description", "")
                if isinstance(hld_requirements, list):
                    hld_requirements = "\n".join(str(r) for r in hld_requirements)

            # User stories
            hld_stories = (exec_obj.context or {}).get("user_stories", []) if exec_obj else []
            stories_text = ""
            if hld_stories:
                if isinstance(hld_stories, list):
                    stories_text = "\n".join(
                        f"- {s.get('title', s.get('summary', str(s)))}: {s.get('description', '')}"
                        if isinstance(s, dict) else str(s)
                        for s in hld_stories
                    )
                else:
                    stories_text = str(hld_stories)

            # Fallback: use legacy generated docs as SRS when context is thin
            legacy_content = ""
            if legacy_docs:
                legacy_content = "\n\n".join(
                    f"## {d.title}\n{d.content}" for d in legacy_docs if d.content.strip()
                )

            combined_srs = f"{hld_srs}\n\n## Requirements\n{hld_requirements}\n\n## User Stories\n{stories_text}".strip()

            # If combined_srs is too thin, use legacy doc content as primary input
            if len(combined_srs.replace("## Requirements", "").replace("## User Stories", "").strip()) < 50:
                combined_srs = legacy_content or combined_srs

            if combined_srs and len(combined_srs) > 20:
                logger.info(f"HLD workflow starting: project={project_name}, srs_len={len(combined_srs)}")
                hld_builder = HLDGraphBuilder(llm=hld_llm)
                hld_graph = hld_builder.build_automated()
                hld_executor = HLDGraphExecutor(llm=hld_llm, graph=hld_graph)
                hld_session_id = f"hld-{_uuid.uuid4().hex[:8]}"

                hld_exec_result = hld_executor.start_design_workflow(
                    session_id=hld_session_id,
                    srs=combined_srs,
                    max_iterations=3,
                    user_message=(
                        f"Project: {project_name}\n\n"
                        "Analyze every requirement and user story thoroughly. "
                        "Generate a comprehensive, production-grade High-Level Design document "
                        "with complete Mermaid diagrams for System Context, Application Architecture, "
                        "Data Architecture, Integration Architecture, and Deployment Architecture. "
                        "Include detailed microservice breakdowns, API specifications, technology "
                        "stack rationale, and Architecture Decision Records."
                    ),
                )

                hld_result = HLDWorkflowResult(
                    hld_document=hld_exec_result.get("current_hld"),
                    gathered_requirements=hld_exec_result.get("gathered_requirements"),
                    review_feedback=hld_exec_result.get("review_feedback"),
                    iteration=hld_exec_result.get("iteration", 1),
                    status=hld_exec_result.get("status", "unknown"),
                )
                logger.info(f"HLD workflow completed: status={hld_result.status}, "
                           f"has_doc={hld_result.hld_document is not None}, "
                           f"iterations={hld_result.iteration}")

                # Store HLD in execution context for downstream phases
                if exec_obj and hld_result.hld_document:
                    exec_obj.context["hld_document"] = hld_result.hld_document
                    exec_obj.context["hld_gathered_requirements"] = hld_result.gathered_requirements
            else:
                logger.warning("HLD workflow skipped: insufficient SRS/requirements content")
        except Exception as hld_err:
            import traceback
            logger.error(f"HLD workflow failed: {hld_err}\n{traceback.format_exc()}")

        return GenerateDesignResponse(
            execution_id=request.execution_id,
            documents=legacy_docs,
            hld=hld_result,
        )
    except Exception as e:
        logger.error(f"Failed to generate design: {e}")
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/push-design", response_model=PushDesignResponse)
async def push_design_to_jira(request: PushDesignRequest):
    """
    Push reviewed/edited design documents to Jira.
    Call this after user has reviewed the generated design.
    """
    logger.info(f"[push-design] execution_id={request.execution_id}, epic_key={request.epic_key}")
    try:
        # ── Resolve epic_key: from request body, or scan known executions ──
        epic_key = request.epic_key
        if not epic_key:
            # Last resort: scan _executions for any that share the same execution_id
            for eid, ex in list(jira_orchestrator._executions.items()):
                if eid == request.execution_id:
                    epic_key = ex.epic_key
                    break
        # If still no epic_key, try to find one from the document titles (e.g. "[WD-1] ...")
        if not epic_key:
            for d in request.documents:
                if d.title and "-" in d.title:
                    # Attempt to extract a Jira key like "WD-1" from "[WD-1] Title"
                    import re as _re
                    m = _re.search(r'\b([A-Z]{2,10}-\d+)\b', d.title)
                    if m:
                        epic_key = m.group(1)
                        logger.info(f"[push-design] Recovered epic_key={epic_key} from document title")
                        break

        documents = [
            {
                "id": d.id,
                "title": d.title,
                "type": d.type,
                "content": d.content
            }
            for d in request.documents
        ]
        
        created_issues = await jira_orchestrator.push_design_to_jira(
            request.execution_id,
            documents,
            epic_key=epic_key
        )
        
        return PushDesignResponse(
            success=True,
            created_issues=created_issues,
            message=f"Successfully created {len(created_issues)} design documents in Jira"
        )
    except Exception as e:
        logger.error(f"Failed to push design: {e}")
        raise HTTPException(status_code=400, detail=str(e))


# ==================== Testing Phase HITL Endpoints ====================

class RTCWorkflowResult(BaseModel):
    """Result from the multi-agent RTC testing workflow."""
    rtc_document: Optional[str] = None
    gathered_requirements: Optional[str] = None
    review_feedback: Optional[str] = None
    test_script: Optional[str] = None
    execution_results: Optional[str] = None
    quality_conclusion: Optional[str] = None
    iteration: int = 1
    status: str = "unknown"


class GenerateTestingResponse(BaseModel):
    """Response with generated regression test cases for review"""
    execution_id: str
    rtc: Optional[RTCWorkflowResult] = None


class PushTestingRequest(BaseModel):
    """Request to push reviewed test cases to Jira"""
    execution_id: str
    epic_key: Optional[str] = None
    rtc_document: str


class PushTestingResponse(BaseModel):
    """Response after pushing test cases to Jira"""
    success: bool
    created_issues: List[str]
    message: str
    next_phase: str = "deployment"


@router.post("/generate-testing", response_model=GenerateTestingResponse)
async def generate_testing_for_review(request: ExecutePhaseRequest):
    """
    Generate Regression Test Cases (RTC) using multi-agent LangGraph workflow.

    Pipeline:  Test Lead → Tester → Quality Review Board
    Requires SRS + HLD from previous phases.
    Uses the same LLM fallback chain that powers all other SDLC phases.
    """
    try:
        from src.dev_pilot.graph.testing_graph_builder import TestingGraphBuilder, TestingGraphExecutor
        import uuid as _uuid

        # Use the orchestrator's testing-specific LLM (Gemini 3.1 Pro Preview with fallback)
        testing_llm = getattr(jira_orchestrator, 'testing_llm', None) or jira_orchestrator.llm
        if not testing_llm:
            raise RuntimeError("LLM not initialised on orchestrator")
        logger.info(f"Testing using testing LLM: {type(testing_llm).__name__}")

        # ── Gather SRS + HLD from execution context (with recovery) ──
        exec_obj = jira_orchestrator._executions.get(request.execution_id)
        if not exec_obj and getattr(request, "epic_key", None):
            try:
                exec_obj = await jira_orchestrator.recover_execution(
                    request.execution_id, request.epic_key
                )
                logger.info(f"Testing: recovered execution from epic_key={request.epic_key}")
            except Exception as recover_err:
                logger.warning(f"Testing: execution recovery failed: {recover_err}")

        srs_content = ""
        hld_content = ""
        project_name = request.execution_id

        if exec_obj:
            exec_ctx = exec_obj.context or {}
            project_name = exec_obj.project_name or request.execution_id

            # SRS
            srs_content = exec_ctx.get("srs_document", "") or ""
            requirements = exec_ctx.get("requirements", "") or exec_ctx.get("epic", {}).get("description", "")
            if isinstance(requirements, list):
                requirements = "\n".join(str(r) for r in requirements)
            user_stories = exec_ctx.get("user_stories", [])
            stories_text = ""
            if user_stories:
                if isinstance(user_stories, list):
                    stories_text = "\n".join(
                        f"- {s.get('title', s.get('summary', str(s)))}: {s.get('description', '')}"
                        if isinstance(s, dict) else str(s)
                        for s in user_stories
                    )
                else:
                    stories_text = str(user_stories)

            srs_content = f"{srs_content}\n\n## Requirements\n{requirements}\n\n## User Stories\n{stories_text}".strip()

            # HLD
            hld_content = exec_ctx.get("hld_document", "") or ""

        if not srs_content or len(srs_content.strip()) < 50:
            logger.error(f"Testing workflow: SRS content too thin ({len(srs_content)} chars) — aborting")
            raise HTTPException(
                status_code=422,
                detail=(
                    "Requirements document (SRS) is missing or too short to generate test cases. "
                    "This usually happens after a server restart. "
                    "Please re-run the Requirements and Design phases first, then retry Testing."
                )
            )

        if not hld_content or len(hld_content.strip()) < 50:
            logger.warning("HLD content is thin — testing will proceed with SRS only")
            hld_content = "No HLD available — generate test cases based on SRS only."

        # Pull generated code from coding phase (if available)
        code_document = ""
        if exec_obj:
            code_document = (exec_obj.context or {}).get("code_document", "") or ""
            if code_document:
                logger.info(f"Testing: found generated code from coding phase ({len(code_document)} chars)")

        logger.info(f"Testing workflow starting: project={project_name}, srs_len={len(srs_content)}, hld_len={len(hld_content)}")

        testing_builder = TestingGraphBuilder(llm=testing_llm)
        testing_graph = testing_builder.build_automated()
        testing_executor = TestingGraphExecutor(llm=testing_llm, graph=testing_graph)
        testing_session_id = f"rtc-{_uuid.uuid4().hex[:8]}"

        rtc_exec_result = testing_executor.start_testing_workflow(
            session_id=testing_session_id,
            srs=srs_content,
            hld=hld_content,
            max_iterations=3,
            generated_code=code_document or None,
            user_message=(
                f"Project: {project_name}\n\n"
                "Analyze the SRS and HLD thoroughly. Generate regression test cases "
                "covering UI/Functional, API, Integration, Edge/Boundary, and Negative categories. "
                "Each test case must have: Test Case ID, Title, Description, Preconditions, "
                "Test Steps, Test Data, Expected Result, and Remarks. "
                "Include a Requirements Traceability Matrix. "
                "Do NOT generate quality dashboards, security audit reports, performance metrics, "
                "or execution summaries."
            ),
        )

        rtc_result = RTCWorkflowResult(
            rtc_document=rtc_exec_result.get("current_rtc"),
            gathered_requirements=rtc_exec_result.get("gathered_requirements"),
            review_feedback=rtc_exec_result.get("review_feedback"),
            test_script=rtc_exec_result.get("test_script"),
            execution_results=rtc_exec_result.get("execution_results"),
            quality_conclusion=rtc_exec_result.get("quality_conclusion"),
            iteration=rtc_exec_result.get("iteration", 1),
            status=rtc_exec_result.get("status", "unknown"),
        )

        logger.info(f"Testing workflow completed: status={rtc_result.status}, "
                    f"has_doc={rtc_result.rtc_document is not None}, "
                    f"iterations={rtc_result.iteration}")

        # Store RTC in execution context for downstream phases
        if exec_obj and rtc_result.rtc_document:
            exec_obj.context["rtc_document"] = rtc_result.rtc_document
            exec_obj.context["rtc_gathered_requirements"] = rtc_result.gathered_requirements

        return GenerateTestingResponse(
            execution_id=request.execution_id,
            rtc=rtc_result,
        )
    except HTTPException:
        raise
    except Exception as e:
        import traceback
        logger.error(f"Testing workflow failed: {e}\n{traceback.format_exc()}")
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/push-testing", response_model=PushTestingResponse)
async def push_testing_to_jira(request: PushTestingRequest):
    """Push reviewed test cases to Jira as sub-tasks under the Epic."""
    try:
        created_issues = await jira_orchestrator.push_testing_to_jira(
            request.execution_id,
            request.rtc_document,
            epic_key=request.epic_key,
        )
        return PushTestingResponse(
            success=True,
            created_issues=created_issues,
            message=f"Successfully created {len(created_issues)} testing issues in Jira"
        )
    except Exception as e:
        # Fallback: create a single test case issue
        try:
            from src.dev_pilot.utils.jira_client import JiraClient
            jira = JiraClient()
            epic_key = request.epic_key
            if not epic_key:
                exec_obj = jira_orchestrator._executions.get(request.execution_id)
                epic_key = exec_obj.epic_key if exec_obj else None

            if epic_key:
                issue = jira.create_issue(
                    project_key=epic_key.split("-")[0],
                    summary="Regression Test Cases",
                    description=request.rtc_document[:30000],
                    issue_type="Task",
                    parent_key=epic_key,
                )
                return PushTestingResponse(
                    success=True,
                    created_issues=[issue["key"]],
                    message="Created 1 testing issue in Jira (fallback mode)"
                )
        except Exception as fallback_err:
            logger.error(f"Fallback push-testing also failed: {fallback_err}")

        logger.error(f"Failed to push testing: {e}")
        raise HTTPException(status_code=400, detail=str(e))


# ==================== Code Generation HITL Endpoints ====================

class CodingWorkflowResult(BaseModel):
    """Result from the multi-agent Coding workflow (Consultant → Developer → Reviewer → Debug loop)."""
    code_document: Optional[str] = None
    gathered_requirements: Optional[str] = None
    review_feedback: Optional[str] = None
    iteration: int = 1
    status: str = "unknown"


class GeneratedCodeFile(BaseModel):
    """A generated code file for review"""
    id: str
    filename: str
    language: str
    description: str
    code: str


class GenerateCodingResponse(BaseModel):
    """Response with code from the multi-agent coding workflow"""
    execution_id: str
    coding: Optional[CodingWorkflowResult] = None


class GenerateCodeResponse(BaseModel):
    """Response with generated code files for review"""
    execution_id: str
    files: List[GeneratedCodeFile]
    detected_language: Optional[str] = None
    coding: Optional[CodingWorkflowResult] = None


class PushCodeRequest(BaseModel):
    """Request to push reviewed code to Jira"""
    execution_id: str
    epic_key: Optional[str] = Field(None, description="Epic key for execution recovery after server restart")
    files: List[GeneratedCodeFile]


class PushCodeResponse(BaseModel):
    """Response after pushing code to Jira"""
    success: bool
    created_issues: List[str]
    message: str


class RunCodeFile(BaseModel):
    """A code file for sandbox execution (lightweight — no id/description needed)"""
    filename: str
    code: str
    language: str = "python"


class RunCodePreviewRequest(BaseModel):
    """Request to execute generated code for live preview"""
    files: List[RunCodeFile]
    language: Optional[str] = None
    entry_point: Optional[str] = None


class RunCodePreviewResponse(BaseModel):
    """Response with execution output for previewing non-web code"""
    language: str
    execution_status: str          # success | failure
    execution_type: str = ""       # docker | cloud | local | web
    stdout: str
    stderr: str
    run_command: str
    preview_type: str              # text | url | html | image | json
    preview_content: str


def _parse_code_document_to_files(code_document: str) -> List[Dict[str, Any]]:
    """
    Parse a coding workflow markdown document into individual code files.

    Handles two common formats produced by the CodingGraphBuilder:
      Format A:  **path/to/file.ext**  followed by a fenced code block
      Format B:  ```lang  with a # File: path/to/file.ext comment on the first line
    Returns a list of dicts: [{filename, language, description, code}, ...]
    """
    import re

    if not code_document or not code_document.strip():
        return []

    EXT_TO_LANG = {
        "py": "python", "js": "javascript", "ts": "typescript", "tsx": "typescript",
        "jsx": "javascript", "java": "java", "go": "go", "rs": "rust", "c": "c",
        "cpp": "cpp", "h": "c", "hpp": "cpp", "cs": "csharp", "rb": "ruby",
        "sh": "shell", "bash": "shell", "html": "html", "css": "css",
        "json": "json", "xml": "xml", "yaml": "yaml", "yml": "yaml",
        "toml": "toml", "md": "markdown", "sql": "sql", "txt": "text",
        "mjs": "javascript", "cjs": "javascript",
    }

    files: List[Dict[str, Any]] = []
    seen_filenames: set = set()

    # ── Strategy A: **filename.ext** header followed by fenced code block ──
    header_block_re = re.compile(
        r'(?:^|\n)\s*\*{1,2}\s*`?([^\s*`]+\.\w{1,6})`?\s*\*{0,2}\s*\n'   # **filename.ext** or *filename.ext*
        r'[^\S\n]*```(\w*)\s*\n'                                            # ```lang
        r'(.*?)\n[^\S\n]*```',                                              # code ... ```
        re.DOTALL,
    )
    for m in header_block_re.finditer(code_document):
        fname = m.group(1).strip().strip("`").strip("*")
        lang_hint = m.group(2).strip().lower()
        code = m.group(3)
        if not code.strip():
            continue
        ext = fname.rsplit(".", 1)[-1].lower() if "." in fname else ""
        lang = EXT_TO_LANG.get(lang_hint, EXT_TO_LANG.get(ext, lang_hint or "text"))
        if fname not in seen_filenames:
            seen_filenames.add(fname)
            files.append({"filename": fname, "language": lang, "description": f"Generated {fname}", "code": code})

    # ── Strategy B: ## filename.ext or ### filename.ext header before code block ──
    if not files:
        heading_block_re = re.compile(
            r'(?:^|\n)#{1,4}\s+`?([^\s`#]+\.\w{1,6})`?\s*\n'
            r'.*?```(\w*)\s*\n'
            r'(.*?)\n\s*```',
            re.DOTALL,
        )
        for m in heading_block_re.finditer(code_document):
            fname = m.group(1).strip().strip("`")
            lang_hint = m.group(2).strip().lower()
            code = m.group(3)
            if not code.strip():
                continue
            ext = fname.rsplit(".", 1)[-1].lower() if "." in fname else ""
            lang = EXT_TO_LANG.get(lang_hint, EXT_TO_LANG.get(ext, lang_hint or "text"))
            if fname not in seen_filenames:
                seen_filenames.add(fname)
                files.append({"filename": fname, "language": lang, "description": f"Generated {fname}", "code": code})

    # ── Strategy C: bare code blocks with # File: or // File: comment on first line ──
    if not files:
        bare_block_re = re.compile(r'```(\w*)\s*\n(.*?)\n\s*```', re.DOTALL)
        idx = 0
        for m in bare_block_re.finditer(code_document):
            lang_hint = m.group(1).strip().lower()
            code = m.group(2)
            if not code.strip():
                continue
            first_line = code.split("\n")[0].strip()
            fname_match = re.search(r'(?:File(?:name)?:?\s*|/[/*]\s*)(.+\.\w{1,6})', first_line, re.IGNORECASE)
            if fname_match:
                fname = fname_match.group(1).strip().strip('"').strip("'")
            else:
                ext_map = {"python": ".py", "javascript": ".js", "typescript": ".ts",
                           "java": ".java", "go": ".go", "json": ".json", "html": ".html",
                           "css": ".css", "shell": ".sh", "bash": ".sh", "sql": ".sql"}
                ext = ext_map.get(lang_hint, f".{lang_hint}" if lang_hint else ".txt")
                idx += 1
                fname = f"file_{idx}{ext}"
            ext = fname.rsplit(".", 1)[-1].lower() if "." in fname else ""
            lang = EXT_TO_LANG.get(lang_hint, EXT_TO_LANG.get(ext, lang_hint or "text"))
            if fname not in seen_filenames:
                seen_filenames.add(fname)
                files.append({"filename": fname, "language": lang, "description": f"Generated {fname}", "code": code})

    return files


def _safe_code_str(s: str) -> str:
    """Sanitize code strings so they survive JSON serialization.

    Fixes incomplete \\uXXXX escapes produced by LLMs that would crash
    json.dumps / Pydantic serialization.
    """
    if not isinstance(s, str):
        return s or ""
    import re as _re
    # Fix incomplete unicode escapes: \u followed by fewer than 4 hex digits
    return _re.sub(r'\\u(?![0-9a-fA-F]{4})', r'\\\\u', s)


@router.post("/generate-code", response_model=GenerateCodeResponse)
async def generate_code_for_review(request: ExecutePhaseRequest):
    """
    Generate code using multi-agent LangGraph workflow + legacy fallback.

    Pipeline:  Dev Consultant → Senior Developer → Code Reviewer → Debug loop
    Uses the same LLM fallback chain that powers all other SDLC phases.
    Falls back to legacy single-shot generation if the graph workflow fails.
    """
    try:
        # ── Coding Multi-Agent Workflow (primary code output) ──
        coding_result = None
        parsed_files: List[Dict[str, Any]] = []
        try:
            from src.dev_pilot.graph.coding_graph_builder import CodingGraphBuilder, CodingGraphExecutor
            import uuid as _uuid

            coding_llm = jira_orchestrator.llm
            if not coding_llm:
                raise RuntimeError("LLM not initialised on orchestrator")

            # ── Gather SRS + HLD from execution context ──
            exec_obj = jira_orchestrator._executions.get(request.execution_id)
            srs_content = ""
            hld_content = ""
            project_name = request.execution_id

            if exec_obj:
                exec_ctx = exec_obj.context or {}
                project_name = exec_obj.project_name or request.execution_id

                # SRS
                srs_content = exec_ctx.get("srs_document", "") or ""
                requirements = exec_ctx.get("requirements", "") or exec_ctx.get("epic", {}).get("description", "")
                if isinstance(requirements, list):
                    requirements = "\n".join(str(r) for r in requirements)
                user_stories = exec_ctx.get("user_stories", [])
                stories_text = ""
                if user_stories:
                    if isinstance(user_stories, list):
                        stories_text = "\n".join(
                            f"- {s.get('title', s.get('summary', str(s)))}: {s.get('description', '')}"
                            if isinstance(s, dict) else str(s)
                            for s in user_stories
                        )
                    else:
                        stories_text = str(user_stories)

                srs_content = f"{srs_content}\n\n## Requirements\n{requirements}\n\n## User Stories\n{stories_text}".strip()

                # HLD
                hld_content = exec_ctx.get("hld_document", "") or ""

            if not srs_content or len(srs_content.strip()) < 50:
                logger.warning("Coding workflow: thin SRS content, will proceed with what's available")
                srs_content = srs_content or "Generate code based on the design documents."

            if not hld_content or len(hld_content.strip()) < 50:
                logger.warning("Coding workflow: thin HLD content, will proceed with SRS only")
                hld_content = hld_content or "No HLD available — generate code based on SRS only."

            logger.info(f"Coding workflow starting: project={project_name}, srs_len={len(srs_content)}, hld_len={len(hld_content)}")

            coding_builder = CodingGraphBuilder(llm=coding_llm)
            coding_graph = coding_builder.build_automated()
            coding_executor = CodingGraphExecutor(llm=coding_llm, graph=coding_graph)
            coding_session_id = f"code-{_uuid.uuid4().hex[:8]}"

            coding_exec_result = coding_executor.start_coding_workflow(
                session_id=coding_session_id,
                srs=srs_content,
                hld=hld_content,
                max_iterations=1,
                user_message=(
                    f"Project: {project_name}\n\n"
                    "Generate clean, runnable code files based on the SRS and HLD. "
                    "Output ONLY fenced code blocks with file paths — no prose."
                ),
            )

            coding_result = CodingWorkflowResult(
                code_document=coding_exec_result.get("current_code"),
                gathered_requirements=coding_exec_result.get("gathered_requirements"),
                review_feedback=coding_exec_result.get("review_feedback"),
                iteration=coding_exec_result.get("iteration", 1),
                status=coding_exec_result.get("status", "unknown"),
            )

            logger.info(f"Coding workflow completed: status={coding_result.status}, "
                       f"has_doc={coding_result.code_document is not None}, "
                       f"iterations={coding_result.iteration}")

            # Store code document in execution context
            if exec_obj and coding_result.code_document:
                exec_obj.context["code_document"] = coding_result.code_document
                exec_obj.context["code_gathered_requirements"] = coding_result.gathered_requirements

            # ── Parse code_document into individual files ──
            if coding_result.code_document:
                parsed_files = _parse_code_document_to_files(coding_result.code_document)
                logger.info(f"Parsed {len(parsed_files)} files from coding document")
                for pf in parsed_files:
                    logger.info(f"  -> {pf['filename']} ({pf['language']}, {len(pf.get('code',''))} chars)")

        except Exception as coding_err:
            import traceback
            logger.error(f"Coding workflow failed (falling back to legacy): {coding_err}\n{traceback.format_exc()}")

        # ── Decide which files to send to frontend ──
        if parsed_files:
            # Use files extracted from the coding workflow document (preferred)
            code_files = parsed_files
            logger.info("Using parsed coding document files for frontend")
        else:
            # Fallback to legacy single-shot generation
            logger.info("No parsed files from coding document — falling back to legacy generator")
            code_files = await jira_orchestrator.generate_code_preview(
                request.execution_id,
                epic_key=request.epic_key
            )

        # Determine detected language from actual files (skip json/text/css/markdown)
        detected_language = "python"
        if code_files:
            lang_counts: Dict[str, int] = {}
            skip_langs = {"text", "json", "css", "markdown", "yaml", "toml", "xml", "html"}
            for f in code_files:
                fl = f.get("language", "text")
                if fl not in skip_langs:
                    lang_counts[fl] = lang_counts.get(fl, 0) + 1
            if lang_counts:
                detected_language = max(lang_counts, key=lang_counts.get)
            elif any(f.get("language") == "html" for f in code_files):
                detected_language = "html"

        return GenerateCodeResponse(
            execution_id=request.execution_id,
            detected_language=detected_language,
            files=[
                GeneratedCodeFile(
                    id=f.get("id", f"code-{i}"),
                    filename=f.get("filename", "file.txt"),
                    language=f.get("language", "text"),
                    description=f.get("description", ""),
                    code=_safe_code_str(f.get("code", ""))
                )
                for i, f in enumerate(code_files)
            ],
            coding=coding_result,
        )
    except Exception as e:
        logger.error(f"Failed to generate code: {e}")
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/run-code-preview", response_model=RunCodePreviewResponse)
async def run_code_preview(request: RunCodePreviewRequest):
    """
    Execute generated code files in a sandbox and return output.
    This powers the live preview for non-web languages (Python, JS, Java, etc.).
    """
    try:
        from src.dev_pilot.execution.sandbox_runner import SandboxRunner
        from src.dev_pilot.execution.preview_generator import PreviewGenerator

        files = [
            {"filename": f.filename, "code": _safe_code_str(f.code), "language": f.language}
            for f in request.files
        ]

        # Auto-detect language from files — prefer real code over HTML/CSS/JSON
        language = request.language
        if not language:
            ext_map = {
                ".py": "python", ".js": "javascript", ".ts": "typescript",
                ".java": "java", ".go": "go", ".rs": "rust", ".c": "c",
                ".cpp": "cpp", ".sh": "shell", ".html": "html",
            }
            lang_counts: Dict[str, int] = {}
            skip_for_primary = {"html", "css", "json", "text", "xml", "yaml", "markdown"}
            for f in files:
                for ext, lang in ext_map.items():
                    if f["filename"].endswith(ext):
                        lang_counts[lang] = lang_counts.get(lang, 0) + 1
                        break
            # Pick the most common non-HTML/CSS/JSON language
            primary_langs = {k: v for k, v in lang_counts.items() if k not in skip_for_primary}
            if primary_langs:
                language = max(primary_langs, key=primary_langs.get)
            elif lang_counts:
                language = max(lang_counts, key=lang_counts.get)
            else:
                language = "python"

        # ONLY treat as web project if there are HTML files but NO code files
        # (i.e., a pure HTML/CSS/JS static page, not a Node.js/Python project that also has HTML)
        has_html = any(f["filename"].endswith(".html") for f in files)
        has_entry_code = any(
            f["filename"].endswith((".py", ".ts", ".java", ".go", ".rs", ".c", ".cpp"))
            or (f["filename"].endswith(".js") and f["filename"] not in ("script.js",))
            for f in files
        )
        if has_html and not has_entry_code:
            language = "html"

        runner = SandboxRunner(project_name="devpilot_preview")
        result = await runner.execute(
            files=files,
            language=language,
            entry_point=request.entry_point,
        )
        result = PreviewGenerator.from_execution_result(result)

        preview = result.get("preview", {})
        logs = result.get("logs", {})

        return RunCodePreviewResponse(
            language=result.get("language", language),
            execution_status=result.get("execution_status", "failure"),
            execution_type=result.get("execution_type", ""),
            stdout=_safe_code_str(logs.get("stdout", "")),
            stderr=_safe_code_str(logs.get("stderr", "")),
            run_command=result.get("run_command", ""),
            preview_type=preview.get("type", "text"),
            preview_content=_safe_code_str(preview.get("content", "")),
        )
    except Exception as e:
        # Log full traceback to pinpoint failures (including JSON parsing issues)
        logger.exception(f"Code preview execution failed: {e}")
        return RunCodePreviewResponse(
            language=request.language or "python",
            execution_status="failure",
            stdout="",
            stderr=str(e),
            run_command="",
            preview_type="text",
            preview_content=f"Execution error: {e}",
        )


@router.post("/push-code", response_model=PushCodeResponse)
async def push_code_to_jira(request: PushCodeRequest):
    """
    Push reviewed/edited code to Jira.
    Call this after user has reviewed the generated code.
    """
    try:
        code_files = [
            {
                "id": f.id,
                "filename": f.filename,
                "language": f.language,
                "description": f.description,
                "code": f.code
            }
            for f in request.files
        ]
        
        created_issues = await jira_orchestrator.push_code_to_jira(
            request.execution_id,
            code_files,
            epic_key=request.epic_key
        )
        
        return PushCodeResponse(
            success=True,
            created_issues=created_issues,
            message=f"Successfully pushed code to Jira"
        )
    except Exception as e:
        logger.error(f"Failed to push code: {e}")
        raise HTTPException(status_code=400, detail=str(e))


@router.post("/preview-code", response_class=HTMLResponse)
async def preview_code(request: PushCodeRequest):
    """
    Generate a live preview of the code files.
    For HTML/web projects, renders the HTML with inline CSS/JS.
    For backend projects, shows a formatted code view.
    """
    try:
        html_file = None
        css_content = ""
        js_content = ""
        other_files = []
        
        for f in request.files:
            lang = (f.language or "").lower()
            fname = (f.filename or "").lower()
            
            if fname.endswith(".html") or lang == "html":
                html_file = f
            elif fname.endswith(".css") or lang == "css":
                css_content += f.code + "\n"
            elif fname.endswith(".js") or lang in ("javascript", "js"):
                js_content += f.code + "\n"
            else:
                other_files.append(f)
        
        if html_file:
            # Web project: render the HTML directly
            html_content = html_file.code
            
            # Inject external CSS and JS if they exist and aren't already in the HTML
            if css_content.strip() and css_content.strip() != "/* Additional styles can be added here */":
                html_content = html_content.replace("</head>", f"<style>\n{css_content}</style>\n</head>")
            if js_content.strip() and js_content.strip() != "// Additional scripts can be added here":
                html_content = html_content.replace("</body>", f"<script>\n{js_content}</script>\n</body>")
            
            return HTMLResponse(content=html_content, status_code=200)
        else:
            # Backend project: render a code viewer page
            file_cards = ""
            for f in request.files:
                escaped_code = (f.code or "").replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
                file_cards += f"""
                <div class="file-card">
                    <div class="file-header">
                        <span class="file-icon">📄</span>
                        <span class="file-name">{f.filename}</span>
                        <span class="file-lang">{f.language}</span>
                    </div>
                    <div class="file-desc">{f.description}</div>
                    <pre class="code-block"><code>{escaped_code}</code></pre>
                </div>
                """
            
            return HTMLResponse(content=f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Code Preview</title>
    <link href="https://fonts.googleapis.com/css2?family=JetBrains+Mono:wght@400;500&family=Inter:wght@400;500;600&display=swap" rel="stylesheet">
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{ font-family: 'Inter', sans-serif; background: #0d1117; color: #c9d1d9; padding: 2rem; }}
        h1 {{ font-size: 1.5rem; margin-bottom: 1.5rem; color: #7B61FF; }}
        .file-card {{ background: #161b22; border: 1px solid #30363d; border-radius: 12px; margin-bottom: 1.5rem; overflow: hidden; }}
        .file-header {{ display: flex; align-items: center; gap: 0.5rem; padding: 0.75rem 1rem; background: #21262d; border-bottom: 1px solid #30363d; }}
        .file-icon {{ font-size: 1rem; }}
        .file-name {{ font-weight: 600; color: #58a6ff; }}
        .file-lang {{ margin-left: auto; font-size: 0.75rem; color: #8b949e; background: #30363d; padding: 2px 8px; border-radius: 99px; }}
        .file-desc {{ padding: 0.5rem 1rem; font-size: 0.85rem; color: #8b949e; }}
        .code-block {{ padding: 1rem; overflow-x: auto; font-family: 'JetBrains Mono', monospace; font-size: 0.85rem; line-height: 1.6; white-space: pre-wrap; word-break: break-word; overflow-wrap: break-word; }}
    </style>
</head>
<body>
    <h1>📦 Generated Code Files</h1>
    {file_cards}
</body>
</html>""", status_code=200)
    except Exception as e:
        logger.error(f"Failed to preview code: {e}")
        raise HTTPException(status_code=400, detail=str(e))


# ==================== Jira Direct Access Endpoints ====================

@router.get("/issue/{issue_key}", response_model=JiraIssueResponse)
async def get_jira_issue(issue_key: str):
    """
    Get details of a specific Jira issue.
    """
    jira_service = JiraWorkflowService()
    result = await jira_service.get_issue(issue_key)
    
    if not result.get("success"):
        error_msg = result.get("error", "Unknown error")
        logger.error(f"Failed to fetch Jira issue {issue_key}: {error_msg}")
        # Distinguish between "not configured", "auth failure", and "not found"
        if "not configured" in error_msg:
            raise HTTPException(status_code=503, detail=error_msg)
        elif "HTTP 401" in error_msg or "HTTP 403" in error_msg:
            raise HTTPException(status_code=502, detail=f"Jira authentication failed: {error_msg}")
        elif "HTTP 404" in error_msg:
            raise HTTPException(status_code=404, detail=f"Issue {issue_key} not found in Jira")
        else:
            raise HTTPException(status_code=502, detail=f"Jira API error: {error_msg}")
    
    data = result.get("data", {})

    # Handle description: may be ADF object (Jira REST v3) or plain string
    desc = data.get("description")
    if isinstance(desc, dict):
        # Extract plain text from ADF using the recursive helper
        desc = JiraSDLCOrchestrator._normalize_description(desc) or None
    elif desc is not None:
        desc = str(desc)

    # Handle status: may be dict or string
    status_raw = data.get("status", {})
    status_name = status_raw.get("name", "Unknown") if isinstance(status_raw, dict) else str(status_raw)

    # Handle issue type
    itype_raw = data.get("issuetype", {})
    itype_name = itype_raw.get("name", "Unknown") if isinstance(itype_raw, dict) else str(itype_raw)

    return JiraIssueResponse(
        key=data.get("key", issue_key),
        summary=data.get("summary", ""),
        description=desc,
        status=status_name,
        issue_type=itype_name,
    )


@router.get("/project/board")
async def get_project_board():
    """
    Get the project board view with all issues organized by status.
    """
    jira_service = JiraWorkflowService()
    result = await jira_service.get_project_board()
    
    if not result.get("success"):
        raise HTTPException(status_code=500, detail=result.get("error"))
    
    return result.get("board", {})


@router.get("/epic/{epic_key}/status")
async def get_epic_workflow_status(epic_key: str):
    """
    Get the workflow status for an Epic including all linked stories.
    """
    jira_service = JiraWorkflowService()
    result = await jira_service.get_workflow_status(epic_key)
    
    if not result.get("success"):
        raise HTTPException(status_code=404, detail=result.get("error"))
    
    return result


@router.post("/issue/{issue_key}/comment")
async def add_issue_comment(issue_key: str, comment: str):
    """
    Add a comment to a Jira issue.
    """
    jira_service = JiraWorkflowService()
    result = await jira_service.add_comment(issue_key, comment)
    
    if not result.get("success"):
        raise HTTPException(status_code=400, detail=result.get("error"))
    
    return {"success": True, "message": "Comment added"}


@router.post("/issue/{issue_key}/transition")
async def transition_issue(issue_key: str, transition_id: str):
    """
    Transition a Jira issue to a new status.
    """
    jira_service = JiraWorkflowService()
    result = await jira_service.transition_issue(issue_key, transition_id)
    
    if not result.get("success"):
        raise HTTPException(status_code=400, detail=result.get("error"))
    
    return {"success": True, "message": "Issue transitioned"}


@router.get("/search")
async def search_jira_issues(jql: str, limit: int = 50):
    """
    Search for Jira issues using JQL.
    Returns a normalized list of issues.
    """
    jira_service = JiraWorkflowService()
    result = await jira_service.search_issues(jql, limit)
    
    if not result.get("success"):
        raise HTTPException(status_code=400, detail=result.get("error"))
    
    raw_data = result.get("data", [])
    
    # Normalize: Jira REST API returns {"issues": [...], "total": N}
    # Extract the issues array and flatten fields for easier frontend use
    if isinstance(raw_data, dict):
        issues_list = raw_data.get("issues", [])
    elif isinstance(raw_data, list):
        issues_list = raw_data
    else:
        issues_list = []
    
    normalized = []
    for issue in issues_list:
        fields = issue.get("fields", {})
        status_obj = fields.get("status", {})
        issuetype_obj = fields.get("issuetype", {})
        normalized.append({
            "key": issue.get("key", ""),
            "summary": fields.get("summary", issue.get("summary", "")),
            "description": fields.get("description", issue.get("description", "")),
            "status": status_obj.get("name", "") if isinstance(status_obj, dict) else str(status_obj),
            "issue_type": issuetype_obj.get("name", "") if isinstance(issuetype_obj, dict) else str(issuetype_obj),
        })
    
    return normalized


@router.get("/epic/{epic_key}/stories")
async def get_epic_stories(epic_key: str):
    """
    Get all Story-type children of an Epic (or Task/Issue).
    Tries multiple JQL patterns to support both classic and next-gen Jira projects.
    Also handles the case where the key is not an actual Epic by searching for
    stories created by DevPilot with a label or text reference.
    """
    jira_service = JiraWorkflowService()
    project_key = epic_key.split("-")[0] if "-" in epic_key else ""
    
    def _normalize_issues(issues_list: list) -> list:
        normalized = []
        for issue in issues_list:
            fields = issue.get("fields", {})
            status_obj = fields.get("status", {})
            normalized.append({
                "key": issue.get("key", ""),
                "summary": fields.get("summary", issue.get("summary", "")),
                "status": status_obj.get("name", "") if isinstance(status_obj, dict) else str(status_obj),
            })
        return normalized
    
    # Try multiple JQL patterns for compatibility
    jql_patterns = [
        # Classic Jira: Epic Link field
        f'project = {project_key} AND issuetype = Story AND "Epic Link" = {epic_key} ORDER BY created ASC',
        # Next-gen Jira: parent field
        f'project = {project_key} AND issuetype = Story AND parent = {epic_key} ORDER BY created ASC',
        # Sub-tasks and stories under parent
        f'project = {project_key} AND issuetype in (Story, Sub-task, Task) AND parent = {epic_key} ORDER BY created ASC',
        # DevPilot-generated stories with label, in the same project
        f'project = {project_key} AND issuetype = Story AND labels = devpilot ORDER BY created DESC',
    ]
    
    for jql in jql_patterns:
        try:
            result = await jira_service.search_issues(jql, 50)
            if not result.get("success"):
                continue
            raw_data = result.get("data", [])
            issues_list = raw_data.get("issues", []) if isinstance(raw_data, dict) else (raw_data if isinstance(raw_data, list) else [])
            
            if len(issues_list) > 0:
                return _normalize_issues(issues_list)
        except Exception as e:
            logger.warning(f"JQL pattern failed: {jql} - {e}")
            continue
    
    return []


# ==================== Phase-specific Endpoints ====================

@router.get("/phases")
async def get_available_phases():
    """
    Get list of all SDLC phases.
    """
    return {
        "phases": [
            {"id": phase.value, "name": phase.name, "description": _get_phase_description(phase)}
            for phase in SDLCPhase
        ]
    }


def _get_phase_description(phase: SDLCPhase) -> str:
    """Get description for a phase"""
    descriptions = {
        SDLCPhase.REQUIREMENTS: "Analyze and document project requirements",
        SDLCPhase.USER_STORIES: "Generate user stories from requirements",
        SDLCPhase.DESIGN: "Create technical design and architecture",
        SDLCPhase.DEVELOPMENT: "Generate code implementation",
        SDLCPhase.TESTING: "Create and run test cases",
        SDLCPhase.SECURITY_REVIEW: "Security analysis and vulnerability scan",
        SDLCPhase.DEPLOYMENT: "Generate deployment plan and scripts",
        SDLCPhase.COMPLETED: "Workflow completed"
    }
    return descriptions.get(phase, "")


# ==================== Validation Endpoints ====================

class ValidateItemsRequest(BaseModel):
    """Request to validate items before pushing to Jira"""
    execution_id: str = Field(..., description="Workflow execution ID")
    phase: str = Field(..., description="SDLC phase (user_stories, design, development)")
    items: List[Dict[str, Any]] = Field(..., description="Items to validate")


class ValidationResponse(BaseModel):
    """Validation result response"""
    success: bool
    should_proceed: bool
    valid_items: List[Dict[str, Any]]
    duplicates_found: List[Dict[str, Any]]
    invalid_items: List[Dict[str, Any]]
    validation_results: List[Dict[str, Any]]
    error_message: Optional[str]


@router.post("/validate", response_model=ValidationResponse)
async def validate_items(request: ValidateItemsRequest):
    """
    Validate items before pushing to Jira.
    Checks for duplicates, format issues, and workflow constraints.
    
    This endpoint uses the ValidatorAgent with LangGraph to:
    1. Validate requirements are complete
    2. Check for duplicate stories/designs/code
    3. Validate item format and required fields
    4. Ensure correct workflow sequencing
    """
    try:
        execution = jira_orchestrator.get_execution(request.execution_id)
        if not execution:
            raise HTTPException(status_code=404, detail="Execution not found")
        
        # Use the orchestrator's validator
        result = await jira_orchestrator.validator.validate(
            epic_key=execution.epic_key,
            execution_id=request.execution_id,
            phase=request.phase,
            items_to_validate=request.items,
            existing_items=[],
            requirements=execution.context.get("requirements", "")
        )
        
        return ValidationResponse(
            success=result.get("success", False),
            should_proceed=result.get("should_proceed", False),
            valid_items=result.get("valid_items", []),
            duplicates_found=result.get("duplicates_found", []),
            invalid_items=result.get("invalid_items", []),
            validation_results=result.get("validation_results", []),
            error_message=result.get("error_message")
        )
    except Exception as e:
        logger.error(f"Validation failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/debug/issue-types")
async def debug_issue_types():
    """Debug endpoint: list all issue types available in the project."""
    jira_service = JiraWorkflowService()
    # Fetch project issue types via createmeta or issuetype endpoint
    result = await jira_service._http_get(f"/issue/createmeta?projectKeys={jira_service.project_key}&expand=projects.issuetypes")
    if result.get("success"):
        projects = result["data"].get("projects", [])
        if projects:
            types = [{"name": t.get("name"), "id": t.get("id"), "subtask": t.get("subtask", False)} for t in projects[0].get("issuetypes", [])]
            return {"project_key": jira_service.project_key, "issue_types": types}
    # Fallback: try the simpler endpoint
    result2 = await jira_service._http_get("/issuetype")
    if result2.get("success"):
        types = [{"name": t.get("name"), "id": t.get("id"), "subtask": t.get("subtask", False)} for t in result2["data"]]
        return {"project_key": jira_service.project_key, "issue_types": types}
    return {"error": result.get("error", ""), "error2": result2.get("error", "")}


@router.post("/debug/create-test-story")
async def debug_create_test_story():
    """Debug: try to create a minimal Story under WD-4 and return the raw result."""
    jira_service = JiraWorkflowService()
    # Test 1: Story with parent
    result1 = await jira_service.create_issue(
        summary="[DEBUG] Test Story with parent",
        description="Debug test story",
        issue_type=IssueType.STORY,
        parent_key="WD-4",
        labels=["devpilot-debug"]
    )
    # Test 2: Story without parent
    result2 = await jira_service.create_issue(
        summary="[DEBUG] Test Story without parent",
        description="Debug test story no parent",
        issue_type=IssueType.STORY,
        labels=["devpilot-debug"]
    )
    return {
        "with_parent": result1,
        "without_parent": result2
    }


@router.get("/validation-status/{execution_id}")
async def get_validation_status(execution_id: str):
    """
    Get the validation status for a workflow execution.
    Returns all validation results from previous operations.
    """
    try:
        execution = jira_orchestrator.get_execution(execution_id)
        if not execution:
            raise HTTPException(status_code=404, detail="Execution not found")
        
        validation_results = execution.context.get("validation_results", {})
        
        return {
            "execution_id": execution_id,
            "epic_key": execution.epic_key,
            "current_phase": execution.current_phase.value,
            "validation_results": validation_results,
            "summary": {
                phase: {
                    "total": len(results),
                    "valid": len([r for r in results if r.get("status") == "valid"]),
                    "duplicates": len([r for r in results if r.get("status") == "duplicate"]),
                    "invalid": len([r for r in results if r.get("status") == "invalid"])
                }
                for phase, results in validation_results.items()
            }
        }
    except Exception as e:
        logger.error(f"Failed to get validation status: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/check-duplicates/{phase}")
async def check_duplicates(
    phase: str,
    execution_id: str,
    items: List[Dict[str, Any]]
):
    """
    Quick duplicate check for items.
    Returns unique items and duplicates without full validation.
    """
    try:
        execution = jira_orchestrator.get_execution(execution_id)
        if not execution:
            raise HTTPException(status_code=404, detail="Execution not found")
        
        if phase == "user_stories":
            existing_keys = execution.context.get("story_keys", [])
            result = await jira_orchestrator.validator.check_story_duplicates(
                epic_key=execution.epic_key,
                stories=items,
                existing_story_keys=existing_keys
            )
        elif phase == "design":
            existing_keys = execution.context.get("design_keys", [])
            result = await jira_orchestrator.validator.check_design_duplicates(
                epic_key=execution.epic_key,
                designs=items,
                existing_design_keys=existing_keys
            )
        else:
            # Generic validation
            result = await jira_orchestrator.validator.validate(
                epic_key=execution.epic_key,
                execution_id=execution_id,
                phase=phase,
                items_to_validate=items
            )
            result = {
                "unique_items": result.get("valid_items", []),
                "duplicate_items": [d["new_item"] for d in result.get("duplicates_found", [])],
                "total_checked": len(items)
            }
        
        return result
    except Exception as e:
        logger.error(f"Duplicate check failed: {e}")
        raise HTTPException(status_code=500, detail=str(e))
