"""
Observability & Logging System
Provides structured logging, metrics, and audit trail for all deployment operations.
"""

import json
import logging
from datetime import datetime
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field, asdict
from enum import Enum
from pathlib import Path
import threading

# Configure structured logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s | %(levelname)s | %(name)s | %(message)s'
)


class EventType(Enum):
    # Deployment events
    DEPLOYMENT_STARTED = "deployment.started"
    DEPLOYMENT_SUCCEEDED = "deployment.succeeded"
    DEPLOYMENT_FAILED = "deployment.failed"
    DEPLOYMENT_ROLLED_BACK = "deployment.rolled_back"
    
    # CI/CD events
    CI_STARTED = "ci.started"
    CI_PASSED = "ci.passed"
    CI_FAILED = "ci.failed"
    
    # Health check events
    HEALTH_CHECK_STARTED = "health_check.started"
    HEALTH_CHECK_PASSED = "health_check.passed"
    HEALTH_CHECK_FAILED = "health_check.failed"
    
    # Jira events
    JIRA_ISSUE_CREATED = "jira.issue_created"
    JIRA_ISSUE_UPDATED = "jira.issue_updated"
    JIRA_TRANSITION = "jira.transition"
    
    # Agent events
    AGENT_DECISION = "agent.decision"
    AGENT_ACTION = "agent.action"
    AGENT_ERROR = "agent.error"
    
    # Human override events
    APPROVAL_REQUESTED = "approval.requested"
    APPROVAL_GRANTED = "approval.granted"
    APPROVAL_DENIED = "approval.denied"
    EMERGENCY_STOP = "emergency.stop"


class Severity(Enum):
    DEBUG = "debug"
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


@dataclass
class Event:
    """Structured event for observability"""
    event_type: EventType
    severity: Severity
    message: str
    timestamp: datetime = field(default_factory=datetime.utcnow)
    deployment_id: Optional[str] = None
    epic_key: Optional[str] = None
    agent_id: Optional[str] = None
    data: Dict[str, Any] = field(default_factory=dict)
    duration_ms: Optional[int] = None
    trace_id: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "event_type": self.event_type.value,
            "severity": self.severity.value,
            "message": self.message,
            "timestamp": self.timestamp.isoformat(),
            "deployment_id": self.deployment_id,
            "epic_key": self.epic_key,
            "agent_id": self.agent_id,
            "data": self.data,
            "duration_ms": self.duration_ms,
            "trace_id": self.trace_id,
        }
    
    def to_json(self) -> str:
        return json.dumps(self.to_dict())


@dataclass
class Metric:
    """Metric for monitoring"""
    name: str
    value: float
    unit: str
    timestamp: datetime = field(default_factory=datetime.utcnow)
    labels: Dict[str, str] = field(default_factory=dict)


class ObservabilityService:
    """
    Central observability service for DevPilot.
    Handles logging, metrics, and audit trail.
    """
    
    def __init__(self, log_dir: Optional[Path] = None):
        self.logger = logging.getLogger("devpilot.observability")
        self.events: List[Event] = []
        self.metrics: List[Metric] = []
        self.log_dir = log_dir or Path("logs")
        self.log_dir.mkdir(exist_ok=True)
        self._lock = threading.Lock()
        
        # Metrics aggregation
        self._deployment_counts = {
            "total": 0,
            "succeeded": 0,
            "failed": 0,
            "rolled_back": 0,
        }
        self._avg_deployment_time_ms = 0
    
    def log_event(self, event: Event):
        """Log a structured event"""
        with self._lock:
            self.events.append(event)
            
            # Update metrics based on event type
            self._update_metrics_from_event(event)
        
        # Log to standard logger
        log_level = getattr(logging, event.severity.value.upper(), logging.INFO)
        self.logger.log(log_level, f"[{event.event_type.value}] {event.message}")
        
        # Write to file
        self._write_to_file(event)
    
    def log_deployment_start(
        self,
        deployment_id: str,
        epic_key: str,
        target: str,
        environment: str,
    ):
        """Log deployment start"""
        self.log_event(Event(
            event_type=EventType.DEPLOYMENT_STARTED,
            severity=Severity.INFO,
            message=f"Deployment {deployment_id} started for {epic_key}",
            deployment_id=deployment_id,
            epic_key=epic_key,
            data={
                "target": target,
                "environment": environment,
            }
        ))
        self._deployment_counts["total"] += 1
    
    def log_deployment_success(
        self,
        deployment_id: str,
        epic_key: str,
        url: str,
        duration_ms: int,
    ):
        """Log successful deployment"""
        self.log_event(Event(
            event_type=EventType.DEPLOYMENT_SUCCEEDED,
            severity=Severity.INFO,
            message=f"Deployment {deployment_id} succeeded",
            deployment_id=deployment_id,
            epic_key=epic_key,
            duration_ms=duration_ms,
            data={"url": url}
        ))
        self._deployment_counts["succeeded"] += 1
        self._update_avg_deployment_time(duration_ms)
    
    def log_deployment_failure(
        self,
        deployment_id: str,
        epic_key: str,
        error: str,
        category: str,
        duration_ms: int,
    ):
        """Log failed deployment"""
        self.log_event(Event(
            event_type=EventType.DEPLOYMENT_FAILED,
            severity=Severity.ERROR,
            message=f"Deployment {deployment_id} failed: {error}",
            deployment_id=deployment_id,
            epic_key=epic_key,
            duration_ms=duration_ms,
            data={
                "error": error,
                "category": category,
            }
        ))
        self._deployment_counts["failed"] += 1
    
    def log_rollback(
        self,
        deployment_id: str,
        epic_key: str,
        reason: str,
    ):
        """Log rollback event"""
        self.log_event(Event(
            event_type=EventType.DEPLOYMENT_ROLLED_BACK,
            severity=Severity.WARNING,
            message=f"Deployment {deployment_id} rolled back: {reason}",
            deployment_id=deployment_id,
            epic_key=epic_key,
            data={"reason": reason}
        ))
        self._deployment_counts["rolled_back"] += 1
    
    def log_ci_event(
        self,
        deployment_id: str,
        passed: bool,
        checks: List[Dict[str, Any]],
        duration_ms: int,
    ):
        """Log CI/CD check results"""
        event_type = EventType.CI_PASSED if passed else EventType.CI_FAILED
        severity = Severity.INFO if passed else Severity.ERROR
        
        self.log_event(Event(
            event_type=event_type,
            severity=severity,
            message=f"CI checks {'passed' if passed else 'failed'}",
            deployment_id=deployment_id,
            duration_ms=duration_ms,
            data={"checks": checks}
        ))
    
    def log_health_check(
        self,
        deployment_id: str,
        passed: bool,
        url: str,
        attempts: int,
    ):
        """Log health check result"""
        event_type = EventType.HEALTH_CHECK_PASSED if passed else EventType.HEALTH_CHECK_FAILED
        severity = Severity.INFO if passed else Severity.ERROR
        
        self.log_event(Event(
            event_type=event_type,
            severity=severity,
            message=f"Health check {'passed' if passed else 'failed'} after {attempts} attempts",
            deployment_id=deployment_id,
            data={
                "url": url,
                "attempts": attempts,
            }
        ))
    
    def log_jira_update(
        self,
        epic_key: str,
        action: str,
        issue_key: Optional[str] = None,
    ):
        """Log Jira update"""
        self.log_event(Event(
            event_type=EventType.JIRA_ISSUE_UPDATED,
            severity=Severity.INFO,
            message=f"Jira updated: {action}",
            epic_key=epic_key,
            data={
                "action": action,
                "issue_key": issue_key,
            }
        ))
    
    def log_agent_decision(
        self,
        agent_id: str,
        decision: str,
        confidence: float,
        inputs: Dict[str, Any],
    ):
        """Log agent decision for audit"""
        self.log_event(Event(
            event_type=EventType.AGENT_DECISION,
            severity=Severity.INFO,
            message=f"Agent {agent_id} decided: {decision}",
            agent_id=agent_id,
            data={
                "decision": decision,
                "confidence": confidence,
                "inputs": inputs,
            }
        ))
    
    def log_approval_request(
        self,
        deployment_id: str,
        reason: str,
    ):
        """Log when manual approval is requested"""
        self.log_event(Event(
            event_type=EventType.APPROVAL_REQUESTED,
            severity=Severity.WARNING,
            message=f"Manual approval requested for {deployment_id}",
            deployment_id=deployment_id,
            data={"reason": reason}
        ))
    
    def log_emergency_stop(
        self,
        deployment_id: str,
        triggered_by: str,
        reason: str,
    ):
        """Log emergency stop"""
        self.log_event(Event(
            event_type=EventType.EMERGENCY_STOP,
            severity=Severity.CRITICAL,
            message=f"EMERGENCY STOP triggered for {deployment_id}",
            deployment_id=deployment_id,
            data={
                "triggered_by": triggered_by,
                "reason": reason,
            }
        ))
    
    def record_metric(
        self,
        name: str,
        value: float,
        unit: str,
        labels: Optional[Dict[str, str]] = None,
    ):
        """Record a metric"""
        metric = Metric(
            name=name,
            value=value,
            unit=unit,
            labels=labels or {},
        )
        with self._lock:
            self.metrics.append(metric)
    
    def get_deployment_stats(self) -> Dict[str, Any]:
        """Get deployment statistics"""
        return {
            "total_deployments": self._deployment_counts["total"],
            "succeeded": self._deployment_counts["succeeded"],
            "failed": self._deployment_counts["failed"],
            "rolled_back": self._deployment_counts["rolled_back"],
            "success_rate": (
                self._deployment_counts["succeeded"] / self._deployment_counts["total"]
                if self._deployment_counts["total"] > 0 else 0
            ),
            "avg_deployment_time_ms": self._avg_deployment_time_ms,
        }
    
    def get_recent_events(
        self,
        limit: int = 100,
        event_types: Optional[List[EventType]] = None,
        severity: Optional[Severity] = None,
    ) -> List[Event]:
        """Get recent events with optional filtering"""
        events = self.events[-limit * 2:]  # Get more for filtering
        
        if event_types:
            events = [e for e in events if e.event_type in event_types]
        
        if severity:
            events = [e for e in events if e.severity == severity]
        
        return events[-limit:]
    
    def get_deployment_timeline(
        self,
        deployment_id: str,
    ) -> List[Event]:
        """Get all events for a specific deployment"""
        return [e for e in self.events if e.deployment_id == deployment_id]
    
    def export_audit_log(
        self,
        start_date: Optional[datetime] = None,
        end_date: Optional[datetime] = None,
    ) -> List[Dict[str, Any]]:
        """Export audit log for compliance"""
        events = self.events
        
        if start_date:
            events = [e for e in events if e.timestamp >= start_date]
        if end_date:
            events = [e for e in events if e.timestamp <= end_date]
        
        return [e.to_dict() for e in events]
    
    def _update_metrics_from_event(self, event: Event):
        """Update internal metrics from event"""
        if event.duration_ms:
            self.record_metric(
                f"deployment.{event.event_type.value}.duration",
                event.duration_ms,
                "milliseconds",
                {"deployment_id": event.deployment_id or "unknown"}
            )
    
    def _update_avg_deployment_time(self, duration_ms: int):
        """Update average deployment time"""
        succeeded = self._deployment_counts["succeeded"]
        if succeeded == 1:
            self._avg_deployment_time_ms = duration_ms
        else:
            self._avg_deployment_time_ms = (
                (self._avg_deployment_time_ms * (succeeded - 1) + duration_ms)
                / succeeded
            )
    
    def _write_to_file(self, event: Event):
        """Write event to log file"""
        try:
            date_str = event.timestamp.strftime("%Y-%m-%d")
            log_file = self.log_dir / f"devpilot-{date_str}.jsonl"
            
            with open(log_file, "a") as f:
                f.write(event.to_json() + "\n")
        except Exception as e:
            self.logger.error(f"Failed to write log: {e}")


# Singleton instance
observability = ObservabilityService()
