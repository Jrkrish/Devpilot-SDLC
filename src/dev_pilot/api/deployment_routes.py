"""
Deployment API Routes
Provides endpoints for the unified deployment pipeline with full observability.
"""

import asyncio
import json

from fastapi import APIRouter, HTTPException, BackgroundTasks, Request
from fastapi.responses import StreamingResponse
from pydantic import BaseModel
from typing import Optional, List, Dict, Any

from ..core import (
    orchestrator,
    DeploymentRequest,
    DeploymentResult,
    OrchestratorState,
    observability,
    human_override,
    versioning,
    permissions,
    Permission,
    Role,
)
from ..core.deployment_executor import deployment_executor, DeploymentConfig, HealthCheckConfig
from ..core.deployment_engine import DeploymentDecisionEngine, DeploymentTarget, Environment

router = APIRouter(prefix="/api/deploy", tags=["Deployment"])


# ============== Request/Response Models ==============

class DeployRequestModel(BaseModel):
    """Request to deploy a project"""
    epic_key: str
    files: Dict[str, str]  # filename -> content
    github_token: Optional[str] = None
    huggingface_token: Optional[str] = None
    environment: str = "development"
    target: Optional[str] = None  # Optional override
    skip_approval: bool = False
    requested_by: str = "api"


class ApprovalActionModel(BaseModel):
    """Approve or deny a deployment"""
    reviewer: str
    notes: Optional[str] = None


class EmergencyStopModel(BaseModel):
    """Trigger emergency stop"""
    triggered_by: str
    reason: str
    global_stop: bool = False


# ============== Deployment Endpoints ==============

@router.post("/execute")
async def execute_deployment(request: DeployRequestModel) -> Dict[str, Any]:
    """
    Execute a full deployment pipeline.
    
    Flow:
    1. Analyze project type
    2. Decide if deployment is needed
    3. Check permissions
    4. Request approval if production
    5. Run CI checks
    6. Deploy to target
    7. Run health checks
    8. Update Jira
    """
    tokens = {}
    if request.github_token:
        tokens["github"] = request.github_token
    if request.huggingface_token:
        tokens["huggingface"] = request.huggingface_token
    
    deploy_request = DeploymentRequest(
        epic_key=request.epic_key,
        files=request.files,
        tokens=tokens,
        requested_by=request.requested_by,
        environment=request.environment,
        force_target=request.target,
        skip_approval=request.skip_approval,
    )
    
    result = await orchestrator.deploy(deploy_request)
    
    return {
        "deployment_id": result.deployment_id,
        "success": result.success,
        "state": result.state.value,
        "version": result.version,
        "urls": result.urls,
        "jira_issue": result.jira_issue,
        "decision": {
            "should_deploy": result.decision.should_deploy,
            "project_type": result.decision.project_type.value,
            "target": result.decision.target.value,
            "confidence": result.decision.confidence,
            "reason": result.decision.reason,
        } if result.decision else None,
        "failure": {
            "category": result.failure.category.value,
            "message": result.failure.message,
            "recoverable": result.failure.recoverable,
            "rollback_performed": result.failure.rollback_performed,
        } if result.failure else None,
        "timeline": result.timeline,
        "duration_ms": result.duration_ms,
    }


@router.post("/execute/stream")
async def execute_deployment_stream(request: DeployRequestModel):
    """
    Execute deployment pipeline with Server-Sent Events (SSE) streaming.

    Streams realtime events:
      step_start   – a pipeline step began
      step_complete – a step finished successfully
      step_failed  – a step failed
      log          – a log line from inside a step
      complete     – the full pipeline finished
      error        – an unrecoverable error occurred
    """
    # Build event queue so the executor can push while we stream
    queue: asyncio.Queue = asyncio.Queue()

    async def on_event(event: dict):
        await queue.put(event)

    # Build a minimal DeploymentConfig from the request
    engine = DeploymentDecisionEngine()
    decision = engine.analyze_project(
        files=list(request.files.keys()),
        file_contents=request.files,
    )
    # Apply overrides
    if request.target:
        try:
            decision.target = DeploymentTarget(request.target)
        except ValueError:
            pass
    try:
        decision.environment = Environment(request.environment)
    except ValueError:
        pass

    tokens = {}
    if request.github_token:
        tokens["github"] = request.github_token
    if request.huggingface_token:
        tokens["huggingface"] = request.huggingface_token

    config = DeploymentConfig(
        decision=decision,
        tokens=tokens,
        files=request.files,
        repo_name=request.epic_key.lower().replace("/", "-").replace(" ", "-"),
        health_check=HealthCheckConfig(enabled=False),  # skip live HTTP check in stream mode
        require_approval=not request.skip_approval and decision.environment == Environment.PRODUCTION,
    )

    # Run the executor in the background; it will push events to the queue
    async def run():
        try:
            await deployment_executor.execute(config, on_event=on_event)
        except Exception as exc:
            await queue.put({"type": "error", "message": str(exc)})
        finally:
            await queue.put(None)  # sentinel: stream is done

    asyncio.create_task(run())

    # Async generator that yields SSE-formatted lines from the queue
    async def event_stream():
        while True:
            event = await queue.get()
            if event is None:
                break
            yield f"data: {json.dumps(event)}\n\n"

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
        },
    )


@router.get("/status/{deployment_id}")
async def get_deployment_status(deployment_id: str) -> Dict[str, Any]:
    """Get the current status of a deployment"""
    state = orchestrator.get_deployment_status(deployment_id)
    
    if not state:
        raise HTTPException(status_code=404, detail="Deployment not found")
    
    return {
        "deployment_id": deployment_id,
        "state": state.value,
    }


@router.get("/stats")
async def get_deployment_stats() -> Dict[str, Any]:
    """Get deployment statistics"""
    return orchestrator.get_deployment_stats()


# ============== Approval Endpoints ==============

@router.get("/approvals/pending")
async def get_pending_approvals() -> List[Dict[str, Any]]:
    """Get all pending approval requests"""
    approvals = orchestrator.get_pending_approvals()
    return [a.to_dict() for a in approvals]


@router.post("/approvals/{request_id}/approve")
async def approve_deployment(request_id: str, action: ApprovalActionModel) -> Dict[str, Any]:
    """Approve a pending deployment"""
    try:
        result = orchestrator.approve_deployment(
            request_id=request_id,
            approved_by=action.reviewer,
            notes=action.notes,
        )
        return result.to_dict()
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


@router.post("/approvals/{request_id}/deny")
async def deny_deployment(request_id: str, action: ApprovalActionModel) -> Dict[str, Any]:
    """Deny a pending deployment"""
    if not action.notes:
        raise HTTPException(status_code=400, detail="Denial reason is required")
    
    try:
        result = orchestrator.deny_deployment(
            request_id=request_id,
            denied_by=action.reviewer,
            reason=action.notes,
        )
        return result.to_dict()
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


# ============== Emergency Stop Endpoints ==============

@router.post("/emergency-stop/{deployment_id}")
async def trigger_emergency_stop(deployment_id: str, stop: EmergencyStopModel) -> Dict[str, Any]:
    """Trigger emergency stop for a deployment"""
    result = await orchestrator.emergency_stop(
        deployment_id=deployment_id,
        triggered_by=stop.triggered_by,
        reason=stop.reason,
        global_stop=stop.global_stop,
    )
    
    return {
        "stop_id": result.stop_id,
        "deployment_id": result.deployment_id,
        "triggered_by": result.triggered_by,
        "triggered_at": result.triggered_at.isoformat(),
        "reason": result.reason,
        "affected_deployments": result.affected_deployments,
    }


@router.get("/emergency-stops")
async def get_active_emergency_stops() -> List[Dict[str, Any]]:
    """Get all active emergency stops"""
    stops = human_override.get_active_emergency_stops()
    return [
        {
            "stop_id": s.stop_id,
            "deployment_id": s.deployment_id,
            "triggered_by": s.triggered_by,
            "triggered_at": s.triggered_at.isoformat(),
            "reason": s.reason,
        }
        for s in stops
    ]


@router.post("/emergency-stops/{stop_id}/resolve")
async def resolve_emergency_stop(stop_id: str, resolved_by: str) -> Dict[str, Any]:
    """Resolve an emergency stop"""
    try:
        result = human_override.resolve_emergency_stop(stop_id, resolved_by)
        return {
            "stop_id": result.stop_id,
            "resolved": result.resolved,
            "resolved_by": result.resolved_by,
            "resolved_at": result.resolved_at.isoformat() if result.resolved_at else None,
        }
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))


# ============== Observability Endpoints ==============

@router.get("/events")
async def get_recent_events(
    limit: int = 100,
    severity: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """Get recent deployment events"""
    from ..core import Severity
    
    sev = None
    if severity:
        try:
            sev = Severity[severity.upper()]
        except KeyError:
            pass
    
    events = observability.get_recent_events(limit=limit, severity=sev)
    return [e.to_dict() for e in events]


@router.get("/events/{deployment_id}/timeline")
async def get_deployment_timeline(deployment_id: str) -> List[Dict[str, Any]]:
    """Get the timeline of events for a specific deployment"""
    events = observability.get_deployment_timeline(deployment_id)
    return [e.to_dict() for e in events]


@router.get("/audit-log")
async def export_audit_log(
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """Export audit log for compliance"""
    from datetime import datetime
    
    start = datetime.fromisoformat(start_date) if start_date else None
    end = datetime.fromisoformat(end_date) if end_date else None
    
    return observability.export_audit_log(start_date=start, end_date=end)


# ============== Version Endpoints ==============

@router.get("/versions/{artifact_id}")
async def get_version_history(artifact_id: str, limit: int = 10) -> List[Dict[str, Any]]:
    """Get version history for an artifact"""
    versions = versioning.get_version_history(artifact_id, limit=limit)
    return [v.to_dict() for v in versions]


@router.get("/versions/{artifact_id}/current")
async def get_current_version(artifact_id: str) -> Dict[str, Any]:
    """Get the current version of an artifact"""
    version = versioning.get_current_version(artifact_id)
    if not version:
        raise HTTPException(status_code=404, detail="Artifact not found")
    return version.to_dict()


@router.get("/versions/{artifact_id}/deployed")
async def get_deployed_versions(
    artifact_id: str,
    environment: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """Get all deployed versions of an artifact"""
    versions = versioning.get_deployed_versions(artifact_id, environment=environment)
    return [v.to_dict() for v in versions]


@router.get("/versions/changelog/{artifact_id}")
async def get_changelog(
    artifact_id: str,
    from_version: str,
    to_version: str,
) -> Dict[str, Any]:
    """Generate changelog between two versions"""
    return versioning.generate_changelog(artifact_id, from_version, to_version)


# ============== Permission Endpoints ==============

@router.get("/permissions/{actor_id}")
async def get_effective_permissions(actor_id: str) -> Dict[str, Any]:
    """Get effective permissions for an actor"""
    perms = permissions.get_effective_permissions(actor_id)
    return {
        "actor_id": actor_id,
        "permissions": [p.value for p in perms],
    }


@router.get("/permissions/audit")
async def get_permission_audit_log(
    actor_id: Optional[str] = None,
    limit: int = 100,
) -> List[Dict[str, Any]]:
    """Get permission check audit log"""
    checks = permissions.get_audit_log(actor_id=actor_id, limit=limit)
    return [
        {
            "allowed": c.allowed,
            "permission": c.permission.value,
            "actor_id": c.actor_id,
            "reason": c.reason,
            "checked_at": c.checked_at.isoformat(),
        }
        for c in checks
    ]
