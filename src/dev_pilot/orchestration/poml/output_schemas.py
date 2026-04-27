"""
POML Output Schemas
Defines expected output structures for each phase.

Each phase has a strict schema that LLM outputs MUST conform to.
This enforces contract-based execution.
"""

from typing import Dict, List, Optional, Any, Union
from pydantic import BaseModel, Field, validator
from enum import Enum


class ValidationSeverity(str, Enum):
    """Severity of validation failure."""
    ERROR = "error"      # Phase fails
    WARNING = "warning"  # Phase continues with warning
    INFO = "info"        # Logged only


class ValidationResult(BaseModel):
    """Result of schema validation."""
    valid: bool
    errors: List[str] = []
    warnings: List[str] = []
    field_coverage: float = 0.0  # % of required fields present
    
    @property
    def can_proceed(self) -> bool:
        """Whether execution can proceed despite validation issues."""
        return self.valid or len(self.errors) == 0


# =====================================================
# REQUIREMENTS PHASE OUTPUT SCHEMA
# =====================================================

class UserStoryOutput(BaseModel):
    """Single user story structure."""
    id: str = Field(description="Story ID (e.g., US-001)")
    title: str = Field(description="Story title", min_length=5)
    description: str = Field(description="As a... I want... So that...")
    priority: int = Field(ge=1, le=4, description="1=Critical, 4=Low")
    acceptance_criteria: List[str] = Field(min_items=1)
    
    @validator('id')
    def validate_id(cls, v):
        if not v.startswith('US-'):
            raise ValueError('User story ID must start with US-')
        return v
    
    @validator('description')
    def validate_description(cls, v):
        lower = v.lower()
        if 'as a' not in lower or 'want' not in lower:
            raise ValueError('Description must follow "As a... I want..." format')
        return v


class RequirementsPhaseOutput(BaseModel):
    """Expected output from Requirements phase."""
    user_stories: List[UserStoryOutput] = Field(min_items=1)
    summary: Optional[str] = None
    total_stories: Optional[int] = None
    priorities: Optional[Dict[str, int]] = None  # {"critical": 2, "high": 3, ...}
    
    @validator('user_stories')
    def validate_stories(cls, v):
        if len(v) < 3:
            raise ValueError('At least 3 user stories required for meaningful coverage')
        return v


# =====================================================
# DESIGN PHASE OUTPUT SCHEMA
# =====================================================

class TechStackItem(BaseModel):
    """Technology stack item."""
    layer: str = Field(description="e.g., frontend, backend, database")
    technology: str = Field(description="Technology name")
    version: Optional[str] = None
    justification: str = Field(description="Why this technology")


class ArchitectureDecision(BaseModel):
    """Architecture Decision Record (ADR)."""
    decision: str = Field(description="What decision was made")
    rationale: str = Field(description="Why this decision")
    alternatives: Optional[List[str]] = None
    consequences: Optional[str] = None


class ServiceSpec(BaseModel):
    """Microservice specification."""
    name: str = Field(description="Service name")
    responsibility: str = Field(description="What the service does")
    technology: Optional[str] = None
    apis: Optional[List[str]] = None
    dependencies: Optional[List[str]] = None


class ReviewComment(BaseModel):
    """HLD review comment."""
    category: str = Field(description="Architecture | Security | Performance | API | Data | Deployment")
    severity: str = Field(description="CRITICAL | MAJOR | MINOR")
    comment: str
    recommendation: Optional[str] = None


# =====================================================
# GATHERED REQUIREMENTS SCHEMA (from Lead Architect)
# =====================================================

class GatheredRequirements(BaseModel):
    """Requirements gathered by Lead Architect."""
    sector: str = Field(description="Industry sector: banking, insurance, telecom, etc.")
    drivers: str = Field(description="Business drivers and motivations")
    functionalities: str = Field(description="Scope, features, functionalities")
    non_functional_requirements: str = Field(description="Performance, availability, response time, etc.")
    channels: str = Field(description="Web, mobile, etc.")
    application_type: str = Field(description="B2B, B2C, etc.")
    cloud: str = Field(default="AWS", description="Cloud platform preference")
    architecture_style: str = Field(default="microservices", description="Monolithic or microservices")
    technology_choice: str = Field(description="UI, Backend, Database choices")
    architecture_decisions: Optional[str] = None
    others: Optional[str] = None


class RequirementsGatheringOutput(BaseModel):
    """Output from Lead Architect requirements gathering."""
    status: str = Field(description="CONFIRMED or NEEDS_CLARIFICATION")
    gathered_requirements: Optional[GatheredRequirements] = None
    clarification_questions: Optional[List[str]] = None
    confirmation_summary: Optional[str] = None
    
    @validator('status')
    def validate_status(cls, v):
        valid = ['CONFIRMED', 'NEEDS_CLARIFICATION']
        if v.upper() not in valid:
            raise ValueError(f'Status must be one of: {valid}')
        return v.upper()


# =====================================================
# HLD REVIEW OUTPUT SCHEMA
# =====================================================

class HLDReviewOutput(BaseModel):
    """Output from HLD review phase."""
    status: str = Field(description="SATISFIED or ENHANCE")
    alignment_score: int = Field(ge=0, le=100, description="Percentage alignment score")
    review_comments: List[ReviewComment] = []
    summary: str = Field(min_length=20)
    ready_for_next_phase: bool = False
    
    @validator('status')
    def validate_status(cls, v):
        valid = ['SATISFIED', 'ENHANCE']
        if v.upper() not in valid:
            raise ValueError(f'Status must be one of: {valid}')
        return v.upper()
    
    @property
    def has_critical_issues(self) -> bool:
        """Check if there are critical issues."""
        return any(c.severity.upper() == 'CRITICAL' for c in self.review_comments)


# =====================================================
# HIGH LEVEL DESIGN DOCUMENT SCHEMA
# =====================================================

class HighLevelDesign(BaseModel):
    """Complete High Level Design document structure."""
    # Core identification
    project_name: str = Field(description="Project/Application name")
    version: str = Field(default="1.0", description="Document version")
    
    # Business context
    sector: str = Field(description="Industry sector")
    drivers: str = Field(description="Business drivers")
    functionalities: str = Field(description="Key functionalities")
    non_functional_requirements: str = Field(description="NFRs")
    channels: List[str] = Field(description="Channels: web, mobile, etc.")
    application_type: str = Field(description="B2B, B2C, etc.")
    
    # Technical architecture
    cloud: str = Field(default="AWS", description="Cloud platform")
    architecture_style: str = Field(default="microservices", description="Architecture style")
    technology_choice: Dict[str, str] = Field(description="Technology stack choices")
    
    # Design details
    architecture_overview: str = Field(min_length=200, description="Architecture overview")
    architecture_diagram: Optional[str] = Field(None, description="Mermaid diagram")
    architecture_decisions: List[ArchitectureDecision] = Field(min_items=1)
    
    # Service design
    services: List[ServiceSpec] = Field(min_items=1, description="Service catalog")
    
    # Integration
    integration_patterns: Optional[str] = None
    api_specifications: Optional[str] = None
    
    # Security & Infrastructure
    security_considerations: Optional[str] = None
    infrastructure_design: Optional[str] = None
    
    # Additional
    risks_and_mitigations: Optional[str] = None
    others: Optional[str] = None
    
    @validator('architecture_style')
    def validate_architecture_style(cls, v):
        valid = ['monolithic', 'microservices', 'event-driven', 'microservices with event-driven', 'hybrid']
        if v.lower() not in valid:
            # Allow variations
            return v
        return v.lower()


class DesignPhaseOutput(BaseModel):
    """Expected output from Design phase - supports both legacy and HLD workflow."""
    # Legacy fields (for backward compatibility)
    functional_design: Optional[str] = Field(None, description="FDD content")
    technical_design: Optional[str] = Field(None, description="TDD content")
    architecture_overview: Optional[str] = None
    tech_stack: Optional[List[TechStackItem]] = None
    database_schema: Optional[str] = None
    api_specs: Optional[str] = None
    
    # New HLD workflow fields
    hld: Optional[HighLevelDesign] = None
    gathered_requirements: Optional[GatheredRequirements] = None
    review_history: Optional[List[HLDReviewOutput]] = None
    revision_count: int = Field(default=0, description="Number of revisions")
    final_review: Optional[HLDReviewOutput] = None
    
    @validator('functional_design', 'technical_design', pre=True, always=True)
    def validate_content(cls, v):
        if v is not None and len(v) < 200:
            raise ValueError('Design document too short - must be comprehensive')
        return v
    
    def is_hld_workflow(self) -> bool:
        """Check if this is an HLD workflow output."""
        return self.hld is not None or self.gathered_requirements is not None
    
    def is_approved(self) -> bool:
        """Check if design is approved."""
        if self.final_review:
            return self.final_review.status == 'SATISFIED' and self.final_review.ready_for_next_phase
        return False


# =====================================================
# DESIGN WORKFLOW STATE SCHEMA
# =====================================================

class DesignWorkflowState(BaseModel):
    """State machine for design workflow."""
    current_phase: str = Field(
        default="information_gathering",
        description="Current phase: information_gathering | generate_hld | review | complete"
    )
    iteration: int = Field(default=0, description="Current iteration")
    max_iterations: int = Field(default=3, description="Maximum iterations before completion")
    
    # Data at each phase
    srs: Optional[str] = None
    clarifications: List[str] = []
    gathered_requirements: Optional[GatheredRequirements] = None
    current_hld: Optional[str] = None
    review_comments: List[HLDReviewOutput] = []
    
    # Flags
    is_clarified: bool = False
    is_reviewed: bool = False
    is_complete: bool = False
    
    def should_continue(self) -> bool:
        """Check if workflow should continue."""
        return not self.is_complete and self.iteration < self.max_iterations
    
    def next_phase(self) -> str:
        """Determine next phase based on current state."""
        if self.current_phase == "information_gathering":
            return "generate_hld" if self.is_clarified else "information_gathering"
        elif self.current_phase == "generate_hld":
            return "review"
        elif self.current_phase == "review":
            if self.is_reviewed:
                return "complete"
            return "generate_hld"  # Needs revision
        return "complete"


# =====================================================
# CODING WORKFLOW SCHEMAS
# =====================================================

class MicroserviceSpec(BaseModel):
    """Microservice specification from clarification gathering."""
    name: str = Field(description="Microservice name")
    responsibility: str = Field(description="What the microservice does")
    apis: Optional[List[str]] = None
    dependencies: Optional[List[str]] = None


class CodingClarifications(BaseModel):
    """Clarifications gathered for code generation."""
    tech_stack: str = Field(description="Full stack: UI, APIs, Middleware, Database")
    microservice_list: List[MicroserviceSpec] = Field(description="List of microservices")
    integration_patterns: Optional[str] = Field(None, description="How microservices communicate")
    api_specifications: Optional[str] = Field(None, description="API specs for each service")
    database_design: Optional[str] = Field(None, description="Database schemas")
    authentication: Optional[str] = Field(None, description="Auth mechanism")
    deployment_target: Optional[str] = Field(None, description="Deployment platform")


class ClarificationGatheringOutput(BaseModel):
    """Output from clarification gathering phase."""
    status: str = Field(description="CONFIRMED or NEEDS_CLARIFICATION")
    gathered_info: Optional[CodingClarifications] = None
    clarification_questions: Optional[List[str]] = None
    confirmation_summary: Optional[str] = None
    
    @validator('status')
    def validate_status(cls, v):
        valid = ['CONFIRMED', 'NEEDS_CLARIFICATION']
        if v.upper() not in valid:
            raise ValueError(f'Status must be one of: {valid}')
        return v.upper()


class CodeReviewComment(BaseModel):
    """Single code review comment."""
    file: Optional[str] = Field(None, description="File path")
    severity: str = Field(description="CRITICAL | MAJOR | MINOR")
    category: str = Field(description="Requirement | Design | Quality | Security | Testing | Documentation | Performance")
    line: Optional[int] = None
    issue: str = Field(description="Description of the issue")
    recommendation: Optional[str] = Field(None, description="How to fix")


class CodeReviewOutput(BaseModel):
    """Output from code review phase."""
    status: str = Field(description="SATISFIED or ENHANCE")
    overall_score: int = Field(ge=0, le=100, description="Quality score 0-100")
    review_comments: List[CodeReviewComment] = []
    summary: str = Field(min_length=10)
    positive_aspects: Optional[List[str]] = None
    ready_for_deployment: bool = False
    
    @validator('status')
    def validate_status(cls, v):
        valid = ['SATISFIED', 'ENHANCE']
        if v.upper() not in valid:
            raise ValueError(f'Status must be one of: {valid}')
        return v.upper()
    
    @property
    def has_critical_issues(self) -> bool:
        """Check if there are critical issues."""
        return any(c.severity.upper() == 'CRITICAL' for c in self.review_comments)


class GeneratedCodeFile(BaseModel):
    """A generated code file."""
    path: str = Field(description="Relative file path")
    content: str = Field(description="File content")
    language: str = Field(default="python", description="Programming language")
    description: Optional[str] = None


class GeneratedCodebase(BaseModel):
    """Complete generated codebase."""
    files: List[GeneratedCodeFile] = Field(min_items=1)
    revision: int = Field(default=1, description="Revision number")
    total_lines: Optional[int] = None
    total_files: Optional[int] = None
    
    def get_file(self, path: str) -> Optional[GeneratedCodeFile]:
        """Get file by path."""
        for f in self.files:
            if f.path == path:
                return f
        return None
    
    def to_markdown(self) -> str:
        """Convert codebase to markdown format."""
        lines = [f"# Generated Codebase (v{self.revision})\n"]
        lines.append(f"**Total Files:** {len(self.files)}\n")
        
        for f in self.files:
            lines.append(f"\n## {f.path}\n")
            lines.append(f"```{f.language}")
            lines.append(f.content)
            lines.append("```\n")
        
        return "\n".join(lines)


class CodingWorkflowState(BaseModel):
    """State machine for coding workflow."""
    current_phase: str = Field(
        default="gather_clarifications",
        description="Current phase: gather_clarifications | generate_code | review_code | debug_code | store_code | complete"
    )
    iteration: int = Field(default=0, description="Current iteration")
    max_iterations: int = Field(default=3, description="Maximum iterations before completion")
    
    # Input data
    srs: Optional[str] = None
    hld: Optional[str] = None
    project_structure: Optional[str] = None
    clarifications: List[str] = []
    
    # Generated data
    gathered_info: Optional[CodingClarifications] = None
    current_codebase: Optional[GeneratedCodebase] = None
    review_history: List[CodeReviewOutput] = []
    
    # Flags
    is_clarified: bool = False
    is_reviewed: bool = False
    is_complete: bool = False
    
    def should_continue(self) -> bool:
        """Check if workflow should continue."""
        return not self.is_complete and self.iteration < self.max_iterations
    
    def next_phase(self) -> str:
        """Determine next phase based on current state."""
        if self.current_phase == "gather_clarifications":
            return "generate_code" if self.is_clarified else "gather_clarifications"
        elif self.current_phase == "generate_code":
            return "review_code"
        elif self.current_phase == "review_code":
            if self.is_reviewed:
                return "store_code"
            return "debug_code"  # Needs revision
        elif self.current_phase == "debug_code":
            return "review_code"
        elif self.current_phase == "store_code":
            return "complete"
        return "complete"


class CodingPhaseOutput(BaseModel):
    """Expected output from complete coding workflow."""
    # Core output
    codebase: Optional[GeneratedCodebase] = None
    gathered_info: Optional[CodingClarifications] = None
    
    # Review tracking
    review_history: Optional[List[CodeReviewOutput]] = None
    revision_count: int = Field(default=0, description="Number of revisions")
    final_review: Optional[CodeReviewOutput] = None
    
    # File outputs
    files_generated: int = 0
    files_list: Optional[List[str]] = None
    
    # Deployment info
    setup_instructions: Optional[str] = None
    test_scripts: Optional[str] = None
    dockerfile: Optional[str] = None
    
    def is_approved(self) -> bool:
        """Check if codebase is approved."""
        if self.final_review:
            return self.final_review.status == 'SATISFIED' and self.final_review.ready_for_deployment
        return False
    
    def get_all_files(self) -> List[GeneratedCodeFile]:
        """Get all generated files."""
        if self.codebase:
            return self.codebase.files
        return []


# =====================================================
# TESTING WORKFLOW SCHEMAS (Regression Test Cases)
# =====================================================

class TestingClarifications(BaseModel):
    """Information gathered by Test Lead for test case generation."""
    requirements: str = Field(description="Functional requirements to test")
    additional_features: Optional[str] = Field(default=None, description="Additional features or edge cases")
    business_domain: Optional[str] = Field(default=None, description="Business domain (banking, insurance, etc.)")
    architecture_style: Optional[str] = Field(default=None, description="Architecture style")
    technology_choice: Optional[str] = Field(default=None, description="Technology stack")
    architecture_decisions: Optional[str] = Field(default=None, description="Key design decisions")
    known_issues: Optional[str] = Field(default=None, description="Known issues or limitations")
    test_scope: Optional[str] = Field(default=None, description="Test scope (included/excluded)")
    test_environment: Optional[str] = Field(default=None, description="Test environments")
    test_data_requirements: Optional[str] = Field(default=None, description="Special data requirements")
    others: Optional[str] = Field(default=None, description="Additional information")


class TestingGatheringOutput(BaseModel):
    """Output from Test Lead information gathering phase."""
    status: str = Field(description="CONFIRMED or NEEDS_CLARIFICATION")
    gathered_info: Optional[TestingClarifications] = None
    clarification_questions: Optional[List[str]] = None
    confirmation_summary: Optional[str] = None


class RTCTestCase(BaseModel):
    """Single Regression Test Case."""
    id: str = Field(description="Test case ID, e.g., RTC_001")
    title: str = Field(description="Short descriptive title")
    description: Optional[str] = Field(default=None, description="Brief objective")
    priority: str = Field(default="Medium", description="High | Medium | Low")
    type: str = Field(default="Functional", description="Functional | Integration | Regression | Edge Case | Negative | API | UI")
    related_requirement: Optional[str] = Field(default=None, description="REQ-XXX or US-XXX")
    preconditions: Optional[List[str]] = None
    test_steps: List[str] = Field(min_items=1, description="Step-by-step test instructions")
    test_data: Optional[Dict[str, str]] = Field(default=None, description="Test data key-value pairs")
    expected_results: List[str] = Field(min_items=1, description="Expected outcomes")
    automation_notes: Optional[Dict[str, str]] = None
    remarks: Optional[str] = None


class RegressionTestSuite(BaseModel):
    """Collection of Regression Test Cases."""
    test_cases: List[RTCTestCase] = Field(min_items=1)
    revision: int = Field(default=1, description="Revision number")
    generated_at: Optional[str] = None
    
    @property
    def total_cases(self) -> int:
        return len(self.test_cases)
    
    @property
    def by_priority(self) -> Dict[str, int]:
        counts = {"High": 0, "Medium": 0, "Low": 0}
        for tc in self.test_cases:
            if tc.priority in counts:
                counts[tc.priority] += 1
        return counts
    
    @property
    def by_type(self) -> Dict[str, int]:
        counts: Dict[str, int] = {}
        for tc in self.test_cases:
            counts[tc.type] = counts.get(tc.type, 0) + 1
        return counts
    
    def to_markdown(self) -> str:
        """Convert test suite to markdown format."""
        lines = [
            "# Regression Test Cases",
            f"\n**Total Test Cases**: {self.total_cases}",
            f"**Revision**: {self.revision}",
            "",
            "## Summary by Priority",
        ]
        for priority, count in self.by_priority.items():
            lines.append(f"- {priority}: {count}")
        
        lines.extend(["", "## Summary by Type"])
        for type_, count in self.by_type.items():
            lines.append(f"- {type_}: {count}")
        
        lines.extend(["", "---", ""])
        
        for tc in self.test_cases:
            lines.extend([
                f"## Test Case ID: {tc.id}",
                f"- **Title**: {tc.title}",
                f"- **Description**: {tc.description or 'N/A'}",
                f"- **Priority**: {tc.priority}",
                f"- **Type**: {tc.type}",
                f"- **Related Requirement**: {tc.related_requirement or 'N/A'}",
                "",
                "### Preconditions",
            ])
            if tc.preconditions:
                for pre in tc.preconditions:
                    lines.append(f"- {pre}")
            else:
                lines.append("- None")
            
            lines.extend(["", "### Test Steps"])
            for i, step in enumerate(tc.test_steps, 1):
                lines.append(f"{i}. {step}")
            
            if tc.test_data:
                lines.extend(["", "### Test Data", "| Field | Value |", "|-------|-------|"])
                for field, value in tc.test_data.items():
                    lines.append(f"| {field} | {value} |")
            
            lines.extend(["", "### Expected Results"])
            for result in tc.expected_results:
                lines.append(f"- {result}")
            
            if tc.remarks:
                lines.extend(["", "### Remarks", tc.remarks])
            
            lines.extend(["", "---", ""])
        
        return "\n".join(lines)


class RTCCoverageSummary(BaseModel):
    """Coverage summary from RTC review."""
    requirements_covered: int = 0
    requirements_total: int = 0
    edge_cases_covered: bool = False
    negative_tests_included: bool = False
    integration_tests_included: bool = False


class RTCReviewComment(BaseModel):
    """Single review comment for RTC."""
    test_case_id: str = Field(description="RTC_XXX or GENERAL")
    severity: str = Field(description="CRITICAL | MAJOR | MINOR")
    category: str = Field(description="Coverage | Quality | Completeness | Data | Steps")
    issue: str = Field(description="Description of issue")
    recommendation: str = Field(description="How to fix")


class RTCReviewOutput(BaseModel):
    """Output from RTC review phase."""
    status: str = Field(description="SATISFIED or ENHANCE")
    coverage_score: int = Field(ge=0, le=100, description="Coverage score 0-100")
    review_comments: List[RTCReviewComment] = []
    coverage_summary: Optional[RTCCoverageSummary] = None
    alignments: Optional[List[str]] = None
    mismatches: Optional[List[str]] = None
    match_percentage: int = Field(default=0, ge=0, le=100)
    positive_aspects: Optional[List[str]] = None
    summary: Optional[str] = None
    ready_for_execution: bool = False
    
    @property
    def has_critical_issues(self) -> bool:
        return any(c.severity == "CRITICAL" for c in self.review_comments)
    
    @property
    def critical_count(self) -> int:
        return sum(1 for c in self.review_comments if c.severity == "CRITICAL")
    
    @property
    def major_count(self) -> int:
        return sum(1 for c in self.review_comments if c.severity == "MAJOR")


class TestingWorkflowState(BaseModel):
    """State machine for testing workflow."""
    current_phase: str = Field(
        default="gather_info",
        description="Current phase: gather_info | generate_rtc | review_rtc | revise_rtc | store_rtc | complete"
    )
    iteration: int = Field(default=0, description="Current iteration")
    max_iterations: int = Field(default=3, description="Maximum iterations")
    
    # Input data
    srs: Optional[str] = None
    hld: Optional[str] = None
    clarifications: List[str] = []
    
    # Generated data
    gathered_info: Optional[TestingClarifications] = None
    current_rtc: Optional[RegressionTestSuite] = None
    review_history: List[RTCReviewOutput] = []
    
    # Flags
    is_clarified: bool = False
    is_reviewed: bool = False
    is_complete: bool = False
    
    def should_continue(self) -> bool:
        """Check if workflow should continue."""
        return not self.is_complete and self.iteration < self.max_iterations
    
    def next_phase(self) -> str:
        """Determine next phase based on current state."""
        if self.current_phase == "gather_info":
            return "generate_rtc" if self.is_clarified else "gather_info"
        elif self.current_phase == "generate_rtc":
            return "review_rtc"
        elif self.current_phase == "review_rtc":
            if self.is_reviewed:
                return "store_rtc"
            return "revise_rtc"
        elif self.current_phase == "revise_rtc":
            return "review_rtc"
        elif self.current_phase == "store_rtc":
            return "complete"
        return "complete"


class TestingPhaseOutput(BaseModel):
    """Expected output from complete testing workflow."""
    # Core output
    test_suite: Optional[RegressionTestSuite] = None
    gathered_info: Optional[TestingClarifications] = None
    
    # Review tracking
    review_history: Optional[List[RTCReviewOutput]] = None
    revision_count: int = Field(default=0, description="Number of revisions")
    final_review: Optional[RTCReviewOutput] = None
    
    # Statistics
    test_cases_generated: int = 0
    coverage_score: int = 0
    
    def is_approved(self) -> bool:
        """Check if test suite is approved."""
        if self.final_review:
            return self.final_review.status == 'SATISFIED' and self.final_review.ready_for_execution
        return False
    
    def get_test_summary(self) -> Dict[str, Any]:
        """Get summary of test cases."""
        if self.test_suite:
            return {
                "total": self.test_suite.total_cases,
                "by_priority": self.test_suite.by_priority,
                "by_type": self.test_suite.by_type,
                "revision": self.test_suite.revision
            }
        return {}


# =====================================================
# DEVELOPMENT PHASE OUTPUT SCHEMA
# =====================================================

class CodeFileOutput(BaseModel):
    """Single code file."""
    path: str = Field(description="File path, e.g., src/main.py")
    content: str = Field(min_length=10, description="File content")
    language: Optional[str] = None
    
    @validator('path')
    def validate_path(cls, v):
        if not v or v.startswith('/'):
            raise ValueError('Path must be relative')
        return v


class DevelopmentPhaseOutput(BaseModel):
    """Expected output from Development phase."""
    files: List[CodeFileOutput] = Field(min_items=1)
    main_file: Optional[str] = None
    dependencies: Optional[List[str]] = None
    setup_instructions: Optional[str] = None
    
    @validator('files')
    def validate_files(cls, v):
        paths = [f.path for f in v]
        # Must have at least a main code file
        has_code = any(p.endswith(('.py', '.js', '.ts', '.java')) for p in paths)
        if not has_code:
            raise ValueError('Must include at least one code file')
        return v


# =====================================================
# CODE REVIEW PHASE OUTPUT SCHEMA
# =====================================================

class ReviewFinding(BaseModel):
    """Single code review finding."""
    severity: str = Field(description="critical/major/minor/suggestion")
    description: str
    file: Optional[str] = None
    line: Optional[int] = None
    recommendation: Optional[str] = None
    
    @validator('severity')
    def validate_severity(cls, v):
        valid = ['critical', 'major', 'minor', 'suggestion', 'info']
        if v.lower() not in valid:
            raise ValueError(f'Severity must be one of: {valid}')
        return v.lower()


class CodeReviewPhaseOutput(BaseModel):
    """Expected output from Code Review phase."""
    overall_score: int = Field(ge=1, le=10, description="Quality score 1-10")
    recommendation: str = Field(description="approve/request_changes/reject")
    findings: List[ReviewFinding] = []
    summary: str = Field(min_length=50)
    positive_aspects: Optional[List[str]] = None
    
    @validator('recommendation')
    def validate_recommendation(cls, v):
        valid = ['approve', 'request_changes', 'reject']
        if v.lower() not in valid:
            raise ValueError(f'Recommendation must be one of: {valid}')
        return v.lower()


# =====================================================
# QA TESTING PHASE OUTPUT SCHEMA
# =====================================================

class TestCaseOutput(BaseModel):
    """Single test case."""
    id: str = Field(description="Test case ID, e.g., TC-001")
    title: str
    type: str = Field(description="functional/integration/edge_case/negative/security/performance")
    priority: str = Field(description="high/medium/low")
    preconditions: Optional[List[str]] = None
    steps: List[str] = Field(min_items=1)
    expected_results: List[str] = Field(min_items=1)
    
    @validator('id')
    def validate_id(cls, v):
        if not v.startswith('TC-'):
            raise ValueError('Test case ID must start with TC-')
        return v


class QAPhaseOutput(BaseModel):
    """Expected output from QA Testing phase."""
    test_cases: List[TestCaseOutput] = Field(min_items=5)
    test_strategy: Optional[str] = None
    coverage_summary: Optional[str] = None
    automation_notes: Optional[str] = None
    
    @validator('test_cases')
    def validate_coverage(cls, v):
        types = set(tc.type for tc in v)
        required_types = {'functional', 'edge_case'}
        if not required_types.issubset(types):
            raise ValueError(f'Test cases must include at least: {required_types}')
        return v


# =====================================================
# SECURITY REVIEW PHASE OUTPUT SCHEMA
# =====================================================

class SecurityFinding(BaseModel):
    """Single security finding."""
    id: str
    severity: str = Field(description="critical/high/medium/low/info")
    title: str
    description: str
    cwe: Optional[str] = None  # CWE reference
    cvss: Optional[float] = Field(None, ge=0.0, le=10.0)
    remediation: str
    
    @validator('severity')
    def validate_severity(cls, v):
        valid = ['critical', 'high', 'medium', 'low', 'info']
        if v.lower() not in valid:
            raise ValueError(f'Severity must be one of: {valid}')
        return v.lower()


class SecurityPhaseOutput(BaseModel):
    """Expected output from Security Review phase."""
    risk_level: str = Field(description="critical/high/medium/low")
    recommendation: str = Field(description="approve/conditional_approve/reject")
    findings: List[SecurityFinding] = []
    summary: str = Field(min_length=50)
    compliance_notes: Optional[str] = None
    
    @validator('risk_level')
    def validate_risk(cls, v):
        valid = ['critical', 'high', 'medium', 'low']
        if v.lower() not in valid:
            raise ValueError(f'Risk level must be one of: {valid}')
        return v.lower()


# =====================================================
# DEPLOYMENT PHASE OUTPUT SCHEMA
# =====================================================

class DeploymentPhaseOutput(BaseModel):
    """Expected output from Deployment phase."""
    deployment_target: str = Field(description="github/huggingface/both")
    github_url: Optional[str] = None
    huggingface_url: Optional[str] = None
    status: str = Field(description="success/partial/failed")
    files_deployed: Optional[int] = None
    verification: Optional[Dict[str, bool]] = None
    jira_issue: Optional[str] = None
    
    @validator('status')
    def validate_status(cls, v):
        valid = ['success', 'partial', 'failed']
        if v.lower() not in valid:
            raise ValueError(f'Status must be one of: {valid}')
        return v.lower()


# =====================================================
# SCHEMA REGISTRY
# =====================================================

PHASE_OUTPUT_SCHEMAS: Dict[str, type] = {
    "requirements": RequirementsPhaseOutput,
    "design": DesignPhaseOutput,
    "development": DevelopmentPhaseOutput,
    "code_review": CodeReviewPhaseOutput,
    "qa_testing": QAPhaseOutput,
    "security_review": SecurityPhaseOutput,
    "deployment": DeploymentPhaseOutput
}


def get_schema_for_phase(phase: str) -> Optional[type]:
    """Get the output schema for a phase."""
    return PHASE_OUTPUT_SCHEMAS.get(phase)


def validate_phase_output(phase: str, output: Any) -> ValidationResult:
    """
    Validate LLM output against phase schema.
    
    Args:
        phase: Phase name
        output: Output to validate (dict or string)
    
    Returns:
        ValidationResult with details
    """
    schema = get_schema_for_phase(phase)
    if not schema:
        return ValidationResult(
            valid=True,
            warnings=[f"No schema defined for phase: {phase}"]
        )
    
    errors = []
    warnings = []
    
    # If output is string, try to parse as structured data
    if isinstance(output, str):
        parsed = _parse_structured_output(output, phase)
        if parsed is None:
            return ValidationResult(
                valid=False,
                errors=[f"Could not parse output as structured data for {phase}"],
                field_coverage=0.0
            )
        output = parsed
    
    # Validate against schema
    try:
        schema(**output)
        return ValidationResult(
            valid=True,
            field_coverage=1.0
        )
    except Exception as e:
        errors.append(str(e))
        
        # Calculate partial coverage
        required_fields = set(schema.__fields__.keys())
        present_fields = set(output.keys()) if isinstance(output, dict) else set()
        coverage = len(present_fields & required_fields) / len(required_fields) if required_fields else 0
        
        return ValidationResult(
            valid=False,
            errors=errors,
            field_coverage=coverage
        )


def _parse_structured_output(text: str, phase: str) -> Optional[Dict]:
    """
    Parse LLM text output into structured format.
    
    Uses phase-specific parsing logic.
    """
    import json
    import re
    
    # Try JSON first
    try:
        # Find JSON block in text
        json_match = re.search(r'```json\s*([\s\S]*?)\s*```', text)
        if json_match:
            return json.loads(json_match.group(1))
        
        # Try raw JSON
        return json.loads(text)
    except:
        pass
    
    # Phase-specific parsing
    if phase == "requirements":
        return _parse_user_stories(text)
    elif phase == "code_review":
        return _parse_code_review(text)
    elif phase == "qa_testing":
        return _parse_test_cases(text)
    elif phase == "security_review":
        return _parse_security_review(text)
    
    return None


def _parse_user_stories(text: str) -> Optional[Dict]:
    """Parse user stories from markdown."""
    import re
    
    stories = []
    # Pattern for US-XXX: Title
    pattern = r'##\s*(US-\d+)[:\s]+(.+?)(?=\n|$)'
    matches = re.findall(pattern, text)
    
    for story_id, title in matches:
        # Extract more details if possible
        stories.append({
            "id": story_id,
            "title": title.strip(),
            "description": f"As a user, I want {title.lower()}",
            "priority": 2,
            "acceptance_criteria": ["Criteria to be defined"]
        })
    
    if stories:
        return {"user_stories": stories}
    return None


def _parse_code_review(text: str) -> Optional[Dict]:
    """Parse code review from markdown."""
    import re
    
    result = {
        "overall_score": 7,
        "recommendation": "approve",
        "findings": [],
        "summary": text[:200] if len(text) > 200 else text
    }
    
    # Find score
    score_match = re.search(r'(?:score|rating)[:\s]*(\d+)/10', text.lower())
    if score_match:
        result["overall_score"] = int(score_match.group(1))
    
    # Find recommendation
    if 'reject' in text.lower():
        result["recommendation"] = "reject"
    elif 'request changes' in text.lower() or 'changes requested' in text.lower():
        result["recommendation"] = "request_changes"
    
    return result


def _parse_test_cases(text: str) -> Optional[Dict]:
    """Parse test cases from markdown."""
    import re
    
    test_cases = []
    # Pattern for TC-XXX: Title
    pattern = r'##\s*(TC-\d+)[:\s]+(.+?)(?=\n|$)'
    matches = re.findall(pattern, text)
    
    for tc_id, title in matches:
        test_cases.append({
            "id": tc_id,
            "title": title.strip(),
            "type": "functional",
            "priority": "medium",
            "steps": ["Step 1"],
            "expected_results": ["Expected result"]
        })
    
    if test_cases:
        return {"test_cases": test_cases}
    return None


def _parse_security_review(text: str) -> Optional[Dict]:
    """Parse security review from markdown."""
    result = {
        "risk_level": "medium",
        "recommendation": "approve",
        "findings": [],
        "summary": text[:200] if len(text) > 200 else text
    }
    
    lower = text.lower()
    if 'critical' in lower:
        result["risk_level"] = "critical"
        result["recommendation"] = "reject"
    elif 'high risk' in lower:
        result["risk_level"] = "high"
        result["recommendation"] = "conditional_approve"
    
    return result
