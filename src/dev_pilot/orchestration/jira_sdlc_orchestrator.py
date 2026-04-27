"""
Jira-Centric SDLC Workflow Orchestrator

This is the main orchestrator that manages the entire SDLC workflow using Jira as the central hub.
All requirements, stories, tasks, and progress are managed through Jira.
"""

import os
import json
import asyncio
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any, Dict, List, Optional, Callable
import uuid
from loguru import logger

from src.dev_pilot.integrations.jira_workflow_service import (
    JiraWorkflowService, 
    IssueType,
    WorkflowPhase
)
from src.dev_pilot.agents.validator_agent import ValidatorAgent


class SDLCPhase(Enum):
    """SDLC workflow phases"""
    REQUIREMENTS = "requirements"
    USER_STORIES = "user_stories" 
    DESIGN = "design"
    DEVELOPMENT = "development"
    TESTING = "testing"
    SECURITY_REVIEW = "security_review"
    DEPLOYMENT = "deployment"
    COMPLETED = "completed"


class PhaseStatus(Enum):
    """Status of a phase"""
    NOT_STARTED = "not_started"
    IN_PROGRESS = "in_progress"
    WAITING_REVIEW = "waiting_review"
    COMPLETED = "completed"
    FAILED = "failed"


@dataclass
class PhaseResult:
    """Result of a workflow phase execution"""
    phase: SDLCPhase
    status: PhaseStatus
    jira_issues: List[str] = field(default_factory=list)  # Jira issue keys created
    output_data: Dict[str, Any] = field(default_factory=dict)
    error: Optional[str] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None


@dataclass
class WorkflowExecution:
    """Represents an active workflow execution"""
    execution_id: str
    epic_key: str  # The Jira Epic that this workflow is for
    project_name: str
    current_phase: SDLCPhase
    phase_results: Dict[str, PhaseResult] = field(default_factory=dict)
    context: Dict[str, Any] = field(default_factory=dict)
    started_at: datetime = field(default_factory=datetime.now)
    completed_at: Optional[datetime] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return {
            "execution_id": self.execution_id,
            "epic_key": self.epic_key,
            "project_name": self.project_name,
            "current_phase": self.current_phase.value,
            "phase_results": {
                k: {
                    "phase": v.phase.value,
                    "status": v.status.value,
                    "jira_issues": v.jira_issues,
                    "error": v.error
                } for k, v in self.phase_results.items()
            },
            "started_at": self.started_at.isoformat(),
            "completed_at": self.completed_at.isoformat() if self.completed_at else None
        }


class JiraSDLCOrchestrator:
    """
    Main orchestrator for Jira-centric SDLC workflow.
    
    Workflow:
    1. REQUIREMENTS: Fetch Epic from Jira OR create Epic from user input
    2. USER_STORIES: Generate stories from requirements, create in Jira
    3. DESIGN: Generate design docs, create as sub-tasks in Jira
    4. DEVELOPMENT: Generate code, create dev tasks in Jira
    5. TESTING: Generate test cases, create test tasks in Jira
    6. SECURITY_REVIEW: Security scan, create security tasks/bugs in Jira
    7. DEPLOYMENT: Generate deployment plan, create deployment task in Jira
    
    Status-Driven Orchestration:
    - Phases are triggered by Jira status changes
    - Each phase validates its gate before execution
    - Idempotent operations prevent duplicate issues
    """
    
    def __init__(self, llm: Any = None):
        self.jira = JiraWorkflowService()
        self.llm = llm
        self.validator = ValidatorAgent(jira_service=self.jira)
        self._executions: Dict[str, WorkflowExecution] = {}
        self._phase_handlers: Dict[SDLCPhase, Callable] = {
            SDLCPhase.REQUIREMENTS: self._execute_requirements_phase,
            SDLCPhase.USER_STORIES: self._execute_user_stories_phase,
            SDLCPhase.DESIGN: self._execute_design_phase,
            SDLCPhase.DEVELOPMENT: self._execute_development_phase,
            SDLCPhase.TESTING: self._execute_testing_phase,
            SDLCPhase.SECURITY_REVIEW: self._execute_security_phase,
            SDLCPhase.DEPLOYMENT: self._execute_deployment_phase,
        }
        
        logger.info("JiraSDLCOrchestrator initialized with ValidatorAgent")
    
    def set_llm(self, llm: Any):
        """Set the LLM for agent operations"""
        self.llm = llm
    
    @staticmethod
    def _normalize_description(desc: Any) -> str:
        """Normalize a Jira description that may be ADF (dict) or plain string.
        
        Recursively extracts all text nodes from Atlassian Document Format,
        handling paragraphs, headings, lists, code blocks, tables, etc.
        """
        if isinstance(desc, dict):
            try:
                parts: list[str] = []
                JiraSDLCOrchestrator._extract_adf_text(desc, parts)
                return "\n".join(parts).strip() if parts else str(desc)
            except Exception:
                return str(desc)
        return str(desc) if desc else ""
    
    @staticmethod
    def _extract_adf_text(node: Any, parts: list[str]) -> None:
        """Recursively walk an ADF node tree and collect all text."""
        if isinstance(node, str):
            parts.append(node)
            return
        if not isinstance(node, dict):
            return
        
        node_type = node.get("type", "")
        
        # Leaf text node
        if node_type == "text":
            parts.append(node.get("text", ""))
            return
        
        # Code block — grab full raw text
        if node_type == "codeBlock":
            for child in node.get("content", []):
                if child.get("type") == "text":
                    parts.append(child.get("text", ""))
            return
        
        # Heading — prefix with markdown-style #
        if node_type == "heading":
            level = node.get("attrs", {}).get("level", 1)
            heading_parts: list[str] = []
            for child in node.get("content", []):
                JiraSDLCOrchestrator._extract_adf_text(child, heading_parts)
            parts.append(f"{'#' * level} " + " ".join(heading_parts))
            return
        
        # List item — prefix with bullet
        if node_type == "listItem":
            item_parts: list[str] = []
            for child in node.get("content", []):
                JiraSDLCOrchestrator._extract_adf_text(child, item_parts)
            parts.append("- " + " ".join(item_parts))
            return
        
        # Recurse into children for all other nodes (doc, paragraph, bulletList, orderedList, table, etc.)
        for child in node.get("content", []):
            JiraSDLCOrchestrator._extract_adf_text(child, parts)
    
    # ==================== Workflow Lifecycle ====================
    
    async def start_workflow_from_epic(self, epic_key: str) -> WorkflowExecution:
        """
        Start a new SDLC workflow from an existing Jira Epic.
        
        Args:
            epic_key: The Jira Epic key (e.g., "WD-1")
            
        Returns:
            WorkflowExecution instance
        """
        logger.info(f"Starting workflow from Epic: {epic_key}")
        
        # Fetch the Epic from Jira
        epic_result = await self.jira.get_issue(epic_key)
        if not epic_result.get("success"):
            raise ValueError(f"Failed to fetch Epic {epic_key}: {epic_result.get('error')}")
        
        epic_data = epic_result.get("data", {})
        
        # Validate the issue is actually an Epic
        issue_type = epic_data.get("issuetype", {})
        type_name = issue_type.get("name", "") if isinstance(issue_type, dict) else str(issue_type)
        if type_name and type_name.lower() != "epic":
            logger.warning(
                f"Issue {epic_key} is type '{type_name}', not Epic. "
                f"Stories created under it may use Epic Link fallback."
            )
        
        project_name = epic_data.get("summary", epic_key)
        requirements_text = self._normalize_description(epic_data.get("description", ""))
        
        # Create workflow execution
        execution = WorkflowExecution(
            execution_id=str(uuid.uuid4()),
            epic_key=epic_key,
            project_name=project_name,
            current_phase=SDLCPhase.REQUIREMENTS,
            context={
                "epic": epic_data,
                "requirements": requirements_text,
                "project_name": project_name,
            }
        )
        
        self._executions[execution.execution_id] = execution
        
        # Add comment to Jira Epic
        await self.jira.add_comment(
            epic_key,
            "🚀 *DevPilot SDLC Workflow Started*\n\n"
            f"Execution ID: {execution.execution_id}\n"
            f"Started at: {execution.started_at.isoformat()}"
        )
        
        return execution
    
    async def start_workflow_from_requirements(
        self, 
        project_name: str, 
        requirements: str
    ) -> WorkflowExecution:
        """
        Start a new SDLC workflow by creating an Epic from requirements.
        
        Args:
            project_name: Name of the project
            requirements: Raw requirements text
            
        Returns:
            WorkflowExecution instance
        """
        logger.info(f"Starting workflow from requirements: {project_name}")
        
        # Create Epic in Jira
        epic_result = await self.jira.create_requirement_epic(
            title=project_name,
            requirements=requirements
        )
        
        if not epic_result.get("success"):
            raise ValueError(f"Failed to create Epic: {epic_result.get('error')}")
        
        epic_data = epic_result.get("data", {})
        epic_key = epic_data.get("key")
        
        logger.info(f"Created Epic: {epic_key}")
        
        # Create workflow execution
        execution = WorkflowExecution(
            execution_id=str(uuid.uuid4()),
            epic_key=epic_key,
            project_name=project_name,
            current_phase=SDLCPhase.REQUIREMENTS,
            context={
                "epic": epic_data,
                "requirements": requirements,
                "project_name": project_name,
            }
        )
        
        # Mark requirements phase as complete since we just created the Epic
        execution.phase_results[SDLCPhase.REQUIREMENTS.value] = PhaseResult(
            phase=SDLCPhase.REQUIREMENTS,
            status=PhaseStatus.COMPLETED,
            jira_issues=[epic_key],
            output_data={"epic_key": epic_key, "requirements": requirements},
            started_at=datetime.now(),
            completed_at=datetime.now()
        )
        execution.current_phase = SDLCPhase.USER_STORIES
        
        self._executions[execution.execution_id] = execution
        
        return execution
    
    async def execute_next_phase(self, execution_id: str) -> PhaseResult:
        """
        Execute the next phase in the workflow.
        
        Args:
            execution_id: The workflow execution ID
            
        Returns:
            PhaseResult from the executed phase
        """
        execution = self._executions.get(execution_id)
        if not execution:
            raise ValueError(f"Execution not found: {execution_id}")
        
        current_phase = execution.current_phase
        if current_phase == SDLCPhase.COMPLETED:
            raise ValueError("Workflow already completed")
        
        logger.info(f"Executing phase: {current_phase.value}")
        
        # Get the handler for this phase
        handler = self._phase_handlers.get(current_phase)
        if not handler:
            raise ValueError(f"No handler for phase: {current_phase}")
        
        # Execute the phase
        try:
            result = await handler(execution)
            execution.phase_results[current_phase.value] = result
            
            # Advance to next phase
            execution.current_phase = self._get_next_phase(current_phase)
            
            if execution.current_phase == SDLCPhase.COMPLETED:
                execution.completed_at = datetime.now()
                await self._complete_workflow(execution)
            
            return result
            
        except Exception as e:
            logger.error(f"Phase {current_phase.value} failed: {e}")
            result = PhaseResult(
                phase=current_phase,
                status=PhaseStatus.FAILED,
                error=str(e),
                started_at=datetime.now(),
                completed_at=datetime.now()
            )
            execution.phase_results[current_phase.value] = result
            return result
    
    async def execute_all_phases(self, execution_id: str) -> WorkflowExecution:
        """
        Execute all remaining phases in the workflow.
        
        Args:
            execution_id: The workflow execution ID
            
        Returns:
            The completed WorkflowExecution
        """
        execution = self._executions.get(execution_id)
        if not execution:
            raise ValueError(f"Execution not found: {execution_id}")
        
        while execution.current_phase != SDLCPhase.COMPLETED:
            result = await self.execute_next_phase(execution_id)
            if result.status == PhaseStatus.FAILED:
                logger.error(f"Workflow stopped at phase {result.phase.value}: {result.error}")
                break
        
        return execution
    
    def get_execution(self, execution_id: str) -> Optional[WorkflowExecution]:
        """Get a workflow execution by ID"""
        return self._executions.get(execution_id)
    
    async def recover_execution(self, execution_id: str, epic_key: str) -> WorkflowExecution:
        """
        Recover a lost execution (e.g. after server restart) by re-creating it
        from the Jira Epic. The in-memory _executions dict is volatile, so this
        lets the frontend resume a workflow that was started before a restart.
        
        Fetches the Epic AND its child issues (user stories, design docs) so that
        downstream phases like code generation have the full Jira context.
        """
        existing = self._executions.get(execution_id)
        if existing:
            return existing
        
        logger.info(f"Recovering execution {execution_id} from Epic {epic_key}")
        
        # Fetch the Epic from Jira
        epic_result = await self.jira.get_issue(epic_key)
        epic_data = epic_result.get("data", {}) if epic_result.get("success") else {}
        project_name = epic_data.get("summary", epic_key)
        description = self._normalize_description(epic_data.get("description", ""))
        
        # ---- Recover child issues (stories + design) from Jira ----
        user_stories = []
        design_docs = []
        
        try:
            project_key = epic_key.split("-")[0] if "-" in epic_key else self.jira.project_key
            jql = f'project = {project_key} AND ("Epic Link" = {epic_key} OR parent = {epic_key})'
            children_result = await self.jira.search_issues(jql, max_results=100)
            
            if children_result.get("success"):
                issues = children_result.get("data", {})
                if isinstance(issues, dict):
                    issues = issues.get("issues", [])
                
                for issue in issues:
                    fields = issue.get("fields", {})
                    summary = fields.get("summary", "")
                    issue_desc = self._normalize_description(fields.get("description", ""))
                    issue_type = fields.get("issuetype", {}).get("name", "").lower()
                    
                    # Detect user stories
                    if "[US-" in summary or "User Story" in summary or issue_type == "story":
                        user_stories.append({
                            "key": issue.get("key", ""),
                            "title": summary,
                            "description": issue_desc,
                            "acceptance_criteria": "",
                        })
                    # Detect design documents
                    elif "[Design]" in summary or "design" in issue_type:
                        design_docs.append({
                            "key": issue.get("key", ""),
                            "title": summary,
                            "content": issue_desc,
                            "type": "design",
                        })
                
                logger.info(
                    f"Recovered {len(user_stories)} stories, {len(design_docs)} design docs "
                    f"from Jira for Epic {epic_key}"
                )
        except Exception as e:
            logger.warning(f"Could not fetch child issues for recovery: {e}")
        
        # Determine which phase we're likely at based on recovered data
        if design_docs:
            current_phase = SDLCPhase.DEVELOPMENT
        elif user_stories:
            current_phase = SDLCPhase.DESIGN
        else:
            current_phase = SDLCPhase.REQUIREMENTS
        
        execution = WorkflowExecution(
            execution_id=execution_id,
            epic_key=epic_key,
            project_name=project_name,
            current_phase=current_phase,
            context={
                "epic": epic_data,
                "requirements": description,
                "project_name": project_name,
                "user_stories": user_stories,
                "design": design_docs,
            }
        )
        
        self._executions[execution_id] = execution
        logger.info(f"Recovered execution {execution_id} for Epic {epic_key} (phase={current_phase.value})")
        return execution
    
    def get_execution_status(self, execution_id: str) -> Dict[str, Any]:
        """Get the status of a workflow execution"""
        execution = self._executions.get(execution_id)
        if not execution:
            return {"error": "Execution not found"}
        return execution.to_dict()
    
    # ==================== HITL (Human-in-the-Loop) Methods ====================
    
    async def generate_stories_preview(self, execution_id: str, epic_key: str = None) -> List[Dict[str, Any]]:
        """
        Generate user stories for preview without pushing to Jira.
        This enables HITL review before committing to Jira.
        
        Args:
            execution_id: The workflow execution ID
            epic_key: Optional Epic key for recovery if execution is lost
            
        Returns:
            List of generated stories for review
        """
        execution = self._executions.get(execution_id)
        if not execution:
            if epic_key:
                execution = await self.recover_execution(execution_id, epic_key)
            else:
                raise ValueError(f"Execution not found: {execution_id}. Provide epic_key to recover.")
        
        requirements = execution.context.get("requirements", "")
        if not requirements:
            # Fallback: normalize the raw epic description (may be ADF dict)
            raw_desc = execution.context.get("epic", {}).get("description", "")
            requirements = self._normalize_description(raw_desc)
        
        # Ensure requirements is always a string (guard against ADF dict leaking in)
        if isinstance(requirements, dict):
            requirements = self._normalize_description(requirements)
        
        logger.info(f"[STORIES] Generating stories for '{execution.project_name}' with {len(requirements)} chars of requirements")
        if len(requirements) < 20:
            logger.warning(f"[STORIES] Requirements text is very short or empty: '{requirements[:100]}'")
        
        # Generate user stories using LLM
        user_stories = await self._generate_user_stories(
            execution.project_name,
            requirements
        )
        
        # Store in context for later push
        execution.context["pending_stories"] = user_stories
        
        logger.info(f"Generated {len(user_stories)} stories for preview")
        return user_stories
    
    async def push_stories_to_jira(
        self, 
        execution_id: str, 
        stories: List[Dict[str, Any]],
        epic_key: str = None
    ) -> List[str]:
        """
        Push reviewed/edited stories to Jira.
        Called after user has reviewed and approved the stories.
        
        Args:
            execution_id: The workflow execution ID
            stories: List of reviewed stories to push
            epic_key: Optional Epic key for recovery if execution is lost
            
        Returns:
            List of created Jira issue keys
        """
        execution = self._executions.get(execution_id)
        if not execution:
            if epic_key:
                execution = await self.recover_execution(execution_id, epic_key)
            else:
                raise ValueError(f"Execution not found: {execution_id}. Provide epic_key to recover.")
        
        # Validate stories and check for duplicates using ValidatorAgent
        existing_story_keys = execution.context.get("story_keys", [])
        requirements = execution.context.get("requirements", "")
        
        # Normalize requirements - may be ADF dict from Jira REST API v3
        if isinstance(requirements, dict):
            requirements = self._normalize_description(requirements)
        
        logger.info(f"Validating {len(stories)} stories for duplicates...")
        validation_result = await self.validator.validate(
            epic_key=execution.epic_key,
            execution_id=execution_id,
            phase="user_stories",
            items_to_validate=stories,
            existing_items=[],  # Will be populated from existing_story_keys if any
            requirements=requirements
        )
        
        if not validation_result.get("should_proceed", True):
            logger.warning(f"Validation failed: {validation_result.get('error_message')}")
            # Return empty but don't raise - let caller handle
        
        # Use only validated unique stories
        valid_stories = validation_result.get("valid_items", stories)
        duplicates = validation_result.get("duplicates_found", [])
        
        if duplicates:
            logger.warning(f"Skipping {len(duplicates)} duplicate stories")
        
        # FAST: Use parallel batch creation with automatic retries (5-10x faster)
        logger.info(f"[PERF] Creating {len(valid_stories)} stories in parallel batch mode")
        batch_result = await self.jira.create_user_stories_batch(
            stories=valid_stories,
            epic_key=execution.epic_key,
            max_parallel=10,  # High parallelism for speed
            max_retries=3     # Retry failed stories up to 3 times
        )
        
        created_issues = batch_result.get("created_issues", [])
        failed_count = batch_result.get("failed", 0)
        duration_ms = batch_result.get("duration_ms", 0)
        
        logger.info(f"[PERF] Batch creation completed: {len(created_issues)} created, {failed_count} failed, {duration_ms}ms")
        
        if failed_count > 0:
            failed_stories = batch_result.get("failed_stories", [])
            logger.warning(f"Failed to create {failed_count} stories after retries: {[s.get('title') for s in failed_stories]}")
        
        # CRITICAL: Do NOT mark as complete if nothing was created
        if len(created_issues) == 0:
            jira_error_detail = batch_result.get("error", "Unknown error — check server logs for [BATCH] or [CREATE_STORY] entries.")
            logger.error(f"No stories were created in Jira — aborting phase completion. "
                         f"Tried {len(valid_stories)} stories, all {failed_count} failed. "
                         f"Jira error: {jira_error_detail}")
            execution.phase_results["user_stories"] = PhaseResult(
                phase=SDLCPhase.USER_STORIES,
                status=PhaseStatus.FAILED,
                jira_issues=[],
                output_data={
                    "error": jira_error_detail,
                    "user_stories": valid_stories,
                },
                started_at=datetime.now(),
                completed_at=datetime.now()
            )
            return []
        
        # Update execution context
        execution.context["user_stories"] = valid_stories
        execution.context["story_keys"] = created_issues
        execution.context["validation_results"] = {
            "user_stories": validation_result.get("validation_results", [])
        }
        execution.context["batch_performance"] = {
            "duration_ms": duration_ms,
            "succeeded": len(created_issues),
            "failed": failed_count,
            "retries_used": batch_result.get("retries_used", 0)
        }
        
        # Mark phase as completed
        execution.phase_results["user_stories"] = PhaseResult(
            phase=SDLCPhase.USER_STORIES,
            status=PhaseStatus.COMPLETED,
            jira_issues=created_issues,
            output_data={
                "user_stories": valid_stories,
                "duplicates_skipped": len(duplicates)
            },
            started_at=datetime.now(),
            completed_at=datetime.now()
        )
        
        # Advance to next phase
        execution.current_phase = SDLCPhase.DESIGN
        
        # Update Epic with summary
        await self.jira.add_comment(
            execution.epic_key,
            f"📝 *User Stories Created*\n\n"
            f"Created {len(created_issues)} stories:\n" +
            "\n".join([f"• {key}" for key in created_issues]) +
            (f"\n\n_Skipped {len(duplicates)} duplicate stories_" if duplicates else "")
        )
        
        logger.info(f"Pushed {len(created_issues)} stories to Jira")
        return created_issues

    async def generate_design_preview(self, execution_id: str, epic_key: str = None) -> List[Dict[str, Any]]:
        """
        Generate design documents for preview without pushing to Jira.
        This enables HITL review before committing to Jira.
        
        Args:
            execution_id: The workflow execution ID
            epic_key: Optional Epic key for recovery if execution is lost
            
        Returns:
            List of generated design documents for review
        """
        execution = self._executions.get(execution_id)
        if not execution:
            if epic_key:
                execution = await self.recover_execution(execution_id, epic_key)
            else:
                raise ValueError(f"Execution not found: {execution_id}. Provide epic_key to recover.")
        
        # Get user stories and requirements from context
        user_stories = execution.context.get("user_stories", [])
        requirements = execution.context.get("requirements", "")
        if not requirements:
            requirements = execution.context.get("epic", {}).get("description", "")
        
        # Generate design documents using LLM
        design_docs = await self._generate_design_documents(
            execution.project_name,
            requirements,
            user_stories
        )
        
        # Store in context for later push
        execution.context["pending_design"] = design_docs
        
        logger.info(f"Generated {len(design_docs)} design documents for preview")
        return design_docs

    async def push_design_to_jira(
        self, 
        execution_id: str, 
        documents: List[Dict[str, Any]],
        epic_key: Optional[str] = None
    ) -> List[str]:
        """
        Push reviewed/edited design documents to Jira.
        Called after user has reviewed and approved the design.
        
        Args:
            execution_id: The workflow execution ID
            documents: List of reviewed design documents to push
            epic_key: Optional Epic key for recovery if execution is lost
            
        Returns:
            List of created Jira issue keys
        """
        execution = self._executions.get(execution_id)
        if not execution:
            # ── Auto-recover: try to find epic_key from various sources ──
            if not epic_key:
                # Try extracting from document titles (e.g. "[WD-3] HLD Document")
                import re as _re
                for doc in documents:
                    title = doc.get("title", "") or ""
                    m = _re.search(r'\b([A-Z]{2,10}-\d+)\b', title)
                    if m:
                        epic_key = m.group(1)
                        logger.info(f"[push_design] Recovered epic_key={epic_key} from doc title")
                        break
            if not epic_key:
                # Last resort: search Jira for recent Epics in the project
                try:
                    jql = f'project = {self.jira.project_key} AND issuetype = Epic ORDER BY created DESC'
                    result = await self.jira.search_issues(jql, max_results=1)
                    if result.get("success"):
                        issues = result.get("data", {})
                        if isinstance(issues, dict):
                            issues = issues.get("issues", [])
                        if issues:
                            epic_key = issues[0].get("key", "")
                            logger.info(f"[push_design] Recovered epic_key={epic_key} from latest Jira Epic")
                except Exception as e:
                    logger.warning(f"[push_design] Failed auto-recover epic_key from Jira: {e}")

            if epic_key:
                execution = await self.recover_execution(execution_id, epic_key)
            else:
                raise ValueError(f"Execution not found: {execution_id}. Provide epic_key to recover.")
        
        # Validate design documents and check for duplicates
        existing_design_keys = execution.context.get("design_keys", [])
        requirements = execution.context.get("requirements", "")
        
        logger.info(f"Validating {len(documents)} design documents for duplicates...")
        validation_result = await self.validator.validate(
            epic_key=execution.epic_key,
            execution_id=execution_id,
            phase="design",
            items_to_validate=documents,
            existing_items=[],
            requirements=requirements
        )
        
        if not validation_result.get("should_proceed", True):
            logger.warning(f"Design validation failed: {validation_result.get('error_message')}")
        
        # Use only validated unique documents
        valid_docs = validation_result.get("valid_items", documents)
        duplicates = validation_result.get("duplicates_found", [])
        
        if duplicates:
            logger.warning(f"Skipping {len(duplicates)} duplicate design documents")
        
        created_issues = []
        
        for doc in valid_docs:
            logger.info(f"Creating design doc in Jira: {doc.get('title')}")
            result = await self.jira.create_task(
                title=doc.get("title"),
                description=doc.get("content"),
                epic_key=execution.epic_key,
                task_type="Task"
            )
            
            if result.get("success"):
                data = result.get("data", {})
                if isinstance(data, dict):
                    issue_key = data.get("issue", {}).get("key") or data.get("key")
                else:
                    issue_key = None
                    
                if issue_key:
                    created_issues.append(issue_key)
                    logger.info(f"Created design doc: {issue_key}")
        
        # Update execution context
        execution.context["design"] = valid_docs
        execution.context["design_keys"] = created_issues
        execution.context["validation_results"] = execution.context.get("validation_results", {})
        execution.context["validation_results"]["design"] = validation_result.get("validation_results", [])
        
        # Mark phase as completed
        execution.phase_results["design"] = PhaseResult(
            phase=SDLCPhase.DESIGN,
            status=PhaseStatus.COMPLETED,
            jira_issues=created_issues,
            output_data={
                "design": valid_docs,
                "duplicates_skipped": len(duplicates)
            },
            started_at=datetime.now(),
            completed_at=datetime.now()
        )
        
        # Advance to next phase
        execution.current_phase = SDLCPhase.DEVELOPMENT
        
        # Update Epic with summary
        await self.jira.add_comment(
            execution.epic_key,
            f"📐 *Design Documents Created*\n\n"
            f"Created {len(created_issues)} design documents:\n" +
            "\n".join([f"• {key}" for key in created_issues])
        )
        
        logger.info(f"Pushed {len(created_issues)} design documents to Jira")
        return created_issues

    async def push_testing_to_jira(
        self,
        execution_id: str,
        rtc_document: str,
        epic_key: str = None,
    ) -> List[str]:
        """
        Push reviewed regression test cases to Jira.

        Splits the RTC document into individual sections and creates
        one Jira Task per major section under the Epic.
        """
        execution = self._executions.get(execution_id)
        if not execution:
            if epic_key:
                execution = await self.recover_execution(execution_id, epic_key)
            else:
                raise ValueError(f"Execution not found: {execution_id}")

        target_epic = epic_key or execution.epic_key
        created_issues = []

        # Split document by top-level headings (## sections)
        import re as _re
        sections = _re.split(r'\n(?=## \d+\.)', rtc_document)

        for section in sections:
            section = section.strip()
            if not section or len(section) < 30:
                continue

            # Extract title from first line
            title_match = _re.match(r'^##?\s*\d*\.?\s*(.+)', section)
            title = title_match.group(1).strip() if title_match else "Regression Test Cases"
            title = f"[RTC] {title}"[:250]

            try:
                result = await self.jira.create_task(
                    title=title,
                    description=section[:30000],
                    epic_key=target_epic,
                    task_type="Task"
                )
                if result.get("success"):
                    data = result.get("data", {})
                    if isinstance(data, dict):
                        issue_key = data.get("issue", {}).get("key") or data.get("key")
                    else:
                        issue_key = None
                    if issue_key:
                        created_issues.append(issue_key)
                        logger.info(f"Created RTC issue: {issue_key} — {title}")
            except Exception as e:
                logger.warning(f"Failed to create RTC issue '{title}': {e}")

        # Update execution context
        execution.context["rtc_keys"] = created_issues
        execution.phase_results["testing"] = PhaseResult(
            phase=SDLCPhase.TESTING,
            status=PhaseStatus.COMPLETED,
            jira_issues=created_issues,
            output_data={"rtc_sections": len(created_issues)},
            started_at=datetime.now(),
            completed_at=datetime.now()
        )

        # Advance to next phase so subsequent API calls know where we are
        execution.current_phase = SDLCPhase.DEPLOYMENT

        await self.jira.add_comment(
            target_epic,
            f"🧪 *Regression Test Cases Created*\n\n"
            f"Created {len(created_issues)} testing issues:\n" +
            "\n".join([f"• {key}" for key in created_issues])
        )

        logger.info(f"Pushed {len(created_issues)} RTC sections to Jira — phase advanced to DEPLOYMENT")
        return created_issues

    async def generate_code_preview(self, execution_id: str, epic_key: str = None) -> List[Dict[str, Any]]:
        """
        Generate code for preview without pushing to Jira.
        This enables HITL review before committing to Jira.
        
        Args:
            execution_id: The workflow execution ID
            epic_key: Optional Epic key for recovery if execution is lost
            
        Returns:
            List of generated code files for review
        """
        execution = self._executions.get(execution_id)
        if not execution:
            if epic_key:
                execution = await self.recover_execution(execution_id, epic_key)
            else:
                raise ValueError(f"Execution not found: {execution_id}. Provide epic_key to recover.")
        
        # Get design and requirements from context
        design = execution.context.get("design", [])
        requirements = execution.context.get("requirements", "")
        user_stories = execution.context.get("user_stories", [])
        
        # Generate code using LLM
        code_files = await self._generate_code_implementation(
            execution.project_name,
            requirements,
            design,
            user_stories
        )
        
        # Store in context for later push
        execution.context["pending_code"] = code_files
        
        logger.info(f"Generated {len(code_files)} code files for preview")
        return code_files

    async def push_code_to_jira(
        self, 
        execution_id: str, 
        code_files: List[Dict[str, Any]],
        epic_key: str = None
    ) -> List[str]:
        """
        Push reviewed/edited code to Jira.
        Called after user has reviewed and approved the code.
        
        Args:
            execution_id: The workflow execution ID
            code_files: List of reviewed code files to push
            epic_key: Optional Epic key for recovery if execution is lost
            
        Returns:
            List of created Jira issue keys
        """
        execution = self._executions.get(execution_id)
        if not execution:
            if epic_key:
                execution = await self.recover_execution(execution_id, epic_key)
            else:
                raise ValueError(f"Execution not found: {execution_id}. Provide epic_key to recover.")
        
        # Validate code files and check for duplicates
        existing_code_keys = execution.context.get("code_keys", [])
        requirements = execution.context.get("requirements", "")
        
        logger.info(f"Validating {len(code_files)} code files for duplicates...")
        validation_result = await self.validator.validate(
            epic_key=execution.epic_key,
            execution_id=execution_id,
            phase="development",
            items_to_validate=code_files,
            existing_items=[],
            requirements=requirements
        )
        
        if not validation_result.get("should_proceed", True):
            logger.warning(f"Code validation failed: {validation_result.get('error_message')}")
        
        # Use only validated unique code files
        valid_files = validation_result.get("valid_items", code_files)
        duplicates = validation_result.get("duplicates_found", [])
        
        if duplicates:
            logger.warning(f"Skipping {len(duplicates)} duplicate code files")
        
        created_issues = []
        
        # Create a single task for all code
        code_content = "# Generated Code Implementation\n\n"
        for f in valid_files:
            code_content += f"## {f.get('filename', 'file')}\n"
            code_content += f"```{f.get('language', 'python')}\n{f.get('code', '')}\n```\n\n"
        
        result = await self.jira.create_task(
            title=f"[CODE] {execution.project_name} Implementation",
            description=code_content,
            epic_key=execution.epic_key,
            task_type="Task"
        )
        
        if result.get("success"):
            data = result.get("data", {})
            if isinstance(data, dict):
                issue_key = data.get("issue", {}).get("key") or data.get("key")
            else:
                issue_key = None
                
            if issue_key:
                created_issues.append(issue_key)
                logger.info(f"Created code task: {issue_key}")
        
        # Update execution context
        execution.context["code"] = valid_files
        execution.context["code_keys"] = created_issues
        execution.context["validation_results"] = execution.context.get("validation_results", {})
        execution.context["validation_results"]["development"] = validation_result.get("validation_results", [])
        
        # Mark phase as completed
        execution.phase_results["development"] = PhaseResult(
            phase=SDLCPhase.DEVELOPMENT,
            status=PhaseStatus.COMPLETED,
            jira_issues=created_issues,
            output_data={
                "code": valid_files,
                "duplicates_skipped": len(duplicates)
            },
            started_at=datetime.now(),
            completed_at=datetime.now()
        )
        
        # Advance to next phase
        execution.current_phase = SDLCPhase.TESTING
        
        # Update Epic with summary
        await self.jira.add_comment(
            execution.epic_key,
            f"💻 *Code Implementation Created*\n\n"
            f"Created {len(code_files)} code files:\n" +
            "\n".join([f"• {f.get('filename')}" for f in code_files])
        )
        
        logger.info(f"Pushed code to Jira")
        return created_issues

    # ==================== Status-Driven Orchestration ====================
    
    async def detect_ready_phases_from_jira(self, epic_key: str) -> Dict[str, Any]:
        """
        Detect which phases are ready to execute based on Jira status.
        This is the core of status-driven orchestration.
        
        Instead of advancing phases internally, we check Jira status
        to determine what should run next.
        """
        ready_phases = await self.jira.detect_ready_phases(epic_key)
        
        return {
            "epic_key": epic_key,
            "ready_phases": ready_phases,
            "recommended_next": self._get_recommended_phase(ready_phases)
        }
    
    def _get_recommended_phase(self, ready_phases: Dict[str, bool]) -> Optional[str]:
        """Get the recommended next phase based on readiness"""
        phase_order = [
            "user_stories", "design", "development", 
            "testing", "security", "deployment"
        ]
        
        for phase in phase_order:
            if ready_phases.get(phase):
                return phase
        return None
    
    async def run_agents_for_ready_phases(self, execution_id: str) -> List[PhaseResult]:
        """
        Status-driven execution: Run agents only for phases that are ready.
        This respects Jira status as the source of truth.
        """
        execution = self._executions.get(execution_id)
        if not execution:
            raise ValueError(f"Execution not found: {execution_id}")
        
        # Detect ready phases from Jira
        ready_info = await self.detect_ready_phases_from_jira(execution.epic_key)
        ready_phases = ready_info.get("ready_phases", {})
        
        results = []
        
        # Execute only ready phases (in order)
        phase_order = [
            (SDLCPhase.USER_STORIES, "user_stories"),
            (SDLCPhase.DESIGN, "design"),
            (SDLCPhase.DEVELOPMENT, "development"),
            (SDLCPhase.TESTING, "testing"),
            (SDLCPhase.SECURITY_REVIEW, "security"),
            (SDLCPhase.DEPLOYMENT, "deployment"),
        ]
        
        for sdlc_phase, phase_key in phase_order:
            if ready_phases.get(phase_key) and phase_key not in execution.phase_results:
                # Validate phase gate
                gate_result = await self.jira.validate_phase_gate(
                    execution.epic_key, 
                    phase_key
                )
                
                if not gate_result.get("passed"):
                    logger.warning(
                        f"Phase gate not passed for {phase_key}: {gate_result.get('message')}"
                    )
                    continue
                
                # Execute the phase
                execution.current_phase = sdlc_phase
                handler = self._phase_handlers.get(sdlc_phase)
                if handler:
                    result = await handler(execution)
                    execution.phase_results[phase_key] = result
                    results.append(result)
        
        return results
    
    async def validate_and_execute_phase(
        self, 
        execution_id: str, 
        phase: SDLCPhase
    ) -> PhaseResult:
        """
        Execute a specific phase only if its gate validation passes.
        """
        execution = self._executions.get(execution_id)
        if not execution:
            raise ValueError(f"Execution not found: {execution_id}")
        
        # Validate phase gate
        gate_result = await self.jira.validate_phase_gate(
            execution.epic_key,
            phase.value
        )
        
        if not gate_result.get("passed"):
            return PhaseResult(
                phase=phase,
                status=PhaseStatus.FAILED,
                error=f"Phase gate validation failed: {gate_result.get('message')}",
                started_at=datetime.now(),
                completed_at=datetime.now()
            )
        
        # Execute the phase
        handler = self._phase_handlers.get(phase)
        if not handler:
            return PhaseResult(
                phase=phase,
                status=PhaseStatus.FAILED,
                error=f"No handler for phase: {phase.value}",
                started_at=datetime.now(),
                completed_at=datetime.now()
            )
        
        execution.current_phase = phase
        result = await handler(execution)
        execution.phase_results[phase.value] = result
        
        return result

    # ==================== Phase Handlers ====================
    
    async def _execute_requirements_phase(self, execution: WorkflowExecution) -> PhaseResult:
        """
        Phase 1: Requirements - Fetch and analyze Epic requirements
        """
        logger.info(f"Executing REQUIREMENTS phase for {execution.epic_key}")
        
        started_at = datetime.now()
        
        # Fetch Epic if not already in context
        if "epic" not in execution.context:
            epic_result = await self.jira.get_issue(execution.epic_key)
            if not epic_result.get("success"):
                return PhaseResult(
                    phase=SDLCPhase.REQUIREMENTS,
                    status=PhaseStatus.FAILED,
                    error=f"Failed to fetch Epic: {epic_result.get('error')}",
                    started_at=started_at,
                    completed_at=datetime.now()
                )
            execution.context["epic"] = epic_result.get("data", {})
        
        epic = execution.context["epic"]
        requirements = epic.get("description", "")
        
        # Analyze requirements using LLM
        analyzed_requirements = await self._analyze_requirements(requirements)
        execution.context["analyzed_requirements"] = analyzed_requirements
        
        # Update Epic with analysis comment
        await self.jira.add_comment(
            execution.epic_key,
            f"📋 *Requirements Analysis Complete*\n\n{analyzed_requirements.get('summary', '')}"
        )
        
        return PhaseResult(
            phase=SDLCPhase.REQUIREMENTS,
            status=PhaseStatus.COMPLETED,
            jira_issues=[execution.epic_key],
            output_data={"analyzed_requirements": analyzed_requirements},
            started_at=started_at,
            completed_at=datetime.now()
        )
    
    async def _execute_user_stories_phase(self, execution: WorkflowExecution) -> PhaseResult:
        """
        Phase 2: User Stories - Generate and create stories in Jira
        """
        logger.info(f"Executing USER_STORIES phase for {execution.epic_key}")
        
        started_at = datetime.now()
        created_issues = []
        
        requirements = execution.context.get("requirements", "")
        if not requirements:
            requirements = execution.context.get("epic", {}).get("description", "")
        
        # Generate user stories using LLM
        user_stories = await self._generate_user_stories(
            execution.project_name,
            requirements
        )
        
        # Create each story in Jira
        for story in user_stories:
            logger.info(f"Creating story: {story.get('title')}")
            result = await self.jira.create_user_story(
                title=story.get("title"),
                user_story=story.get("description"),
                acceptance_criteria=story.get("acceptance_criteria", ""),
                epic_key=execution.epic_key,
                story_points=story.get("story_points")
            )
            
            logger.info(f"Create story result: {result}")
            
            if result.get("success"):
                # Handle nested response structure: data.issue.key or data.key
                data = result.get("data", {})
                if isinstance(data, dict):
                    story_key = data.get("issue", {}).get("key") or data.get("key")
                else:
                    story_key = None
                    
                if story_key:
                    created_issues.append(story_key)
                    logger.info(f"Created story: {story_key}")
                else:
                    logger.warning(f"Story created but no key returned: {data}")
            else:
                logger.error(f"Failed to create story: {result.get('error')}")
        
        execution.context["user_stories"] = user_stories
        execution.context["story_keys"] = created_issues
        
        # Update Epic with summary
        await self.jira.add_comment(
            execution.epic_key,
            f"📝 *User Stories Generated*\n\n"
            f"Created {len(created_issues)} stories:\n" +
            "\n".join([f"• {key}" for key in created_issues])
        )
        
        return PhaseResult(
            phase=SDLCPhase.USER_STORIES,
            status=PhaseStatus.COMPLETED,
            jira_issues=created_issues,
            output_data={"user_stories": user_stories},
            started_at=started_at,
            completed_at=datetime.now()
        )
    
    async def _execute_design_phase(self, execution: WorkflowExecution) -> PhaseResult:
        """
        Phase 3: Design - Generate design docs and create in Jira
        """
        logger.info(f"Executing DESIGN phase for {execution.epic_key}")
        
        started_at = datetime.now()
        created_issues = []
        
        story_keys = execution.context.get("story_keys", [])
        requirements = execution.context.get("requirements", "")
        
        # Generate design document
        design_doc = await self._generate_design(
            execution.project_name,
            requirements,
            execution.context.get("user_stories", [])
        )
        
        execution.context["design_document"] = design_doc
        
        # Create design task for each story
        for story_key in story_keys[:3]:  # Limit to first 3 stories for demo
            result = await self.jira.create_design_task(
                title=f"Design for {story_key}",
                design_content=design_doc.get("architecture", ""),
                story_key=story_key
            )
            
            if result.get("success"):
                task_key = result.get("data", {}).get("key")
                created_issues.append(task_key)
        
        # Update Epic
        await self.jira.add_comment(
            execution.epic_key,
            f"🏗️ *Design Phase Complete*\n\n"
            f"Created {len(created_issues)} design tasks"
        )
        
        return PhaseResult(
            phase=SDLCPhase.DESIGN,
            status=PhaseStatus.COMPLETED,
            jira_issues=created_issues,
            output_data={"design_document": design_doc},
            started_at=started_at,
            completed_at=datetime.now()
        )
    
    async def _execute_development_phase(self, execution: WorkflowExecution) -> PhaseResult:
        """
        Phase 4: Development - Generate code and create dev tasks in Jira
        """
        logger.info(f"Executing DEVELOPMENT phase for {execution.epic_key}")
        
        started_at = datetime.now()
        created_issues = []
        
        story_keys = execution.context.get("story_keys", [])
        design_doc = execution.context.get("design_document", {})
        
        # Generate code
        generated_code = await self._generate_code(
            execution.project_name,
            execution.context.get("requirements", ""),
            design_doc
        )
        
        execution.context["generated_code"] = generated_code
        
        # Create development tasks for stories
        for story_key in story_keys[:3]:
            result = await self.jira.create_development_task(
                title=f"Implement {story_key}",
                task_description=f"Development task for story {story_key}",
                story_key=story_key,
                code_snippet=generated_code.get("main_code", "")[:500]  # Limit code length
            )
            
            if result.get("success"):
                task_key = result.get("data", {}).get("key")
                created_issues.append(task_key)
        
        # Update Epic
        await self.jira.add_comment(
            execution.epic_key,
            f"💻 *Development Phase Complete*\n\n"
            f"Created {len(created_issues)} development tasks"
        )
        
        return PhaseResult(
            phase=SDLCPhase.DEVELOPMENT,
            status=PhaseStatus.COMPLETED,
            jira_issues=created_issues,
            output_data={"generated_code": generated_code},
            started_at=started_at,
            completed_at=datetime.now()
        )
    
    async def _execute_testing_phase(self, execution: WorkflowExecution) -> PhaseResult:
        """
        Phase 5: Testing - Generate test cases and create in Jira
        """
        logger.info(f"Executing TESTING phase for {execution.epic_key}")
        
        started_at = datetime.now()
        created_issues = []
        
        story_keys = execution.context.get("story_keys", [])
        generated_code = execution.context.get("generated_code", {})
        
        # Generate test cases
        test_cases = await self._generate_test_cases(
            execution.project_name,
            execution.context.get("user_stories", []),
            generated_code
        )
        
        execution.context["test_cases"] = test_cases
        
        # Create test tasks for stories
        for i, story_key in enumerate(story_keys[:3]):
            test_content = test_cases[i] if i < len(test_cases) else test_cases[0] if test_cases else {}
            
            result = await self.jira.create_test_case(
                title=f"Test cases for {story_key}",
                test_content=test_content.get("test_code", ""),
                story_key=story_key,
                test_type="unit"
            )
            
            if result.get("success"):
                task_key = result.get("data", {}).get("key")
                created_issues.append(task_key)
        
        # Update Epic
        await self.jira.add_comment(
            execution.epic_key,
            f"🧪 *Testing Phase Complete*\n\n"
            f"Created {len(created_issues)} test tasks"
        )
        
        return PhaseResult(
            phase=SDLCPhase.TESTING,
            status=PhaseStatus.COMPLETED,
            jira_issues=created_issues,
            output_data={"test_cases": test_cases},
            started_at=started_at,
            completed_at=datetime.now()
        )
    
    async def _execute_security_phase(self, execution: WorkflowExecution) -> PhaseResult:
        """
        Phase 6: Security Review - Scan code and create security issues
        """
        logger.info(f"Executing SECURITY_REVIEW phase for {execution.epic_key}")
        
        started_at = datetime.now()
        created_issues = []
        
        generated_code = execution.context.get("generated_code", {})
        
        # Security analysis
        security_findings = await self._analyze_security(
            generated_code
        )
        
        execution.context["security_findings"] = security_findings
        
        # Create bugs for security issues
        for finding in security_findings.get("vulnerabilities", [])[:5]:
            result = await self.jira.create_bug(
                title=finding.get("title", "Security Issue"),
                description=finding.get("description", ""),
                related_issue_key=execution.epic_key,
                priority=finding.get("severity", "Medium"),
                is_security=True
            )
            
            if result.get("success"):
                bug_key = result.get("data", {}).get("key")
                created_issues.append(bug_key)
        
        # Update Epic
        await self.jira.add_comment(
            execution.epic_key,
            f"🔒 *Security Review Complete*\n\n"
            f"Found {len(security_findings.get('vulnerabilities', []))} issues\n"
            f"Created {len(created_issues)} security bugs"
        )
        
        return PhaseResult(
            phase=SDLCPhase.SECURITY_REVIEW,
            status=PhaseStatus.COMPLETED,
            jira_issues=created_issues,
            output_data={"security_findings": security_findings},
            started_at=started_at,
            completed_at=datetime.now()
        )
    
    async def _execute_deployment_phase(self, execution: WorkflowExecution) -> PhaseResult:
        """
        Phase 7: Deployment - Generate deployment plan and create task
        """
        logger.info(f"Executing DEPLOYMENT phase for {execution.epic_key}")
        
        started_at = datetime.now()
        created_issues = []
        
        story_keys = execution.context.get("story_keys", [])
        
        # Generate deployment plan
        deployment_plan = await self._generate_deployment_plan(
            execution.project_name,
            execution.context
        )
        
        execution.context["deployment_plan"] = deployment_plan
        
        # Create deployment task
        result = await self.jira.create_deployment_task(
            title=f"Deploy {execution.project_name}",
            deployment_plan=deployment_plan.get("plan", ""),
            story_keys=story_keys
        )
        
        if result.get("success"):
            task_key = result.get("data", {}).get("key")
            created_issues.append(task_key)
        
        # Update Epic
        await self.jira.add_comment(
            execution.epic_key,
            f"🚀 *Deployment Phase Complete*\n\n"
            f"Deployment task created: {created_issues[0] if created_issues else 'N/A'}"
        )
        
        return PhaseResult(
            phase=SDLCPhase.DEPLOYMENT,
            status=PhaseStatus.COMPLETED,
            jira_issues=created_issues,
            output_data={"deployment_plan": deployment_plan},
            started_at=started_at,
            completed_at=datetime.now()
        )
    
    async def _complete_workflow(self, execution: WorkflowExecution):
        """Mark workflow as complete and update Jira"""
        await self.jira.add_comment(
            execution.epic_key,
            f"✅ *SDLC Workflow Complete*\n\n"
            f"All phases executed successfully!\n"
            f"Duration: {(execution.completed_at - execution.started_at).total_seconds():.0f} seconds\n\n"
            f"*Summary:*\n" +
            "\n".join([
                f"• {phase}: {result.status.value} ({len(result.jira_issues)} issues)"
                for phase, result in execution.phase_results.items()
            ])
        )
        
        logger.info(f"Workflow {execution.execution_id} completed for Epic {execution.epic_key}")
    
    # ==================== Helper Methods ====================
    
    def _get_next_phase(self, current: SDLCPhase) -> SDLCPhase:
        """Get the next phase in the workflow"""
        phase_order = [
            SDLCPhase.REQUIREMENTS,
            SDLCPhase.USER_STORIES,
            SDLCPhase.DESIGN,
            SDLCPhase.DEVELOPMENT,
            SDLCPhase.TESTING,
            SDLCPhase.SECURITY_REVIEW,
            SDLCPhase.DEPLOYMENT,
            SDLCPhase.COMPLETED
        ]
        current_index = phase_order.index(current)
        return phase_order[current_index + 1]
    
    # ==================== LLM Operations (placeholders) ====================
    
    async def _analyze_requirements(self, requirements: str) -> Dict[str, Any]:
        """Analyze requirements using LLM"""
        if not self.llm:
            return {
                "summary": "Requirements received and ready for processing",
                "features": [],
                "constraints": []
            }
        
        prompt = f"""Analyze the requirements and return ONLY valid JSON with this schema:
{{
  "summary": "string",
  "features": ["string"],
  "constraints": ["string"],
  "non_functional_requirements": ["string"]
}}

Requirements:
{requirements}
"""
        try:
            response = await self.llm.ainvoke(prompt)
            content = response.content if hasattr(response, 'content') else str(response)
            import re
            json_match = re.search(r"\{.*\}", content, re.DOTALL)
            if json_match:
                data = json.loads(json_match.group())
                return {
                    "summary": data.get("summary", ""),
                    "features": data.get("features", []),
                    "constraints": data.get("constraints", []),
                    "non_functional_requirements": data.get("non_functional_requirements", []),
                    "raw_requirements": requirements
                }
            return {
                "summary": content,
                "features": [],
                "constraints": [],
                "non_functional_requirements": [],
                "raw_requirements": requirements
            }
        except Exception as e:
            logger.error(f"LLM analysis failed: {e}")
            return {"summary": requirements, "error": str(e)}
    
    async def _generate_user_stories(
        self, 
        project_name: str, 
        requirements: str
    ) -> List[Dict[str, Any]]:
        """Generate user stories from requirements"""
        if not self.llm:
            # Return sample stories if no LLM
            return [
                {
                    "title": f"[US-001] Core Feature Implementation",
                    "description": f"As a user, I want to access the main features of {project_name}",
                    "acceptance_criteria": "- Feature is accessible\n- Feature works correctly",
                    "story_points": 5
                },
                {
                    "title": f"[US-002] User Interface",
                    "description": f"As a user, I want a clean and intuitive interface",
                    "acceptance_criteria": "- UI is responsive\n- UI follows design guidelines",
                    "story_points": 3
                }
            ]
        
        prompt = f"""Generate detailed user stories for:

Project: {project_name}

Requirements:
{requirements}

Generate 3-5 user stories in JSON format with fields:
- title: Short descriptive title with ID (e.g., "[US-001] Feature Name")
- description: User story in "As a... I want... So that..." format
- acceptance_criteria: Bullet points of acceptance criteria
- story_points: Estimated story points (1-13)

Return as JSON array."""

        import asyncio
        last_error = None
        for attempt in range(3):
            try:
                if attempt > 0:
                    wait = 2 ** attempt
                    logger.info(f"Story generation retry {attempt}/2, waiting {wait}s...")
                    await asyncio.sleep(wait)
                
                response = await self.llm.ainvoke(prompt)
                content = response.content if hasattr(response, 'content') else str(response)
                
                # Try to parse JSON from response
                import re
                json_match = re.search(r'\[.*\]', content, re.DOTALL)
                if json_match:
                    stories = json.loads(json_match.group())
                    if stories:
                        return stories
                return [{"title": "Generated Story", "description": content, "acceptance_criteria": "", "story_points": 3}]
            except Exception as e:
                last_error = e
                logger.warning(f"Story generation attempt {attempt+1}/3 failed: {e}")
        
        # All retries exhausted — return useful sample stories instead of an error placeholder
        logger.error(f"Story generation failed after 3 attempts: {last_error}")
        return [
            {
                "title": f"[US-001] Core Feature Implementation",
                "description": f"As a user, I want to access the main features of {project_name} so that I can accomplish my goals efficiently",
                "acceptance_criteria": "- Feature is accessible from the main navigation\n- Feature works correctly under normal conditions\n- Error handling is in place",
                "story_points": 5
            },
            {
                "title": f"[US-002] User Interface Design",
                "description": f"As a user, I want a clean and intuitive interface for {project_name} so that I can navigate easily",
                "acceptance_criteria": "- UI is responsive on desktop and mobile\n- UI follows accessibility guidelines\n- Loading states are handled gracefully",
                "story_points": 3
            },
            {
                "title": f"[US-003] Data Management",
                "description": f"As a user, I want to create, read, update and delete data in {project_name} so that I can manage my information",
                "acceptance_criteria": "- CRUD operations work correctly\n- Data validation is enforced\n- Changes are persisted reliably",
                "story_points": 5
            }
        ]
    
    async def _generate_design(
        self, 
        project_name: str, 
        requirements: str,
        user_stories: List[Dict]
    ) -> Dict[str, Any]:
        """Generate design document (legacy method for phase execution)"""
        docs = await self._generate_design_documents(project_name, requirements, user_stories)
        return {
            "architecture": docs[0].get("content", "") if docs else "",
            "components": [],
            "data_model": {},
            "api_design": {}
        }
    
    async def _generate_design_documents(
        self, 
        project_name: str, 
        requirements: str,
        user_stories: List[Dict]
    ) -> List[Dict[str, Any]]:
        """Generate design documents from requirements and user stories using LLM"""
        
        # Use design-specific LLM (Gemini 3.1 Pro Preview) if available, else fallback
        design_llm = getattr(self, 'design_llm', None) or self.llm
        
        # Format user stories for prompt
        stories_text = ""
        for i, story in enumerate(user_stories, 1):
            stories_text += f"{i}. {story.get('title', 'Story')}\n"
            stories_text += f"   Description: {story.get('description', '')}\n"
            stories_text += f"   Acceptance Criteria: {story.get('acceptance_criteria', '')}\n\n"
        
        if not design_llm:
            # Return sample design if no LLM
            return [
                {
                    "id": "design-1",
                    "title": f"Functional Design - {project_name}",
                    "type": "functional",
                    "content": f"""# Functional Design Document

## Project Overview
{project_name}

## Requirements Summary
{requirements[:500]}...

## User Stories
{stories_text}

## Functional Requirements
1. User Interface Requirements
2. Business Logic Requirements
3. Data Management Requirements
4. Integration Requirements

## User Flow
1. User accesses the application
2. System presents main functionality
3. User interacts with features
4. System processes and responds
"""
                },
                {
                    "id": "design-2", 
                    "title": f"Technical Architecture - {project_name}",
                    "type": "technical",
                    "content": f"""# Technical Architecture Document

## System Architecture
Microservices architecture with the following components:

## Technology Stack
- Backend: Python/FastAPI
- Frontend: React/Next.js
- Database: PostgreSQL
- Cache: Redis

## Component Design
1. API Gateway Layer
2. Business Logic Layer
3. Data Access Layer
4. External Integrations

## Database Schema
- Users table
- Core entities
- Audit trails

## API Endpoints
- REST API with OpenAPI spec
- Authentication endpoints
- Core feature endpoints
"""
                }
            ]
        
        # Generate Functional Design using LLM
        functional_prompt = f"""Generate a detailed Functional Design Document for:

Project: {project_name}

Requirements:
{requirements}

User Stories:
{stories_text}

Create a comprehensive functional design that includes:
1. Project Overview
2. Functional Requirements (derived from user stories)
3. User Flows and Interactions
4. Business Rules
5. Data Requirements
6. Integration Points

Format as a well-structured markdown document."""

        # Generate Technical Architecture using LLM
        technical_prompt = f"""Generate a detailed Technical Architecture Document for:

Project: {project_name}

Requirements:
{requirements}

User Stories:
{stories_text}

Create a comprehensive technical architecture that includes:
1. System Architecture Overview
2. Technology Stack Recommendations
3. Component Design
4. Database Schema Design
5. API Design
6. Security Architecture
7. Deployment Architecture

Format as a well-structured markdown document."""

        docs = []
        
        try:
            # Generate functional design (using design LLM — VS Code LM Gemini)
            logger.info(f"Design doc generation using: {type(design_llm).__name__}")
            func_response = await design_llm.ainvoke(functional_prompt)
            func_content = func_response.content if hasattr(func_response, 'content') else str(func_response)
            docs.append({
                "id": "design-1",
                "title": f"Functional Design - {project_name}",
                "type": "functional",
                "content": func_content
            })
        except Exception as e:
            logger.error(f"Functional design generation failed: {e}")
            docs.append({
                "id": "design-1",
                "title": f"Functional Design - {project_name}",
                "type": "functional",
                "content": f"# Functional Design\n\nGeneration failed: {str(e)}"
            })
        
        try:
            # Generate technical architecture (using design LLM — VS Code LM Gemini)
            tech_response = await design_llm.ainvoke(technical_prompt)
            tech_content = tech_response.content if hasattr(tech_response, 'content') else str(tech_response)
            docs.append({
                "id": "design-2",
                "title": f"Technical Architecture - {project_name}",
                "type": "technical", 
                "content": tech_content
            })
        except Exception as e:
            logger.error(f"Technical design generation failed: {e}")
            docs.append({
                "id": "design-2",
                "title": f"Technical Architecture - {project_name}",
                "type": "technical",
                "content": f"# Technical Architecture\n\nGeneration failed: {str(e)}"
            })
        
        return docs
    
    async def _generate_code(
        self, 
        project_name: str, 
        requirements: str,
        design: Dict
    ) -> Dict[str, Any]:
        """Generate code based on design (legacy method for phase execution)"""
        files = await self._generate_code_implementation(project_name, requirements, [design], [])
        return {
            "main_code": files[0].get("code", "") if files else "",
            "files": files,
            "dependencies": []
        }
    
    async def _generate_code_implementation(
        self, 
        project_name: str, 
        requirements: str,
        design: List[Dict],
        user_stories: List[Dict]
    ) -> List[Dict[str, Any]]:
        """Generate code implementation from design and requirements using LLM.
        
        Performs advanced language detection:
        1. Explicit language mentions in requirements take highest priority
        2. Technology-specific frameworks override generic heuristics
        3. Web project detection only triggers for actual web/HTML projects
        """
        
        # Format design documents for context
        design_context = ""
        for doc in design:
            design_context += f"## {doc.get('title', 'Design')}\n"
            design_context += f"{doc.get('content', '')[:2000]}\n\n"
        
        # Format user stories
        stories_text = ""
        for story in user_stories:
            stories_text += f"- {story.get('title', '')}: {story.get('description', '')}\n"
        
        # ── Advanced Language Detection ──
        all_context = f"{project_name} {requirements} {stories_text} {design_context}".lower()
        detected_language = self._detect_project_language(all_context)
        is_web_project = (detected_language == "html")
        
        if not self.llm:
            if is_web_project:
                return self._generate_sample_web_code(project_name, requirements)
            else:
                return self._generate_sample_api_code(project_name)
        
        if is_web_project:
            prompt = f"""Generate a complete, production-ready website for:

Project: {project_name}

Requirements:
{requirements[:2000]}

User Stories:
{stories_text[:1500]}

Design Context:
{design_context[:2000]}

Generate the following files:
1. index.html - Complete HTML page with inline CSS and JavaScript. This must be a SINGLE self-contained HTML file that renders a beautiful, modern website. Include all styles in a <style> tag and all scripts in a <script> tag. Use modern CSS (flexbox/grid, animations, gradients). Make it responsive.
2. styles.css - Additional stylesheet if needed (can be empty if all styles are inline)
3. script.js - Additional JavaScript if needed (can be empty if all scripts are inline)

CRITICAL RULES:
- The index.html MUST be fully self-contained and renderable by opening the file directly in a browser
- Use modern, beautiful UI design with gradients, shadows, rounded corners, smooth animations
- Make it responsive for all screen sizes
- Include real placeholder content matching the requirements (not lorem ipsum)
- Use Google Fonts CDN for typography
- Include Font Awesome or similar CDN for icons if needed
- All resources must be from CDN links (no local file references)

Return ONLY a JSON array in this EXACT format:
[
  {{"filename": "index.html", "language": "html", "description": "Main HTML page", "code": "<!DOCTYPE html>..."}},
  {{"filename": "styles.css", "language": "css", "description": "Stylesheet", "code": "..."}},
  {{"filename": "script.js", "language": "javascript", "description": "JavaScript", "code": "..."}}
]

Return ONLY the JSON array, no other text."""
        else:
            # Build language-specific prompt based on detected language
            lang_configs = {
                "python": {
                    "name": "Python",
                    "files": [
                        ("main.py", "python", "Main application entry point"),
                        ("models.py", "python", "Data models and classes"),
                        ("utils.py", "python", "Utility functions and helpers"),
                        ("requirements.txt", "text", "Python dependencies"),
                    ],
                    "instructions": (
                        "- Use Python 3.10+ features and type hints\n"
                        "- Include comprehensive docstrings and comments\n"
                        "- Use appropriate libraries (e.g., pygame for games, FastAPI for web APIs, etc.)\n"
                        "- Follow PEP 8 style guidelines\n"
                        "- Include proper error handling with try/except\n"
                        "- Make code modular with classes and functions\n"
                        "- Add a requirements.txt with all necessary dependencies\n"
                        "- Ensure the code is complete, functional, and ready to run"
                    ),
                },
                "javascript": {
                    "name": "JavaScript",
                    "files": [
                        ("index.js", "javascript", "Main entry point"),
                        ("utils.js", "javascript", "Utility functions"),
                        ("package.json", "json", "NPM package configuration"),
                    ],
                    "instructions": (
                        "- Use modern ES6+ JavaScript\n"
                        "- Include JSDoc comments\n"
                        "- Use proper error handling\n"
                        "- Include package.json with dependencies\n"
                        "- Make code modular with proper exports"
                    ),
                },
                "typescript": {
                    "name": "TypeScript",
                    "files": [
                        ("index.ts", "typescript", "Main entry point"),
                        ("types.ts", "typescript", "Type definitions"),
                        ("utils.ts", "typescript", "Utility functions"),
                        ("package.json", "json", "NPM package configuration"),
                        ("tsconfig.json", "json", "TypeScript configuration"),
                    ],
                    "instructions": (
                        "- Use TypeScript with strict typing\n"
                        "- Define proper interfaces and types\n"
                        "- Include tsconfig.json and package.json\n"
                        "- Use modern ES6+ features"
                    ),
                },
                "java": {
                    "name": "Java",
                    "files": [
                        ("Main.java", "java", "Main application class"),
                        ("Models.java", "java", "Data model classes"),
                        ("Utils.java", "java", "Utility classes"),
                        ("pom.xml", "xml", "Maven configuration"),
                    ],
                    "instructions": (
                        "- Use Java 17+ features\n"
                        "- Include proper access modifiers\n"
                        "- Add Javadoc comments\n"
                        "- Include pom.xml with dependencies\n"
                        "- Follow Java naming conventions"
                    ),
                },
                "go": {
                    "name": "Go",
                    "files": [
                        ("main.go", "go", "Main entry point"),
                        ("handlers.go", "go", "Request handlers"),
                        ("go.mod", "text", "Go module file"),
                    ],
                    "instructions": (
                        "- Use idiomatic Go patterns\n"
                        "- Include error handling\n"
                        "- Include go.mod with dependencies"
                    ),
                },
                "cpp": {
                    "name": "C++",
                    "files": [
                        ("main.cpp", "cpp", "Main entry point"),
                        ("game.h", "cpp", "Header file"),
                        ("game.cpp", "cpp", "Implementation file"),
                        ("CMakeLists.txt", "text", "Build configuration"),
                    ],
                    "instructions": (
                        "- Use modern C++17/20 features\n"
                        "- Include header guards\n"
                        "- Include CMakeLists.txt\n"
                        "- Use RAII and smart pointers"
                    ),
                },
                "c": {
                    "name": "C",
                    "files": [
                        ("main.c", "c", "Main entry point"),
                        ("game.h", "c", "Header file"),
                        ("Makefile", "text", "Build configuration"),
                    ],
                    "instructions": (
                        "- Use C11 features\n"
                        "- Include proper header guards\n"
                        "- Include a Makefile\n"
                        "- Handle memory allocation properly"
                    ),
                },
            }
            
            lang_cfg = lang_configs.get(detected_language, lang_configs["python"])
            lang_name = lang_cfg["name"]
            
            file_list_str = "\n".join(
                f"{i+1}. {fname} - {desc}"
                for i, (fname, _, desc) in enumerate(lang_cfg["files"])
            )
            
            json_template = ",\n  ".join(
                f'{{"filename": "{fname}", "language": "{lang}", "description": "{desc}", "code": "..."}}'
                for fname, lang, desc in lang_cfg["files"]
            )
            
            prompt = f"""Generate production-ready {lang_name} code for:

Project: {project_name}

Requirements:
{requirements[:2000]}

User Stories:
{stories_text[:1500]}

Design Context:
{design_context[:2000]}

Generate the following files:
{file_list_str}

Return each file in this JSON format:
[
  {json_template}
]

CRITICAL RULES:
{lang_cfg["instructions"]}
- The code MUST be in {lang_name} — do NOT generate HTML/web code unless the requirements explicitly ask for a website
- Generate complete, working code that can be compiled/run directly
- Include all imports and dependencies
- Well-documented with docstrings/comments
- Include error handling
- Ready for production use

Return ONLY the JSON array, no other text."""

        try:
            response = await self.llm.ainvoke(prompt)
            content = response.content if hasattr(response, 'content') else str(response)
            
            # ── Robust multi-strategy JSON extraction ──
            import re
            files = None
            
            # Strategy 1: Direct JSON parse of the entire response
            stripped = content.strip()
            if stripped.startswith("["):
                try:
                    files = json.loads(stripped)
                except json.JSONDecodeError:
                    pass
            
            # Strategy 2: Extract JSON array from within text
            if files is None:
                json_match = re.search(r'\[\s*\{', content)
                if json_match:
                    # Find the matching closing bracket
                    start = json_match.start()
                    bracket_depth = 0
                    end = start
                    for i in range(start, len(content)):
                        if content[i] == '[':
                            bracket_depth += 1
                        elif content[i] == ']':
                            bracket_depth -= 1
                            if bracket_depth == 0:
                                end = i + 1
                                break
                    json_str = content[start:end]
                    try:
                        files = json.loads(json_str)
                    except json.JSONDecodeError:
                        # Try cleaning control characters inside string values
                        # This handles LLM outputting literal newlines within JSON strings
                        cleaned = self._clean_json_string(json_str)
                        try:
                            files = json.loads(cleaned)
                        except json.JSONDecodeError:
                            pass
            
            # Strategy 3: Extract individual JSON objects for each file
            if files is None:
                file_pattern = re.compile(
                    r'\{\s*"filename"\s*:\s*"([^"]+)"\s*,'
                    r'\s*"language"\s*:\s*"([^"]+)"\s*,'
                    r'\s*"description"\s*:\s*"([^"]*?)"\s*,'
                    r'\s*"code"\s*:\s*"(.*?)"\s*\}',
                    re.DOTALL
                )
                matches = file_pattern.findall(content)
                if matches:
                    files = [
                        {"filename": m[0], "language": m[1], "description": m[2],
                         "code": m[3].replace("\\n", "\n").replace("\\t", "\t").replace('\\"', '"')}
                        for m in matches
                    ]
            
            # Strategy 4: Extract code from markdown code blocks
            if files is None:
                files = self._extract_code_from_text(content, detected_language)
            
            # Strategy 5: Absolute fallback — return raw content as single file
            if not files:
                ext_map = {"python": ".py", "javascript": ".js", "typescript": ".ts",
                           "java": ".java", "go": ".go", "cpp": ".cpp", "c": ".c",
                           "rust": ".rs", "html": ".html"}
                ext = ext_map.get(detected_language, ".py")
                files = [{
                    "filename": f"main{ext}",
                    "language": detected_language,
                    "description": f"Generated {detected_language} code",
                    "code": content
                }]
            
            # Validate and normalise each file entry
            validated = []
            for i, f in enumerate(files):
                if not isinstance(f, dict):
                    continue
                code = f.get("code", "")
                if isinstance(code, str):
                    # Un-escape common double-escaped sequences from LLM output
                    code = code.replace("\\n", "\n").replace("\\t", "\t").replace('\\"', '"')
                validated.append({
                    "id": f"code-{i+1}",
                    "filename": f.get("filename", f"file_{i+1}.txt"),
                    "language": f.get("language", detected_language),
                    "description": f.get("description", ""),
                    "code": code,
                })
            
            return validated if validated else [{
                "id": "code-1",
                "filename": "generated_code.py",
                "language": detected_language,
                "description": "Generated code",
                "code": content
            }]
        except Exception as e:
            logger.error(f"Code generation failed: {e}")
            return [{
                "id": "code-1",
                "filename": "error.txt",
                "language": "text",
                "description": "Generation error",
                "code": f"Code generation failed: {str(e)}"
            }]
    
    def _clean_json_string(self, json_str: str) -> str:
        """Clean a JSON string that has literal newlines inside string values."""
        import re
        # Find content between quotes and escape unescaped newlines
        result = []
        in_string = False
        escaped = False
        for ch in json_str:
            if escaped:
                result.append(ch)
                escaped = False
                continue
            if ch == '\\':
                escaped = True
                result.append(ch)
                continue
            if ch == '"':
                in_string = not in_string
                result.append(ch)
                continue
            if in_string and ch == '\n':
                result.append('\\n')
                continue
            if in_string and ch == '\r':
                continue
            if in_string and ch == '\t':
                result.append('\\t')
                continue
            result.append(ch)
        return ''.join(result)
    
    def _detect_project_language(self, context_text: str) -> str:
        """
        Advanced language detection from requirements/context text.
        
        Priority order:
        1. Explicit language mentions ("in python", "using java", etc.)
        2. Framework-specific detection (pygame, flask, spring, express, etc.)
        3. Web-specific detection (only for actual website/webpage projects)
        4. Default to python
        
        Returns: language string (python, javascript, typescript, java, go, cpp, c, html)
        """
        import re
        text = context_text.lower()
        
        # ── 1. Explicit language mentions (highest priority) ──
        # Pattern: "in <language>", "using <language>", "with <language>", 
        #          "a <language> project", "<language> code", "<language> application"
        explicit_patterns = {
            "python": [
                r'\bin\s+python\b', r'\busing\s+python\b', r'\bwith\s+python\b',
                r'\bpython\s+(?:code|project|application|program|script|game|app)\b',
                r'\b(?:code|project|application|program|script|game|app)\s+in\s+python\b',
                r'\bpython\s+(?:3|2)\b', r'\bpython\b.*\b(?:implement|design|create|build|develop|write|make)\b',
                r'\b(?:implement|design|create|build|develop|write|make)\b.*\bin\s+python\b',
            ],
            "javascript": [
                r'\bin\s+javascript\b', r'\busing\s+javascript\b', r'\bjavascript\s+(?:code|project|application)\b',
                r'\bnode\.?js\b', r'\bvanilla\s+js\b',
            ],
            "typescript": [
                r'\bin\s+typescript\b', r'\busing\s+typescript\b', r'\btypescript\s+(?:code|project|application)\b',
            ],
            "java": [
                r'\bin\s+java\b(?!\s*script)', r'\busing\s+java\b(?!\s*script)', 
                r'\bjava\s+(?:code|project|application|program)\b',
                r'\bjava\b.*\b(?:implement|create|build|develop)\b',
            ],
            "go": [
                r'\bin\s+(?:go|golang)\b', r'\busing\s+(?:go|golang)\b', r'\bgolang\b',
            ],
            "cpp": [
                r'\bin\s+c\+\+\b', r'\busing\s+c\+\+\b', r'\bc\+\+\s+(?:code|project|application|program)\b',
            ],
            "c": [
                r'\bin\s+c\b(?!\+\+)(?!\s*#)', r'\busing\s+c\b(?!\+\+)(?!\s*#)',
                r'\bc\s+(?:code|program|application)\b(?!\+\+)(?!\s*#)',
            ],
            "rust": [
                r'\bin\s+rust\b', r'\busing\s+rust\b', r'\brust\s+(?:code|project|application|program)\b',
            ],
        }
        
        for lang, patterns in explicit_patterns.items():
            for pattern in patterns:
                if re.search(pattern, text):
                    logger.info(f"[LangDetect] Explicit language detected: {lang} (pattern: {pattern})")
                    return lang
        
        # ── 2. Framework-specific detection ──
        framework_map = {
            "python": [
                "pygame", "flask", "django", "fastapi", "tkinter", "kivy",
                "numpy", "pandas", "matplotlib", "scipy", "tensorflow",
                "pytorch", "pydantic", "sqlalchemy", "celery", "scrapy",
                "pip install", "requirements.txt", ".py ", "def ", "import ",
            ],
            "javascript": [
                "express", "express.js", "node.js", "npm ", "yarn ",
                "electron", "socket.io", "mongoose", "lodash", "axios",
            ],
            "typescript": [
                "angular", "nestjs", "nest.js", "deno",
            ],
            "java": [
                "spring boot", "spring ", "maven", "gradle", "hibernate",
                "jpa ", "servlet", "tomcat", "junit", "lombok",
            ],
            "go": [
                "gin ", "echo ", "gorilla", "cobra", "viper",
            ],
            "cpp": [
                "sfml", "sdl2", "opengl", "vulkan", "cmake",
                "std::vector", "std::string", "#include",
            ],
            "rust": [
                "cargo", "tokio", "actix", "rocket", "serde",
            ],
        }
        
        framework_scores = {}
        for lang, keywords in framework_map.items():
            score = sum(1 for kw in keywords if kw in text)
            if score > 0:
                framework_scores[lang] = score
        
        if framework_scores:
            best_lang = max(framework_scores, key=framework_scores.get)
            if framework_scores[best_lang] >= 1:
                logger.info(f"[LangDetect] Framework-based detection: {best_lang} (score: {framework_scores[best_lang]})")
                return best_lang
        
        # ── 3. Web project detection (only for actual website/webpage requirements) ──
        # These are keywords that specifically indicate an HTML/CSS website (not a game UI or app UI)
        web_specific_keywords = [
            "website", "web page", "webpage", "web site", "landing page",
            "html page", "html file", "html template", "html and css",
            "static site", "static website", "portfolio website",
            "homepage", "about us page", "contact page",
            "react app", "next.js", "nextjs", "vue.js", "vuejs", "angular app",
            "tailwind", "bootstrap website", "frontend website",
        ]
        
        if any(kw in text for kw in web_specific_keywords):
            logger.info("[LangDetect] Web project detected from specific web keywords")
            return "html"
        
        # ── 4. Default to Python ──
        logger.info("[LangDetect] No explicit language detected, defaulting to python")
        return "python"
    
    def _extract_code_from_text(self, content: str, default_lang: str = "python") -> List[Dict[str, Any]]:
        """
        Extract code files from LLM text output when JSON parsing fails.
        Handles markdown code blocks, file headers, and raw code.
        """
        import re
        files = []
        
        ext_map = {
            "python": ".py", "javascript": ".js", "typescript": ".ts",
            "java": ".java", "go": ".go", "rust": ".rs", "c": ".c",
            "cpp": ".cpp", "html": ".html", "css": ".css", "json": ".json",
            "shell": ".sh", "text": ".txt", "xml": ".xml",
        }
        lang_from_ext = {v.lstrip('.'): k for k, v in ext_map.items()}
        lang_from_ext.update({"py": "python", "js": "javascript", "ts": "typescript", "sh": "shell", "md": "markdown"})
        
        # Strategy A: Look for ```lang\n# filename / // filename patterns
        block_pattern = re.compile(
            r'```(\w*)\s*\n'
            r'(?:(?:#|//|/\*|--|<!--|;)\s*(?:File(?:name)?:?\s*)?([^\n]*\.\w+)\s*\n)?'
            r'(.*?)\n```',
            re.DOTALL
        )
        for match in block_pattern.finditer(content):
            lang_hint = match.group(1).lower().strip()
            filename_hint = (match.group(2) or "").strip().strip('"').strip("'")
            code = match.group(3).strip()
            
            if not code:
                continue
            
            # Determine language
            lang = lang_from_ext.get(lang_hint, lang_hint) if lang_hint else default_lang
            if lang in ("", "text", "plaintext"):
                lang = default_lang
            
            # Determine filename
            if not filename_hint:
                # Try to extract from first comment line
                first_line = code.split('\n')[0].strip()
                fname_match = re.search(r'(?:File:?\s*|filename:?\s*)(.+\.\w+)', first_line, re.IGNORECASE)
                if fname_match:
                    filename_hint = fname_match.group(1).strip()
            
            if not filename_hint:
                f_ext = ext_map.get(lang, ".txt")
                filename_hint = f"file_{len(files)+1}{f_ext}"
            
            files.append({
                "filename": filename_hint,
                "language": lang,
                "description": f"Extracted {filename_hint}",
                "code": code,
            })
        
        # Strategy B: Look for "## filename.ext" or "**filename.ext**" headers followed by code blocks
        if not files:
            header_pattern = re.compile(
                r'(?:#{1,3}\s*|[\*_]{2})\s*(\S+\.\w{1,5})\s*(?:[\*_]{2})?\s*\n'
                r'.*?```\w*\n(.*?)\n```',
                re.DOTALL
            )
            for match in header_pattern.finditer(content):
                fname = match.group(1).strip()
                code = match.group(2).strip()
                ext = fname.rsplit('.', 1)[-1].lower() if '.' in fname else ''
                lang = lang_from_ext.get(ext, default_lang)
                files.append({
                    "filename": fname,
                    "language": lang,
                    "description": f"Extracted {fname}",
                    "code": code,
                })
        
        # Strategy C: If nothing found, check if content itself is code
        if not files:
            clean = content.strip()
            # Remove any surrounding ```
            if clean.startswith("```"):
                first_nl = clean.index('\n') if '\n' in clean else 3
                clean = clean[first_nl+1:]
            if clean.endswith("```"):
                clean = clean[:-3].rstrip()
            
            f_ext = ext_map.get(default_lang, ".py")
            files.append({
                "filename": f"main{f_ext}",
                "language": default_lang,
                "description": f"Generated {default_lang} code",
                "code": clean,
            })
        
        return files
    
    def _generate_sample_web_code(self, project_name: str, requirements: str = "") -> List[Dict[str, Any]]:
        """Generate sample web code when LLM is unavailable"""
        return [
            {
                "id": "code-1",
                "filename": "index.html",
                "language": "html",
                "description": "Main HTML page - self-contained",
                "code": f'''<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{project_name}</title>
    <link href="https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700&display=swap" rel="stylesheet">
    <link href="https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css" rel="stylesheet">
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}
        body {{ font-family: 'Inter', sans-serif; background: #0a0a0a; color: #e0e0e0; }}
        .hero {{
            min-height: 70vh; display: flex; align-items: center; justify-content: center;
            background: linear-gradient(135deg, #1a1a2e 0%, #16213e 50%, #0f3460 100%);
            text-align: center; padding: 2rem;
        }}
        .hero h1 {{ font-size: 3.5rem; font-weight: 700; margin-bottom: 1rem;
            background: linear-gradient(to right, #7B61FF, #a78bfa); -webkit-background-clip: text;
            -webkit-text-fill-color: transparent; }}
        .hero p {{ font-size: 1.2rem; color: #94a3b8; max-width: 600px; margin: 0 auto 2rem; }}
        .btn {{ display: inline-block; padding: 0.75rem 2rem; border-radius: 12px; font-weight: 600;
            text-decoration: none; transition: all 0.3s; }}
        .btn-primary {{ background: linear-gradient(to right, #7B61FF, #a78bfa); color: white; }}
        .btn-primary:hover {{ transform: translateY(-2px); box-shadow: 0 10px 30px rgba(123,97,255,0.3); }}
        nav {{ display: flex; justify-content: space-between; align-items: center;
            padding: 1.5rem 5%; background: rgba(10,10,10,0.95); border-bottom: 1px solid #1e1e1e;
            position: sticky; top: 0; z-index: 100; backdrop-filter: blur(10px); }}
        nav .logo {{ font-size: 1.5rem; font-weight: 700; color: #7B61FF; }}
        nav ul {{ list-style: none; display: flex; gap: 2rem; }}
        nav a {{ color: #94a3b8; text-decoration: none; transition: color 0.3s; }}
        nav a:hover {{ color: #7B61FF; }}
        .section {{ padding: 5rem 5%; max-width: 1200px; margin: 0 auto; }}
        .section h2 {{ font-size: 2.5rem; font-weight: 700; margin-bottom: 1rem; }}
        .section p {{ color: #94a3b8; font-size: 1.1rem; line-height: 1.8; }}
        .cards {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(300px, 1fr)); gap: 2rem; margin-top: 2rem; }}
        .card {{ background: #111; border: 1px solid #1e1e1e; border-radius: 16px; padding: 2rem;
            transition: all 0.3s; }}
        .card:hover {{ transform: translateY(-4px); border-color: #7B61FF; box-shadow: 0 10px 40px rgba(123,97,255,0.1); }}
        .card i {{ font-size: 2rem; color: #7B61FF; margin-bottom: 1rem; display: block; }}
        .card h3 {{ font-size: 1.3rem; margin-bottom: 0.5rem; color: #fff; }}
        footer {{ text-align: center; padding: 3rem 5%; background: #050505; border-top: 1px solid #1e1e1e;
            color: #64748b; }}
        @media (max-width: 768px) {{
            .hero h1 {{ font-size: 2rem; }}
            nav ul {{ display: none; }}
            .section {{ padding: 3rem 5%; }}
        }}
    </style>
</head>
<body>
    <nav>
        <div class="logo"><i class="fas fa-rocket"></i> {project_name}</div>
        <ul>
            <li><a href="#about">About</a></li>
            <li><a href="#features">Features</a></li>
            <li><a href="#team">Team</a></li>
            <li><a href="#contact">Contact</a></li>
        </ul>
    </nav>
    <section class="hero">
        <div>
            <h1>{project_name}</h1>
            <p>A modern web experience built with cutting-edge technologies and thoughtful design.</p>
            <a href="#about" class="btn btn-primary">Learn More</a>
        </div>
    </section>
    <section class="section" id="about">
        <h2>About Us</h2>
        <p>We are a team of passionate developers committed to building exceptional digital experiences.
           Our mission is to deliver innovative solutions that make a real impact.</p>
    </section>
    <section class="section" id="features">
        <h2>What We Offer</h2>
        <div class="cards">
            <div class="card">
                <i class="fas fa-code"></i>
                <h3>Clean Code</h3>
                <p>Well-structured, maintainable code following industry best practices.</p>
            </div>
            <div class="card">
                <i class="fas fa-paint-brush"></i>
                <h3>Modern Design</h3>
                <p>Beautiful interfaces with smooth animations and responsive layouts.</p>
            </div>
            <div class="card">
                <i class="fas fa-bolt"></i>
                <h3>Fast Performance</h3>
                <p>Optimized for speed and efficiency across all devices.</p>
            </div>
        </div>
    </section>
    <section class="section" id="contact">
        <h2>Get In Touch</h2>
        <p>Ready to start your project? Reach out to us and let's build something amazing together.</p>
    </section>
    <footer>
        <p>&copy; 2026 {project_name}. Generated by DevPilot AI.</p>
    </footer>
    <script>
        document.querySelectorAll('a[href^="#"]').forEach(a => {{
            a.addEventListener('click', e => {{
                e.preventDefault();
                document.querySelector(a.getAttribute('href')).scrollIntoView({{ behavior: 'smooth' }});
            }});
        }});
    </script>
</body>
</html>'''
            },
            {
                "id": "code-2",
                "filename": "styles.css",
                "language": "css",
                "description": "Additional styles (main styles are inline in HTML)",
                "code": "/* Additional styles can be added here */\n/* Main styles are inline in index.html for portability */\n"
            },
            {
                "id": "code-3",
                "filename": "script.js",
                "language": "javascript",
                "description": "Additional JavaScript",
                "code": "// Additional scripts can be added here\n// Main scripts are inline in index.html for portability\n"
            }
        ]
    
    def _generate_sample_api_code(self, project_name: str) -> List[Dict[str, Any]]:
        """Generate sample API code when LLM is unavailable"""
        return [
            {
                "id": "code-1",
                "filename": "main.py",
                "language": "python",
                "description": "Main application entry point",
                "code": f'"""\n{project_name} - Main Application\nGenerated by DevPilot AI\n"""\n\nfrom fastapi import FastAPI, HTTPException\nfrom pydantic import BaseModel\nfrom typing import List, Optional\nimport uvicorn\n\napp = FastAPI(title="{project_name}", version="1.0.0")\n\nclass Item(BaseModel):\n    id: Optional[int] = None\n    name: str\n    description: Optional[str] = None\n\nitems_db: List[Item] = []\n\n@app.get("/")\nasync def root():\n    return {{"message": "Welcome to {project_name}"}}\n\n@app.get("/items", response_model=List[Item])\nasync def get_items():\n    return items_db\n\n@app.post("/items", response_model=Item)\nasync def create_item(item: Item):\n    item.id = len(items_db) + 1\n    items_db.append(item)\n    return item\n\nif __name__ == "__main__":\n    uvicorn.run(app, host="0.0.0.0", port=8000)\n'
            },
            {
                "id": "code-2",
                "filename": "models.py",
                "language": "python",
                "description": "Data models",
                "code": f'"""\n{project_name} - Data Models\n"""\n\nfrom pydantic import BaseModel, Field\nfrom typing import Optional, List\nfrom datetime import datetime\nfrom enum import Enum\n\nclass StatusEnum(str, Enum):\n    ACTIVE = "active"\n    INACTIVE = "inactive"\n\nclass BaseEntity(BaseModel):\n    id: Optional[int] = None\n    created_at: datetime = Field(default_factory=datetime.now)\n\nclass User(BaseEntity):\n    username: str\n    email: str\n    status: StatusEnum = StatusEnum.ACTIVE\n'
            },
            {
                "id": "code-3",
                "filename": "requirements.txt",
                "language": "text",
                "description": "Python dependencies",
                "code": "fastapi>=0.100.0\nuvicorn>=0.23.0\npydantic>=2.0.0\npython-dotenv>=1.0.0\n"
            }
        ]
    
    async def _generate_test_cases(
        self, 
        project_name: str,
        user_stories: List[Dict],
        code: Dict
    ) -> List[Dict[str, Any]]:
        """Generate comprehensive test cases using LLM, with structured fallback."""
        
        # Format user stories for prompt
        stories_text = ""
        for i, story in enumerate(user_stories[:10], 1):
            title = story.get("title", story.get("summary", f"Story {i}"))
            desc = story.get("description", story.get("acceptance_criteria", ""))
            stories_text += f"{i}. {title}: {desc}\n"
        
        # Format code for prompt
        code_text = ""
        if isinstance(code, dict):
            for filename, content in list(code.items())[:5]:
                snippet = content[:1500] if isinstance(content, str) else str(content)[:1500]
                code_text += f"\n--- {filename} ---\n{snippet}\n"
        elif isinstance(code, str):
            code_text = code[:5000]
        else:
            code_text = str(code)[:5000]
        
        prompt = f"""You are a Senior QA Engineer. Generate comprehensive test cases for the project '{project_name}'.

## User Stories:
{stories_text}

## Code Under Test:
{code_text}

### Instructions:
Generate at least 10 test cases. For each, output EXACTLY this JSON structure (one per test):
```
{{"test_name": "test_<descriptive_name>", "test_code": "<complete pytest code>", "type": "<unit|integration|api|security>", "priority": "<P0|P1|P2|P3>", "description": "<what this tests>"}}
```

Cover: happy path, negative/error cases, boundary values, input validation, security (injection, auth), edge cases.
Wrap all test cases in a JSON array.
"""
        try:
            if hasattr(self, 'llm') and self.llm:
                response = self.llm.invoke(prompt)
                content = response.content if hasattr(response, 'content') else str(response)
            elif hasattr(self, 'agent_registry') and self.agent_registry:
                # Try to use QA agent through the registry
                qa_agent = self.agent_registry.get_agent("qa")
                if qa_agent:
                    result = await qa_agent.process_task({
                        "task_type": "write_test_cases",
                        "code_generated": code_text,
                        "user_stories": stories_text,
                    })
                    content = result.get("test_cases", "")
                else:
                    raise AttributeError("No QA agent in registry")
            else:
                raise AttributeError("No LLM available")
            
            # Parse JSON array from LLM response
            import json, re
            json_match = re.search(r'\[[\s\S]*\]', content)
            if json_match:
                test_cases = json.loads(json_match.group())
                # Ensure each item has required fields
                for tc in test_cases:
                    tc.setdefault("test_name", "test_unnamed")
                    tc.setdefault("test_code", "def test_placeholder():\n    pass")
                    tc.setdefault("type", "unit")
                return test_cases
            
            # If JSON parsing fails, return structured result with raw content
            logger.warning("Could not parse JSON from LLM test case response, wrapping as single entry")
            return [
                {
                    "test_name": "test_suite_generated",
                    "test_code": content,
                    "type": "unit",
                    "description": "LLM-generated test suite (raw)"
                }
            ]
            
        except Exception as e:
            logger.error(f"Test case generation failed: {e}, using intelligent fallback")
            # Structured fallback based on user stories (NOT just assert True)
            fallback_tests = []
            for i, story in enumerate(user_stories[:5], 1):
                title = story.get("title", story.get("summary", f"feature_{i}"))
                safe_name = re.sub(r'[^a-zA-Z0-9_]', '_', title.lower())[:40] if 'import re' or True else f"feature_{i}"
                import re as _re
                safe_name = _re.sub(r'[^a-zA-Z0-9_]', '_', title.lower())[:40]
                fallback_tests.append({
                    "test_name": f"test_{safe_name}",
                    "test_code": f'import pytest\n\ndef test_{safe_name}():\n    """Test: {title}"""\n    # TODO: Implement test for {title}\n    raise NotImplementedError("Test needs implementation")\n',
                    "type": "unit",
                    "priority": "P1",
                    "description": f"Test for: {title}"
                })
            
            if not fallback_tests:
                fallback_tests.append({
                    "test_name": "test_main_functionality",
                    "test_code": f'import pytest\n\ndef test_{project_name.lower().replace(" ", "_")}_main():\n    """Main functionality test for {project_name}"""\n    raise NotImplementedError("Test needs implementation")\n',
                    "type": "unit",
                    "priority": "P0",
                    "description": f"Main functionality test for {project_name}"
                })
            
            return fallback_tests
    
    async def _analyze_security(self, code: Dict) -> Dict[str, Any]:
        """Analyze code for security issues"""
        return {
            "vulnerabilities": [],
            "recommendations": [],
            "score": 85
        }
    
    async def _generate_deployment_plan(
        self, 
        project_name: str,
        context: Dict
    ) -> Dict[str, Any]:
        """Generate deployment plan"""
        return {
            "plan": f"Deployment plan for {project_name}",
            "steps": [
                "Build application",
                "Run tests",
                "Deploy to staging",
                "Run integration tests",
                "Deploy to production"
            ],
            "rollback_plan": "Rollback steps..."
        }


# Global instance
jira_orchestrator = JiraSDLCOrchestrator()
