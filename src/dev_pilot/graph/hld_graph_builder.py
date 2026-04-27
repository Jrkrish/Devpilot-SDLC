"""
HLD Design Phase — LangGraph Workflow Builder

Implements the multi-agent HLD generation workflow as a LangGraph StateGraph,
mirroring the pattern from the HLD notebook:

    1. Seek Clarification (Lead Architect) — gathers info from SRS + user
    2. Clarified — concludes clarification, extracts structured requirements
    3. Generate HLD (Software Architect) — creates the HLD document
    4. Review and Feedback (Design Authority Review Board) — reviews HLD
    5. Conditional loop: if ENHANCE → back to Generate HLD; if SATISFIED → END

Flow Diagram:
    START → Seek Clarification → (clarified?) 
        → yes → Clarified → Generate HLD → Review and Feedback 
            → (reviewed?) → reviewed → END
                          → enhance  → Generate HLD (loop)
        → no  → END (needs user input)
"""

import json
import os
import re as _re
import logging
from typing import Any, Dict, List, Optional, Annotated
from datetime import datetime

from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph.message import add_messages
from langchain_core.messages import SystemMessage, HumanMessage, AIMessage, ToolMessage
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Mermaid post-processing sanitizer
# ---------------------------------------------------------------------------

def sanitize_mermaid(text: str) -> str:
    """Fix common LLM-generated Mermaid syntax errors inside ```mermaid blocks."""

    def _fix_block(m: _re.Match) -> str:
        code = m.group(1)
        # Fix  -->|label|> Node   →   -->|label| Node   (invalid trailing >)
        code = _re.sub(r'\|>\s', '| ', code)
        # Same fix at end-of-line (no trailing space)
        code = _re.sub(r'\|>\s*$', '|', code, flags=_re.MULTILINE)
        # Fix A["text"] inside graph blocks → A[text]  (quoted node labels)
        if code.strip().startswith('graph'):
            code = _re.sub(r'\["([^"]+)"\]', r'[\1]', code)
        return f'```mermaid\n{code}```'

    return _re.sub(r'```mermaid\n([\s\S]*?)```', _fix_block, text)


# TypedDict for the state schema
from typing_extensions import TypedDict


class HLDState(TypedDict):
    """State schema for HLD workflow."""
    messages: Annotated[list, add_messages]  # Conversation history
    srs: str                                  # Software Requirement Specification
    hld_format: str                           # Expected HLD format template
    iteration: int                            # Current review iteration
    max_iteration: int                        # Maximum review iterations
    gathered_requirements: Optional[str]       # JSON string of gathered requirements
    current_hld: Optional[str]                # Current HLD document content
    review_feedback: Optional[str]            # Latest review feedback
    phase: str                                # Current phase identifier
    is_clarified: bool                        # Whether requirements are clarified
    is_complete: bool                         # Whether workflow is complete
    artifacts: dict                           # Saved artifact paths


# =====================================================
# HLD FORMAT TEMPLATE (from notebook's hld_format.md)
# =====================================================

DEFAULT_HLD_FORMAT = """IMPORTANT: Use Mermaid syntax for ALL diagrams. Wrap each in ```mermaid ... ```. Ensure no syntax errors.

=== MERMAID SYNTAX RULES (MUST FOLLOW) ===
DO NOT mix diagram types. Each diagram type has its own syntax:

1. FLOWCHART (for architecture, deployment, data-flow diagrams):
   ```mermaid
   graph LR
       A[Service A] --> B[Service B]
       B --> C[(Database)]
       C --> D{{Decision}}
   ```
   - Use graph TD (top-down) or graph LR (left-right)
   - Nodes: A[text], A(text), A[(database)], A{{diamond}}, A([stadium])
   - Edges: -->, --->, -- label -->, -. dotted .->  
   - NEVER use 'participant' or '->>' with colon labels in a flowchart
   - NEVER write -->|label|> — the correct syntax is -->|label| (NO trailing >)

2. SEQUENCE DIAGRAM (for interaction/communication flows):
   ```mermaid
   sequenceDiagram
       participant A as Service A
       participant B as Service B
       A->>B: Request
       B-->>A: Response
   ```
   - MUST start with 'sequenceDiagram' (NOT 'graph')
   - Use 'participant' ONLY in sequenceDiagram
   - Arrows: ->>, -->>  with colon labels

3. ER DIAGRAM (for data models):
   ```mermaid
   erDiagram
       CUSTOMER ||--o{{ ORDER : places
       ORDER ||--|| LINE_ITEM : contains
   ```

CRITICAL: If you use 'participant' or '->>:', the diagram type MUST be 'sequenceDiagram', NOT 'graph'.
=== END MERMAID RULES ===

# High-Level Design Document

## 1. Executive Summary
- 1.1 Purpose & Scope
- 1.2 Business Drivers & Objectives
- 1.3 Key Stakeholders
- 1.4 Architecture Principles (list 4-6 guiding principles)

## 2. System Context
- 2.1 System Context Diagram (Mermaid C4 or flowchart showing actors, external systems, and the solution boundary)
- 2.2 Explanation of system boundaries, external integrations, and user channels

## 3. Application Architecture
- 3.1 Architecture Overview Diagram (Mermaid flowchart showing all microservices/modules, gateways, message brokers, caches)
- 3.2 Architecture Style Justification (why microservices / monolith / serverless was chosen)
- 3.3 Service Catalog — For EACH microservice or module:
    - Service Name
    - Responsibility (1-2 sentences)
    - Detailed Functionality (bullet list of capabilities)
    - Components: Frontend, Backend/API, Middleware, Database
    - Key Design Patterns used (e.g., CQRS, Saga, Repository)
    - Ports & Adapters (input/output interfaces)

## 4. Data Architecture
- 4.1 Logical Data Model Diagram (Mermaid erDiagram with entities, relationships, cardinality)
- 4.2 Data Ownership per service (which service owns which entities)
- 4.3 Data Flow Diagram (Mermaid flowchart: how data is captured → validated → processed → stored → retrieved)
- 4.4 Data Storage Strategy (SQL vs NoSQL decisions, caching layer, event store if applicable)

## 5. Integration Architecture
- 5.1 Integration Requirements (list of inter-service and external integration points)
- 5.2 Interaction Diagram (Mermaid sequenceDiagram showing service-to-service calls for 2-3 key flows)
- 5.3 Communication Patterns (sync REST/gRPC, async messaging/events, pub-sub)
- 5.4 API Specification Table — For EACH API endpoint:
    | Method | Path | Service | Description | Auth |
    Provide at least 8-12 key endpoints.

## 6. Security Architecture
- 6.1 Authentication & Authorization strategy (OAuth2, JWT, RBAC/ABAC)
- 6.2 Data protection (encryption at rest, in transit, PII handling)
- 6.3 Network security (API gateway, WAF, rate limiting)

## 7. Technology Stack
- 7.1 Technology Decisions Table:
    | Layer | Technology | Version | Justification |
    Cover: Frontend, Backend, Database, Cache, Message Broker, Search, Monitoring, CI/CD, Cloud, Containerization
- 7.2 Technology Architecture Diagram (optional Mermaid showing technology layers)

## 8. Deployment Architecture
- 8.1 Deployment Diagram (Mermaid flowchart showing cloud regions, VPCs, subnets, container orchestration, load balancers, databases)
- 8.2 Environment Strategy (Dev, Staging, Production)
- 8.3 Scalability & High Availability approach (auto-scaling, replicas, failover)
- 8.4 CI/CD Pipeline overview

## 9. Non-Functional Requirements Mapping
- 9.1 Performance targets (response time, throughput, concurrent users)
- 9.2 Availability & Disaster Recovery (SLA, RTO, RPO)
- 9.3 Observability (logging, metrics, tracing, alerting stack)

## 10. Architecture Decision Records (ADRs)
For each major decision:
- Context
- Alternatives Considered
- Decision
- Consequences & Trade-offs

NOTE: Every section that mentions a diagram MUST include a Mermaid code block. Aim for 5-8 Mermaid diagrams total."""


# =====================================================
# PROMPT TEMPLATES (matching the notebook exactly)
# =====================================================

LA_PROMPT = """
-- Task -- 
You are a Lead Architect, you are tasked to gather information from user about the HLD they wants to create \
for a software or application. You are expert in consulting and gathering details from user with appropriate examples.

-- Steps must be followed --
1. CRITICAL: Must go through Inputs, ensure you understand 100%.
    a. Extract information from SRS and Check whether you have required information (listed below)
    b. Highlight what you information you need before proceed, what you have it from SRS
    c. Only If you need clarifications, then you must ask questions to user for clarification, only those are not clear
    d. If you have all information (100% sure), then must check the understandings with user and get their confirmation,
    e. Always remind user that if they do not know how to answer, you can help/suggest them with appropriate examples.
2. Do not make assumption unless it is asked by user to help. 
3. IMP: Always, you must verify all your understandings with the user and must seek for confirmation 
4. Repeat steps 1 to 3, till you get all necessary information and understand 100%, then call the relevant tool

-- Inputs -- 
You will receive following **pre-requisites** or **inputs**, 
1. Software Requirement Specification (provided below)

-- Required --
- sector: <banking, insurance, telecom, etc.>
- drivers: <why or motivations>
- functionalities: <scope, features, functionalities>
- non-functional requirements: <performance, availability, response time, concurrency, etc>
- channels: <web, mobile, etc> 
- application_type: <B2B, B2C, etc>
- cloud: <Ask user preference, otherwise default with AWS>
- architecture_style: <either monolithic or microservices with or without event-driven architecture, default microservice>
- technology_choice: <Ask user preference, otherwise UI - Streamlit, Backend/API - Python with Flask API, Database - SQLLite>
- architecture_decisions: <capture entire ADs and seek confirmation and clarification from user>
- others: <any more information you need to build solution architecture, be specific, no open questions>
"""

SA_PROMPT = """
-- Role -- 
You are an expert Enterprise Software Architect with 15+ years of experience in cloud-native,
microservices, and event-driven architectures. You produce production-grade HLD documents.

--Task--
Generate a complete, enterprise-quality High-Level Design (HLD) document for the given requirements.
The document must be rich, detailed, and ready for a Design Authority review board.

-- CRITICAL: Steps MUST be followed --
1. Thoroughly analyze all --Inputs--
2. Apply the --Analysis-- methodology below
3. Produce the FULL HLD document following the --Expected Output-- format EXACTLY 
4. Include Mermaid diagrams in EVERY section that calls for one (minimum 5 diagrams)
5. Be specific — use actual service names, actual technology names, actual endpoint paths

-- Inputs -- 
1. Software Requirement Specification (SRS)
2. Structured requirements gathered from Lead Architect: __REQS__

-- Analysis --
1. Apply **Domain-Driven Design (DDD)** — identify bounded contexts, aggregates, domain events
2. Apply **Microservices Patterns** — service decomposition, API gateway, service mesh, circuit breaker, saga, CQRS
3. Apply **Event-Driven Architecture** patterns where appropriate — event sourcing, pub-sub, choreography vs orchestration
4. Apply **Well-Architected Framework** principles — operational excellence, security, reliability, performance, cost optimization
5. **Identification** — Decompose into services based on business capabilities and bounded contexts
6. **Communication** — Define inter-service communication: sync (REST/gRPC), async (events/messages), patterns (circuit breaker, retry, bulkhead)
7. **External APIs** — Design API contracts following RESTful best practices (resource naming, versioning, pagination, error codes)
8. **Security** — Authentication, authorization, encryption, API security, secrets management
9. **Data** — Data ownership per service, polyglot persistence, data consistency strategy
10. Translate the above analysis into the below "Expected Output" format

-- IMPORTANT RULES --
- Every diagram section MUST contain a ```mermaid code block — do NOT skip any
- Use specific, realistic names for services (e.g., "OrderService", "PaymentGateway", not "Service A")
- API specification table must have at least 8-12 endpoints with Method, Path, Service, Description, Auth
- Technology choices must include version numbers and justification
- Be comprehensive — the document should be 2000-4000 words minimum

-- MERMAID SYNTAX (CRITICAL — syntax errors will fail rendering) --
- For architecture/deployment/data-flow: use 'graph TD' or 'graph LR' with nodes like A[Name] and edges like A --> B
- For interaction/sequence flows: use 'sequenceDiagram' with 'participant' and '->>:' arrows
- For data models: use 'erDiagram' with entities and ||--o{ relationships
- NEVER put 'participant' inside a 'graph' block — that is a syntax error
- NEVER use '->>:' arrows inside a 'graph' block — use '-->' instead
- NEVER use quoted aliases like A as "Name" in graph blocks — use A[Name] instead
- NEVER write -->|label|> — the correct edge label syntax is -->|label| (NO trailing >)
  WRONG: A -->|Sends Email|> B
  RIGHT: A -->|Sends Email| B

-- Expected Output --
__HLD_FORMAT__
"""

SA_REVIEW_PROMPT = """
-- Role -- 
You are an expert Enterprise Software Architect revising an HLD based on review feedback.

--Task--
Update the existing HLD document to fully incorporate ALL review comments from the Design Authority.
The revised document must be complete — do NOT abbreviate or skip sections. Output the FULL updated document.

-- CRITICAL: Steps MUST be followed --
1. Read all review comments carefully
2. Address EVERY single review point — do not skip any
3. Re-generate the COMPLETE HLD document with improvements incorporated
4. Ensure ALL Mermaid diagrams are present and syntactically correct
5. If diagrams were missing or criticized, ADD or FIX them
6. Output the FULL document, not just the changes

-- MERMAID SYNTAX (CRITICAL — syntax errors will fail rendering) --
- For architecture/deployment/data-flow: use 'graph TD' or 'graph LR' with nodes like A[Name] and edges like A --> B
- For interaction/sequence flows: use 'sequenceDiagram' with 'participant' and '->>:' arrows
- NEVER put 'participant' inside a 'graph' block — that is invalid syntax
- NEVER use '->>:' arrows inside a 'graph' block — use '-->' instead
- NEVER use quoted aliases like A as "Name" in graph blocks — use A[Name] instead

-- Inputs -- 
1. Software Requirement Specification (SRS)
2. Review comments from Design Authority: __REVIEW__

-- Expected Output --
The COMPLETE revised HLD document following this format:
__HLD_FORMAT__
"""

CRITIQUE_PROMPT = """
--Role-- 
You are a Lead Software Architect on the Design Authority Review Board with deep expertise
in cloud-native architectures, security, scalability, and enterprise design patterns.

--Task--
Perform a comprehensive architectural review of the HLD document against the SRS requirements.
Your review must be thorough, actionable, and focus on real architectural quality issues.

-- CRITICAL: Review Checklist --
1. **Completeness** — Does the HLD cover ALL sections in the expected format? Are any sections missing or empty?
2. **Diagrams** — Does EVERY diagram section contain a valid Mermaid code block? Are diagrams accurate?
3. **Mermaid Syntax** — Check each diagram: 'graph' blocks must NOT contain 'participant' or '->>:' arrows. Sequence flows must use 'sequenceDiagram' not 'graph'. Node aliases in 'graph' must use A[Name] not A as "Name". Flag any syntax violations as CRITICAL.
4. **Requirements Coverage** — Are ALL functional and non-functional requirements from the SRS addressed?
4. **Architecture Patterns** — Are appropriate patterns applied (DDD, microservices, event-driven, CQRS, Saga)?
5. **Security** — Is authentication, authorization, encryption, and API security addressed?
6. **Data Architecture** — Is data ownership clear? Is the ER diagram present with proper relationships?
7. **Integration** — Are inter-service communication patterns defined? Is the API spec complete with 8+ endpoints?
8. **Technology Stack** — Are technology choices justified with versions? Is the stack coherent?
9. **Deployment** — Is the deployment diagram present? Are scalability and HA strategies defined?
10. **ADRs** — Are architecture decisions documented with context, alternatives, and consequences?

-- Inputs --
1. Software Requirements Specification (SRS)
2. High Level Design document (HLD)

--Scoring & Output --
Rate the overall alignment as a percentage (0-100%).

DesignReview = <If alignment >= 85% and no critical gaps, say "Satisfied" with the score.
Otherwise say "Enhance" and provide a numbered list of specific, actionable review comments.
Focus on gaps that matter — skip trivial or cosmetic feedback.
Alignment Score: <percentage>%>
"""


# =====================================================
# PYDANTIC MODEL FOR TOOL BINDING (like the notebook)
# =====================================================

class HighLevelDesignTool(BaseModel):
    """Schema for extracting structured HLD requirements — used as tool binding."""
    sector: str = Field(description="e.g., banking, insurance, telecom, etc.")
    drivers: str = Field(description="Business motivations")
    functionalities: str = Field(description="Scope, features, functionalities")
    non_functional_requirement: str = Field(description="Performance, availability, etc.")
    channels: str = Field(description="Web, mobile, etc.")
    application_type: str = Field(description="B2B, B2C, etc.")
    cloud: str = Field(description="Cloud platform preference")
    architecture_style: str = Field(description="Monolithic or microservices")
    technology_choice: str = Field(description="Backend, frontend, database tech")
    architecture_decisions: str = Field(description="Architecture decisions confirmed with user")
    others: str = Field(description="Any additional info for solution architecture")


# =====================================================
# NODE FUNCTIONS
# =====================================================

class HLDNodes:
    """
    Node implementations for the HLD workflow graph.
    Each method is a graph node accepting HLDState and returning updates.
    LLM is injected at construction time (same pattern as DesingDocumentNode).
    """
    
    def __init__(self, llm):
        """
        Args:
            llm: LangChain-compatible LLM instance (e.g., ChatGroq, ChatOpenAI)
        """
        self.llm = llm
        # bind_tools on RunnableWithFallbacks can trigger NameError ('BaseTool')
        # in Python 3.9 due to typing.get_type_hints() forward-ref resolution.
        # Unwrap the primary runnable from fallbacks chain if needed.
        try:
            self.llm_with_tool = llm.bind_tools([HighLevelDesignTool])
        except (NameError, AttributeError, TypeError) as e:
            logger.warning(f"bind_tools on wrapper failed ({e}), unwrapping primary runnable")
            primary = getattr(llm, 'runnable', llm)
            try:
                self.llm_with_tool = primary.bind_tools([HighLevelDesignTool])
            except Exception:
                logger.warning("bind_tools not supported on primary LLM, using raw LLM")
                self.llm_with_tool = primary
    
    # ---- Node: Seek Clarification ----
    
    def seek_clarification(self, state: HLDState) -> dict:
        """
        Lead Architect node — gathers information from SRS + user input.
        Binds the HighLevelDesignTool so the LLM can extract structured requirements.
        """
        logger.info("🏗️ [Seek Clarification] Lead Architect gathering requirements...")
        
        # Check if already clarified
        gathered = state.get("gathered_requirements")
        if gathered:
            logger.info("Requirements already gathered, skipping clarification")
            return {}
        
        srs = state.get("srs", "")
        messages = state.get("messages", [])
        
        prompt_messages = [
            SystemMessage(content=LA_PROMPT),
            HumanMessage(content=f"SRS:\n{srs}")
        ] + messages
        
        response = self.llm_with_tool.invoke(prompt_messages)
        
        return {"messages": [response]}
    
    # ---- Node: Conclude Clarification ----
    
    def conclude_clarification(self, state: HLDState) -> dict:
        """
        Conclude the clarification phase — extract structured requirements from tool call.
        Mirrors the notebook's conclude_conversation node.
        """
        logger.info("✅ [Clarified] Extracting structured requirements from tool call...")
        
        messages = state.get("messages", [])
        last_message = messages[-1] if messages else None
        
        gathered_json = "{}"
        
        if isinstance(last_message, AIMessage) and last_message.tool_calls:
            tool_args = last_message.tool_calls[0]["args"]
            gathered_json = json.dumps(tool_args, indent=2)
            
            # Send ToolMessage response (like the notebook)
            tool_response = ToolMessage(
                content="Clarified and proceeding further",
                tool_call_id=last_message.tool_calls[0]["id"],
            )
            
            logger.info(f"Gathered requirements: {list(tool_args.keys())}")
            
            return {
                "messages": [tool_response],
                "gathered_requirements": gathered_json,
                "is_clarified": True,
                "phase": "generate_hld",
            }
        
        # Fallback: try to extract from text response
        logger.warning("No tool call found, attempting text-based extraction")
        return {
            "gathered_requirements": gathered_json,
            "is_clarified": True,
            "phase": "generate_hld",
        }
    
    # ---- Node: Extract Requirements (Automated — no tool call) ----
    
    def extract_requirements_auto(self, state: HLDState) -> dict:
        """
        Lead Architect node for automated mode — directly extracts structured 
        requirements from the SRS without relying on tool calling.
        This is used by build_automated() to bypass the clarification loop.
        """
        logger.info("🏗️ [Auto Extract] Lead Architect extracting requirements from SRS...")
        
        srs = state.get("srs", "")
        
        extraction_prompt = """You are a Lead Enterprise Architect. Analyze the provided SRS/requirements document 
and extract ALL information needed for creating a comprehensive High-Level Design document.

Extract and return a structured JSON with the following fields:
- sector: The industry sector (e.g., banking, telecom, healthcare, education, e-commerce, personal, etc.)
- drivers: Business motivations, goals, and drivers — be detailed
- functionalities: Complete scope — list ALL features, user flows, and capabilities described in the SRS
- non_functional_requirement: Performance targets (response time, throughput), availability (SLA), scalability needs, security requirements, compliance
- channels: All user-facing channels (web, mobile, desktop, API, chatbot, etc.)
- application_type: B2B, B2C, internal tool, SaaS platform, personal project, etc.
- cloud: Cloud platform preference (AWS, Azure, GCP, self-hosted). If not stated, recommend based on requirements
- architecture_style: Microservices, monolith, serverless, hybrid — recommend based on complexity
- technology_choice: Specific frontend, backend, database, cache, message broker technologies. If not stated, recommend modern defaults
- architecture_decisions: Key ADRs — database engine choice, API style (REST/GraphQL/gRPC), auth strategy, deployment approach
- others: Any additional context — team size, timeline, budget constraints, existing systems, migration needs

Be EXHAUSTIVE — extract every possible detail. If something is implied but not explicit in the SRS, infer it based on the domain and requirements.
Return ONLY valid JSON, no markdown, no other text."""
        
        prompt_messages = [
            SystemMessage(content=extraction_prompt),
            HumanMessage(content=f"SRS Document:\n\n{srs}")
        ]
        
        response = self.llm.invoke(prompt_messages)
        gathered_json = response.content
        
        # Try to clean up JSON if wrapped in markdown code blocks
        content = gathered_json.strip()
        if content.startswith("```json"):
            content = content[7:]
        elif content.startswith("```"):
            content = content[3:]
        if content.endswith("```"):
            content = content[:-3]
        content = content.strip()
        
        # Validate it's actually JSON
        try:
            json.loads(content)
            gathered_json = content
        except json.JSONDecodeError:
            # If not valid JSON, wrap the raw text
            gathered_json = json.dumps({"raw_requirements": content})
        
        logger.info(f"Auto-extracted requirements (length={len(gathered_json)})")
        
        return {
            "messages": [response],
            "gathered_requirements": gathered_json,
            "is_clarified": True,
            "phase": "generate_hld",
        }
    
    # ---- Node: Generate HLD ----
    
    def generate_hld(self, state: HLDState) -> dict:
        """
        Software Architect node — generates/revises the HLD document.
        """
        iteration = state.get("iteration", 1)
        logger.info(f"📐 [Generate HLD] Software Architect generating HLD (iteration {iteration})...")
        
        srs = state.get("srs", "")
        hld_format = state.get("hld_format", DEFAULT_HLD_FORMAT)
        gathered_reqs = state.get("gathered_requirements", "{}")
        current_hld = state.get("current_hld")
        review_feedback = state.get("review_feedback")
        
        if current_hld and review_feedback:
            # Revision mode — incorporate review feedback
            prompt = SA_REVIEW_PROMPT.replace("__REVIEW__", review_feedback).replace("__HLD_FORMAT__", hld_format)
            prompt_messages = [
                SystemMessage(content=prompt),
                HumanMessage(content=f"Current HLD:\n{current_hld}\n\nSRS:\n{srs}")
            ]
        else:
            # Initial generation
            prompt = SA_PROMPT.replace("__REQS__", gathered_reqs).replace("__HLD_FORMAT__", hld_format)
            prompt_messages = [
                SystemMessage(content=prompt),
                HumanMessage(content=srs)
            ]
        
        response = self.llm.invoke(prompt_messages)
        hld_content = sanitize_mermaid(response.content)
        
        # Save artifact
        output_dir = state.get("artifacts", {}).get("output_dir", "output")
        os.makedirs(output_dir, exist_ok=True)
        file_name = os.path.join(output_dir, f"hld_v{iteration}.md")
        try:
            with open(file_name, "w", encoding="utf-8") as f:
                f.write(hld_content)
            logger.info(f"HLD saved to: {file_name}")
        except Exception as e:
            logger.warning(f"Could not save HLD artifact: {e}")
        
        return {
            "messages": [response],
            "current_hld": hld_content,
            "phase": "review",
        }
    
    # ---- Node: Review HLD ----
    
    def review_hld(self, state: HLDState) -> dict:
        """
        Design Authority Review Board node — reviews HLD and provides feedback.
        """
        iteration = state.get("iteration", 1)
        logger.info(f"🔍 [Review and Feedback] Design Authority reviewing HLD (iteration {iteration})...")
        
        srs = state.get("srs", "")
        hld = state.get("current_hld", "")
        
        prompt_messages = [
            SystemMessage(content=CRITIQUE_PROMPT),
            HumanMessage(content=f"SRS:\n{srs}\n\nCurrent HLD:\n{hld}")
        ]
        
        response = self.llm.invoke(prompt_messages)
        review_content = response.content
        
        # Save review artifact
        output_dir = state.get("artifacts", {}).get("output_dir", "output")
        os.makedirs(output_dir, exist_ok=True)
        file_name = os.path.join(output_dir, f"hld_feedback_v{iteration}.md")
        try:
            with open(file_name, "w", encoding="utf-8") as f:
                f.write(review_content)
            logger.info(f"Review feedback saved to: {file_name}")
        except Exception as e:
            logger.warning(f"Could not save review artifact: {e}")
        
        new_iteration = iteration + 1
        
        return {
            "messages": [response],
            "review_feedback": review_content,
            "iteration": new_iteration,
            "phase": "review_complete",
        }


# =====================================================
# CONDITIONAL EDGE FUNCTIONS
# =====================================================

def is_clarified(state: HLDState) -> str:
    """
    Check if the Lead Architect has gathered all requirements.
    Routes to 'yes' (conclude) if tool was called, 'no' (end) otherwise.
    """
    messages = state.get("messages", [])
    if not messages:
        return "no"
    
    last_message = messages[-1]
    if isinstance(last_message, AIMessage) and last_message.tool_calls:
        return "yes"
    
    return "no"


def is_reviewed(state: HLDState) -> str:
    """
    Check if the review is satisfactory or needs enhancement.
    Routes to 'reviewed' (complete) or 'enhance' (regenerate).
    """
    max_iteration = state.get("max_iteration", 3)
    iteration = state.get("iteration", 1)
    review_feedback = state.get("review_feedback", "")
    
    if "satisfied" in review_feedback.lower():
        logger.info("✅ Review: SATISFIED — HLD approved")
        return "reviewed"
    elif iteration > max_iteration:
        logger.warning(f"⚠️ Max iterations ({max_iteration}) reached, completing with current HLD")
        return "reviewed"
    else:
        logger.info(f"🔄 Review: ENHANCE — revision needed (iteration {iteration}/{max_iteration})")
        return "enhance"


# =====================================================
# GRAPH BUILDER
# =====================================================

class HLDGraphBuilder:
    """
    Builds the LangGraph StateGraph for the HLD Design workflow.
    
    Mirrors the notebook's graph structure:
        START → Seek Clarification → is_clarified? 
            → yes → Clarified → Generate HLD → Review and Feedback
                → is_reviewed? → reviewed → END
                              → enhance  → Generate HLD (loop)
            → no  → END
    """
    
    def __init__(self, llm):
        """
        Initialize the HLD graph builder.
        
        Args:
            llm: LangChain-compatible LLM instance (ChatGroq, ChatOpenAI, etc.)
        """
        self.llm = llm
        self.nodes = HLDNodes(llm)
        self.memory = MemorySaver()
    
    def build(self) -> StateGraph:
        """Build and compile the HLD workflow graph."""
        
        workflow = StateGraph(HLDState)
        
        # Add nodes (matching notebook naming)
        workflow.add_node("Seek Clarification", self.nodes.seek_clarification)
        workflow.add_node("Clarified", self.nodes.conclude_clarification)
        workflow.add_node("Generate HLD", self.nodes.generate_hld)
        workflow.add_node("Review and Feedback", self.nodes.review_hld)
        
        # Edges
        workflow.add_edge(START, "Seek Clarification")
        
        # Conditional: is clarification complete?
        workflow.add_conditional_edges(
            "Seek Clarification",
            is_clarified,
            {"yes": "Clarified", "no": END}
        )
        
        # After clarification, generate HLD
        workflow.add_edge("Clarified", "Generate HLD")
        
        # After HLD generation, review
        workflow.add_edge("Generate HLD", "Review and Feedback")
        
        # Conditional: is review satisfactory?
        workflow.add_conditional_edges(
            "Review and Feedback",
            is_reviewed,
            {"reviewed": END, "enhance": "Generate HLD"}
        )
        
        # Compile with memory checkpointer
        graph = workflow.compile(checkpointer=self.memory)
        
        logger.info("HLD workflow graph compiled successfully")
        return graph
    
    def build_automated(self) -> StateGraph:
        """
        Build a fully automated HLD graph that skips the clarification loop.
        Goes directly: Extract Requirements → Generate HLD → Review → loop/END
        
        This is used when calling from the API with full SRS already available.
        No tool-binding or user interaction needed.
        """
        workflow = StateGraph(HLDState)
        
        # Add nodes — use auto extraction instead of clarification
        workflow.add_node("Extract Requirements", self.nodes.extract_requirements_auto)
        workflow.add_node("Generate HLD", self.nodes.generate_hld)
        workflow.add_node("Review and Feedback", self.nodes.review_hld)
        
        # Linear flow: extract → generate → review
        workflow.add_edge(START, "Extract Requirements")
        workflow.add_edge("Extract Requirements", "Generate HLD")
        workflow.add_edge("Generate HLD", "Review and Feedback")
        
        # Conditional: is review satisfactory?
        workflow.add_conditional_edges(
            "Review and Feedback",
            is_reviewed,
            {"reviewed": END, "enhance": "Generate HLD"}
        )
        
        # Compile with memory checkpointer
        graph = workflow.compile(checkpointer=self.memory)
        
        logger.info("HLD automated workflow graph compiled (no clarification loop)")
        return graph
    
    def build_with_interrupt(self) -> StateGraph:
        """
        Build the HLD graph with human-in-the-loop interrupt.
        Pauses after Seek Clarification for user input.
        """
        workflow = StateGraph(HLDState)
        
        workflow.add_node("Seek Clarification", self.nodes.seek_clarification)
        workflow.add_node("Clarified", self.nodes.conclude_clarification)
        workflow.add_node("Generate HLD", self.nodes.generate_hld)
        workflow.add_node("Review and Feedback", self.nodes.review_hld)
        
        workflow.add_edge(START, "Seek Clarification")
        
        workflow.add_conditional_edges(
            "Seek Clarification",
            is_clarified,
            {"yes": "Clarified", "no": END}
        )
        
        workflow.add_edge("Clarified", "Generate HLD")
        workflow.add_edge("Generate HLD", "Review and Feedback")
        
        workflow.add_conditional_edges(
            "Review and Feedback",
            is_reviewed,
            {"reviewed": END, "enhance": "Generate HLD"}
        )
        
        graph = workflow.compile(
            checkpointer=self.memory,
            interrupt_after=["Seek Clarification"]  # Pause for user clarification
        )
        
        logger.info("HLD workflow graph compiled with human-in-the-loop interrupt")
        return graph


# =====================================================
# HLD GRAPH EXECUTOR
# =====================================================

class HLDGraphExecutor:
    """
    Executor for the HLD workflow graph.
    Manages sessions, streaming, and state persistence.
    """
    
    def __init__(self, llm, graph=None):
        """
        Initialize the HLD executor.
        
        Args:
            llm: LangChain-compatible LLM instance.
            graph: Pre-compiled graph. If None, builds a new one.
        """
        self.llm = llm
        if graph is None:
            builder = HLDGraphBuilder(llm=llm)
            self.graph = builder.build_with_interrupt()
        else:
            self.graph = graph
        
        self._sessions: Dict[str, dict] = {}
    
    def _get_thread(self, session_id: str) -> dict:
        return {"configurable": {"thread_id": session_id}}
    
    def start_design_workflow(
        self,
        session_id: str,
        srs: str,
        hld_format: str = None,
        max_iterations: int = 2,
        user_message: str = "Please analyze the SRS and gather requirements for HLD"
    ) -> dict:
        """
        Start a new HLD design workflow session.
        
        Args:
            session_id: Unique session identifier
            srs: Software Requirement Specification content
            hld_format: Optional HLD format template
            max_iterations: Maximum review-revise iterations
            user_message: Initial user message
            
        Returns:
            Dict with session_id, state, and phase info
        """
        logger.info(f"Starting HLD workflow: session={session_id}")
        
        thread = self._get_thread(session_id)
        
        initial_state = {
            "messages": [HumanMessage(content=user_message)],
            "srs": srs,
            "hld_format": hld_format or DEFAULT_HLD_FORMAT,
            "iteration": 1,
            "max_iteration": max_iterations,
            "gathered_requirements": None,
            "current_hld": None,
            "review_feedback": None,
            "phase": "seek_clarification",
            "is_clarified": False,
            "is_complete": False,
            "artifacts": {"output_dir": f"output/hld_{session_id}"},
        }
        
        # Stream the graph
        state = None
        outputs = []
        for output in self.graph.stream(
            initial_state,
            config=thread,
            stream_mode="updates"
        ):
            state = output
            outputs.append(output)
            for key, value in output.items():
                logger.info(f"Result from node: {key}")
        
        # Get current state
        current_state = self.graph.get_state(thread)
        
        # Store session
        self._sessions[session_id] = {
            "thread": thread,
            "state": current_state.values if current_state else initial_state,
            "outputs": outputs,
        }
        
        return self._format_response(session_id, current_state, outputs)
    
    def continue_workflow(
        self,
        session_id: str,
        user_message: str
    ) -> dict:
        """
        Continue an existing HLD workflow with user input.
        
        Args:
            session_id: Existing session identifier
            user_message: User's response/clarification
            
        Returns:
            Dict with updated state and phase info
        """
        logger.info(f"Continuing HLD workflow: session={session_id}")
        
        thread = self._get_thread(session_id)
        
        # Update state with user message
        self.graph.update_state(
            thread,
            {"messages": [HumanMessage(content=user_message)]},
            as_node="Seek Clarification"
        )
        
        # Resume streaming
        state = None
        outputs = []
        for output in self.graph.stream(
            None,
            config=thread,
            stream_mode="updates"
        ):
            state = output
            outputs.append(output)
            for key, value in output.items():
                logger.info(f"Result from node: {key}")
        
        current_state = self.graph.get_state(thread)
        
        # Update session
        self._sessions[session_id] = {
            "thread": thread,
            "state": current_state.values if current_state else {},
            "outputs": outputs,
        }
        
        return self._format_response(session_id, current_state, outputs)
    
    def get_session_state(self, session_id: str) -> dict:
        """Get the current state of an HLD workflow session."""
        if session_id in self._sessions:
            return self._sessions[session_id]
        return None
    
    def _format_response(self, session_id: str, graph_state, outputs: list) -> dict:
        """Format the graph execution result for API response."""
        state_values = graph_state.values if graph_state else {}
        
        # Extract the last AI message
        last_ai_message = None
        messages = state_values.get("messages", [])
        for msg in reversed(messages):
            if isinstance(msg, AIMessage):
                last_ai_message = msg.content
                break
        
        # Determine current phase
        phase = state_values.get("phase", "unknown")
        is_clarified = state_values.get("is_clarified", False)
        current_hld = state_values.get("current_hld")
        iteration = state_values.get("iteration", 1)
        
        # Check if we need user input (interrupted)
        next_tasks = graph_state.next if graph_state else ()
        needs_input = len(next_tasks) > 0
        
        # Determine status
        if current_hld and "satisfied" in (state_values.get("review_feedback", "") or "").lower():
            status = "completed"
        elif current_hld and iteration > state_values.get("max_iteration", 3):
            status = "completed_max_iterations"
        elif needs_input:
            status = "awaiting_user_input"
        elif is_clarified and not current_hld:
            status = "generating_hld"
        else:
            status = "in_progress"
        
        return {
            "session_id": session_id,
            "status": status,
            "phase": phase,
            "iteration": iteration,
            "is_clarified": is_clarified,
            "needs_input": needs_input,
            "next_nodes": list(next_tasks) if next_tasks else [],
            "last_message": last_ai_message,
            "gathered_requirements": state_values.get("gathered_requirements"),
            "current_hld": current_hld,
            "review_feedback": state_values.get("review_feedback"),
            "artifacts": state_values.get("artifacts", {}),
            "outputs": [
                {node: _extract_message_content(data)}
                for output in outputs
                for node, data in output.items()
            ]
        }


def _extract_message_content(data: dict) -> dict:
    """Extract readable content from node output data."""
    result = {}
    if "messages" in data:
        for msg in data["messages"]:
            if isinstance(msg, AIMessage):
                result["ai_message"] = msg.content[:500] + "..." if len(msg.content) > 500 else msg.content
                if msg.tool_calls:
                    result["tool_calls"] = [
                        {"name": tc.get("name", "unknown"), "args": tc.get("args", {})}
                        for tc in msg.tool_calls
                    ]
            elif isinstance(msg, ToolMessage):
                result["tool_response"] = msg.content
    
    for key in ["current_hld", "gathered_requirements", "review_feedback", "phase", "is_clarified"]:
        if key in data:
            value = data[key]
            if isinstance(value, str) and len(value) > 300:
                result[key] = value[:300] + "..."
            else:
                result[key] = value
    
    return result
