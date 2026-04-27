"""
POML Schema Definitions
Defines the structure for prompts, agents, and phases in the orchestration system.
"""

from typing import Dict, List, Optional, Any, Literal
from pydantic import BaseModel, Field
from enum import Enum


class AgentRole(str, Enum):
    """Available agent roles in the SDLC workflow."""
    SUPERVISOR = "supervisor"
    BUSINESS_ANALYST = "business_analyst"
    ARCHITECT = "architect"
    DEVELOPER = "developer"
    CODE_REVIEWER = "code_reviewer"
    QA = "qa"
    SECURITY = "security"
    DEVOPS = "devops"
    DEPLOYMENT = "deployment"


class PhaseType(str, Enum):
    """SDLC phases in order of execution."""
    REQUIREMENTS = "requirements"
    DESIGN = "design"
    DEVELOPMENT = "development"
    CODE_REVIEW = "code_review"
    QA_TESTING = "qa_testing"
    SECURITY_REVIEW = "security_review"
    DEPLOYMENT = "deployment"


class OutputFormat(str, Enum):
    """Supported output formats for agent responses."""
    MARKDOWN = "markdown"
    JSON = "json"
    CODE = "code"
    STRUCTURED = "structured"


class PromptVariable(BaseModel):
    """Variable that can be injected into prompts."""
    name: str = Field(description="Variable name (used as {{name}} in templates)")
    description: str = Field(description="Description of what this variable represents")
    required: bool = Field(default=True, description="Whether this variable is required")
    default: Optional[str] = Field(default=None, description="Default value if not provided")


class PromptTemplate(BaseModel):
    """
    A reusable prompt template.
    
    Templates support variable interpolation using {{variable_name}} syntax.
    """
    id: str = Field(description="Unique identifier for this prompt")
    name: str = Field(description="Human-readable name")
    description: str = Field(description="What this prompt is for")
    template: str = Field(description="The prompt template with {{variables}}")
    variables: List[PromptVariable] = Field(default_factory=list)
    output_format: OutputFormat = Field(default=OutputFormat.MARKDOWN)
    
    def render(self, **kwargs) -> str:
        """Render the template with provided variables."""
        result = self.template
        for var in self.variables:
            key = var.name
            value = kwargs.get(key, var.default)
            if value is None and var.required:
                raise ValueError(f"Required variable '{key}' not provided")
            if value is not None:
                result = result.replace(f"{{{{{key}}}}}", str(value))
        return result


class AgentCapabilityDef(BaseModel):
    """Definition of an agent capability."""
    name: str = Field(description="Capability name")
    description: str = Field(description="What this capability does")
    prompt_id: str = Field(description="ID of the prompt template to use")
    input_schema: Optional[Dict[str, Any]] = Field(default=None)
    output_schema: Optional[Dict[str, Any]] = Field(default=None)


class AgentDefinition(BaseModel):
    """
    Complete definition of an AI agent.
    
    Defines the agent's role, system prompt, capabilities, and how it 
    interacts with other agents.
    """
    id: str = Field(description="Unique agent identifier")
    role: AgentRole = Field(description="Agent role in SDLC")
    name: str = Field(description="Display name")
    description: str = Field(description="What this agent does")
    system_prompt: str = Field(description="System prompt defining agent behavior")
    capabilities: List[AgentCapabilityDef] = Field(default_factory=list)
    can_delegate_to: List[AgentRole] = Field(default_factory=list)
    requires_approval: bool = Field(default=True, description="Whether output needs human approval")
    max_retries: int = Field(default=3, description="Max retries on failure")
    temperature: float = Field(default=0.7, description="LLM temperature for this agent")


class PhaseTransition(BaseModel):
    """Defines transition logic between phases."""
    from_phase: PhaseType
    to_phase: PhaseType
    condition: str = Field(description="Condition for transition (e.g., 'approved', 'all_tests_pass')")
    auto_transition: bool = Field(default=False, description="Whether to auto-transition without approval")


class PhaseDefinition(BaseModel):
    """
    Complete definition of an SDLC phase.
    
    Defines what agents are involved, what prompts are used,
    and how the phase transitions to the next.
    """
    id: str = Field(description="Phase identifier")
    phase_type: PhaseType = Field(description="Type of SDLC phase")
    name: str = Field(description="Display name")
    description: str = Field(description="What happens in this phase")
    primary_agent: AgentRole = Field(description="Main agent responsible for this phase")
    supporting_agents: List[AgentRole] = Field(default_factory=list)
    entry_prompt_id: str = Field(description="Prompt to use when entering this phase")
    validation_prompt_id: Optional[str] = Field(default=None, description="Prompt for validating phase output")
    required_inputs: List[str] = Field(default_factory=list, description="Keys of required input data")
    outputs: List[str] = Field(default_factory=list, description="Keys of output data this phase produces")
    jira_issue_type: str = Field(default="Task", description="Jira issue type to create")
    transitions: List[PhaseTransition] = Field(default_factory=list)


class POMLSchema(BaseModel):
    """
    Complete POML Schema defining the entire orchestration.
    
    This is the top-level configuration that ties together
    all agents, prompts, and phases.
    """
    version: str = Field(default="1.0.0")
    name: str = Field(description="Name of this orchestration")
    description: str = Field(description="Description of what this orchestration does")
    
    # Prompt templates
    prompts: Dict[str, PromptTemplate] = Field(default_factory=dict)
    
    # Agent definitions
    agents: Dict[str, AgentDefinition] = Field(default_factory=dict)
    
    # Phase definitions
    phases: Dict[str, PhaseDefinition] = Field(default_factory=dict)
    
    # Phase execution order
    phase_order: List[PhaseType] = Field(default_factory=list)
    
    # Global settings
    settings: Dict[str, Any] = Field(default_factory=dict)
    
    def get_prompt(self, prompt_id: str) -> Optional[PromptTemplate]:
        """Get a prompt template by ID."""
        return self.prompts.get(prompt_id)
    
    def get_agent(self, agent_id: str) -> Optional[AgentDefinition]:
        """Get an agent definition by ID."""
        return self.agents.get(agent_id)
    
    def get_phase(self, phase_id: str) -> Optional[PhaseDefinition]:
        """Get a phase definition by ID."""
        return self.phases.get(phase_id)
    
    def get_next_phase(self, current_phase: PhaseType) -> Optional[PhaseType]:
        """Get the next phase in the workflow."""
        try:
            idx = self.phase_order.index(current_phase)
            if idx + 1 < len(self.phase_order):
                return self.phase_order[idx + 1]
        except ValueError:
            pass
        return None
