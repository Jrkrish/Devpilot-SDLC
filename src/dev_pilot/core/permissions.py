"""
Permission Boundary System
Defines and enforces what agents can and cannot do.
"""

from typing import Dict, List, Optional, Set, Any
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime


class Permission(Enum):
    """Individual permissions that can be granted"""
    # File operations
    FILE_READ = "file:read"
    FILE_WRITE = "file:write"
    FILE_DELETE = "file:delete"
    FILE_CREATE = "file:create"
    
    # Git operations
    GIT_READ = "git:read"
    GIT_COMMIT = "git:commit"
    GIT_PUSH = "git:push"
    GIT_BRANCH_CREATE = "git:branch:create"
    GIT_BRANCH_DELETE = "git:branch:delete"
    GIT_TAG = "git:tag"
    
    # Deployment operations
    DEPLOY_DEV = "deploy:dev"
    DEPLOY_STAGING = "deploy:staging"
    DEPLOY_PRODUCTION = "deploy:production"
    DEPLOY_ROLLBACK = "deploy:rollback"
    
    # Jira operations
    JIRA_READ = "jira:read"
    JIRA_CREATE = "jira:create"
    JIRA_UPDATE = "jira:update"
    JIRA_TRANSITION = "jira:transition"
    JIRA_DELETE = "jira:delete"
    
    # External service operations
    GITHUB_API = "github:api"
    HUGGINGFACE_API = "huggingface:api"
    EXTERNAL_HTTP = "external:http"
    
    # Agent operations
    AGENT_SPAWN = "agent:spawn"
    AGENT_CONFIGURE = "agent:configure"
    AGENT_OVERRIDE = "agent:override"
    
    # System operations
    SYSTEM_CONFIG_READ = "system:config:read"
    SYSTEM_CONFIG_WRITE = "system:config:write"
    SYSTEM_LOGS_READ = "system:logs:read"
    SYSTEM_METRICS_READ = "system:metrics:read"


class Role(Enum):
    """Predefined roles with permission sets"""
    VIEWER = "viewer"
    DEVELOPER = "developer"
    DEPLOYER = "deployer"
    ADMIN = "admin"
    AGENT = "agent"
    CI_SYSTEM = "ci_system"


# Default permissions per role
ROLE_PERMISSIONS: Dict[Role, Set[Permission]] = {
    Role.VIEWER: {
        Permission.FILE_READ,
        Permission.GIT_READ,
        Permission.JIRA_READ,
        Permission.SYSTEM_LOGS_READ,
        Permission.SYSTEM_METRICS_READ,
    },
    Role.DEVELOPER: {
        Permission.FILE_READ,
        Permission.FILE_WRITE,
        Permission.FILE_CREATE,
        Permission.GIT_READ,
        Permission.GIT_COMMIT,
        Permission.GIT_PUSH,
        Permission.GIT_BRANCH_CREATE,
        Permission.JIRA_READ,
        Permission.JIRA_CREATE,
        Permission.JIRA_UPDATE,
        Permission.DEPLOY_DEV,
        Permission.GITHUB_API,
        Permission.HUGGINGFACE_API,
    },
    Role.DEPLOYER: {
        Permission.FILE_READ,
        Permission.GIT_READ,
        Permission.GIT_PUSH,
        Permission.GIT_TAG,
        Permission.JIRA_READ,
        Permission.JIRA_UPDATE,
        Permission.JIRA_TRANSITION,
        Permission.DEPLOY_DEV,
        Permission.DEPLOY_STAGING,
        Permission.DEPLOY_PRODUCTION,
        Permission.DEPLOY_ROLLBACK,
        Permission.GITHUB_API,
        Permission.HUGGINGFACE_API,
    },
    Role.ADMIN: set(Permission),  # All permissions
    Role.AGENT: {
        Permission.FILE_READ,
        Permission.FILE_WRITE,
        Permission.FILE_CREATE,
        Permission.GIT_READ,
        Permission.GIT_COMMIT,
        Permission.GIT_PUSH,
        Permission.GIT_BRANCH_CREATE,
        Permission.JIRA_READ,
        Permission.JIRA_CREATE,
        Permission.JIRA_UPDATE,
        Permission.JIRA_TRANSITION,
        Permission.DEPLOY_DEV,
        Permission.DEPLOY_STAGING,  # No production by default
        Permission.GITHUB_API,
        Permission.HUGGINGFACE_API,
        Permission.AGENT_SPAWN,
        Permission.SYSTEM_LOGS_READ,
    },
    Role.CI_SYSTEM: {
        Permission.FILE_READ,
        Permission.GIT_READ,
        Permission.GIT_COMMIT,
        Permission.GIT_PUSH,
        Permission.GIT_TAG,
        Permission.JIRA_READ,
        Permission.JIRA_UPDATE,
        Permission.DEPLOY_DEV,
        Permission.DEPLOY_STAGING,
        Permission.GITHUB_API,
        Permission.HUGGINGFACE_API,
    },
}


@dataclass
class PermissionContext:
    """Context for permission evaluation"""
    actor_id: str
    actor_type: str  # "user", "agent", "system"
    roles: List[Role]
    explicit_permissions: Set[Permission] = field(default_factory=set)
    denied_permissions: Set[Permission] = field(default_factory=set)
    resource_scope: Optional[str] = None  # e.g., "project:myproject"
    time_limited: bool = False
    expires_at: Optional[datetime] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class PermissionCheck:
    """Result of a permission check"""
    allowed: bool
    permission: Permission
    actor_id: str
    reason: str
    checked_at: datetime = field(default_factory=datetime.utcnow)


class PermissionDeniedError(Exception):
    """Raised when a permission check fails"""
    def __init__(self, permission: Permission, actor_id: str, reason: str):
        self.permission = permission
        self.actor_id = actor_id
        self.reason = reason
        super().__init__(f"Permission denied: {permission.value} for {actor_id} - {reason}")


class PermissionBoundaryService:
    """
    Manages permission boundaries for agents and users.
    """
    
    def __init__(self):
        self._contexts: Dict[str, PermissionContext] = {}
        self._audit_log: List[PermissionCheck] = []
        self._global_denied: Set[Permission] = set()
        self._resource_permissions: Dict[str, Dict[str, Set[Permission]]] = {}
    
    def create_context(
        self,
        actor_id: str,
        actor_type: str,
        roles: List[Role],
        explicit_permissions: Optional[Set[Permission]] = None,
        denied_permissions: Optional[Set[Permission]] = None,
        resource_scope: Optional[str] = None,
        time_limited: bool = False,
        expires_at: Optional[datetime] = None,
    ) -> PermissionContext:
        """Create a permission context for an actor"""
        context = PermissionContext(
            actor_id=actor_id,
            actor_type=actor_type,
            roles=roles,
            explicit_permissions=explicit_permissions or set(),
            denied_permissions=denied_permissions or set(),
            resource_scope=resource_scope,
            time_limited=time_limited,
            expires_at=expires_at,
        )
        
        self._contexts[actor_id] = context
        return context
    
    def check_permission(
        self,
        actor_id: str,
        permission: Permission,
        resource: Optional[str] = None,
    ) -> PermissionCheck:
        """
        Check if an actor has a specific permission.
        Does not raise, returns result.
        """
        context = self._contexts.get(actor_id)
        
        if not context:
            result = PermissionCheck(
                allowed=False,
                permission=permission,
                actor_id=actor_id,
                reason="No permission context found",
            )
            self._audit_log.append(result)
            return result
        
        # Check time limit
        if context.time_limited and context.expires_at:
            if datetime.utcnow() > context.expires_at:
                result = PermissionCheck(
                    allowed=False,
                    permission=permission,
                    actor_id=actor_id,
                    reason="Permission context has expired",
                )
                self._audit_log.append(result)
                return result
        
        # Check global denials
        if permission in self._global_denied:
            result = PermissionCheck(
                allowed=False,
                permission=permission,
                actor_id=actor_id,
                reason="Permission globally denied",
            )
            self._audit_log.append(result)
            return result
        
        # Check explicit denials
        if permission in context.denied_permissions:
            result = PermissionCheck(
                allowed=False,
                permission=permission,
                actor_id=actor_id,
                reason="Permission explicitly denied for actor",
            )
            self._audit_log.append(result)
            return result
        
        # Check explicit grants
        if permission in context.explicit_permissions:
            result = PermissionCheck(
                allowed=True,
                permission=permission,
                actor_id=actor_id,
                reason="Permission explicitly granted",
            )
            self._audit_log.append(result)
            return result
        
        # Check resource-specific permissions
        if resource:
            resource_perms = self._resource_permissions.get(resource, {}).get(actor_id, set())
            if permission in resource_perms:
                result = PermissionCheck(
                    allowed=True,
                    permission=permission,
                    actor_id=actor_id,
                    reason=f"Permission granted for resource {resource}",
                )
                self._audit_log.append(result)
                return result
        
        # Check role-based permissions
        for role in context.roles:
            role_perms = ROLE_PERMISSIONS.get(role, set())
            if permission in role_perms:
                result = PermissionCheck(
                    allowed=True,
                    permission=permission,
                    actor_id=actor_id,
                    reason=f"Permission granted via role {role.value}",
                )
                self._audit_log.append(result)
                return result
        
        # Default deny
        result = PermissionCheck(
            allowed=False,
            permission=permission,
            actor_id=actor_id,
            reason="Permission not granted by any role or explicit grant",
        )
        self._audit_log.append(result)
        return result
    
    def require_permission(
        self,
        actor_id: str,
        permission: Permission,
        resource: Optional[str] = None,
    ):
        """
        Check permission and raise if not allowed.
        Use this as a guard in functions.
        """
        result = self.check_permission(actor_id, permission, resource)
        if not result.allowed:
            raise PermissionDeniedError(permission, actor_id, result.reason)
    
    def grant_permission(
        self,
        actor_id: str,
        permission: Permission,
    ):
        """Grant an explicit permission to an actor"""
        context = self._contexts.get(actor_id)
        if not context:
            raise ValueError(f"No context for actor {actor_id}")
        
        context.explicit_permissions.add(permission)
        context.denied_permissions.discard(permission)
    
    def deny_permission(
        self,
        actor_id: str,
        permission: Permission,
    ):
        """Explicitly deny a permission to an actor"""
        context = self._contexts.get(actor_id)
        if not context:
            raise ValueError(f"No context for actor {actor_id}")
        
        context.denied_permissions.add(permission)
        context.explicit_permissions.discard(permission)
    
    def grant_resource_permission(
        self,
        actor_id: str,
        resource: str,
        permission: Permission,
    ):
        """Grant permission for a specific resource"""
        if resource not in self._resource_permissions:
            self._resource_permissions[resource] = {}
        if actor_id not in self._resource_permissions[resource]:
            self._resource_permissions[resource][actor_id] = set()
        
        self._resource_permissions[resource][actor_id].add(permission)
    
    def global_deny(self, permission: Permission):
        """Globally deny a permission (emergency brake)"""
        self._global_denied.add(permission)
    
    def global_allow(self, permission: Permission):
        """Remove global denial"""
        self._global_denied.discard(permission)
    
    def add_role(self, actor_id: str, role: Role):
        """Add a role to an actor"""
        context = self._contexts.get(actor_id)
        if not context:
            raise ValueError(f"No context for actor {actor_id}")
        
        if role not in context.roles:
            context.roles.append(role)
    
    def remove_role(self, actor_id: str, role: Role):
        """Remove a role from an actor"""
        context = self._contexts.get(actor_id)
        if not context:
            raise ValueError(f"No context for actor {actor_id}")
        
        if role in context.roles:
            context.roles.remove(role)
    
    def get_effective_permissions(
        self,
        actor_id: str,
    ) -> Set[Permission]:
        """Get all effective permissions for an actor"""
        context = self._contexts.get(actor_id)
        if not context:
            return set()
        
        # Start with role permissions
        permissions = set()
        for role in context.roles:
            permissions.update(ROLE_PERMISSIONS.get(role, set()))
        
        # Add explicit grants
        permissions.update(context.explicit_permissions)
        
        # Remove denials
        permissions -= context.denied_permissions
        permissions -= self._global_denied
        
        return permissions
    
    def get_audit_log(
        self,
        actor_id: Optional[str] = None,
        permission: Optional[Permission] = None,
        allowed_only: Optional[bool] = None,
        limit: int = 100,
    ) -> List[PermissionCheck]:
        """Get permission check audit log"""
        log = self._audit_log[-limit * 2:]
        
        if actor_id:
            log = [c for c in log if c.actor_id == actor_id]
        if permission:
            log = [c for c in log if c.permission == permission]
        if allowed_only is not None:
            log = [c for c in log if c.allowed == allowed_only]
        
        return log[-limit:]
    
    def create_agent_context(
        self,
        agent_id: str,
        agent_type: str,
        additional_permissions: Optional[Set[Permission]] = None,
        denied_permissions: Optional[Set[Permission]] = None,
    ) -> PermissionContext:
        """
        Create a standard context for an AI agent.
        Agents get limited permissions by default.
        """
        # Default denied for agents: production deploy, destructive operations
        default_denied = {
            Permission.DEPLOY_PRODUCTION,
            Permission.FILE_DELETE,
            Permission.GIT_BRANCH_DELETE,
            Permission.JIRA_DELETE,
            Permission.SYSTEM_CONFIG_WRITE,
        }
        
        if denied_permissions:
            default_denied.update(denied_permissions)
        
        return self.create_context(
            actor_id=agent_id,
            actor_type="agent",
            roles=[Role.AGENT],
            explicit_permissions=additional_permissions,
            denied_permissions=default_denied,
            metadata={"agent_type": agent_type},
        )
    
    def elevate_for_production(
        self,
        actor_id: str,
        approved_by: str,
        approval_id: str,
    ):
        """
        Temporarily elevate permissions for production deployment.
        Requires prior approval.
        """
        context = self._contexts.get(actor_id)
        if not context:
            raise ValueError(f"No context for actor {actor_id}")
        
        context.denied_permissions.discard(Permission.DEPLOY_PRODUCTION)
        context.explicit_permissions.add(Permission.DEPLOY_PRODUCTION)
        context.metadata["production_approved_by"] = approved_by
        context.metadata["production_approval_id"] = approval_id


# Singleton instance
permissions = PermissionBoundaryService()
