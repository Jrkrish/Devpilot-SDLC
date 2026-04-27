"""
DevPilot Core Module
Enterprise-grade deployment infrastructure with full observability and control.
"""

from src.dev_pilot.core.agent_factory import AgentFactory
from src.dev_pilot.core.agentic_system import AgenticSystem

# Deployment Decision Engine
from .deployment_engine import (
    DeploymentDecisionEngine,
    DeploymentDecision,
    ProjectType,
    DeploymentTarget,
    Environment,
)

# Deployment Executor
from .deployment_executor import (
    DeploymentExecutor,
    DeploymentConfig,
    HealthCheckConfig,
    FailureContract,
    FailureCategory,
    DeploymentStatus,
    DeploymentException,
)

# Observability
from .observability import (
    ObservabilityService,
    observability,
    Event,
    EventType,
    Severity,
    Metric,
)

# Human Override
from .human_override import (
    HumanOverrideService,
    human_override,
    ApprovalRequest,
    ApprovalStatus,
    OverrideReason,
    EmergencyStop,
)

# Versioning
from .versioning import (
    ArtifactVersioningService,
    versioning,
    ArtifactVersion,
    SemanticVersion,
    VersionType,
    VersionMapping,
)

# Permissions
from .permissions import (
    PermissionBoundaryService,
    permissions,
    Permission,
    Role,
    PermissionContext,
    PermissionCheck,
    PermissionDeniedError,
    ROLE_PERMISSIONS,
)

# Orchestrator
from .orchestrator import (
    DeploymentOrchestrator,
    orchestrator,
    DeploymentRequest,
    DeploymentResult,
    OrchestratorState,
)

__all__ = [
    # Legacy
    "AgentFactory",
    "AgenticSystem",
    
    # Deployment Decision Engine
    "DeploymentDecisionEngine",
    "DeploymentDecision",
    "ProjectType",
    "DeploymentTarget",
    "Environment",
    
    # Deployment Executor
    "DeploymentExecutor",
    "DeploymentConfig",
    "HealthCheckConfig",
    "FailureContract",
    "FailureCategory",
    "DeploymentStatus",
    "DeploymentException",
    
    # Observability
    "ObservabilityService",
    "observability",
    "Event",
    "EventType",
    "Severity",
    "Metric",
    
    # Human Override
    "HumanOverrideService",
    "human_override",
    "ApprovalRequest",
    "ApprovalStatus",
    "OverrideReason",
    "EmergencyStop",
    
    # Versioning
    "ArtifactVersioningService",
    "versioning",
    "ArtifactVersion",
    "SemanticVersion",
    "VersionType",
    "VersionMapping",
    
    # Permissions
    "PermissionBoundaryService",
    "permissions",
    "Permission",
    "Role",
    "PermissionContext",
    "PermissionCheck",
    "PermissionDeniedError",
    "ROLE_PERMISSIONS",
    
    # Orchestrator
    "DeploymentOrchestrator",
    "orchestrator",
    "DeploymentRequest",
    "DeploymentResult",
    "OrchestratorState",
]
