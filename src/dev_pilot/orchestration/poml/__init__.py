"""
POML - Prompt Orchestration Markup Language
A declarative system for orchestrating AI agents and prompts in SDLC workflows.

POML is an EXECUTION ENGINE, not just a prompt manager.
It enforces: VALIDATE → PERSIST → VERSION

Key Features:
- Output schema validation for each phase
- Execution persistence with prompt versioning
- Jira comment generation with version tracking
- Phase retry logic on validation failure
- Multi-agent HLD design workflow
- Multi-agent coding workflow with review/debug cycles
- Multi-agent testing workflow for regression test cases
"""

from .schema import POMLSchema, AgentDefinition, PhaseDefinition, PromptTemplate
from .orchestrator import POMLOrchestrator, PhaseExecutionError, SimpleAgent
from .prompt_registry import PromptRegistry, prompt_registry
from .output_schemas import (
    validate_phase_output,
    RequirementsPhaseOutput,
    DesignPhaseOutput,
    DevelopmentPhaseOutput,
    CodeReviewPhaseOutput,
    QAPhaseOutput,
    SecurityPhaseOutput,
    DeploymentPhaseOutput,
    # HLD workflow schemas
    GatheredRequirements,
    RequirementsGatheringOutput,
    HLDReviewOutput,
    HighLevelDesign,
    DesignWorkflowState,
    # Coding workflow schemas
    MicroserviceSpec,
    CodingClarifications,
    ClarificationGatheringOutput,
    CodeReviewComment,
    CodeReviewOutput,
    GeneratedCodeFile,
    GeneratedCodebase,
    CodingWorkflowState,
    CodingPhaseOutput,
    # Testing workflow schemas
    TestingClarifications,
    TestingGatheringOutput,
    RTCTestCase,
    RegressionTestSuite,
    RTCReviewComment,
    RTCReviewOutput,
    RTCCoverageSummary,
    TestingWorkflowState,
    TestingPhaseOutput
)
from .execution_store import (
    ExecutionStore,
    ExecutionRecord,
    PromptVersion,
    PhaseExecutionSummary,
    execution_store
)
from .design_workflow import (
    DesignWorkflowExecutor,
    DesignWorkflowUIAdapter,
    DesignPhase
)
from .coding_workflow import (
    CodingWorkflowExecutor,
    CodingWorkflowUIAdapter,
    CodingPhase
)
from .testing_workflow import (
    TestingWorkflowExecutor,
    TestingWorkflowUIAdapter,
    TestingPhase
)

__all__ = [
    # Schema
    "POMLSchema",
    "AgentDefinition", 
    "PhaseDefinition",
    "PromptTemplate",
    # Orchestrator
    "POMLOrchestrator",
    "PhaseExecutionError",
    "SimpleAgent",
    # Prompt Registry
    "PromptRegistry",
    "prompt_registry",
    # Output Validation
    "validate_phase_output",
    "RequirementsPhaseOutput",
    "DesignPhaseOutput",
    "DevelopmentPhaseOutput",
    "CodeReviewPhaseOutput",
    "QAPhaseOutput",
    "SecurityPhaseOutput",
    "DeploymentPhaseOutput",
    # HLD Workflow Schemas
    "GatheredRequirements",
    "RequirementsGatheringOutput", 
    "HLDReviewOutput",
    "HighLevelDesign",
    "DesignWorkflowState",
    # Coding Workflow Schemas
    "MicroserviceSpec",
    "CodingClarifications",
    "ClarificationGatheringOutput",
    "CodeReviewComment",
    "CodeReviewOutput",
    "GeneratedCodeFile",
    "GeneratedCodebase",
    "CodingWorkflowState",
    "CodingPhaseOutput",
    # Testing Workflow Schemas
    "TestingClarifications",
    "TestingGatheringOutput",
    "RTCTestCase",
    "RegressionTestSuite",
    "RTCReviewComment",
    "RTCReviewOutput",
    "RTCCoverageSummary",
    "TestingWorkflowState",
    "TestingPhaseOutput",
    # Design Workflow
    "DesignWorkflowExecutor",
    "DesignWorkflowUIAdapter",
    "DesignPhase",
    # Coding Workflow
    "CodingWorkflowExecutor",
    "CodingWorkflowUIAdapter",
    "CodingPhase",
    # Testing Workflow
    "TestingWorkflowExecutor",
    "TestingWorkflowUIAdapter",
    "TestingPhase",
    # Execution Persistence
    "ExecutionStore",
    "ExecutionRecord",
    "PromptVersion",
    "PhaseExecutionSummary",
    "execution_store"
]
