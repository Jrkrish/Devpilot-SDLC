"""
Design Domain Models

Pydantic models representing the complete design contract:
- Functional design (pages, components, user flows)
- Technical design (architecture, data model, diagrams)
- Shared schema linking functional ↔ technical
- Consistency validation results

These models are the SINGLE SOURCE OF TRUTH for the design phase.
"""

from __future__ import annotations
from typing import Any, Dict, List, Literal, Optional
from pydantic import BaseModel, Field
from enum import Enum
import uuid


# ═══════════════════════════════════════════════════════════════
# ENUMS & CONSTANTS
# ═══════════════════════════════════════════════════════════════

class DesignType(str, Enum):
    HIGH_LEVEL = "high_level"
    LOW_LEVEL = "low_level"
    MIXED = "mixed"


class ComponentType(str, Enum):
    FORM = "form"
    TABLE = "table"
    CARD = "card"
    MODAL = "modal"
    NAV = "navigation"
    DASHBOARD = "dashboard"
    CHART = "chart"
    LIST = "list"
    DETAIL_VIEW = "detail_view"
    SEARCH = "search"
    NOTIFICATION = "notification"
    FILE_UPLOAD = "file_upload"
    AUTH = "authentication"
    SIDEBAR = "sidebar"
    HEADER = "header"
    FOOTER = "footer"
    WIZARD = "wizard"
    TIMELINE = "timeline"
    KANBAN = "kanban"
    CALENDAR = "calendar"
    CUSTOM = "custom"


class InteractionType(str, Enum):
    CREATE = "create"
    READ = "read"
    UPDATE = "update"
    DELETE = "delete"
    SEARCH = "search"
    FILTER = "filter"
    SORT = "sort"
    NAVIGATE = "navigate"
    SUBMIT = "submit"
    UPLOAD = "upload"
    DOWNLOAD = "download"
    NOTIFY = "notify"
    AUTHENTICATE = "authenticate"
    AUTHORIZE = "authorize"
    EXPORT = "export"
    IMPORT = "import"


class StateType(str, Enum):
    LOADING = "loading"
    SUCCESS = "success"
    ERROR = "error"
    EMPTY = "empty"
    DISABLED = "disabled"
    ACTIVE = "active"
    HOVER = "hover"
    SELECTED = "selected"
    EDITING = "editing"
    CONFIRMING = "confirming"


class ServiceType(str, Enum):
    API_GATEWAY = "api_gateway"
    MICROSERVICE = "microservice"
    DATABASE = "database"
    CACHE = "cache"
    MESSAGE_QUEUE = "message_queue"
    AUTH_SERVICE = "auth_service"
    FILE_STORAGE = "file_storage"
    CDN = "cdn"
    SEARCH_ENGINE = "search_engine"
    MONITORING = "monitoring"
    LOAD_BALANCER = "load_balancer"
    WEB_SERVER = "web_server"
    WORKER = "worker"
    SCHEDULER = "scheduler"
    NOTIFICATION = "notification_service"
    EXTERNAL = "external_integration"


class CommunicationType(str, Enum):
    REST = "rest"
    GRAPHQL = "graphql"
    GRPC = "grpc"
    WEBSOCKET = "websocket"
    MESSAGE_QUEUE = "message_queue"
    EVENT_BUS = "event_bus"
    DIRECT = "direct"
    CALLBACK = "callback"


# ═══════════════════════════════════════════════════════════════
# FUNCTIONAL DESIGN MODELS
# ═══════════════════════════════════════════════════════════════

class FieldDefinition(BaseModel):
    """A single field in a form or data entity."""
    name: str = Field(..., description="Field name/identifier")
    label: str = Field(..., description="Human-readable label")
    field_type: str = Field(..., description="text | number | email | date | select | boolean | file | textarea | rich_text")
    required: bool = Field(default=False)
    validation_rules: List[str] = Field(default_factory=list, description="Validation rules like min_length:3, max:100, pattern:email")
    placeholder: Optional[str] = None
    default_value: Optional[str] = None
    options: Optional[List[str]] = Field(default=None, description="Dropdown/select options")


class ActionDefinition(BaseModel):
    """An action/button a user can perform."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4())[:8])
    label: str = Field(..., description="Button/action label")
    action_type: InteractionType = Field(...)
    target_page: Optional[str] = Field(default=None, description="Page to navigate to after action")
    api_endpoint: Optional[str] = Field(default=None, description="Backend endpoint this action calls")
    confirmation_required: bool = Field(default=False)
    permissions: List[str] = Field(default_factory=list)


class StateDefinition(BaseModel):
    """A UI state for a component or page."""
    state_type: StateType
    description: str = Field(..., description="What happens in this state")
    visual_cue: Optional[str] = Field(default=None, description="Visual indicator: spinner, shake, green check, etc.")
    message: Optional[str] = Field(default=None, description="User-facing message")
    transitions_to: List[str] = Field(default_factory=list, description="States this can transition to")


class ComponentDefinition(BaseModel):
    """A reusable UI component definition."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4())[:8])
    name: str = Field(..., description="Component name")
    component_type: ComponentType
    description: str = Field(default="")
    fields: List[FieldDefinition] = Field(default_factory=list)
    actions: List[ActionDefinition] = Field(default_factory=list)
    states: List[StateDefinition] = Field(default_factory=list)
    data_source: Optional[str] = Field(default=None, description="API endpoint or data entity")
    permissions: List[str] = Field(default_factory=list)
    props: Dict[str, Any] = Field(default_factory=dict, description="Component props/config")
    children: List[str] = Field(default_factory=list, description="Child component IDs")


class PageDefinition(BaseModel):
    """A full page/screen definition."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4())[:8])
    name: str = Field(..., description="Page name")
    route: str = Field(..., description="URL route pattern e.g. /users/:id")
    description: str = Field(default="")
    layout: str = Field(default="default", description="Layout template: default | sidebar | fullscreen | dashboard")
    components: List[ComponentDefinition] = Field(default_factory=list)
    required_auth: bool = Field(default=True)
    required_roles: List[str] = Field(default_factory=list)
    states: List[StateDefinition] = Field(default_factory=list)
    seo_title: Optional[str] = None
    breadcrumb: List[str] = Field(default_factory=list)
    linked_user_stories: List[str] = Field(default_factory=list, description="User story IDs this page satisfies")


class UserFlowStep(BaseModel):
    """A single step in a user flow."""
    step_number: int
    page_id: str
    description: str
    action: Optional[str] = None
    expected_result: Optional[str] = None
    alternative_paths: List[str] = Field(default_factory=list)


class UserFlowDefinition(BaseModel):
    """A complete user flow / journey."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4())[:8])
    name: str = Field(..., description="Flow name e.g. 'User Registration Flow'")
    description: str = Field(default="")
    actor: str = Field(..., description="The user role performing this flow")
    preconditions: List[str] = Field(default_factory=list)
    steps: List[UserFlowStep] = Field(default_factory=list)
    postconditions: List[str] = Field(default_factory=list)
    linked_user_stories: List[str] = Field(default_factory=list)
    happy_path: bool = Field(default=True)


class UserRoleDefinition(BaseModel):
    """A user role in the system."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4())[:8])
    name: str
    description: str = ""
    permissions: List[str] = Field(default_factory=list)
    accessible_pages: List[str] = Field(default_factory=list, description="Page IDs this role can access")


class BusinessRule(BaseModel):
    """A business rule or validation constraint."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4())[:8])
    name: str
    description: str
    entity: Optional[str] = None
    condition: str = Field(..., description="The rule condition in natural language")
    action: str = Field(..., description="What happens when condition is met")
    priority: int = Field(default=1, description="1=highest")


class FunctionalDesignModel(BaseModel):
    """
    Complete functional design model.
    Represents WHAT users see and experience.
    """
    description: str = Field(default="", description="High-level functional description")
    pages: List[PageDefinition] = Field(default_factory=list)
    components: List[ComponentDefinition] = Field(default_factory=list, description="Shared/global components")
    user_flows: List[UserFlowDefinition] = Field(default_factory=list)
    user_roles: List[UserRoleDefinition] = Field(default_factory=list)
    business_rules: List[BusinessRule] = Field(default_factory=list)
    feature_page_mapping: Dict[str, List[str]] = Field(
        default_factory=dict,
        description="Map of feature/user-story ID → page IDs"
    )
    navigation_structure: Dict[str, Any] = Field(
        default_factory=dict,
        description="Menu/nav hierarchy"
    )


# ═══════════════════════════════════════════════════════════════
# TECHNICAL DESIGN MODELS
# ═══════════════════════════════════════════════════════════════

class TechStackItem(BaseModel):
    """A technology in the stack."""
    name: str
    category: str = Field(..., description="frontend | backend | database | devops | testing | monitoring")
    version: Optional[str] = None
    justification: str = Field(default="", description="Why this technology was chosen")


class ServiceDefinition(BaseModel):
    """A service/component in the system architecture."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4())[:8])
    name: str
    service_type: ServiceType
    description: str = ""
    technology: str = Field(default="", description="Primary technology/framework")
    port: Optional[int] = None
    responsibilities: List[str] = Field(default_factory=list)
    dependencies: List[str] = Field(default_factory=list, description="IDs of services this depends on")
    api_endpoints: List[Dict[str, str]] = Field(default_factory=list, description="List of {method, path, description}")
    environment_vars: List[str] = Field(default_factory=list)
    scaling_strategy: Optional[str] = None


class ServiceConnection(BaseModel):
    """A connection between two services."""
    source_id: str
    target_id: str
    communication_type: CommunicationType
    protocol: str = Field(default="", description="HTTP/2, AMQP, etc.")
    description: str = ""
    is_async: bool = False
    data_format: str = Field(default="JSON")


class ColumnDefinition(BaseModel):
    """A database column."""
    name: str
    data_type: str
    nullable: bool = True
    primary_key: bool = False
    foreign_key: Optional[str] = Field(default=None, description="table.column reference")
    unique: bool = False
    default: Optional[str] = None
    indexed: bool = False
    description: str = ""


class DataModelEntity(BaseModel):
    """A database table/entity."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4())[:8])
    name: str = Field(..., description="Table/entity name")
    description: str = ""
    columns: List[ColumnDefinition] = Field(default_factory=list)
    indexes: List[Dict[str, Any]] = Field(default_factory=list)
    relationships: List[Dict[str, str]] = Field(
        default_factory=list,
        description="List of {type: one-to-many, target: entity_name, via: column}"
    )


class APIEndpoint(BaseModel):
    """An API endpoint specification."""
    method: str = Field(..., description="GET | POST | PUT | PATCH | DELETE")
    path: str = Field(..., description="/api/v1/users/:id")
    description: str = ""
    request_body: Optional[Dict[str, Any]] = None
    response_body: Optional[Dict[str, Any]] = None
    status_codes: Dict[int, str] = Field(default_factory=dict)
    auth_required: bool = True
    rate_limit: Optional[str] = None
    tags: List[str] = Field(default_factory=list)


class SecurityConfig(BaseModel):
    """Security configuration."""
    auth_method: str = Field(default="JWT", description="JWT | OAuth2 | API_KEY | Session")
    encryption: str = Field(default="AES-256")
    tls_version: str = Field(default="1.3")
    cors_policy: Dict[str, Any] = Field(default_factory=dict)
    rate_limiting: Dict[str, Any] = Field(default_factory=dict)
    data_protection: List[str] = Field(default_factory=list)
    compliance: List[str] = Field(default_factory=list, description="GDPR, HIPAA, SOC2, etc.")


class DeploymentNode(BaseModel):
    """A node in the deployment topology."""
    id: str = Field(default_factory=lambda: str(uuid.uuid4())[:8])
    name: str
    node_type: str = Field(..., description="container | vm | serverless | cdn | managed_service")
    cloud_provider: Optional[str] = None
    region: Optional[str] = None
    services: List[str] = Field(default_factory=list, description="Service IDs deployed here")
    replicas: int = 1
    resources: Dict[str, str] = Field(default_factory=dict, description="cpu, memory, storage")


class ArchitectureModel(BaseModel):
    """Complete system architecture model."""
    style: str = Field(default="microservices", description="monolith | microservices | serverless | hybrid")
    tech_stack: List[TechStackItem] = Field(default_factory=list)
    services: List[ServiceDefinition] = Field(default_factory=list)
    connections: List[ServiceConnection] = Field(default_factory=list)
    data_model: List[DataModelEntity] = Field(default_factory=list)
    api_specifications: List[APIEndpoint] = Field(default_factory=list)
    security: SecurityConfig = Field(default_factory=SecurityConfig)
    deployment_nodes: List[DeploymentNode] = Field(default_factory=list)
    environments: List[str] = Field(default_factory=lambda: ["development", "staging", "production"])
    scaling_policies: Dict[str, Any] = Field(default_factory=dict)
    monitoring: Dict[str, Any] = Field(default_factory=dict)


class DiagramSet(BaseModel):
    """All Mermaid-compatible diagrams for the design."""
    system_context: str = Field(default="", description="C4 System Context diagram (Mermaid)")
    application_architecture: str = Field(default="", description="Service architecture (Mermaid flowchart)")
    data_model: str = Field(default="", description="ER diagram (Mermaid erDiagram)")
    data_flow: str = Field(default="", description="Data flow diagram (Mermaid flowchart)")
    interaction_flow: str = Field(default="", description="Sequence diagram (Mermaid)")
    deployment_architecture: str = Field(default="", description="Deployment diagram (Mermaid)")
    user_journey: str = Field(default="", description="User journey diagram (Mermaid)")
    state_machine: str = Field(default="", description="State diagram (Mermaid)")


class TechnicalDesignModel(BaseModel):
    """
    Complete technical design model.
    Represents HOW the system is structured and works.
    """
    architecture_model: ArchitectureModel = Field(default_factory=ArchitectureModel)
    diagrams: DiagramSet = Field(default_factory=DiagramSet)


# ═══════════════════════════════════════════════════════════════
# SHARED DESIGN SCHEMA (CONTRACT)
# ═══════════════════════════════════════════════════════════════

class DesignTraceEntry(BaseModel):
    """Links a design element to its input source."""
    element_type: str = Field(..., description="page | component | service | entity | flow")
    element_id: str
    element_name: str
    source_type: str = Field(..., description="requirement | user_story | architecture_note | srs")
    source_ref: str = Field(..., description="The specific requirement/story text or ID")


class DesignSchema(BaseModel):
    """
    Shared design contract linking functional ↔ technical.
    This is the glue ensuring consistency.
    """
    project_name: str
    design_version: str = Field(default="1.0.0")
    created_at: str = Field(default="")
    
    # Entity ↔ Page mapping
    entity_page_map: Dict[str, List[str]] = Field(
        default_factory=dict,
        description="Map of data entity name → page IDs that use it"
    )
    
    # Service ↔ Page mapping
    service_page_map: Dict[str, List[str]] = Field(
        default_factory=dict,
        description="Map of service ID → page IDs that consume it"
    )
    
    # API ↔ Component mapping
    api_component_map: Dict[str, List[str]] = Field(
        default_factory=dict,
        description="Map of API endpoint path → component IDs that call it"
    )
    
    # Traceability
    trace: List[DesignTraceEntry] = Field(
        default_factory=list,
        description="Full traceability from design elements to input documents"
    )


class DesignConsistencyCheck(BaseModel):
    """Result of consistency validation."""
    matches_input_documents: bool = Field(default=True)
    assumptions_made: List[str] = Field(default_factory=list)
    warnings: List[str] = Field(default_factory=list)
    coverage_score: float = Field(default=0.0, description="Percentage of requirements covered by design")
    orphaned_components: List[str] = Field(default_factory=list, description="Components not linked to any requirement")
    missing_requirements: List[str] = Field(default_factory=list, description="Requirements not covered by any page/flow")


# ═══════════════════════════════════════════════════════════════
# TOP-LEVEL OUTPUT
# ═══════════════════════════════════════════════════════════════

class DesignCompilationOutput(BaseModel):
    """
    The complete, structured design output.
    This is what the Design Compiler returns.
    """
    design_type: DesignType = Field(default=DesignType.MIXED)
    
    functional_design: FunctionalDesignModel = Field(default_factory=FunctionalDesignModel)
    technical_design: TechnicalDesignModel = Field(default_factory=TechnicalDesignModel)
    design_schema: DesignSchema = Field(default_factory=lambda: DesignSchema(project_name=""))
    
    design_consistency_check: DesignConsistencyCheck = Field(default_factory=DesignConsistencyCheck)
    
    next_node: str = Field(default="review_design")
    
    # Preview-ready outputs (rendered markdown/HTML)
    functional_preview: str = Field(default="", description="Rendered functional design preview")
    technical_preview: str = Field(default="", description="Rendered technical design preview")
    diagram_preview: str = Field(default="", description="Rendered diagram gallery")
