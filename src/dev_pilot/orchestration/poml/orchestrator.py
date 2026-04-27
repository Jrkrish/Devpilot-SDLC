"""
POML Orchestrator
Orchestrates agent execution based on POML schema definitions.

This is the EXECUTION ENGINE that:
1. Loads agent and phase definitions
2. Renders prompts with context
3. Routes tasks to appropriate agents
4. VALIDATES outputs against schemas
5. PERSISTS execution records
6. Handles phase transitions with RETRY logic
7. Tracks execution state
"""

from typing import Any, Dict, List, Optional, Callable
from dataclasses import dataclass, field
from enum import Enum
from datetime import datetime
import asyncio
from loguru import logger

from .schema import (
    POMLSchema, 
    AgentDefinition, 
    PhaseDefinition,
    PromptTemplate,
    PhaseType,
    AgentRole,
    PhaseTransition
)
from .prompt_registry import prompt_registry
from .output_schemas import validate_phase_output, ValidationResult, PHASE_OUTPUT_SCHEMAS
from .execution_store import (
    ExecutionStore, 
    ExecutionRecord, 
    PromptVersion,
    PhaseExecutionSummary,
    ExecutionStatus as StoreStatus,
    execution_store
)


class PhaseExecutionError(Exception):
    """Raised when phase execution fails validation."""
    def __init__(self, message: str, validation_result: Optional[ValidationResult] = None):
        super().__init__(message)
        self.validation_result = validation_result


class ExecutionStatus(str, Enum):
    """Status of an execution step."""
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    VALIDATION_FAILED = "validation_failed"
    WAITING_APPROVAL = "waiting_approval"
    SKIPPED = "skipped"


@dataclass
class ExecutionContext:
    """Context passed through the orchestration."""
    epic_key: str
    execution_id: str
    current_phase: PhaseType
    phase_outputs: Dict[str, Any] = field(default_factory=dict)
    variables: Dict[str, Any] = field(default_factory=dict)
    errors: List[str] = field(default_factory=list)
    started_at: datetime = field(default_factory=datetime.utcnow)
    
    def get_variable(self, key: str, default: Any = None) -> Any:
        """Get a variable from context."""
        return self.variables.get(key, default)
    
    def set_variable(self, key: str, value: Any) -> None:
        """Set a variable in context."""
        self.variables[key] = value
    
    def add_phase_output(self, phase: str, output: Any) -> None:
        """Add output from a phase."""
        self.phase_outputs[phase] = output
    
    def get_phase_output(self, phase: str) -> Optional[Any]:
        """Get output from a specific phase."""
        return self.phase_outputs.get(phase)


@dataclass
class AgentResult:
    """Result from an agent execution."""
    agent_role: AgentRole
    success: bool
    output: Any
    parsed_output: Optional[Dict] = None
    validation_result: Optional[ValidationResult] = None
    error: Optional[str] = None
    execution_time_ms: int = 0
    retry_count: int = 0
    metadata: Dict[str, Any] = field(default_factory=dict)


class POMLOrchestrator:
    """
    Main orchestrator for POML-based agent execution.
    
    This is an EXECUTION ENGINE, not just a prompt manager.
    
    Responsibilities:
    - Load and validate POML schema
    - Manage agent lifecycle
    - Route tasks to agents
    - Render prompts with context
    - VALIDATE outputs against schemas (CRITICAL)
    - PERSIST execution records
    - Handle phase transitions with RETRY
    - Track execution state
    """
    
    def __init__(
        self,
        schema: Optional[POMLSchema] = None,
        llm: Optional[Any] = None,
        agent_factory: Optional[Callable] = None,
        execution_store: Optional[ExecutionStore] = None,
        max_retries: int = 3,
        strict_validation: bool = True,
    ):
        self.schema = schema or self._create_default_schema()
        self.llm = llm
        self.agent_factory = agent_factory
        self.store = execution_store or globals().get('execution_store')
        self.max_retries = max_retries
        self.strict_validation = strict_validation
        self._agents: Dict[str, Any] = {}
        self._execution_contexts: Dict[str, ExecutionContext] = {}
        
        logger.info(f"POMLOrchestrator initialized (strict_validation={strict_validation}, max_retries={max_retries})")
    
    def _create_default_schema(self) -> POMLSchema:
        """Create the default SDLC schema."""
        from .sdlc_schema import create_sdlc_schema
        return create_sdlc_schema()
    
    # ==================== Prompt Rendering ====================
    
    def render_prompt(
        self, 
        prompt_id: str, 
        context: ExecutionContext,
        **extra_vars
    ) -> str:
        """
        Render a prompt template with context variables.
        
        Args:
            prompt_id: ID of the prompt template
            context: Execution context
            **extra_vars: Additional variables to inject
        
        Returns:
            Rendered prompt string
        """
        # Try schema first, then global registry
        prompt = self.schema.get_prompt(prompt_id)
        if not prompt:
            prompt = prompt_registry.get(prompt_id)
        
        if not prompt:
            raise ValueError(f"Prompt not found: {prompt_id}")
        
        # Build variable dict from context
        variables = {
            "epic_key": context.epic_key,
            "execution_id": context.execution_id,
            "current_phase": context.current_phase.value,
            **context.variables,
            **extra_vars
        }
        
        # Add phase outputs as variables
        for phase, output in context.phase_outputs.items():
            if isinstance(output, str):
                variables[f"{phase}_output"] = output
            elif isinstance(output, dict):
                for key, value in output.items():
                    variables[f"{phase}_{key}"] = value
        
        return prompt.render(**variables)
    
    def get_agent_system_prompt(self, role: AgentRole) -> str:
        """Get the system prompt for an agent role."""
        prompt_id = f"{role.value}.system"
        prompt = prompt_registry.get(prompt_id)
        return prompt.template if prompt else ""
    
    # ==================== Agent Management ====================
    
    async def get_agent(self, role: AgentRole) -> Any:
        """
        Get or create an agent instance for the specified role.
        
        Uses lazy initialization and caching.
        """
        role_key = role.value
        
        if role_key not in self._agents:
            if self.agent_factory:
                self._agents[role_key] = await self.agent_factory(role, self.llm)
            else:
                # Create a simple wrapper agent
                self._agents[role_key] = SimpleAgent(
                    role=role,
                    llm=self.llm,
                    system_prompt=self.get_agent_system_prompt(role)
                )
        
        return self._agents[role_key]
    
    async def invoke_agent(
        self,
        role: AgentRole,
        prompt_id: str,
        context: ExecutionContext,
        phase_type: Optional[PhaseType] = None,
        **variables
    ) -> AgentResult:
        """
        Invoke an agent with a specific prompt.
        
        FLOW:
        1. Render prompt from template
        2. Register prompt version for tracking
        3. Create execution record (PERSIST)
        4. Execute agent
        5. Validate output against schema (VALIDATE)
        6. Update execution record with result
        7. Return AgentResult with validation info
        
        Args:
            role: Agent role to invoke
            prompt_id: Prompt template to use
            context: Execution context
            phase_type: Phase type for schema validation
            **variables: Additional prompt variables
        
        Returns:
            AgentResult with validated output
        """
        start_time = datetime.utcnow()
        
        try:
            # 1. Render the prompt
            rendered_prompt = self.render_prompt(prompt_id, context, **variables)
            
            # 2. Register prompt version for tracking
            prompt_version = self.execution_store.register_prompt_version(
                prompt_id=prompt_id,
                content=rendered_prompt
            )
            
            # 3. Create execution record
            execution_record = self.execution_store.create_execution_record(
                execution_id=context.execution_id,
                phase_type=phase_type.value if phase_type else context.current_phase.value,
                agent_role=role.value,
                prompt_version=prompt_version,
                rendered_prompt=rendered_prompt
            )
            
            # 4. Get the agent and execute
            agent = await self.get_agent(role)
            logger.info(f"[POML] Invoking {role.value} with prompt {prompt_id} (version: {prompt_version.version_tag})")
            
            if hasattr(agent, 'execute'):
                output = await agent.execute(rendered_prompt)
            elif hasattr(agent, 'invoke'):
                output = await agent.invoke(rendered_prompt)
            else:
                # Direct LLM call as fallback
                output = await self._direct_llm_call(role, rendered_prompt)
            
            execution_time = int((datetime.utcnow() - start_time).total_seconds() * 1000)
            
            # 5. Validate output against schema
            validated_output = None
            validation_result = {"valid": True, "errors": []}
            
            if phase_type and self.strict_validation:
                try:
                    validated_output = validate_phase_output(phase_type.value, output)
                    validation_result["valid"] = True
                    logger.info(f"[POML] Output validation PASSED for {phase_type.value}")
                except Exception as val_error:
                    validation_result["valid"] = False
                    validation_result["errors"].append(str(val_error))
                    logger.warning(f"[POML] Output validation FAILED for {phase_type.value}: {val_error}")
            
            # 6. Update execution record
            self.execution_store.update_execution_record(
                record_id=execution_record.id,
                raw_output=output,
                parsed_output=validated_output.model_dump() if validated_output else None,
                validation_passed=validation_result["valid"],
                validation_errors=validation_result["errors"],
                execution_time_ms=execution_time
            )
            
            # 7. Return result
            return AgentResult(
                agent_role=role,
                success=True,
                output=output,
                parsed_output=validated_output,
                validation_result=validation_result,
                execution_time_ms=execution_time,
                metadata={
                    "prompt_id": prompt_id,
                    "prompt_version": prompt_version.version_tag,
                    "record_id": execution_record.id
                }
            )
            
        except Exception as e:
            logger.error(f"[POML] Agent {role.value} failed: {e}")
            return AgentResult(
                agent_role=role,
                success=False,
                output=None,
                error=str(e)
            )
    
    async def _direct_llm_call(self, role: AgentRole, prompt: str) -> str:
        """Direct LLM call when no agent wrapper is available."""
        if not self.llm:
            raise ValueError("No LLM configured")
        
        system_prompt = self.get_agent_system_prompt(role)
        
        # Handle different LLM interfaces
        if hasattr(self.llm, 'generate_content'):
            # Gemini-style
            response = self.llm.generate_content(f"{system_prompt}\n\n{prompt}")
            return response.text
        elif hasattr(self.llm, 'invoke'):
            # LangChain-style
            from langchain_core.messages import SystemMessage, HumanMessage
            messages = [
                SystemMessage(content=system_prompt),
                HumanMessage(content=prompt)
            ]
            response = await self.llm.ainvoke(messages)
            return response.content
        else:
            raise ValueError(f"Unsupported LLM type: {type(self.llm)}")
    
    # ==================== Phase Execution ====================
    
    async def execute_phase(
        self,
        phase_type: PhaseType,
        context: ExecutionContext
    ) -> Dict[str, Any]:
        """
        Execute a complete SDLC phase with validation and retry logic.
        
        FLOW:
        1. Get phase definition from schema
        2. Execute primary agent with retry loop
        3. VALIDATE output against phase schema
        4. If validation fails and retries remaining, retry
        5. If validation fails and no retries, raise PhaseExecutionError
        6. Execute supporting agents
        7. Create phase summary for Jira
        
        Args:
            phase_type: Type of phase to execute
            context: Execution context
        
        Returns:
            Phase execution results with validation status
        
        Raises:
            PhaseExecutionError: If validation fails after all retries (strict mode)
        """
        phase_def = self.schema.get_phase(phase_type.value)
        if not phase_def:
            raise ValueError(f"Phase not defined: {phase_type.value}")
        
        logger.info(f"[POML] Executing phase: {phase_type.value}")
        context.current_phase = phase_type
        
        results = {
            "phase": phase_type.value,
            "status": ExecutionStatus.RUNNING.value,
            "outputs": {},
            "agent_results": [],
            "validation": {"passed": False, "attempts": 0, "errors": []},
            "prompt_versions": []
        }
        
        try:
            # Execute primary agent with retry loop for validation
            primary_result = None
            retry_count = 0
            validation_passed = False
            all_validation_errors = []
            
            while retry_count <= self.max_retries and not validation_passed:
                if retry_count > 0:
                    logger.info(f"[POML] Retry {retry_count}/{self.max_retries} for {phase_type.value}")
                
                # Execute primary agent with phase_type for validation
                primary_result = await self.invoke_agent(
                    role=phase_def.primary_agent,
                    prompt_id=phase_def.entry_prompt_id,
                    context=context,
                    phase_type=phase_type,
                    retry_attempt=retry_count
                )
                
                # Track prompt version
                if primary_result.metadata and "prompt_version" in primary_result.metadata:
                    results["prompt_versions"].append(primary_result.metadata["prompt_version"])
                
                results["agent_results"].append({
                    "role": phase_def.primary_agent.value,
                    "success": primary_result.success,
                    "output": primary_result.output,
                    "retry_count": retry_count,
                    "validation": primary_result.validation_result
                })
                
                if not primary_result.success:
                    results["status"] = ExecutionStatus.FAILED.value
                    results["error"] = primary_result.error
                    return results
                
                # Check validation result
                if primary_result.validation_result and primary_result.validation_result.get("valid"):
                    validation_passed = True
                    logger.info(f"[POML] Phase {phase_type.value} validation PASSED on attempt {retry_count + 1}")
                else:
                    # Collect validation errors
                    if primary_result.validation_result:
                        all_validation_errors.extend(primary_result.validation_result.get("errors", []))
                    retry_count += 1
            
            # Final validation check
            results["validation"]["attempts"] = retry_count
            results["validation"]["passed"] = validation_passed
            results["validation"]["errors"] = all_validation_errors
            
            if not validation_passed and self.strict_validation:
                error_msg = f"Phase {phase_type.value} validation failed after {retry_count} attempts: {all_validation_errors}"
                logger.error(f"[POML] {error_msg}")
                results["status"] = ExecutionStatus.VALIDATION_FAILED.value
                results["error"] = error_msg
                raise PhaseExecutionError(error_msg, phase_type.value, all_validation_errors)
            
            # Store primary output
            results["outputs"]["primary"] = primary_result.output
            if primary_result.parsed_output:
                results["outputs"]["parsed"] = primary_result.parsed_output.model_dump() if hasattr(primary_result.parsed_output, 'model_dump') else primary_result.parsed_output
            context.add_phase_output(phase_type.value, primary_result.output)
            
            # Execute supporting agents if any
            for supporting_role in phase_def.supporting_agents:
                support_result = await self.invoke_agent(
                    role=supporting_role,
                    prompt_id=f"{supporting_role.value}.support",
                    context=context,
                    phase_type=None  # Supporting agents don't require strict validation
                )
                results["agent_results"].append({
                    "role": supporting_role.value,
                    "success": support_result.success,
                    "output": support_result.output
                })
            
            # Validate phase if validation prompt exists
            if phase_def.validation_prompt_id:
                validation_result = await self.invoke_agent(
                    role=AgentRole.SUPERVISOR,
                    prompt_id=phase_def.validation_prompt_id,
                    context=context
                )
                results["validation"]["supervisor_review"] = validation_result.output
            
            # Create phase summary for Jira comment
            phase_summary = self.execution_store.create_phase_summary(
                execution_id=context.execution_id,
                phase_type=phase_type.value
            )
            results["jira_comment"] = phase_summary.to_jira_comment() if phase_summary else None
            results["status"] = ExecutionStatus.COMPLETED.value
            
        except PhaseExecutionError:
            # Re-raise PhaseExecutionError for strict validation failures
            raise
        except Exception as e:
            logger.error(f"[POML] Phase execution failed: {e}")
            results["status"] = ExecutionStatus.FAILED.value
            results["error"] = str(e)
        
        return results
    
    async def execute_workflow(
        self,
        epic_key: str,
        execution_id: str,
        initial_context: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """
        Execute the complete SDLC workflow with validation and persistence.
        
        FLOW:
        1. Create execution context
        2. Execute each phase in order
        3. VALIDATE each phase output
        4. Persist all execution records
        5. Generate Jira comments with prompt versions
        6. Return comprehensive results
        
        Args:
            epic_key: Jira Epic key
            execution_id: Unique execution ID
            initial_context: Initial variables/context
        
        Returns:
            Complete workflow results with validation and Jira info
        """
        # Create execution context
        context = ExecutionContext(
            epic_key=epic_key,
            execution_id=execution_id,
            current_phase=self.schema.phase_order[0] if self.schema.phase_order else PhaseType.REQUIREMENTS,
            variables=initial_context or {}
        )
        self._execution_contexts[execution_id] = context
        
        results = {
            "execution_id": execution_id,
            "epic_key": epic_key,
            "started_at": context.started_at.isoformat(),
            "phases": {},
            "status": ExecutionStatus.RUNNING.value,
            "validation_summary": {
                "total_phases": len(self.schema.phase_order),
                "validated": 0,
                "failed_validation": 0,
                "retried": 0
            },
            "prompt_versions": [],
            "jira_comments": []
        }
        
        try:
            for phase_type in self.schema.phase_order:
                logger.info(f"[POML] Starting phase: {phase_type.value}")
                
                try:
                    phase_result = await self.execute_phase(phase_type, context)
                    results["phases"][phase_type.value] = phase_result
                    
                    # Track validation metrics
                    if phase_result.get("validation", {}).get("passed"):
                        results["validation_summary"]["validated"] += 1
                    else:
                        results["validation_summary"]["failed_validation"] += 1
                    
                    if phase_result.get("validation", {}).get("attempts", 0) > 1:
                        results["validation_summary"]["retried"] += 1
                    
                    # Collect prompt versions
                    if "prompt_versions" in phase_result:
                        results["prompt_versions"].extend(phase_result["prompt_versions"])
                    
                    # Collect Jira comments
                    if phase_result.get("jira_comment"):
                        results["jira_comments"].append({
                            "phase": phase_type.value,
                            "comment": phase_result["jira_comment"]
                        })
                    
                except PhaseExecutionError as pe:
                    # Phase validation failed in strict mode
                    results["phases"][phase_type.value] = {
                        "phase": phase_type.value,
                        "status": ExecutionStatus.VALIDATION_FAILED.value,
                        "error": str(pe),
                        "validation_errors": pe.validation_errors
                    }
                    results["status"] = ExecutionStatus.VALIDATION_FAILED.value
                    results["failed_at_phase"] = phase_type.value
                    results["validation_summary"]["failed_validation"] += 1
                    break
                
                # Check if phase failed (non-validation failure)
                if phase_result.get("status") == ExecutionStatus.FAILED.value:
                    results["status"] = ExecutionStatus.FAILED.value
                    results["failed_at_phase"] = phase_type.value
                    break
                
                # Check if approval is needed
                phase_def = self.schema.get_phase(phase_type.value)
                if phase_def and phase_def.requires_approval:
                    results["waiting_approval_for"] = phase_type.value
                    results["status"] = ExecutionStatus.WAITING_APPROVAL.value
                    break
            
            if results["status"] == ExecutionStatus.RUNNING.value:
                results["status"] = ExecutionStatus.COMPLETED.value
            
        except Exception as e:
            logger.error(f"[POML] Workflow execution failed: {e}")
            results["status"] = ExecutionStatus.FAILED.value
            results["error"] = str(e)
        
        results["completed_at"] = datetime.utcnow().isoformat()
        
        # Generate workflow summary for Jira
        results["workflow_jira_summary"] = self._generate_workflow_jira_summary(results)
        
        return results
    
    def _generate_workflow_jira_summary(self, results: Dict[str, Any]) -> str:
        """Generate a comprehensive Jira comment summarizing the workflow execution."""
        lines = [
            f"## SDLC Workflow Execution Summary",
            f"",
            f"**Execution ID:** `{results['execution_id']}`",
            f"**Epic:** {results['epic_key']}",
            f"**Status:** {results['status']}",
            f"**Started:** {results['started_at']}",
            f"**Completed:** {results.get('completed_at', 'In Progress')}",
            f"",
            f"### Validation Summary",
            f"- Phases Validated: {results['validation_summary']['validated']}/{results['validation_summary']['total_phases']}",
            f"- Failed Validation: {results['validation_summary']['failed_validation']}",
            f"- Retried Phases: {results['validation_summary']['retried']}",
            f"",
            f"### Prompt Versions Used",
        ]
        
        for version in results.get("prompt_versions", []):
            lines.append(f"- `{version}`")
        
        if results.get("failed_at_phase"):
            lines.extend([
                f"",
                f"### ⚠️ Failure Details",
                f"- Failed at phase: **{results['failed_at_phase']}**",
                f"- Error: {results.get('error', 'Unknown')}"
            ])
        
        lines.append(f"\n---\n*Generated by POML Orchestrator*")
        
        return "\n".join(lines)
    
    # ==================== Context Management ====================
    
    def get_context(self, execution_id: str) -> Optional[ExecutionContext]:
        """Get execution context by ID."""
        return self._execution_contexts.get(execution_id)
    
    def update_context(
        self, 
        execution_id: str, 
        updates: Dict[str, Any]
    ) -> None:
        """Update execution context variables."""
        context = self._execution_contexts.get(execution_id)
        if context:
            context.variables.update(updates)


class SimpleAgent:
    """
    Simple agent wrapper for direct LLM calls.
    Used when no custom agent implementation is provided.
    """
    
    def __init__(
        self,
        role: AgentRole,
        llm: Any,
        system_prompt: str
    ):
        self.role = role
        self.llm = llm
        self.system_prompt = system_prompt
    
    async def execute(self, prompt: str) -> str:
        """Execute the agent with the given prompt."""
        if not self.llm:
            return f"[Mock output for {self.role.value}]\n\n{prompt[:500]}..."
        
        # Build full prompt with system context
        full_prompt = f"{self.system_prompt}\n\n---\n\n{prompt}"
        
        # Handle different LLM types
        if hasattr(self.llm, 'generate_content'):
            response = self.llm.generate_content(full_prompt)
            return response.text
        elif hasattr(self.llm, 'invoke'):
            response = await self.llm.ainvoke(full_prompt)
            return response.content if hasattr(response, 'content') else str(response)
        else:
            return f"[No LLM configured for {self.role.value}]"


# Create global orchestrator instance
poml_orchestrator = POMLOrchestrator()
