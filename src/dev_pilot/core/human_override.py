"""
Human Override & Approval System
Provides approval gates, emergency stops, and manual intervention points.
"""

import asyncio
import uuid
from datetime import datetime, timedelta
from typing import Dict, Optional, Callable, Any, List
from dataclasses import dataclass, field
from enum import Enum
import threading


class ApprovalStatus(Enum):
    PENDING = "pending"
    APPROVED = "approved"
    DENIED = "denied"
    EXPIRED = "expired"
    BYPASSED = "bypassed"  # For emergency overrides


class OverrideReason(Enum):
    PRODUCTION_DEPLOYMENT = "production_deployment"
    HIGH_RISK_CHANGE = "high_risk_change"
    SECURITY_REVIEW = "security_review"
    COMPLIANCE_REQUIREMENT = "compliance_requirement"
    MANUAL_OVERRIDE = "manual_override"


@dataclass
class ApprovalRequest:
    """A request for human approval"""
    request_id: str
    deployment_id: str
    epic_key: str
    reason: OverrideReason
    description: str
    requested_by: str
    requested_at: datetime
    expires_at: datetime
    status: ApprovalStatus = ApprovalStatus.PENDING
    reviewed_by: Optional[str] = None
    reviewed_at: Optional[datetime] = None
    review_notes: Optional[str] = None
    context: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "request_id": self.request_id,
            "deployment_id": self.deployment_id,
            "epic_key": self.epic_key,
            "reason": self.reason.value,
            "description": self.description,
            "requested_by": self.requested_by,
            "requested_at": self.requested_at.isoformat(),
            "expires_at": self.expires_at.isoformat(),
            "status": self.status.value,
            "reviewed_by": self.reviewed_by,
            "reviewed_at": self.reviewed_at.isoformat() if self.reviewed_at else None,
            "review_notes": self.review_notes,
            "context": self.context,
        }


@dataclass
class EmergencyStop:
    """Emergency stop record"""
    stop_id: str
    deployment_id: str
    triggered_by: str
    triggered_at: datetime
    reason: str
    affected_deployments: List[str] = field(default_factory=list)
    resolved: bool = False
    resolved_by: Optional[str] = None
    resolved_at: Optional[datetime] = None


class HumanOverrideService:
    """
    Manages human intervention points in the deployment pipeline.
    """
    
    def __init__(
        self,
        default_timeout_minutes: int = 60,
        require_production_approval: bool = True,
    ):
        self.default_timeout_minutes = default_timeout_minutes
        self.require_production_approval = require_production_approval
        
        self._pending_approvals: Dict[str, ApprovalRequest] = {}
        self._approval_history: List[ApprovalRequest] = []
        self._emergency_stops: Dict[str, EmergencyStop] = {}
        self._global_emergency_stop = False
        self._callbacks: Dict[str, Callable] = {}
        self._lock = threading.Lock()
    
    def requires_approval(
        self,
        environment: str,
        change_type: str,
        confidence: float,
    ) -> tuple[bool, Optional[OverrideReason]]:
        """
        Determine if an action requires human approval.
        
        Returns:
            (requires_approval, reason)
        """
        # Production always requires approval if configured
        if environment == "production" and self.require_production_approval:
            return True, OverrideReason.PRODUCTION_DEPLOYMENT
        
        # Low confidence decisions need approval
        if confidence < 0.7:
            return True, OverrideReason.HIGH_RISK_CHANGE
        
        # Security-related changes need approval
        if "security" in change_type.lower():
            return True, OverrideReason.SECURITY_REVIEW
        
        return False, None
    
    def request_approval(
        self,
        deployment_id: str,
        epic_key: str,
        reason: OverrideReason,
        description: str,
        requested_by: str = "system",
        timeout_minutes: Optional[int] = None,
        context: Optional[Dict[str, Any]] = None,
    ) -> ApprovalRequest:
        """Request human approval for an action"""
        timeout = timeout_minutes or self.default_timeout_minutes
        
        request = ApprovalRequest(
            request_id=str(uuid.uuid4()),
            deployment_id=deployment_id,
            epic_key=epic_key,
            reason=reason,
            description=description,
            requested_by=requested_by,
            requested_at=datetime.utcnow(),
            expires_at=datetime.utcnow() + timedelta(minutes=timeout),
            context=context or {},
        )
        
        with self._lock:
            self._pending_approvals[request.request_id] = request
        
        # Trigger notification callback if registered
        if "on_approval_request" in self._callbacks:
            self._callbacks["on_approval_request"](request)
        
        return request
    
    async def wait_for_approval(
        self,
        request_id: str,
        poll_interval: float = 5.0,
    ) -> ApprovalRequest:
        """Wait for an approval to be granted or denied"""
        while True:
            with self._lock:
                request = self._pending_approvals.get(request_id)
                if not request:
                    # Check history
                    for r in self._approval_history:
                        if r.request_id == request_id:
                            return r
                    raise ValueError(f"Approval request {request_id} not found")
                
                # Check if expired
                if datetime.utcnow() > request.expires_at:
                    request.status = ApprovalStatus.EXPIRED
                    self._approval_history.append(request)
                    del self._pending_approvals[request_id]
                    return request
                
                # Check if resolved
                if request.status != ApprovalStatus.PENDING:
                    self._approval_history.append(request)
                    del self._pending_approvals[request_id]
                    return request
            
            await asyncio.sleep(poll_interval)
    
    def approve(
        self,
        request_id: str,
        approved_by: str,
        notes: Optional[str] = None,
    ) -> ApprovalRequest:
        """Approve a pending request"""
        with self._lock:
            request = self._pending_approvals.get(request_id)
            if not request:
                raise ValueError(f"Approval request {request_id} not found")
            
            request.status = ApprovalStatus.APPROVED
            request.reviewed_by = approved_by
            request.reviewed_at = datetime.utcnow()
            request.review_notes = notes
            
            self._approval_history.append(request)
            del self._pending_approvals[request_id]
            
            # Trigger callback
            if "on_approval_granted" in self._callbacks:
                self._callbacks["on_approval_granted"](request)
            
            return request
    
    def deny(
        self,
        request_id: str,
        denied_by: str,
        reason: str,
    ) -> ApprovalRequest:
        """Deny a pending request"""
        with self._lock:
            request = self._pending_approvals.get(request_id)
            if not request:
                raise ValueError(f"Approval request {request_id} not found")
            
            request.status = ApprovalStatus.DENIED
            request.reviewed_by = denied_by
            request.reviewed_at = datetime.utcnow()
            request.review_notes = reason
            
            self._approval_history.append(request)
            del self._pending_approvals[request_id]
            
            # Trigger callback
            if "on_approval_denied" in self._callbacks:
                self._callbacks["on_approval_denied"](request)
            
            return request
    
    def trigger_emergency_stop(
        self,
        deployment_id: str,
        triggered_by: str,
        reason: str,
        global_stop: bool = False,
    ) -> EmergencyStop:
        """
        Trigger an emergency stop.
        Can be deployment-specific or global.
        """
        stop = EmergencyStop(
            stop_id=str(uuid.uuid4()),
            deployment_id=deployment_id,
            triggered_by=triggered_by,
            triggered_at=datetime.utcnow(),
            reason=reason,
        )
        
        with self._lock:
            self._emergency_stops[stop.stop_id] = stop
            
            if global_stop:
                self._global_emergency_stop = True
                # Cancel all pending approvals
                for req_id, request in list(self._pending_approvals.items()):
                    request.status = ApprovalStatus.DENIED
                    request.review_notes = f"Emergency stop: {reason}"
                    stop.affected_deployments.append(request.deployment_id)
                    self._approval_history.append(request)
                self._pending_approvals.clear()
        
        # Trigger callback
        if "on_emergency_stop" in self._callbacks:
            self._callbacks["on_emergency_stop"](stop)
        
        return stop
    
    def resolve_emergency_stop(
        self,
        stop_id: str,
        resolved_by: str,
    ) -> EmergencyStop:
        """Resolve an emergency stop"""
        with self._lock:
            stop = self._emergency_stops.get(stop_id)
            if not stop:
                raise ValueError(f"Emergency stop {stop_id} not found")
            
            stop.resolved = True
            stop.resolved_by = resolved_by
            stop.resolved_at = datetime.utcnow()
            
            # Clear global stop if this was the last one
            active_stops = [s for s in self._emergency_stops.values() if not s.resolved]
            if not active_stops:
                self._global_emergency_stop = False
        
        return stop
    
    def is_blocked(self, deployment_id: Optional[str] = None) -> tuple[bool, Optional[str]]:
        """
        Check if deployments are blocked.
        
        Returns:
            (is_blocked, reason)
        """
        with self._lock:
            if self._global_emergency_stop:
                return True, "Global emergency stop is active"
            
            if deployment_id:
                for stop in self._emergency_stops.values():
                    if not stop.resolved and stop.deployment_id == deployment_id:
                        return True, f"Emergency stop: {stop.reason}"
        
        return False, None
    
    def get_pending_approvals(self) -> List[ApprovalRequest]:
        """Get all pending approval requests"""
        with self._lock:
            return list(self._pending_approvals.values())
    
    def get_approval_history(
        self,
        limit: int = 100,
        epic_key: Optional[str] = None,
    ) -> List[ApprovalRequest]:
        """Get approval history"""
        history = self._approval_history[-limit * 2:]
        
        if epic_key:
            history = [r for r in history if r.epic_key == epic_key]
        
        return history[-limit:]
    
    def get_active_emergency_stops(self) -> List[EmergencyStop]:
        """Get all active (unresolved) emergency stops"""
        with self._lock:
            return [s for s in self._emergency_stops.values() if not s.resolved]
    
    def register_callback(self, event: str, callback: Callable):
        """
        Register a callback for events.
        
        Events:
            - on_approval_request
            - on_approval_granted
            - on_approval_denied
            - on_emergency_stop
        """
        self._callbacks[event] = callback
    
    def bypass_for_testing(
        self,
        request_id: str,
        bypass_reason: str,
    ) -> ApprovalRequest:
        """
        Bypass approval for testing purposes.
        This should be disabled in production.
        """
        import os
        if os.getenv("ENVIRONMENT", "development") == "production":
            raise PermissionError("Approval bypass is not allowed in production")
        
        with self._lock:
            request = self._pending_approvals.get(request_id)
            if not request:
                raise ValueError(f"Approval request {request_id} not found")
            
            request.status = ApprovalStatus.BYPASSED
            request.reviewed_by = "TESTING_BYPASS"
            request.reviewed_at = datetime.utcnow()
            request.review_notes = bypass_reason
            
            self._approval_history.append(request)
            del self._pending_approvals[request_id]
            
            return request


# Singleton instance
human_override = HumanOverrideService()
