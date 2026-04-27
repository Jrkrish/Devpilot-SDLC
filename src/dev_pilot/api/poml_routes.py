"""
POML API Routes
Exposes the POML orchestration system via REST API.

These endpoints allow:
- Viewing prompt templates
- Listing agents and phases
- Executing workflows via POML with VALIDATION
- Rendering prompts with context
- Viewing execution history with PERSISTENCE
- Generating Jira comments with VERSION TRACKING
- PUBLISHING comments to Jira (POST)
- PREVIEW of full SDLC outputs
"""

from fastapi import APIRouter, HTTPException, Request
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
from loguru import logger

from src.dev_pilot.orchestration.poml import (
    POMLOrchestrator,
    PromptRegistry,
    prompt_registry,
    execution_store,
    validate_phase_output
)
from src.dev_pilot.orchestration.poml.schema import PhaseType, AgentRole
from src.dev_pilot.orchestration.poml.sdlc_schema import SDLC_SCHEMA
from src.dev_pilot.integrations.jira_client import jira_client

router = APIRouter(prefix="/poml", tags=["poml-orchestration"])


# ==================== Request/Response Models ====================

class RenderPromptRequest(BaseModel):
    """Request to render a prompt template."""
    prompt_id: str
    variables: Dict[str, Any] = {}


class RenderPromptResponse(BaseModel):
    """Rendered prompt response."""
    prompt_id: str
    rendered: str
    variables_used: Dict[str, Any]


class ExecutePhaseRequest(BaseModel):
    """Request to execute a single phase."""
    epic_key: str
    execution_id: str
    phase: str
    context_variables: Dict[str, Any] = {}


class ExecuteWorkflowRequest(BaseModel):
    """Request to execute full workflow."""
    epic_key: str
    execution_id: str
    epic_title: str = ""
    epic_description: str = ""
    initial_context: Dict[str, Any] = {}


class PublishToJiraRequest(BaseModel):
    """Request to publish phase execution to Jira."""
    issue_key: str  # e.g., PROJ-123


class PublishWorkflowToJiraRequest(BaseModel):
    """Request to publish full workflow to Jira."""
    epic_key: str  # The epic issue key


class CreateUserStoriesBatchRequest(BaseModel):
    """Request to create multiple user stories in parallel (FAST)."""
    epic_key: Optional[str] = None
    user_stories: List[Dict[str, Any]]  # List of {title, description, acceptance_criteria, priority}
    max_parallel: int = 5


# ==================== Prompt Endpoints ====================

@router.get("/prompts")
async def list_prompts():
    """
    List all available prompt templates.
    
    Returns:
        List of prompt IDs with their descriptions
    """
    prompts = prompt_registry.all()
    return {
        "count": len(prompts),
        "prompts": [
            {
                "id": p.id,
                "name": p.name,
                "description": p.description,
                "variables": [v.name for v in p.variables],
                "output_format": p.output_format.value
            }
            for p in prompts.values()
        ]
    }


@router.get("/prompts/{prompt_id}")
async def get_prompt(prompt_id: str):
    """
    Get a specific prompt template.
    
    Args:
        prompt_id: ID of the prompt
    
    Returns:
        Full prompt template details
    """
    prompt = prompt_registry.get(prompt_id)
    if not prompt:
        raise HTTPException(status_code=404, detail=f"Prompt not found: {prompt_id}")
    
    return {
        "id": prompt.id,
        "name": prompt.name,
        "description": prompt.description,
        "template": prompt.template,
        "variables": [
            {
                "name": v.name,
                "description": v.description,
                "required": v.required,
                "default": v.default
            }
            for v in prompt.variables
        ],
        "output_format": prompt.output_format.value
    }


@router.post("/prompts/render", response_model=RenderPromptResponse)
async def render_prompt(request: RenderPromptRequest):
    """
    Render a prompt template with variables.
    
    This is useful for previewing prompts before execution.
    """
    prompt = prompt_registry.get(request.prompt_id)
    if not prompt:
        raise HTTPException(status_code=404, detail=f"Prompt not found: {request.prompt_id}")
    
    try:
        rendered = prompt.render(**request.variables)
        return RenderPromptResponse(
            prompt_id=request.prompt_id,
            rendered=rendered,
            variables_used=request.variables
        )
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# ==================== Agent Endpoints ====================

@router.get("/agents")
async def list_agents():
    """
    List all agent definitions from the SDLC schema.
    """
    return {
        "count": len(SDLC_SCHEMA.agents),
        "agents": [
            {
                "id": agent.id,
                "role": agent.role.value,
                "name": agent.name,
                "description": agent.description,
                "capabilities": [c.name for c in agent.capabilities],
                "can_delegate_to": [r.value for r in agent.can_delegate_to],
                "requires_approval": agent.requires_approval,
                "temperature": agent.temperature
            }
            for agent in SDLC_SCHEMA.agents.values()
        ]
    }


@router.get("/agents/{agent_id}")
async def get_agent(agent_id: str):
    """
    Get detailed agent definition.
    """
    agent = SDLC_SCHEMA.agents.get(agent_id)
    if not agent:
        raise HTTPException(status_code=404, detail=f"Agent not found: {agent_id}")
    
    return {
        "id": agent.id,
        "role": agent.role.value,
        "name": agent.name,
        "description": agent.description,
        "system_prompt": agent.system_prompt[:500] + "..." if len(agent.system_prompt) > 500 else agent.system_prompt,
        "capabilities": [
            {
                "name": c.name,
                "description": c.description,
                "prompt_id": c.prompt_id
            }
            for c in agent.capabilities
        ],
        "can_delegate_to": [r.value for r in agent.can_delegate_to],
        "requires_approval": agent.requires_approval,
        "temperature": agent.temperature
    }


@router.get("/agents/{agent_id}/system-prompt")
async def get_agent_system_prompt(agent_id: str):
    """
    Get the full system prompt for an agent.
    """
    agent = SDLC_SCHEMA.agents.get(agent_id)
    if not agent:
        raise HTTPException(status_code=404, detail=f"Agent not found: {agent_id}")
    
    return {
        "agent_id": agent_id,
        "agent_name": agent.name,
        "system_prompt": agent.system_prompt
    }


# ==================== Phase Endpoints ====================

@router.get("/phases")
async def list_phases():
    """
    List all SDLC phase definitions.
    """
    return {
        "count": len(SDLC_SCHEMA.phases),
        "order": [p.value for p in SDLC_SCHEMA.phase_order],
        "phases": [
            {
                "id": phase.id,
                "type": phase.phase_type.value,
                "name": phase.name,
                "description": phase.description,
                "primary_agent": phase.primary_agent.value,
                "supporting_agents": [a.value for a in phase.supporting_agents],
                "required_inputs": phase.required_inputs,
                "outputs": phase.outputs,
                "jira_issue_type": phase.jira_issue_type
            }
            for phase in SDLC_SCHEMA.phases.values()
        ]
    }


@router.get("/phases/{phase_id}")
async def get_phase(phase_id: str):
    """
    Get detailed phase definition.
    """
    phase = SDLC_SCHEMA.phases.get(phase_id)
    if not phase:
        raise HTTPException(status_code=404, detail=f"Phase not found: {phase_id}")
    
    return {
        "id": phase.id,
        "type": phase.phase_type.value,
        "name": phase.name,
        "description": phase.description,
        "primary_agent": phase.primary_agent.value,
        "supporting_agents": [a.value for a in phase.supporting_agents],
        "entry_prompt_id": phase.entry_prompt_id,
        "validation_prompt_id": phase.validation_prompt_id,
        "required_inputs": phase.required_inputs,
        "outputs": phase.outputs,
        "jira_issue_type": phase.jira_issue_type,
        "transitions": [
            {
                "from": t.from_phase.value,
                "to": t.to_phase.value,
                "condition": t.condition,
                "auto_transition": t.auto_transition
            }
            for t in phase.transitions
        ]
    }


# ==================== Schema Endpoints ====================

@router.get("/schema")
async def get_schema():
    """
    Get the complete POML schema overview.
    """
    return {
        "version": SDLC_SCHEMA.version,
        "name": SDLC_SCHEMA.name,
        "description": SDLC_SCHEMA.description,
        "stats": {
            "prompt_count": len(SDLC_SCHEMA.prompts),
            "agent_count": len(SDLC_SCHEMA.agents),
            "phase_count": len(SDLC_SCHEMA.phases)
        },
        "phase_order": [p.value for p in SDLC_SCHEMA.phase_order],
        "settings": SDLC_SCHEMA.settings
    }


@router.get("/schema/export")
async def export_schema():
    """
    Export the complete POML schema as JSON.
    
    This can be used to save/share the orchestration configuration.
    """
    return {
        "version": SDLC_SCHEMA.version,
        "name": SDLC_SCHEMA.name,
        "description": SDLC_SCHEMA.description,
        "prompts": {
            pid: {
                "id": p.id,
                "name": p.name,
                "description": p.description,
                "template": p.template,
                "variables": [v.dict() for v in p.variables],
                "output_format": p.output_format.value
            }
            for pid, p in SDLC_SCHEMA.prompts.items()
        },
        "agents": {
            aid: {
                "id": a.id,
                "role": a.role.value,
                "name": a.name,
                "description": a.description,
                "system_prompt": a.system_prompt,
                "capabilities": [c.dict() for c in a.capabilities],
                "can_delegate_to": [r.value for r in a.can_delegate_to],
                "requires_approval": a.requires_approval,
                "temperature": a.temperature
            }
            for aid, a in SDLC_SCHEMA.agents.items()
        },
        "phases": {
            pid: {
                "id": p.id,
                "type": p.phase_type.value,
                "name": p.name,
                "description": p.description,
                "primary_agent": p.primary_agent.value,
                "supporting_agents": [a.value for a in p.supporting_agents],
                "entry_prompt_id": p.entry_prompt_id,
                "validation_prompt_id": p.validation_prompt_id,
                "required_inputs": p.required_inputs,
                "outputs": p.outputs,
                "jira_issue_type": p.jira_issue_type,
                "transitions": [t.dict() for t in p.transitions]
            }
            for pid, p in SDLC_SCHEMA.phases.items()
        },
        "phase_order": [p.value for p in SDLC_SCHEMA.phase_order],
        "settings": SDLC_SCHEMA.settings
    }


# ==================== Execution Endpoints ====================

@router.post("/execute/phase")
async def execute_phase(request: ExecutePhaseRequest):
    """
    Execute a single SDLC phase using POML orchestration.
    
    This is useful for step-by-step execution with human approval.
    """
    from src.dev_pilot.orchestration.poml.orchestrator import (
        POMLOrchestrator,
        ExecutionContext
    )
    
    try:
        phase_type = PhaseType(request.phase)
    except ValueError:
        raise HTTPException(
            status_code=400, 
            detail=f"Invalid phase: {request.phase}. Valid phases: {[p.value for p in PhaseType]}"
        )
    
    # Create orchestrator and context
    orchestrator = POMLOrchestrator(schema=SDLC_SCHEMA)
    context = ExecutionContext(
        epic_key=request.epic_key,
        execution_id=request.execution_id,
        current_phase=phase_type,
        variables=request.context_variables
    )
    
    # Execute the phase
    result = await orchestrator.execute_phase(phase_type, context)
    
    return result


@router.post("/execute/workflow")
async def execute_workflow(request: ExecuteWorkflowRequest):
    """
    Execute the complete SDLC workflow using POML orchestration.
    
    This runs all phases in sequence, pausing for approvals as configured.
    """
    from src.dev_pilot.orchestration.poml.orchestrator import POMLOrchestrator
    
    # Create orchestrator
    orchestrator = POMLOrchestrator(schema=SDLC_SCHEMA)
    
    # Build initial context
    initial_context = {
        "epic_title": request.epic_title,
        "epic_description": request.epic_description,
        **request.initial_context
    }
    
    # Execute workflow
    result = await orchestrator.execute_workflow(
        epic_key=request.epic_key,
        execution_id=request.execution_id,
        initial_context=initial_context
    )
    
    return result


# ==================== Utility Endpoints ====================

@router.get("/health")
async def poml_health():
    """Check POML system health."""
    return {
        "status": "healthy",
        "schema_loaded": SDLC_SCHEMA is not None,
        "schema_name": SDLC_SCHEMA.name if SDLC_SCHEMA else None,
        "prompt_count": len(prompt_registry.all()),
        "agent_count": len(SDLC_SCHEMA.agents) if SDLC_SCHEMA else 0,
        "phase_count": len(SDLC_SCHEMA.phases) if SDLC_SCHEMA else 0,
        "execution_records": len(execution_store._execution_records),
        "prompt_versions": len(execution_store._prompt_versions)
    }


# ==================== Execution History Endpoints ====================

@router.get("/executions")
async def list_executions():
    """
    List all execution records.
    
    Returns summary of all workflow executions with validation status.
    """
    records = list(execution_store._execution_records.values())
    
    # Group by execution_id
    executions = {}
    for record in records:
        if record.execution_id not in executions:
            executions[record.execution_id] = {
                "execution_id": record.execution_id,
                "phases": [],
                "total_records": 0,
                "validation_passed": 0,
                "validation_failed": 0
            }
        
        executions[record.execution_id]["phases"].append(record.phase_type)
        executions[record.execution_id]["total_records"] += 1
        
        if record.validation_passed:
            executions[record.execution_id]["validation_passed"] += 1
        else:
            executions[record.execution_id]["validation_failed"] += 1
    
    return {
        "count": len(executions),
        "executions": list(executions.values())
    }


@router.get("/executions/{execution_id}")
async def get_execution(execution_id: str):
    """
    Get detailed execution records for a specific workflow execution.
    """
    records = [
        r for r in execution_store._execution_records.values()
        if r.execution_id == execution_id
    ]
    
    if not records:
        raise HTTPException(status_code=404, detail=f"Execution not found: {execution_id}")
    
    return {
        "execution_id": execution_id,
        "records": [
            {
                "id": r.id,
                "phase_type": r.phase_type,
                "agent_role": r.agent_role,
                "prompt_version": r.prompt_version.version_tag if r.prompt_version else None,
                "validation_passed": r.validation_passed,
                "validation_errors": r.validation_errors,
                "execution_time_ms": r.execution_time_ms,
                "created_at": r.created_at.isoformat()
            }
            for r in sorted(records, key=lambda x: x.created_at)
        ]
    }


@router.get("/executions/{execution_id}/phases/{phase_type}")
async def get_phase_execution(execution_id: str, phase_type: str):
    """
    Get detailed phase execution with Jira comment.
    """
    summary = execution_store.create_phase_summary(execution_id, phase_type)
    
    if not summary:
        raise HTTPException(
            status_code=404, 
            detail=f"Phase execution not found: {execution_id}/{phase_type}"
        )
    
    return {
        "execution_id": summary.execution_id,
        "phase_type": summary.phase_type,
        "prompt_versions": [pv.version_tag for pv in summary.prompt_versions],
        "validation_passed": summary.validation_passed,
        "validation_errors": summary.validation_errors,
        "total_execution_time_ms": summary.total_execution_time_ms,
        "jira_comment": summary.to_jira_comment()
    }


# ==================== Prompt Version Endpoints ====================

@router.get("/prompt-versions")
async def list_prompt_versions():
    """
    List all registered prompt versions.
    
    Useful for tracking which prompt versions were used in executions.
    """
    versions = list(execution_store._prompt_versions.values())
    
    return {
        "count": len(versions),
        "versions": [
            {
                "prompt_id": v.prompt_id,
                "version": v.version,
                "content_hash": v.content_hash,
                "version_tag": v.version_tag,
                "created_at": v.created_at.isoformat()
            }
            for v in sorted(versions, key=lambda x: x.created_at, reverse=True)
        ]
    }


@router.get("/prompt-versions/{prompt_id}")
async def get_prompt_versions(prompt_id: str):
    """
    Get all versions of a specific prompt.
    """
    versions = [
        v for v in execution_store._prompt_versions.values()
        if v.prompt_id == prompt_id
    ]
    
    if not versions:
        raise HTTPException(status_code=404, detail=f"No versions found for: {prompt_id}")
    
    return {
        "prompt_id": prompt_id,
        "total_versions": len(versions),
        "versions": [
            {
                "version": v.version,
                "content_hash": v.content_hash,
                "version_tag": v.version_tag,
                "created_at": v.created_at.isoformat(),
                "content_preview": v.content[:200] + "..." if len(v.content) > 200 else v.content
            }
            for v in sorted(versions, key=lambda x: x.version)
        ]
    }


# ==================== Jira Integration Endpoints ====================

@router.get("/jira-comments/{execution_id}")
async def generate_jira_comments(execution_id: str):
    """
    Generate all Jira comments for a workflow execution.
    
    Returns formatted comments ready to post to Jira issues.
    """
    records = [
        r for r in execution_store._execution_records.values()
        if r.execution_id == execution_id
    ]
    
    if not records:
        raise HTTPException(status_code=404, detail=f"Execution not found: {execution_id}")
    
    # Group by phase
    phase_records: Dict[str, list] = {}
    for r in records:
        if r.phase_type not in phase_records:
            phase_records[r.phase_type] = []
        phase_records[r.phase_type].append(r)
    
    comments = []
    for phase_type, phase_record_list in phase_records.items():
        summary = execution_store.create_phase_summary(execution_id, phase_type)
        if summary:
            comments.append({
                "phase": phase_type,
                "jira_comment": summary.to_jira_comment(),
                "validation_passed": summary.validation_passed
            })
    
    return {
        "execution_id": execution_id,
        "total_phases": len(comments),
        "comments": comments
    }


# ==================== Fast Batch Creation Endpoints ====================

@router.post("/jira/create-user-stories-batch")
async def create_user_stories_batch_endpoint(request: CreateUserStoriesBatchRequest):
    """
    Create multiple user stories in Jira IN PARALLEL (5-10x faster).
    
    This endpoint uses asyncio.gather to create multiple stories simultaneously,
    dramatically reducing the time to push user stories to Jira.
    
    Example:
        POST /poml/jira/create-user-stories-batch
        {
            "epic_key": "PROJ-123",
            "user_stories": [
                {
                    "title": "User Login",
                    "description": "As a user I want to login",
                    "acceptance_criteria": ["Valid credentials work", "Invalid show error"],
                    "priority": "High"
                }
            ],
            "max_parallel": 5
        }
    
    Returns: {total, succeeded, failed, issues[], duration_ms}
    """
    logger.info(f"[PERF] Batch creating {len(request.user_stories)} user stories (max_parallel={request.max_parallel})")
    
    result = await jira_client.create_user_stories_batch(
        user_stories=request.user_stories,
        epic_key=request.epic_key,
        max_parallel=request.max_parallel
    )
    
    return result


# ==================== Validation Endpoints ====================

class ValidateOutputRequest(BaseModel):
    """Request to validate LLM output against phase schema."""
    phase_type: str
    output: str


@router.post("/validate-output")
async def validate_output(request: ValidateOutputRequest):
    """
    Validate LLM output against a phase's output schema.
    
    This is useful for testing output validation before full execution.
    """
    try:
        phase_type = PhaseType(request.phase_type)
    except ValueError:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid phase type: {request.phase_type}"
        )
    
    try:
        validated = validate_phase_output(request.phase_type, request.output)
        return {
            "valid": True,
            "phase_type": request.phase_type,
            "parsed_output": validated.model_dump() if validated else None
        }
    except Exception as e:
        return {
            "valid": False,
            "phase_type": request.phase_type,
            "error": str(e)
        }


# ==================== Jira Publishing Endpoints ====================

@router.post("/executions/{execution_id}/publish-to-jira")
async def publish_execution_to_jira(execution_id: str, request: PublishToJiraRequest):
    """
    Publish all phase execution summaries to a Jira issue as comments.
    
    POST /rest/api/3/issue/{issueIdOrKey}/comment
    
    This is the REAL integration - you will SEE output in Jira!
    """
    records = [
        r for r in execution_store._execution_records.values()
        if r.execution_id == execution_id
    ]
    
    if not records:
        raise HTTPException(status_code=404, detail=f"Execution not found: {execution_id}")
    
    # Group by phase
    phase_types = list(set(r.phase_type for r in records))
    
    results = {
        "execution_id": execution_id,
        "issue_key": request.issue_key,
        "published_comments": [],
        "failed_comments": [],
        "total_phases": len(phase_types)
    }
    
    for phase_type in sorted(phase_types):
        summary = execution_store.create_phase_summary(execution_id, phase_type)
        if summary:
            # Publish to Jira
            result = await jira_client.publish_phase_comment(
                issue_key=request.issue_key,
                execution_id=execution_id,
                phase_type=phase_type,
                phase_summary=summary
            )
            
            if result.get("success"):
                results["published_comments"].append({
                    "phase": phase_type,
                    "comment_id": result.get("comment_id"),
                    "comment_url": result.get("comment_url")
                })
            else:
                results["failed_comments"].append({
                    "phase": phase_type,
                    "error": result.get("message")
                })
    
    results["success"] = len(results["failed_comments"]) == 0
    return results


@router.post("/executions/{execution_id}/phases/{phase_type}/publish-to-jira")
async def publish_phase_to_jira(execution_id: str, phase_type: str, request: PublishToJiraRequest):
    """
    Publish a single phase execution to Jira as a comment.
    
    Use this for step-by-step publishing as phases complete.
    """
    summary = execution_store.create_phase_summary(execution_id, phase_type)
    
    if not summary:
        raise HTTPException(
            status_code=404,
            detail=f"Phase execution not found: {execution_id}/{phase_type}"
        )
    
    # Publish to Jira
    result = await jira_client.publish_phase_comment(
        issue_key=request.issue_key,
        execution_id=execution_id,
        phase_type=phase_type,
        phase_summary=summary
    )
    
    return {
        "execution_id": execution_id,
        "phase_type": phase_type,
        "issue_key": request.issue_key,
        "success": result.get("success"),
        "comment_id": result.get("comment_id"),
        "comment_url": result.get("comment_url"),
        "error": result.get("message") if not result.get("success") else None
    }


# ==================== Preview Endpoints ====================

@router.get("/executions/{execution_id}/preview")
async def preview_execution(execution_id: str):
    """
    Preview full SDLC execution output in browser.
    
    Returns structured output for each phase:
    {
        "requirements": {...},
        "design": {...},
        "code": {...},
        "qa": {...},
        "security": {...},
        "deployment": {...}
    }
    
    📌 Result: Browser shows full AI-generated SDLC output
    """
    records = [
        r for r in execution_store._execution_records.values()
        if r.execution_id == execution_id
    ]
    
    if not records:
        raise HTTPException(status_code=404, detail=f"Execution not found: {execution_id}")
    
    # Build preview structure
    preview = {
        "execution_id": execution_id,
        "generated_at": records[0].created_at.isoformat() if records else None,
        "phases": {},
        "summary": {
            "total_phases": 0,
            "validated": 0,
            "failed": 0,
            "total_execution_time_ms": 0
        }
    }
    
    # Group by phase and extract outputs
    for phase_type in ["requirements", "design", "development", "code_review", "qa_testing", "security_review", "deployment"]:
        phase_records = [r for r in records if r.phase_type == phase_type]
        
        if phase_records:
            # Get the last (most recent) record for this phase
            latest_record = max(phase_records, key=lambda r: r.created_at)
            
            preview["phases"][phase_type] = {
                "status": "completed" if latest_record.validation_passed else "failed",
                "validation_passed": latest_record.validation_passed,
                "validation_errors": latest_record.validation_errors or [],
                "execution_time_ms": latest_record.execution_time_ms,
                "prompt_version": latest_record.prompt_version.version_tag if latest_record.prompt_version else None,
                "raw_output": latest_record.raw_output,
                "parsed_output": latest_record.parsed_output,
                "agent_role": latest_record.agent_role,
                "created_at": latest_record.created_at.isoformat()
            }
            
            preview["summary"]["total_phases"] += 1
            preview["summary"]["total_execution_time_ms"] += latest_record.execution_time_ms or 0
            
            if latest_record.validation_passed:
                preview["summary"]["validated"] += 1
            else:
                preview["summary"]["failed"] += 1
    
    return preview


@router.get("/executions/{execution_id}/preview/html")
async def preview_execution_html(execution_id: str):
    """
    Get HTML-formatted preview of execution.
    
    Returns a styled HTML page showing all SDLC outputs.
    Useful for quick visual inspection in browser.
    """
    from fastapi.responses import HTMLResponse
    
    records = [
        r for r in execution_store._execution_records.values()
        if r.execution_id == execution_id
    ]
    
    if not records:
        raise HTTPException(status_code=404, detail=f"Execution not found: {execution_id}")
    
    # Build HTML
    html = f"""
<!DOCTYPE html>
<html>
<head>
    <title>POML Execution Preview - {execution_id}</title>
    <style>
        body {{ font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif; margin: 0; padding: 20px; background: #f5f5f5; }}
        .container {{ max-width: 1200px; margin: 0 auto; }}
        h1 {{ color: #1a73e8; }}
        .phase {{ background: white; border-radius: 8px; padding: 20px; margin: 15px 0; box-shadow: 0 2px 4px rgba(0,0,0,0.1); }}
        .phase-header {{ display: flex; justify-content: space-between; align-items: center; border-bottom: 1px solid #e0e0e0; padding-bottom: 10px; margin-bottom: 15px; }}
        .phase-title {{ font-size: 18px; font-weight: 600; color: #333; }}
        .badge {{ padding: 4px 12px; border-radius: 12px; font-size: 12px; font-weight: 500; }}
        .badge-success {{ background: #e6f4ea; color: #137333; }}
        .badge-error {{ background: #fce8e6; color: #c5221f; }}
        .output {{ background: #f8f9fa; border-radius: 4px; padding: 15px; font-family: monospace; font-size: 13px; white-space: pre-wrap; overflow-x: auto; max-height: 400px; overflow-y: auto; }}
        .meta {{ color: #666; font-size: 12px; margin-top: 10px; }}
        .summary {{ background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); color: white; border-radius: 8px; padding: 20px; margin-bottom: 20px; }}
        .summary h2 {{ margin: 0 0 15px 0; }}
        .stats {{ display: flex; gap: 30px; }}
        .stat {{ text-align: center; }}
        .stat-value {{ font-size: 24px; font-weight: bold; }}
        .stat-label {{ font-size: 12px; opacity: 0.8; }}
    </style>
</head>
<body>
    <div class="container">
        <h1>🚀 POML Execution Preview</h1>
        <p><strong>Execution ID:</strong> <code>{execution_id}</code></p>
        
        <div class="summary">
            <h2>Summary</h2>
            <div class="stats">
                <div class="stat">
                    <div class="stat-value">{len(set(r.phase_type for r in records))}</div>
                    <div class="stat-label">Phases</div>
                </div>
                <div class="stat">
                    <div class="stat-value">{sum(1 for r in records if r.validation_passed)}</div>
                    <div class="stat-label">Validated</div>
                </div>
                <div class="stat">
                    <div class="stat-value">{sum(r.execution_time_ms or 0 for r in records)}ms</div>
                    <div class="stat-label">Total Time</div>
                </div>
            </div>
        </div>
"""
    
    # Add each phase
    for phase_type in ["requirements", "design", "development", "code_review", "qa_testing", "security_review", "deployment"]:
        phase_records = [r for r in records if r.phase_type == phase_type]
        
        if phase_records:
            latest = max(phase_records, key=lambda r: r.created_at)
            status_badge = "badge-success" if latest.validation_passed else "badge-error"
            status_text = "✅ Validated" if latest.validation_passed else "❌ Failed"
            
            output_preview = (latest.raw_output or "No output")[:2000]
            if len(latest.raw_output or "") > 2000:
                output_preview += "\n\n... (truncated)"
            
            html += f"""
        <div class="phase">
            <div class="phase-header">
                <span class="phase-title">📋 {phase_type.replace('_', ' ').title()}</span>
                <span class="badge {status_badge}">{status_text}</span>
            </div>
            <div class="output">{output_preview}</div>
            <div class="meta">
                Agent: {latest.agent_role} | 
                Time: {latest.execution_time_ms}ms | 
                Version: {latest.prompt_version.version_tag if latest.prompt_version else 'N/A'}
            </div>
        </div>
"""
    
    html += """
    </div>
</body>
</html>
"""
    
    return HTMLResponse(content=html)


@router.get("/executions/{execution_id}/artifacts")
async def get_execution_artifacts(execution_id: str):
    """
    Get downloadable artifacts from execution.
    
    Returns structured data suitable for:
    - Saving to files
    - Importing to other tools
    - Generating reports
    """
    records = [
        r for r in execution_store._execution_records.values()
        if r.execution_id == execution_id
    ]
    
    if not records:
        raise HTTPException(status_code=404, detail=f"Execution not found: {execution_id}")
    
    artifacts = {
        "execution_id": execution_id,
        "artifacts": []
    }
    
    # Generate artifacts for each phase
    phase_artifact_map = {
        "requirements": {"filename": "user_stories.md", "type": "markdown"},
        "design": {"filename": "design_document.md", "type": "markdown"},
        "development": {"filename": "generated_code.py", "type": "code"},
        "code_review": {"filename": "code_review.md", "type": "markdown"},
        "qa_testing": {"filename": "test_cases.md", "type": "markdown"},
        "security_review": {"filename": "security_report.md", "type": "markdown"},
        "deployment": {"filename": "deployment_config.yaml", "type": "config"}
    }
    
    for phase_type, artifact_info in phase_artifact_map.items():
        phase_records = [r for r in records if r.phase_type == phase_type]
        
        if phase_records:
            latest = max(phase_records, key=lambda r: r.created_at)
            
            artifacts["artifacts"].append({
                "phase": phase_type,
                "filename": artifact_info["filename"],
                "type": artifact_info["type"],
                "content": latest.raw_output,
                "validated": latest.validation_passed,
                "prompt_version": latest.prompt_version.version_tag if latest.prompt_version else None
            })
    
    return artifacts


# ==================== Design Workflow Endpoints ====================

class DesignWorkflowRequest(BaseModel):
    """Request to execute the HLD generation workflow."""
    epic_key: str
    srs: str  # Software Requirements Specification
    clarifications: Optional[List[str]] = None
    initial_requirements: Optional[Dict[str, Any]] = None
    max_iterations: int = 3


class DesignClarificationRequest(BaseModel):
    """Request to provide clarifications for design workflow."""
    execution_id: str
    clarifications: List[str]


class DesignWorkflowStatusResponse(BaseModel):
    """Status response for design workflow."""
    execution_id: str
    current_phase: str
    iteration: int
    status: str
    gathered_requirements: Optional[Dict[str, Any]] = None
    clarification_questions: Optional[List[str]] = None
    review_summary: Optional[Dict[str, Any]] = None


@router.post("/design/execute")
async def execute_design_workflow(request: DesignWorkflowRequest):
    """
    Execute the complete HLD generation workflow.
    
    This implements the multi-agent design workflow:
    1. Lead Architect gathers requirements from SRS
    2. Software Architect generates HLD
    3. Lead Architect (Review Board) reviews HLD
    4. If ENHANCE: Software Architect revises HLD
    5. Repeat until SATISFIED or max iterations
    
    Returns structured output for UI display.
    """
    import uuid
    from datetime import datetime
    
    try:
        from src.dev_pilot.orchestration.poml.design_workflow import (
            DesignWorkflowExecutor,
            DesignWorkflowUIAdapter
        )
        from src.dev_pilot.LLMS.llm_manager import LLMManager
        
        # Get LLM client
        llm_manager = LLMManager()
        llm = llm_manager.get_default_llm()
        
        # Create executor
        executor = DesignWorkflowExecutor(
            llm_client=llm,
            prompt_registry=prompt_registry,
            max_iterations=request.max_iterations,
            output_dir=f"output/{request.epic_key}"
        )
        
        execution_id = f"design_{request.epic_key}_{uuid.uuid4().hex[:8]}"
        
        # Track intermediate outputs
        intermediate_outputs = []
        
        async def on_output(output_type: str, data: dict):
            intermediate_outputs.append({
                "type": output_type,
                "timestamp": datetime.now().isoformat(),
                "data": data
            })
        
        # Execute workflow
        result = await executor.execute(
            srs=request.srs,
            user_clarifications=request.clarifications,
            initial_requirements=request.initial_requirements,
            on_output=on_output
        )
        
        # Format for UI
        ui_output = DesignWorkflowUIAdapter.format_for_ui(result)
        artifact_output = DesignWorkflowUIAdapter.format_for_artifact(result)
        
        return {
            "success": True,
            "execution_id": execution_id,
            "epic_key": request.epic_key,
            "status": "approved" if result.is_approved() else "pending_review",
            "revision_count": result.revision_count,
            "ui_output": ui_output,
            "artifact_markdown": artifact_output,
            "intermediate_outputs": intermediate_outputs,
            "final_review": result.final_review.dict() if result.final_review else None,
            "gathered_requirements": result.gathered_requirements.dict() if result.gathered_requirements else None
        }
        
    except ImportError as e:
        logger.error(f"Design workflow import error: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Design workflow module not available: {str(e)}"
        )
    except Exception as e:
        logger.error(f"Design workflow error: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Design workflow failed: {str(e)}"
        )


@router.post("/design/gather-requirements")
async def gather_design_requirements(
    srs: str,
    clarifications: Optional[List[str]] = None
):
    """
    Step 1: Lead Architect gathers requirements from SRS.
    
    Returns gathered requirements or clarification questions.
    Use this for step-by-step workflow control.
    """
    try:
        from src.dev_pilot.orchestration.poml.design_workflow import DesignWorkflowExecutor
        from src.dev_pilot.LLMS.llm_manager import LLMManager
        from src.dev_pilot.orchestration.poml.output_schemas import DesignWorkflowState
        
        # Get LLM client
        llm_manager = LLMManager()
        llm = llm_manager.get_default_llm()
        
        # Create executor
        executor = DesignWorkflowExecutor(
            llm_client=llm,
            prompt_registry=prompt_registry
        )
        
        # Create initial state
        state = DesignWorkflowState(
            srs=srs,
            clarifications=clarifications or []
        )
        
        # Gather requirements
        result = await executor._gather_requirements(state)
        
        return {
            "status": result.status,
            "gathered_requirements": result.gathered_requirements.dict() if result.gathered_requirements else None,
            "clarification_questions": result.clarification_questions,
            "confirmation_summary": result.confirmation_summary,
            "ready_for_hld": result.status == "CONFIRMED"
        }
        
    except Exception as e:
        logger.error(f"Requirements gathering error: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Requirements gathering failed: {str(e)}"
        )


@router.post("/design/generate-hld")
async def generate_hld(
    srs: str,
    gathered_requirements: Dict[str, Any],
    clarifications: Optional[List[str]] = None
):
    """
    Step 2: Software Architect generates HLD.
    
    Requires gathered requirements from step 1.
    """
    try:
        from src.dev_pilot.orchestration.poml.design_workflow import DesignWorkflowExecutor
        from src.dev_pilot.orchestration.poml.output_schemas import (
            DesignWorkflowState,
            GatheredRequirements
        )
        from src.dev_pilot.LLMS.llm_manager import LLMManager
        
        # Get LLM client
        llm_manager = LLMManager()
        llm = llm_manager.get_default_llm()
        
        # Create executor
        executor = DesignWorkflowExecutor(
            llm_client=llm,
            prompt_registry=prompt_registry
        )
        
        # Create state with requirements
        state = DesignWorkflowState(
            srs=srs,
            clarifications=clarifications or [],
            gathered_requirements=GatheredRequirements(**gathered_requirements),
            is_clarified=True
        )
        
        # Generate HLD
        hld = await executor._generate_hld(state)
        
        return {
            "success": True,
            "hld": hld,
            "ready_for_review": True
        }
        
    except Exception as e:
        logger.error(f"HLD generation error: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"HLD generation failed: {str(e)}"
        )


@router.post("/design/review-hld")
async def review_hld(
    srs: str,
    hld: str,
    iteration: int = 1
):
    """
    Step 3: Lead Architect (Review Board) reviews HLD.
    
    Returns review comments and status (SATISFIED or ENHANCE).
    """
    try:
        from src.dev_pilot.orchestration.poml.design_workflow import DesignWorkflowExecutor
        from src.dev_pilot.orchestration.poml.output_schemas import DesignWorkflowState
        from src.dev_pilot.LLMS.llm_manager import LLMManager
        
        # Get LLM client
        llm_manager = LLMManager()
        llm = llm_manager.get_default_llm()
        
        # Create executor
        executor = DesignWorkflowExecutor(
            llm_client=llm,
            prompt_registry=prompt_registry
        )
        
        # Create state
        state = DesignWorkflowState(
            srs=srs,
            current_hld=hld,
            iteration=iteration
        )
        
        # Review HLD
        review = await executor._review_hld(state)
        
        return {
            "status": review.status,
            "alignment_score": review.alignment_score,
            "review_comments": [c.dict() for c in review.review_comments],
            "summary": review.summary,
            "ready_for_next_phase": review.ready_for_next_phase,
            "has_critical_issues": review.has_critical_issues,
            "needs_revision": review.status == "ENHANCE"
        }
        
    except Exception as e:
        logger.error(f"HLD review error: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"HLD review failed: {str(e)}"
        )


@router.get("/design/prompts")
async def list_design_prompts():
    """
    List all design-related prompts.
    
    Returns the HLD workflow prompts including:
    - architect.gather_requirements
    - architect.generate_hld
    - architect.revise_hld
    - architect.review_hld
    - architect.hld_format
    """
    design_prompts = [
        "architect.system",
        "architect.create_design",
        "architect.gather_requirements",
        "architect.generate_hld",
        "architect.revise_hld",
        "architect.review_hld",
        "architect.hld_format"
    ]
    
    prompts = []
    for prompt_id in design_prompts:
        try:
            template = prompt_registry.get(prompt_id)
            prompts.append({
                "id": template.id,
                "name": template.name,
                "description": template.description,
                "variables": [
                    {
                        "name": v.name,
                        "description": v.description,
                        "required": v.required
                    }
                    for v in template.variables
                ],
                "output_format": template.output_format.value
            })
        except Exception:
            pass  # Skip if prompt not found
    
    return {
        "count": len(prompts),
        "workflow": "HLD Generation Workflow",
        "phases": [
            "1. Information Gathering (gather_requirements)",
            "2. HLD Generation (generate_hld)", 
            "3. HLD Review (review_hld)",
            "4. HLD Revision (revise_hld) - if needed"
        ],
        "prompts": prompts
    }


@router.get("/design/hld-format")
async def get_hld_format():
    """
    Get the standard HLD format template.
    
    This template defines the expected structure for
    High Level Design documents.
    """
    try:
        template = prompt_registry.get("architect.hld_format")
        return {
            "format": template.template,
            "description": template.description
        }
    except Exception as e:
        raise HTTPException(
            status_code=404,
            detail="HLD format template not found"
        )


# ==================== Coding Workflow Endpoints ====================

class CodingWorkflowRequest(BaseModel):
    """Request to execute the code generation workflow."""
    epic_key: str
    srs: str  # Software Requirements Specification
    hld: str  # High Level Design
    clarifications: Optional[List[str]] = None
    initial_info: Optional[Dict[str, Any]] = None
    max_iterations: int = 3
    project_name: Optional[str] = "app"


class CodingClarificationRequest(BaseModel):
    """Request to provide clarifications for coding workflow."""
    execution_id: str
    clarifications: List[str]


@router.post("/coding/execute")
async def execute_coding_workflow(request: CodingWorkflowRequest):
    """
    Execute the complete code generation workflow.
    
    This implements the multi-agent coding workflow:
    1. Senior Consultant gathers clarifications from SRS/HLD
    2. Senior Developer generates codebase
    3. Senior Developer reviews code
    4. If ENHANCE: Senior Developer debugs/revises code
    5. Repeat until SATISFIED or max iterations
    6. Store code to disk
    
    Returns structured output for UI display.
    """
    import uuid
    from datetime import datetime
    
    try:
        from src.dev_pilot.orchestration.poml.coding_workflow import (
            CodingWorkflowExecutor,
            CodingWorkflowUIAdapter
        )
        from src.dev_pilot.LLMS.llm_manager import LLMManager
        
        # Get LLM client
        llm_manager = LLMManager()
        llm = llm_manager.get_default_llm()
        
        # Create executor
        executor = CodingWorkflowExecutor(
            llm_client=llm,
            prompt_registry=prompt_registry,
            max_iterations=request.max_iterations,
            output_dir=f"output/{request.epic_key}",
            code_dir=f"code/{request.project_name or request.epic_key}"
        )
        
        execution_id = f"coding_{request.epic_key}_{uuid.uuid4().hex[:8]}"
        
        # Track intermediate outputs
        intermediate_outputs = []
        
        async def on_output(output_type: str, data: dict):
            intermediate_outputs.append({
                "type": output_type,
                "timestamp": datetime.now().isoformat(),
                "data": data
            })
        
        # Execute workflow
        result = await executor.execute(
            srs=request.srs,
            hld=request.hld,
            user_clarifications=request.clarifications,
            initial_info=request.initial_info,
            on_output=on_output
        )
        
        # Format for UI
        ui_output = CodingWorkflowUIAdapter.format_for_ui(result)
        artifact_output = CodingWorkflowUIAdapter.format_for_artifact(result)
        
        return {
            "success": True,
            "execution_id": execution_id,
            "epic_key": request.epic_key,
            "status": "approved" if result.is_approved() else "pending_review",
            "revision_count": result.revision_count,
            "files_generated": result.files_generated,
            "files_list": result.files_list,
            "ui_output": ui_output,
            "artifact_markdown": artifact_output,
            "intermediate_outputs": intermediate_outputs,
            "final_review": result.final_review.dict() if result.final_review else None,
            "gathered_info": result.gathered_info.dict() if result.gathered_info else None,
            "code_directory": f"code/{request.project_name or request.epic_key}"
        }
        
    except ImportError as e:
        logger.error(f"Coding workflow import error: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Coding workflow module not available: {str(e)}"
        )
    except Exception as e:
        logger.error(f"Coding workflow error: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Coding workflow failed: {str(e)}"
        )


@router.post("/coding/gather-clarifications")
async def gather_coding_clarifications(
    srs: str,
    hld: str,
    clarifications: Optional[List[str]] = None
):
    """
    Step 1: Senior Consultant gathers implementation clarifications.
    
    Returns gathered info or clarification questions.
    Use this for step-by-step workflow control.
    """
    try:
        from src.dev_pilot.orchestration.poml.coding_workflow import CodingWorkflowExecutor
        from src.dev_pilot.orchestration.poml.output_schemas import CodingWorkflowState
        from src.dev_pilot.LLMS.llm_manager import LLMManager
        
        # Get LLM client
        llm_manager = LLMManager()
        llm = llm_manager.get_default_llm()
        
        # Create executor
        executor = CodingWorkflowExecutor(
            llm_client=llm,
            prompt_registry=prompt_registry
        )
        
        # Create initial state
        state = CodingWorkflowState(
            srs=srs,
            hld=hld,
            clarifications=clarifications or []
        )
        
        # Gather clarifications
        result = await executor._gather_clarifications(state)
        
        return {
            "status": result.status,
            "gathered_info": result.gathered_info.dict() if result.gathered_info else None,
            "clarification_questions": result.clarification_questions,
            "confirmation_summary": result.confirmation_summary,
            "ready_for_code_generation": result.status == "CONFIRMED"
        }
        
    except Exception as e:
        logger.error(f"Clarification gathering error: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Clarification gathering failed: {str(e)}"
        )


@router.post("/coding/generate-code")
async def generate_code(
    srs: str,
    hld: str,
    gathered_info: Dict[str, Any],
    project_structure: Optional[str] = None
):
    """
    Step 2: Senior Developer generates codebase.
    
    Requires gathered info from step 1.
    """
    try:
        from src.dev_pilot.orchestration.poml.coding_workflow import CodingWorkflowExecutor
        from src.dev_pilot.orchestration.poml.output_schemas import (
            CodingWorkflowState,
            CodingClarifications,
            MicroserviceSpec
        )
        from src.dev_pilot.LLMS.llm_manager import LLMManager
        
        # Get LLM client
        llm_manager = LLMManager()
        llm = llm_manager.get_default_llm()
        
        # Create executor
        executor = CodingWorkflowExecutor(
            llm_client=llm,
            prompt_registry=prompt_registry
        )
        
        # Parse gathered info
        microservices = []
        if gathered_info.get("microservice_list"):
            for ms in gathered_info["microservice_list"]:
                if isinstance(ms, dict):
                    microservices.append(MicroserviceSpec(**ms))
                elif isinstance(ms, str):
                    microservices.append(MicroserviceSpec(name=ms, responsibility=ms))
        
        clarifications = CodingClarifications(
            tech_stack=gathered_info.get("tech_stack", "Python/FastAPI"),
            microservice_list=microservices,
            integration_patterns=gathered_info.get("integration_patterns"),
            api_specifications=gathered_info.get("api_specifications"),
            database_design=gathered_info.get("database_design"),
            authentication=gathered_info.get("authentication"),
            deployment_target=gathered_info.get("deployment_target")
        )
        
        # Create state with info
        state = CodingWorkflowState(
            srs=srs,
            hld=hld,
            gathered_info=clarifications,
            project_structure=project_structure or executor.project_structure,
            is_clarified=True
        )
        
        # Generate code
        codebase = await executor._generate_code(state)
        
        return {
            "success": True,
            "files": [{"path": f.path, "language": f.language, "lines": len(f.content.split('\n'))} for f in codebase.files],
            "total_files": codebase.total_files,
            "total_lines": codebase.total_lines,
            "codebase_markdown": codebase.to_markdown(),
            "ready_for_review": True
        }
        
    except Exception as e:
        logger.error(f"Code generation error: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Code generation failed: {str(e)}"
        )


@router.post("/coding/review-code")
async def review_code(
    srs: str,
    hld: str,
    codebase_markdown: str,
    iteration: int = 1
):
    """
    Step 3: Senior Developer reviews generated code.
    
    Returns review comments and status (SATISFIED or ENHANCE).
    """
    try:
        from src.dev_pilot.orchestration.poml.coding_workflow import CodingWorkflowExecutor
        from src.dev_pilot.orchestration.poml.output_schemas import (
            CodingWorkflowState,
            GeneratedCodebase,
            GeneratedCodeFile
        )
        from src.dev_pilot.LLMS.llm_manager import LLMManager
        
        # Get LLM client
        llm_manager = LLMManager()
        llm = llm_manager.get_default_llm()
        
        # Create executor
        executor = CodingWorkflowExecutor(
            llm_client=llm,
            prompt_registry=prompt_registry
        )
        
        # Parse codebase from markdown (simplified - in reality would parse the files)
        codebase = GeneratedCodebase(
            files=[GeneratedCodeFile(path="codebase.md", content=codebase_markdown, language="markdown")],
            revision=iteration
        )
        
        # Create state
        state = CodingWorkflowState(
            srs=srs,
            hld=hld,
            current_codebase=codebase,
            iteration=iteration
        )
        
        # Review code
        review = await executor._review_code(state)
        
        return {
            "status": review.status,
            "overall_score": review.overall_score,
            "review_comments": [c.dict() for c in review.review_comments],
            "summary": review.summary,
            "positive_aspects": review.positive_aspects,
            "ready_for_deployment": review.ready_for_deployment,
            "has_critical_issues": review.has_critical_issues,
            "needs_revision": review.status == "ENHANCE"
        }
        
    except Exception as e:
        logger.error(f"Code review error: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Code review failed: {str(e)}"
        )


@router.get("/coding/prompts")
async def list_coding_prompts():
    """
    List all coding-related prompts.
    
    Returns the coding workflow prompts including:
    - developer.gather_clarifications
    - developer.generate_codebase
    - developer.review_code
    - developer.debug_code
    - developer.project_structure
    """
    coding_prompts = [
        "developer.system",
        "developer.generate_code",
        "developer.gather_clarifications",
        "developer.generate_codebase",
        "developer.review_code",
        "developer.debug_code",
        "developer.project_structure"
    ]
    
    prompts = []
    for prompt_id in coding_prompts:
        try:
            template = prompt_registry.get(prompt_id)
            prompts.append({
                "id": template.id,
                "name": template.name,
                "description": template.description,
                "variables": [
                    {
                        "name": v.name,
                        "description": v.description,
                        "required": v.required
                    }
                    for v in template.variables
                ],
                "output_format": template.output_format.value
            })
        except Exception:
            pass  # Skip if prompt not found
    
    return {
        "count": len(prompts),
        "workflow": "Code Generation Workflow",
        "phases": [
            "1. Gather Clarifications (gather_clarifications)",
            "2. Generate Codebase (generate_codebase)", 
            "3. Review Code (review_code)",
            "4. Debug/Revise Code (debug_code) - if needed",
            "5. Store Code"
        ],
        "prompts": prompts
    }


@router.get("/coding/project-structure")
async def get_project_structure(project_name: str = "app"):
    """
    Get the standard project structure template.
    
    This template defines the expected folder structure for
    generated code projects.
    """
    try:
        template = prompt_registry.get("developer.project_structure")
        return {
            "structure": template.render(project_name=project_name),
            "description": template.description
        }
    except Exception as e:
        raise HTTPException(
            status_code=404,
            detail="Project structure template not found"
        )


# ==================== Testing Workflow Endpoints ====================

class TestingWorkflowRequest(BaseModel):
    """Request to execute the testing workflow.
    Accepts both original (srs/hld) and UI field names (design_doc/code_output).
    """
    epic_key: str
    srs: Optional[str] = None
    hld: Optional[str] = None
    design_doc: Optional[str] = None
    code_output: Optional[str] = None
    user_stories: Optional[str] = None
    requirements: Optional[List[str]] = None
    clarifications: Optional[List[str]] = None
    initial_info: Optional[Dict[str, Any]] = None
    max_iterations: int = 3


def _parse_test_metrics(
    test_cases: str,
    manual_results: str,
    bug_report: str,
    security_results: str = "",
    performance_results: str = "",
) -> Dict[str, Any]:
    """Extract real metrics from LLM-generated testing output via regex parsing.
    
    Parses: test counts, pass/fail, bugs, coverage, security vulns, perf SLA.
    """
    import re
    
    # ── Test Cases ──
    tc_ids = set(re.findall(r'TC-\d{3}', test_cases))
    test_count = len(tc_ids) if tc_ids else 0
    
    # ── Manual Testing pass/fail/blocked ──
    pass_count = len(re.findall(r'✅\s*PASS|PASS\s*✅|\|\s*PASS\s*\|', manual_results, re.IGNORECASE))
    fail_count = len(re.findall(r'❌\s*FAIL|FAIL\s*❌|\|\s*FAIL\s*\|', manual_results, re.IGNORECASE))
    blocked_count = len(re.findall(r'⚠️\s*BLOCKED|BLOCKED\s*⚠️|\|\s*BLOCKED\s*\|', manual_results, re.IGNORECASE))
    skipped_count = len(re.findall(r'⏭️?\s*SKIP|SKIP\s*⏭️?|\|\s*SKIPPED?\s*\|', manual_results, re.IGNORECASE))
    total_executed = pass_count + fail_count + blocked_count + skipped_count
    pass_rate = round((pass_count / total_executed * 100), 1) if total_executed > 0 else 0.0
    
    # ── Bug Counts ──
    bug_ids = set(re.findall(r'BUG-\d{3}', bug_report))
    total_bugs = len(bug_ids)
    critical_bugs = len(re.findall(r'Critical', bug_report, re.IGNORECASE))
    major_bugs = len(re.findall(r'Major', bug_report, re.IGNORECASE))
    minor_bugs = len(re.findall(r'Minor', bug_report, re.IGNORECASE))
    
    # ── Coverage ──
    all_text = bug_report + manual_results + security_results + performance_results
    coverage_match = re.search(r'(?:coverage|Coverage)[:\s]*(\d{1,3})%', all_text)
    coverage_score = int(coverage_match.group(1)) if coverage_match else 0
    
    # ── Security Metrics ──
    sec_ids = set(re.findall(r'SEC-\d{3}', security_results))
    dast_ids = set(re.findall(r'DAST-\d{3}', security_results))
    vulnerabilities_found = len(sec_ids) + len(dast_ids)
    sec_critical = len(re.findall(r'Critical', security_results, re.IGNORECASE))
    sec_high = len(re.findall(r'High', security_results, re.IGNORECASE))
    sec_medium = len(re.findall(r'Medium', security_results, re.IGNORECASE))
    sec_low = len(re.findall(r'Low', security_results, re.IGNORECASE))
    # Security overall score (parsed from scorecard or estimated)
    sec_score_match = re.search(r'Overall.*?(\d+(?:\.\d+)?)\s*/\s*10', security_results)
    security_score = float(sec_score_match.group(1)) if sec_score_match else 0.0
    
    # ── Performance Metrics ──
    p95_match = re.search(r'p95[^<\d]*?(\d+)\s*ms', performance_results, re.IGNORECASE)
    p99_match = re.search(r'p99[^<\d]*?(\d+)\s*ms', performance_results, re.IGNORECASE)
    rps_match = re.search(r'(\d+)\s*RPS', performance_results, re.IGNORECASE)
    error_rate_match = re.search(r'error\s*rate[:\s]*<?(\d+(?:\.\d+)?)%', performance_results, re.IGNORECASE)
    
    p95_latency_ms = int(p95_match.group(1)) if p95_match else 0
    p99_latency_ms = int(p99_match.group(1)) if p99_match else 0
    load_test_rps = int(rps_match.group(1)) if rps_match else 0
    error_rate = float(error_rate_match.group(1)) if error_rate_match else 0.0
    
    return {
        # Testing core metrics
        "test_cases_generated": test_count or 10,
        "total_executed": total_executed,
        "passed": pass_count,
        "failed": fail_count,
        "blocked": blocked_count,
        "skipped": skipped_count,
        "pass_rate": pass_rate,
        # Bug metrics
        "total_bugs": total_bugs,
        "critical_bugs": critical_bugs,
        "major_bugs": major_bugs,
        "minor_bugs": minor_bugs,
        "coverage_score": coverage_score,
        # Security metrics
        "vulnerabilities_found": vulnerabilities_found,
        "security_critical": sec_critical,
        "security_high": sec_high,
        "security_medium": sec_medium,
        "security_low": sec_low,
        "security_score": security_score,
        # Performance metrics
        "p95_latency_ms": p95_latency_ms,
        "p99_latency_ms": p99_latency_ms,
        "load_test_rps": load_test_rps,
        "error_rate": error_rate,
    }


def _determine_verdict(bug_report: str, metrics: Dict[str, Any]) -> str:
    """Determine QA verdict based on bug report, security findings, and perf SLA."""
    text = bug_report.upper()
    
    # Explicit LLM verdicts
    if "NEEDS_FIXES" in text or "NEEDS FIXES" in text:
        return "needs_fixes"
    
    if "APPROVED" in text and metrics.get("critical_bugs", 0) == 0 and metrics.get("security_critical", 0) == 0:
        return "approved"
    
    # Hard-fail conditions
    if metrics.get("critical_bugs", 0) > 0:
        return "needs_fixes"
    if metrics.get("major_bugs", 0) >= 3:
        return "needs_fixes"
    if metrics.get("pass_rate", 0) < 60:
        return "needs_fixes"
    if metrics.get("failed", 0) > 0 and metrics.get("pass_rate", 100) < 80:
        return "needs_fixes"
    # Security gate
    if metrics.get("security_critical", 0) > 0:
        return "needs_fixes"
    if metrics.get("security_high", 0) >= 3:
        return "needs_fixes"
    # Performance gate
    if metrics.get("p95_latency_ms", 0) > 2000:
        return "needs_fixes"
    if metrics.get("error_rate", 0) > 5.0:
        return "needs_fixes"
    
    return "approved"


@router.post("/testing/execute")
async def execute_testing_workflow(request: TestingWorkflowRequest, http_request: Request):
    """
    Execute the enterprise 8-step testing pipeline using the QA Agent.
    
    Pipeline:
      Step 1: Requirement Analysis      — RTM, risk heatmap, test strategy
      Step 2: Test Case Writing          — BDD/Gherkin, TC-IDs, data-driven
      Step 3: Sandbox & Environment      — Docker, k8s, mock services, seed data
      Step 4: Manual Testing             — structured + exploratory execution
      Step 5: Automation Testing         — pytest, E2E, CI/CD config
      Step 6: Security Testing           — SAST/DAST, OWASP, CVE scan
      Step 7: Performance & Load Testing — k6/Locust, SLA validation
      Step 8: Bug Report & Quality Gate  — release readiness, go/no-go verdict
    
    Returns:
      - Per-step markdown content for UI display
      - Parsed metrics (test count, pass rate, bugs, security vulns, perf SLA)
      - Quality verdict computed from metrics + security + performance gates
      - Execution metadata (timestamps, durations per step)
    """
    import uuid
    from datetime import datetime
    
    # Resolve field aliases
    design_doc = request.design_doc or request.srs or request.hld or ""
    code_output = request.code_output or ""
    epic = request.epic_key or "EPIC"
    user_stories = request.user_stories or ""
    requirements = request.requirements or []

    llm = http_request.app.state.llm
    if not llm:
        raise HTTPException(status_code=503, detail="LLM not initialised")
    
    execution_id = f"testing_{epic}_{uuid.uuid4().hex[:8]}"
    started_at = datetime.now()
    step_timings: Dict[str, Dict[str, str]] = {}

    try:
        # Try using the QAAgent (best prompts, proper system persona)
        try:
            from src.dev_pilot.agents.specialized.qa_agent import QAAgent
            agent = QAAgent(llm=llm)
            
            logger.info(f"🧪 [{epic}] Starting 8-step enterprise QA pipeline via QAAgent")
            
            # Step 1: Requirement Analysis & Risk Heatmap
            t1 = datetime.now()
            step1 = await agent._requirement_analysis(
                requirements if requirements else [design_doc],
                user_stories or design_doc,
                design_doc,
            )
            step_timings["requirement_analysis"] = {
                "started": t1.isoformat(),
                "completed": datetime.now().isoformat(),
                "duration_s": str(round((datetime.now() - t1).total_seconds(), 1)),
            }
            requirement_analysis = step1.get("requirement_analysis", "")
            
            # Step 2: Test Case Writing (BDD + Data-Driven)
            t2 = datetime.now()
            step2 = await agent._write_test_cases(code_output, user_stories or design_doc, requirement_analysis)
            step_timings["test_case_writing"] = {
                "started": t2.isoformat(),
                "completed": datetime.now().isoformat(),
                "duration_s": str(round((datetime.now() - t2).total_seconds(), 1)),
            }
            test_cases = step2.get("test_cases", "")
            
            # Step 3: Sandbox & Environment Provisioning
            t3 = datetime.now()
            step3 = await agent._sandbox_environment(code_output, requirement_analysis, design_doc)
            step_timings["sandbox_environment"] = {
                "started": t3.isoformat(),
                "completed": datetime.now().isoformat(),
                "duration_s": str(round((datetime.now() - t3).total_seconds(), 1)),
            }
            sandbox_environment = step3.get("sandbox_environment", "")
            
            # Step 4: Manual Testing (Structured + Exploratory)
            t4 = datetime.now()
            step4 = await agent._manual_testing(code_output, test_cases)
            step_timings["manual_testing"] = {
                "started": t4.isoformat(),
                "completed": datetime.now().isoformat(),
                "duration_s": str(round((datetime.now() - t4).total_seconds(), 1)),
            }
            manual_testing_results = step4.get("manual_testing_results", "")
            
            # Step 5: Automation Testing (pytest + E2E + CI/CD)
            t5 = datetime.now()
            step5 = await agent._automation_testing(code_output, test_cases, manual_testing_results)
            step_timings["automation_testing"] = {
                "started": t5.isoformat(),
                "completed": datetime.now().isoformat(),
                "duration_s": str(round((datetime.now() - t5).total_seconds(), 1)),
            }
            automation_testing_results = step5.get("automation_testing_results", "")
            
            # Step 6: Security Testing (SAST/DAST/CVE)
            t6 = datetime.now()
            step6 = await agent._security_testing(code_output, test_cases, design_doc)
            step_timings["security_testing"] = {
                "started": t6.isoformat(),
                "completed": datetime.now().isoformat(),
                "duration_s": str(round((datetime.now() - t6).total_seconds(), 1)),
            }
            security_testing_results = step6.get("security_testing_results", "")
            
            # Step 7: Performance & Load Testing
            t7 = datetime.now()
            step7 = await agent._performance_testing(code_output, design_doc, test_cases)
            step_timings["performance_testing"] = {
                "started": t7.isoformat(),
                "completed": datetime.now().isoformat(),
                "duration_s": str(round((datetime.now() - t7).total_seconds(), 1)),
            }
            performance_testing_results = step7.get("performance_testing_results", "")
            
            # Step 8: Bug Report & Quality Gate
            t8 = datetime.now()
            step8 = await agent._bug_reporting(
                code_output, test_cases, manual_testing_results,
                automation_testing_results, security_testing_results,
                performance_testing_results,
            )
            step_timings["bug_reporting"] = {
                "started": t8.isoformat(),
                "completed": datetime.now().isoformat(),
                "duration_s": str(round((datetime.now() - t8).total_seconds(), 1)),
            }
            bug_report = step8.get("bug_report", "")
            
            logger.info(f"✅ [{epic}] QAAgent 8-step pipeline complete")
            
        except ImportError:
            logger.warning("QAAgent not available, falling back to direct LLM calls")
            # ── Fallback: direct LLM calls with chained context ──
            
            # Step 1: Requirement Analysis
            t1 = datetime.now()
            req_response = llm.invoke(f"""You are a Principal QA Architect. Analyse project artifacts and produce a Requirement Analysis with RTM and Risk Heatmap.
## Epic: {epic}
## Design Document / SRS:
{design_doc[:5000]}
## Generated Code:
{code_output[:5000]}
Provide: Testable Requirements table, Risk Heatmap (Likelihood × Impact), Test Strategy, Environment Requirements, Coverage Goals.""")
            requirement_analysis = req_response.content if hasattr(req_response, 'content') else str(req_response)
            step_timings["requirement_analysis"] = {"started": t1.isoformat(), "completed": datetime.now().isoformat(), "duration_s": str(round((datetime.now() - t1).total_seconds(), 1))}
            
            # Step 2: Test Case Writing (BDD)
            t2 = datetime.now()
            tc_response = llm.invoke(f"""You are a QA Test Architect. Write comprehensive test cases in BDD/Gherkin format AND structured tables.
## Requirement Analysis:
{requirement_analysis[:4000]}
## Code Under Test:
{code_output[:4000]}
Write: BDD Gherkin scenarios, Markdown table: | TC-ID | Title | Priority | Type | Steps | Expected Result | Data |
Include 20+ test cases: happy path, negative, boundary, security, concurrency, API contract. Priorities P0-P3.""")
            test_cases = tc_response.content if hasattr(tc_response, 'content') else str(tc_response)
            step_timings["test_case_writing"] = {"started": t2.isoformat(), "completed": datetime.now().isoformat(), "duration_s": str(round((datetime.now() - t2).total_seconds(), 1))}
            
            # Step 3: Sandbox & Environment
            t3 = datetime.now()
            sb_response = llm.invoke(f"""You are a DevOps/QA Infra Engineer. Design the complete sandbox test environment.
## Requirements Analysis:
{requirement_analysis[:3000]}
## Code Under Test:
{code_output[:3000]}
Provide: Dockerfile, docker-compose.test.yml, .env.test, test data seed scripts, mock service config (WireMock), k8s sandbox manifest, teardown script, environment matrix table.""")
            sandbox_environment = sb_response.content if hasattr(sb_response, 'content') else str(sb_response)
            step_timings["sandbox_environment"] = {"started": t3.isoformat(), "completed": datetime.now().isoformat(), "duration_s": str(round((datetime.now() - t3).total_seconds(), 1))}
            
            # Step 4: Manual Testing
            t4 = datetime.now()
            mt_response = llm.invoke(f"""You are a Manual QA Tester. Execute each test case step-by-step, plus exploratory testing sessions.
## Test Cases:
{test_cases[:5000]}
## Code Under Test:
{code_output[:3000]}
Create: Structured execution report | TC-ID | Status | Actual | Evidence |, Exploratory testing sessions (charter-based), Accessibility audit.
Use ✅ PASS, ❌ FAIL, ⚠️ BLOCKED, ⏭️ SKIPPED. Include summary with pass rate.""")
            manual_testing_results = mt_response.content if hasattr(mt_response, 'content') else str(mt_response)
            step_timings["manual_testing"] = {"started": t4.isoformat(), "completed": datetime.now().isoformat(), "duration_s": str(round((datetime.now() - t4).total_seconds(), 1))}
            
            # Step 5: Automation Testing
            t5 = datetime.now()
            at_response = llm.invoke(f"""You are a Test Automation Architect. Generate enterprise automation suite with CI/CD.
## Test Cases:
{test_cases[:4000]}
## Code Under Test:
{code_output[:4000]}
## Manual Testing Defects:
{manual_testing_results[:2000]}
Provide: pytest unit tests, integration tests, E2E tests (Playwright/httpx), conftest.py, GitHub Actions CI pipeline YAML, pytest.ini config, test suite summary table. Include smoke/regression/E2E suites.""")
            automation_testing_results = at_response.content if hasattr(at_response, 'content') else str(at_response)
            step_timings["automation_testing"] = {"started": t5.isoformat(), "completed": datetime.now().isoformat(), "duration_s": str(round((datetime.now() - t5).total_seconds(), 1))}
            
            # Step 6: Security Testing (SAST/DAST)
            t6 = datetime.now()
            sec_response = llm.invoke(f"""You are a Security Testing Engineer. Perform comprehensive SAST/DAST analysis.
## Code Under Test:
{code_output[:5000]}
## Design Document:
{design_doc[:2000]}
Provide: SAST findings table (SEC-ID, OWASP category, severity, CWE, remediation), Bandit/Semgrep config, DAST test results (DAST-ID, test, payload, risk), Dependency CVE audit table, Secrets detection results, Security Score Card (0-10 per category), Security Verdict: PASS/CONDITIONAL PASS/FAIL.""")
            security_testing_results = sec_response.content if hasattr(sec_response, 'content') else str(sec_response)
            step_timings["security_testing"] = {"started": t6.isoformat(), "completed": datetime.now().isoformat(), "duration_s": str(round((datetime.now() - t6).total_seconds(), 1))}
            
            # Step 7: Performance & Load Testing
            t7 = datetime.now()
            perf_response = llm.invoke(f"""You are a Performance Testing Engineer. Design and generate load test scripts with SLA validation.
## Code Under Test:
{code_output[:4000]}
## Design Document:
{design_doc[:2000]}
Provide: k6 load test script, Locust locustfile.py, SLA definition table (p50/p95/p99 latency, error rate, RPS), Test scenarios table (baseline/load/stress/spike/soak), Monitoring alerting rules, Capacity planning table. Performance Verdict: PASS/CONDITIONAL PASS/FAIL.""")
            performance_testing_results = perf_response.content if hasattr(perf_response, 'content') else str(perf_response)
            step_timings["performance_testing"] = {"started": t7.isoformat(), "completed": datetime.now().isoformat(), "duration_s": str(round((datetime.now() - t7).total_seconds(), 1))}
            
            # Step 8: Bug Report & Quality Gate
            t8 = datetime.now()
            br_response = llm.invoke(f"""You are a QA Lead. Compile a comprehensive bug report and quality gate evaluation from ALL 7 testing phases.
## Manual Testing Results:
{manual_testing_results[:3000]}
## Automation Testing Results:
{automation_testing_results[:2000]}
## Security Testing Results:
{security_testing_results[:2000]}
## Performance Testing Results:
{performance_testing_results[:2000]}
For each bug: BUG-ID, Title, Severity, Priority, Source (Manual/Automation/Security/Performance), Steps, Expected, Actual, Fix Recommendation.
Include: Bug Registry table, Quality Gate Evaluation table (coverage, critical bugs, security, perf SLA), Release Readiness Checklist, Bug Summary, Go/No-Go Verdict: APPROVED / CONDITIONAL_PASS / NEEDS_FIXES, Recommendations.""")
            bug_report = br_response.content if hasattr(br_response, 'content') else str(br_response)
            step_timings["bug_reporting"] = {"started": t8.isoformat(), "completed": datetime.now().isoformat(), "duration_s": str(round((datetime.now() - t8).total_seconds(), 1))}
        
        # Parse real metrics from the generated content (includes security + perf)
        metrics = _parse_test_metrics(
            test_cases, manual_testing_results, bug_report,
            security_testing_results, performance_testing_results,
        )
        verdict = _determine_verdict(bug_report, metrics)
        total_duration = round((datetime.now() - started_at).total_seconds(), 1)
        
        logger.info(
            f"📊 [{epic}] Metrics: {metrics['test_cases_generated']} TCs, "
            f"{metrics['pass_rate']}% pass rate, {metrics['total_bugs']} bugs, "
            f"{metrics['vulnerabilities_found']} vulns, p95={metrics['p95_latency_ms']}ms, "
            f"verdict={verdict}, {total_duration}s total"
        )
        
        return {
            "success": True,
            "execution_id": execution_id,
            "epic_key": epic,
            "verdict": verdict,
            "status": "satisfied" if verdict == "approved" else "needs_fixes",
            # Per-step content (field names match UI mapping — 8 steps)
            "requirement_analysis": requirement_analysis,
            "test_cases_markdown": test_cases,
            "test_cases": test_cases,
            "sandbox_environment": sandbox_environment,
            "manual_testing_results": manual_testing_results,
            "review_comments": manual_testing_results,
            "automation_testing_results": automation_testing_results,
            "test_code": automation_testing_results,
            "security_testing_results": security_testing_results,
            "performance_testing_results": performance_testing_results,
            "bug_report": bug_report,
            "summary": bug_report,
            "gathered_info": requirement_analysis,
            # Parsed metrics (real, not hardcoded)
            "metrics": metrics,
            "test_cases_generated": metrics["test_cases_generated"],
            "coverage_score": metrics["coverage_score"],
            "pass_rate": metrics["pass_rate"],
            "total_bugs": metrics["total_bugs"],
            "vulnerabilities_found": metrics["vulnerabilities_found"],
            "security_score": metrics["security_score"],
            "p95_latency_ms": metrics["p95_latency_ms"],
            "p99_latency_ms": metrics["p99_latency_ms"],
            "load_test_rps": metrics["load_test_rps"],
            "error_rate": metrics["error_rate"],
            # Execution metadata
            "execution_metadata": {
                "started_at": started_at.isoformat(),
                "completed_at": datetime.now().isoformat(),
                "total_duration_s": total_duration,
                "step_timings": step_timings,
                "pipeline": "qa_agent_enterprise_8step",
                "model": str(getattr(llm, 'model_name', 'unknown')),
                "steps_executed": 8,
            },
        }
        
    except Exception as e:
        logger.error(f"Testing workflow error: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Testing workflow failed: {str(e)}"
        )


@router.post("/testing/gather-info")
async def gather_testing_info(
    srs: str,
    hld: str,
    clarifications: Optional[List[str]] = None
):
    """
    Step 1: Test Lead gathers testing requirements.
    
    Returns gathered info or clarification questions.
    """
    try:
        from src.dev_pilot.orchestration.poml.testing_workflow import TestingWorkflowExecutor
        from src.dev_pilot.orchestration.poml.output_schemas import TestingWorkflowState
        from src.dev_pilot.LLMS.llm_manager import LLMManager
        
        # Get LLM client
        llm_manager = LLMManager()
        llm = llm_manager.get_default_llm()
        
        # Create executor
        executor = TestingWorkflowExecutor(
            llm_client=llm,
            prompt_registry=prompt_registry
        )
        
        # Create initial state
        state = TestingWorkflowState(
            srs=srs,
            hld=hld,
            clarifications=clarifications or []
        )
        
        # Gather info
        result = await executor._gather_info(state)
        
        return {
            "status": result.status,
            "gathered_info": result.gathered_info.dict() if result.gathered_info else None,
            "clarification_questions": result.clarification_questions,
            "confirmation_summary": result.confirmation_summary,
            "ready_for_rtc_generation": result.status == "CONFIRMED"
        }
        
    except Exception as e:
        logger.error(f"Testing info gathering error: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"Testing info gathering failed: {str(e)}"
        )


@router.post("/testing/generate-rtc")
async def generate_rtc(
    srs: str,
    hld: str,
    gathered_info: Dict[str, Any]
):
    """
    Step 2: Tester generates regression test cases.
    
    Requires gathered info from step 1.
    """
    try:
        from src.dev_pilot.orchestration.poml.testing_workflow import TestingWorkflowExecutor
        from src.dev_pilot.orchestration.poml.output_schemas import (
            TestingWorkflowState,
            TestingClarifications
        )
        from src.dev_pilot.LLMS.llm_manager import LLMManager
        
        # Get LLM client
        llm_manager = LLMManager()
        llm = llm_manager.get_default_llm()
        
        # Create executor
        executor = TestingWorkflowExecutor(
            llm_client=llm,
            prompt_registry=prompt_registry
        )
        
        # Parse gathered info
        clarifications = TestingClarifications(**gathered_info)
        
        # Create state
        state = TestingWorkflowState(
            srs=srs,
            hld=hld,
            gathered_info=clarifications,
            is_clarified=True
        )
        
        # Generate RTC
        test_suite = await executor._generate_rtc(state)
        
        return {
            "success": True,
            "test_cases_count": test_suite.total_cases,
            "by_priority": test_suite.by_priority,
            "by_type": test_suite.by_type,
            "test_cases_markdown": test_suite.to_markdown(),
            "ready_for_review": True
        }
        
    except Exception as e:
        logger.error(f"RTC generation error: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"RTC generation failed: {str(e)}"
        )


@router.post("/testing/review-rtc")
async def review_rtc(
    srs: str,
    hld: str,
    rtc_markdown: str,
    iteration: int = 1
):
    """
    Step 3: Senior Tester reviews test cases.
    
    Returns review comments and status (SATISFIED or ENHANCE).
    """
    try:
        from src.dev_pilot.orchestration.poml.testing_workflow import TestingWorkflowExecutor
        from src.dev_pilot.orchestration.poml.output_schemas import (
            TestingWorkflowState,
            RegressionTestSuite,
            RTCTestCase
        )
        from src.dev_pilot.LLMS.llm_manager import LLMManager
        
        # Get LLM client
        llm_manager = LLMManager()
        llm = llm_manager.get_default_llm()
        
        # Create executor
        executor = TestingWorkflowExecutor(
            llm_client=llm,
            prompt_registry=prompt_registry
        )
        
        # Parse RTC from markdown (simplified)
        test_suite = RegressionTestSuite(
            test_cases=[RTCTestCase(
                id="RTC_REVIEW",
                title="Submitted for review",
                test_steps=["See markdown content"],
                expected_results=["Review in progress"]
            )],
            revision=iteration
        )
        test_suite._markdown_content = rtc_markdown  # Store for review
        
        # Create state
        state = TestingWorkflowState(
            srs=srs,
            hld=hld,
            current_rtc=test_suite,
            iteration=iteration
        )
        
        # Override to_markdown to return original
        original_to_markdown = test_suite.to_markdown
        test_suite.to_markdown = lambda: rtc_markdown
        
        # Review RTC
        review = await executor._review_rtc(state)
        
        return {
            "status": review.status,
            "coverage_score": review.coverage_score,
            "review_comments": [c.dict() for c in review.review_comments],
            "coverage_summary": review.coverage_summary.dict() if review.coverage_summary else None,
            "alignments": review.alignments,
            "mismatches": review.mismatches,
            "match_percentage": review.match_percentage,
            "positive_aspects": review.positive_aspects,
            "summary": review.summary,
            "ready_for_execution": review.ready_for_execution,
            "has_critical_issues": review.has_critical_issues,
            "needs_revision": review.status == "ENHANCE"
        }
        
    except Exception as e:
        logger.error(f"RTC review error: {e}")
        raise HTTPException(
            status_code=500,
            detail=f"RTC review failed: {str(e)}"
        )


@router.get("/testing/prompts")
async def list_testing_prompts():
    """
    List all testing-related prompts.
    
    Returns the testing workflow prompts including:
    - tester.gather_info
    - tester.generate_rtc
    - tester.review_rtc
    - tester.revise_rtc
    """
    testing_prompts = [
        "qa.system",
        "qa.generate_test_cases",
        "tester.gather_info",
        "tester.generate_rtc",
        "tester.review_rtc",
        "tester.revise_rtc"
    ]
    
    prompts = []
    for prompt_id in testing_prompts:
        try:
            template = prompt_registry.get(prompt_id)
            prompts.append({
                "id": template.id,
                "name": template.name,
                "description": template.description,
                "variables": [
                    {
                        "name": v.name,
                        "description": v.description,
                        "required": v.required
                    }
                    for v in template.variables
                ],
                "output_format": template.output_format.value
            })
        except Exception:
            pass
    
    return {
        "count": len(prompts),
        "workflow": "Regression Test Cases Workflow",
        "phases": [
            "1. Gather Testing Info (gather_info)",
            "2. Generate RTC (generate_rtc)", 
            "3. Review RTC (review_rtc)",
            "4. Revise RTC (revise_rtc) - if needed",
            "5. Store RTC"
        ],
        "prompts": prompts
    }
