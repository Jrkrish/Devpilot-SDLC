"""
POML Execution Persistence
Stores and retrieves execution history, prompts, and outputs.

This enables:
- Audit trail of all LLM interactions
- Prompt versioning and tracking
- Output analysis and scoring
- Jira integration with version references
"""

from typing import Dict, List, Optional, Any
from dataclasses import dataclass, field, asdict
from datetime import datetime
from enum import Enum
import json
import hashlib
from pathlib import Path
from loguru import logger


class ExecutionStatus(str, Enum):
    """Status of execution."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    VALIDATION_FAILED = "validation_failed"


@dataclass
class PromptVersion:
    """
    Versioned prompt record.
    
    Each prompt has a version hash based on its content.
    This allows tracking which version was used for each execution.
    """
    prompt_id: str
    version: str  # Semantic version e.g., "1.0.0"
    content_hash: str  # SHA256 of template content
    template: str
    created_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    
    @classmethod
    def from_template(cls, prompt_id: str, template: str, version: str = "1.0.0") -> "PromptVersion":
        """Create a version record from a template."""
        content_hash = hashlib.sha256(template.encode()).hexdigest()[:16]
        return cls(
            prompt_id=prompt_id,
            version=version,
            content_hash=content_hash,
            template=template
        )
    
    @property
    def version_tag(self) -> str:
        """Get version tag for Jira comments."""
        return f"{self.prompt_id}@v{self.version}#{self.content_hash}"


@dataclass
class ExecutionRecord:
    """
    Record of a single prompt execution.
    
    This is the core unit of persistence - every LLM call is recorded.
    """
    execution_id: str
    phase: str
    agent_role: str
    prompt_id: str
    prompt_version: PromptVersion
    rendered_prompt: str
    llm_output: str
    parsed_output: Optional[Dict] = None
    validation_result: Optional[Dict] = None
    status: ExecutionStatus = ExecutionStatus.PENDING
    started_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    completed_at: Optional[str] = None
    execution_time_ms: int = 0
    retry_count: int = 0
    error: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)
    
    def to_dict(self) -> Dict:
        """Convert to dictionary for serialization."""
        data = asdict(self)
        data['status'] = self.status.value
        data['prompt_version'] = asdict(self.prompt_version)
        return data
    
    @classmethod
    def from_dict(cls, data: Dict) -> "ExecutionRecord":
        """Create from dictionary."""
        data['status'] = ExecutionStatus(data['status'])
        data['prompt_version'] = PromptVersion(**data['prompt_version'])
        return cls(**data)


@dataclass
class PhaseExecutionSummary:
    """Summary of a phase execution for Jira."""
    phase: str
    status: str
    prompt_versions_used: List[str]  # List of version tags
    execution_time_ms: int
    output_validation: str  # "passed" / "failed" / "warnings"
    key_outputs: Dict[str, Any]
    
    def to_jira_comment(self) -> str:
        """Generate Jira comment content."""
        lines = [
            f"## Phase: {self.phase.replace('_', ' ').title()}",
            f"**Status**: {self.status}",
            f"**Execution Time**: {self.execution_time_ms}ms",
            f"**Output Validation**: {self.output_validation}",
            "",
            "### Prompt Versions Used",
        ]
        for version in self.prompt_versions_used:
            lines.append(f"- `{version}`")
        
        if self.key_outputs:
            lines.append("")
            lines.append("### Key Outputs")
            for key, value in self.key_outputs.items():
                if isinstance(value, (list, dict)):
                    lines.append(f"- **{key}**: {len(value)} items")
                else:
                    lines.append(f"- **{key}**: {value}")
        
        return "\n".join(lines)


class ExecutionStore:
    """
    Persistent store for execution records.
    
    Stores:
    - Prompt versions
    - Execution records
    - Phase summaries
    
    Can be backed by file system, database, or in-memory.
    """
    
    def __init__(self, storage_path: Optional[str] = None):
        self.storage_path = Path(storage_path) if storage_path else None
        self._prompt_versions: Dict[str, PromptVersion] = {}
        self._executions: Dict[str, List[ExecutionRecord]] = {}  # execution_id -> records
        self._phase_summaries: Dict[str, Dict[str, PhaseExecutionSummary]] = {}
        
        if self.storage_path:
            self.storage_path.mkdir(parents=True, exist_ok=True)
    
    # ==================== Prompt Versioning ====================
    
    def register_prompt_version(self, prompt_id: str, template: str, version: str = "1.0.0") -> PromptVersion:
        """Register a prompt version."""
        pv = PromptVersion.from_template(prompt_id, template, version)
        key = f"{prompt_id}:{pv.content_hash}"
        
        if key not in self._prompt_versions:
            self._prompt_versions[key] = pv
            logger.debug(f"Registered prompt version: {pv.version_tag}")
        
        return self._prompt_versions[key]
    
    def get_prompt_version(self, prompt_id: str, content_hash: Optional[str] = None) -> Optional[PromptVersion]:
        """Get a specific prompt version."""
        if content_hash:
            return self._prompt_versions.get(f"{prompt_id}:{content_hash}")
        
        # Return latest version for this prompt
        matching = [pv for pv in self._prompt_versions.values() if pv.prompt_id == prompt_id]
        return matching[-1] if matching else None
    
    def get_all_prompt_versions(self, prompt_id: str) -> List[PromptVersion]:
        """Get all versions of a prompt."""
        return [pv for pv in self._prompt_versions.values() if pv.prompt_id == prompt_id]
    
    # ==================== Execution Records ====================
    
    def create_execution_record(
        self,
        execution_id: str,
        phase: str,
        agent_role: str,
        prompt_id: str,
        template: str,
        rendered_prompt: str,
        version: str = "1.0.0"
    ) -> ExecutionRecord:
        """Create and store a new execution record."""
        prompt_version = self.register_prompt_version(prompt_id, template, version)
        
        record = ExecutionRecord(
            execution_id=execution_id,
            phase=phase,
            agent_role=agent_role,
            prompt_id=prompt_id,
            prompt_version=prompt_version,
            rendered_prompt=rendered_prompt,
            llm_output=""
        )
        
        if execution_id not in self._executions:
            self._executions[execution_id] = []
        self._executions[execution_id].append(record)
        
        return record
    
    def update_execution_record(
        self,
        record: ExecutionRecord,
        llm_output: str,
        parsed_output: Optional[Dict] = None,
        validation_result: Optional[Dict] = None,
        status: ExecutionStatus = ExecutionStatus.COMPLETED,
        error: Optional[str] = None
    ) -> None:
        """Update an execution record with results."""
        record.llm_output = llm_output
        record.parsed_output = parsed_output
        record.validation_result = validation_result
        record.status = status
        record.completed_at = datetime.utcnow().isoformat()
        record.error = error
        
        if record.started_at:
            start = datetime.fromisoformat(record.started_at)
            end = datetime.fromisoformat(record.completed_at)
            record.execution_time_ms = int((end - start).total_seconds() * 1000)
        
        # Persist if storage configured
        if self.storage_path:
            self._persist_execution(record)
    
    def get_execution_records(self, execution_id: str) -> List[ExecutionRecord]:
        """Get all records for an execution."""
        return self._executions.get(execution_id, [])
    
    def get_phase_records(self, execution_id: str, phase: str) -> List[ExecutionRecord]:
        """Get records for a specific phase."""
        return [r for r in self.get_execution_records(execution_id) if r.phase == phase]
    
    # ==================== Phase Summaries ====================
    
    def create_phase_summary(
        self,
        execution_id: str,
        phase: str,
        status: str,
        key_outputs: Dict[str, Any]
    ) -> PhaseExecutionSummary:
        """Create a phase execution summary."""
        records = self.get_phase_records(execution_id, phase)
        
        prompt_versions = [r.prompt_version.version_tag for r in records]
        total_time = sum(r.execution_time_ms for r in records)
        
        # Determine validation status
        validation_status = "passed"
        for r in records:
            if r.validation_result:
                if not r.validation_result.get('valid', True):
                    validation_status = "failed"
                    break
                if r.validation_result.get('warnings'):
                    validation_status = "warnings"
        
        summary = PhaseExecutionSummary(
            phase=phase,
            status=status,
            prompt_versions_used=prompt_versions,
            execution_time_ms=total_time,
            output_validation=validation_status,
            key_outputs=key_outputs
        )
        
        if execution_id not in self._phase_summaries:
            self._phase_summaries[execution_id] = {}
        self._phase_summaries[execution_id][phase] = summary
        
        return summary
    
    def get_phase_summary(self, execution_id: str, phase: str) -> Optional[PhaseExecutionSummary]:
        """Get phase summary."""
        return self._phase_summaries.get(execution_id, {}).get(phase)
    
    # ==================== Persistence ====================
    
    def _persist_execution(self, record: ExecutionRecord) -> None:
        """Persist execution record to storage."""
        if not self.storage_path:
            return
        
        exec_dir = self.storage_path / record.execution_id
        exec_dir.mkdir(exist_ok=True)
        
        # Save record
        record_file = exec_dir / f"{record.phase}_{record.prompt_id}.json"
        with open(record_file, 'w') as f:
            json.dump(record.to_dict(), f, indent=2)
    
    def load_execution(self, execution_id: str) -> List[ExecutionRecord]:
        """Load execution records from storage."""
        if not self.storage_path:
            return []
        
        exec_dir = self.storage_path / execution_id
        if not exec_dir.exists():
            return []
        
        records = []
        for record_file in exec_dir.glob("*.json"):
            with open(record_file) as f:
                data = json.load(f)
                records.append(ExecutionRecord.from_dict(data))
        
        return records
    
    def export_execution_report(self, execution_id: str) -> Dict:
        """Export complete execution report."""
        records = self.get_execution_records(execution_id)
        summaries = self._phase_summaries.get(execution_id, {})
        
        return {
            "execution_id": execution_id,
            "total_records": len(records),
            "phases": {
                phase: summary.to_jira_comment()
                for phase, summary in summaries.items()
            },
            "prompt_versions": [
                r.prompt_version.version_tag for r in records
            ],
            "validation_summary": {
                r.phase: r.validation_result for r in records if r.validation_result
            },
            "total_execution_time_ms": sum(r.execution_time_ms for r in records)
        }


# Global store instance
execution_store = ExecutionStore()
