"""
Unified Deployment Orchestrator
Ties together all deployment subsystems into a cohesive pipeline.
"""

import asyncio
import uuid
from datetime import datetime
from typing import Dict, Optional, Any, List
from dataclasses import dataclass, field
from enum import Enum

from .deployment_engine import DeploymentDecisionEngine, DeploymentDecision, Environment
from .deployment_executor import DeploymentExecutor, DeploymentConfig, HealthCheckConfig, FailureContract
from .observability import observability, EventType, Severity, Event
from .human_override import human_override, OverrideReason, ApprovalStatus
from .versioning import versioning, VersionType
from .permissions import permissions, Permission, Role


class OrchestratorState(Enum):
    IDLE = "idle"
    ANALYZING = "analyzing"
    AWAITING_APPROVAL = "awaiting_approval"
    DEPLOYING = "deploying"
    VALIDATING = "validating"
    COMPLETED = "completed"
    FAILED = "failed"
    ROLLED_BACK = "rolled_back"
    STOPPED = "stopped"


@dataclass
class DeploymentRequest:
    """A request to deploy an artifact"""
    epic_key: str
    files: Dict[str, str]  # filename -> content
    tokens: Dict[str, str]  # service -> token
    requested_by: str
    environment: Optional[str] = None
    force_target: Optional[str] = None
    skip_approval: bool = False
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class DeploymentResult:
    """Result of a deployment"""
    deployment_id: str
    success: bool
    state: OrchestratorState
    version: Optional[str] = None
    urls: Dict[str, str] = field(default_factory=dict)
    jira_issue: Optional[str] = None
    decision: Optional[DeploymentDecision] = None
    failure: Optional[FailureContract] = None
    timeline: List[Dict[str, Any]] = field(default_factory=list)
    duration_ms: int = 0


class DeploymentOrchestrator:
    """
    Unified orchestrator for the entire deployment pipeline.
    
    Flow:
    1. Analyze project → Deployment Decision
    2. Check permissions
    3. Request approval if needed
    4. Create version
    5. Execute deployment
    6. Run health checks
    7. Update Jira
    8. Record metrics
    """
    
    def __init__(
        self,
        jira_base_url: str = "",
        jira_email: str = "",
        jira_api_token: str = "",
    ):
        self.decision_engine = DeploymentDecisionEngine()
        self.jira_base_url = jira_base_url
        self.jira_email = jira_email
        self.jira_api_token = jira_api_token
        self.executor = DeploymentExecutor()
        self._active_deployments: Dict[str, OrchestratorState] = {}
    
    async def deploy(
        self,
        request: DeploymentRequest,
    ) -> DeploymentResult:
        """
        Main entry point for deployment.
        Orchestrates the entire pipeline.
        """
        deployment_id = str(uuid.uuid4())
        start_time = datetime.utcnow()
        timeline: List[Dict[str, Any]] = []
        
        self._active_deployments[deployment_id] = OrchestratorState.ANALYZING
        
        def add_to_timeline(step: str, status: str, details: Optional[Dict] = None):
            timeline.append({
                "step": step,
                "status": status,
                "timestamp": datetime.utcnow().isoformat(),
                "details": details or {},
            })
        
        try:
            # Step 1: Analyze and decide
            add_to_timeline("analysis", "started")
            
            decision = self.decision_engine.analyze_project(
                files=request.files,
                jira_labels=[],
            )
            
            observability.log_agent_decision(
                agent_id="deployment_orchestrator",
                decision=f"deploy={decision.should_deploy}, target={decision.target.value}",
                confidence=decision.confidence,
                inputs={
                    "epic_key": request.epic_key,
                    "file_count": len(request.files),
                    "environment": request.environment,
                },
            )
            
            if not decision.should_deploy:
                add_to_timeline("analysis", "skipped", {"reason": decision.reason})
                return DeploymentResult(
                    deployment_id=deployment_id,
                    success=True,
                    state=OrchestratorState.COMPLETED,
                    decision=decision,
                    timeline=timeline,
                    duration_ms=self._calculate_duration(start_time),
                )
            
            add_to_timeline("analysis", "completed", {
                "project_type": decision.project_type.value,
                "target": decision.target.value,
                "confidence": decision.confidence,
            })
            
            # Override environment if specified
            environment = Environment[request.environment.upper()] if request.environment else decision.environment
            
            # Step 2: Check permissions
            add_to_timeline("permission_check", "started")
            
            # Create agent context if not exists
            agent_id = f"deploy_agent_{deployment_id}"
            permissions.create_agent_context(
                agent_id=agent_id,
                agent_type="deployment_orchestrator",
            )
            
            # Check deployment permission based on environment
            deploy_permission = {
                Environment.DEVELOPMENT: Permission.DEPLOY_DEV,
                Environment.STAGING: Permission.DEPLOY_STAGING,
                Environment.PRODUCTION: Permission.DEPLOY_PRODUCTION,
            }.get(environment, Permission.DEPLOY_DEV)
            
            perm_check = permissions.check_permission(agent_id, deploy_permission)
            
            if not perm_check.allowed:
                # Need approval for elevation
                if environment == Environment.PRODUCTION and not request.skip_approval:
                    add_to_timeline("permission_check", "elevation_needed")
                else:
                    add_to_timeline("permission_check", "denied", {"reason": perm_check.reason})
                    return DeploymentResult(
                        deployment_id=deployment_id,
                        success=False,
                        state=OrchestratorState.FAILED,
                        decision=decision,
                        timeline=timeline,
                        duration_ms=self._calculate_duration(start_time),
                    )
            else:
                add_to_timeline("permission_check", "granted")
            
            # Step 3: Request approval if needed
            self._active_deployments[deployment_id] = OrchestratorState.AWAITING_APPROVAL
            
            needs_approval, approval_reason = human_override.requires_approval(
                environment=environment.value,
                change_type="deployment",
                confidence=decision.confidence,
            )
            
            if needs_approval and not request.skip_approval:
                add_to_timeline("approval", "requested", {"reason": approval_reason.value if approval_reason else "policy"})
                
                observability.log_approval_request(
                    deployment_id=deployment_id,
                    reason=approval_reason.value if approval_reason else "required by policy",
                )
                
                approval_request = human_override.request_approval(
                    deployment_id=deployment_id,
                    epic_key=request.epic_key,
                    reason=approval_reason or OverrideReason.PRODUCTION_DEPLOYMENT,
                    description=f"Deploy {decision.project_type.value} to {decision.target.value}",
                    requested_by=request.requested_by,
                    context={
                        "decision": {
                            "project_type": decision.project_type.value,
                            "target": decision.target.value,
                            "environment": environment.value,
                            "confidence": decision.confidence,
                        }
                    },
                )
                
                # Wait for approval
                approval_result = await human_override.wait_for_approval(
                    approval_request.request_id,
                )
                
                if approval_result.status == ApprovalStatus.APPROVED:
                    add_to_timeline("approval", "granted", {"by": approval_result.reviewed_by})
                    
                    # Elevate permissions for production
                    if environment == Environment.PRODUCTION:
                        permissions.elevate_for_production(
                            actor_id=agent_id,
                            approved_by=approval_result.reviewed_by or "system",
                            approval_id=approval_request.request_id,
                        )
                else:
                    add_to_timeline("approval", "denied", {
                        "status": approval_result.status.value,
                        "reason": approval_result.review_notes,
                    })
                    return DeploymentResult(
                        deployment_id=deployment_id,
                        success=False,
                        state=OrchestratorState.STOPPED,
                        decision=decision,
                        timeline=timeline,
                        duration_ms=self._calculate_duration(start_time),
                    )
            else:
                add_to_timeline("approval", "not_required")
            
            # Step 4: Create version
            add_to_timeline("versioning", "started")
            
            artifact_id = f"{request.epic_key}:{decision.project_type.value}"
            version = versioning.create_version(
                artifact_id=artifact_id,
                version_type=VersionType.SEMANTIC,
                jira_epic=request.epic_key,
            )
            
            add_to_timeline("versioning", "completed", {"version": version.version})
            
            # Step 5: Execute deployment
            self._active_deployments[deployment_id] = OrchestratorState.DEPLOYING
            add_to_timeline("deployment", "started")
            
            observability.log_deployment_start(
                deployment_id=deployment_id,
                epic_key=request.epic_key,
                target=decision.target.value,
                environment=environment.value,
            )
            
            # Create deployment config
            config = DeploymentConfig(
                decision=decision,
                tokens=request.tokens,
                files=request.files,
                health_check=HealthCheckConfig(
                    enabled=True,
                    endpoint="/health",
                    expected_status=200,
                    timeout_seconds=30,
                    retry_count=3,
                ),
                jira_config={
                    "base_url": self.jira_base_url,
                    "email": self.jira_email,
                    "api_token": self.jira_api_token,
                    "epic_key": request.epic_key,
                },
                require_approval=False,  # Already handled above
            )
            
            # Execute
            exec_result = await self.executor.execute(config)
            
            if exec_result.get("success"):
                add_to_timeline("deployment", "completed", {
                    "url": exec_result.get("url"),
                    "github_url": exec_result.get("github_url"),
                    "jira_issue": exec_result.get("jira_issue"),
                })
                
                # Update version with deployment info
                versioning.mark_deployed(
                    artifact_id=artifact_id,
                    version=version.version,
                    deployment_id=deployment_id,
                    environment=environment.value,
                    deployed_url=exec_result.get("url"),
                )
                
                # Tag with git if available
                if exec_result.get("github_url"):
                    versioning.tag_with_git(
                        artifact_id=artifact_id,
                        version=version.version,
                        git_commit="HEAD",  # Would be actual commit in real impl
                        git_tag=f"v{version.version}",
                        git_repo=exec_result.get("github_url"),
                    )
                
                observability.log_deployment_success(
                    deployment_id=deployment_id,
                    epic_key=request.epic_key,
                    url=exec_result.get("url", ""),
                    duration_ms=self._calculate_duration(start_time),
                )
                
                self._active_deployments[deployment_id] = OrchestratorState.COMPLETED
                
                return DeploymentResult(
                    deployment_id=deployment_id,
                    success=True,
                    state=OrchestratorState.COMPLETED,
                    version=version.version,
                    urls={
                        "primary": exec_result.get("url", ""),
                        "github": exec_result.get("github_url", ""),
                        "playground": exec_result.get("playground_url", ""),
                    },
                    jira_issue=exec_result.get("jira_issue"),
                    decision=decision,
                    timeline=timeline,
                    duration_ms=self._calculate_duration(start_time),
                )
            else:
                failure = exec_result.get("failure")
                add_to_timeline("deployment", "failed", {
                    "category": failure.category.value if failure else "unknown",
                    "message": failure.message if failure else "Unknown error",
                })
                
                observability.log_deployment_failure(
                    deployment_id=deployment_id,
                    epic_key=request.epic_key,
                    error=failure.message if failure else "Unknown error",
                    category=failure.category.value if failure else "unknown",
                    duration_ms=self._calculate_duration(start_time),
                )
                
                if failure and failure.rollback_performed:
                    add_to_timeline("rollback", "completed")
                    observability.log_rollback(
                        deployment_id=deployment_id,
                        epic_key=request.epic_key,
                        reason=failure.message,
                    )
                    self._active_deployments[deployment_id] = OrchestratorState.ROLLED_BACK
                else:
                    self._active_deployments[deployment_id] = OrchestratorState.FAILED
                
                return DeploymentResult(
                    deployment_id=deployment_id,
                    success=False,
                    state=self._active_deployments[deployment_id],
                    decision=decision,
                    failure=failure,
                    timeline=timeline,
                    duration_ms=self._calculate_duration(start_time),
                )
                
        except Exception as e:
            add_to_timeline("error", "exception", {"message": str(e)})
            
            observability.log_event(Event(
                event_type=EventType.AGENT_ERROR,
                severity=Severity.ERROR,
                message=f"Orchestrator error: {str(e)}",
                deployment_id=deployment_id,
                epic_key=request.epic_key,
            ))
            
            self._active_deployments[deployment_id] = OrchestratorState.FAILED
            
            return DeploymentResult(
                deployment_id=deployment_id,
                success=False,
                state=OrchestratorState.FAILED,
                timeline=timeline,
                duration_ms=self._calculate_duration(start_time),
            )
    
    async def emergency_stop(
        self,
        deployment_id: str,
        triggered_by: str,
        reason: str,
        global_stop: bool = False,
    ):
        """Trigger emergency stop"""
        stop = human_override.trigger_emergency_stop(
            deployment_id=deployment_id,
            triggered_by=triggered_by,
            reason=reason,
            global_stop=global_stop,
        )
        
        observability.log_emergency_stop(
            deployment_id=deployment_id,
            triggered_by=triggered_by,
            reason=reason,
        )
        
        if deployment_id in self._active_deployments:
            self._active_deployments[deployment_id] = OrchestratorState.STOPPED
        
        return stop
    
    def get_deployment_status(
        self,
        deployment_id: str,
    ) -> Optional[OrchestratorState]:
        """Get current status of a deployment"""
        return self._active_deployments.get(deployment_id)
    
    def get_deployment_stats(self) -> Dict[str, Any]:
        """Get deployment statistics"""
        return observability.get_deployment_stats()
    
    def get_pending_approvals(self):
        """Get all pending approval requests"""
        return human_override.get_pending_approvals()
    
    def approve_deployment(
        self,
        request_id: str,
        approved_by: str,
        notes: Optional[str] = None,
    ):
        """Approve a pending deployment"""
        return human_override.approve(request_id, approved_by, notes)
    
    def deny_deployment(
        self,
        request_id: str,
        denied_by: str,
        reason: str,
    ):
        """Deny a pending deployment"""
        return human_override.deny(request_id, denied_by, reason)
    
    def _calculate_duration(self, start_time: datetime) -> int:
        """Calculate duration in milliseconds"""
        delta = datetime.utcnow() - start_time
        return int(delta.total_seconds() * 1000)


# Create default orchestrator
orchestrator = DeploymentOrchestrator()
