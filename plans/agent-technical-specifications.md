# DevPilot Agent System Technical Specifications

**Version:** 1.0  
**Status:** Draft  
**Created:** 2025-12-30

---

## 1. Agent Specifications

This section details the persona, responsibilities, inputs, outputs, and tools for each specialized agent in the DevPilot ecosystem.

### 1.1 Supervisor Agent (The Orchestrator)
*   **Role:** Project Manager & System Orchestrator.
*   **Goal:** Decompose high-level user requests into actionable plans and delegate tasks to specialized agents.
*   **Inputs:** User prompts, Project Context, Agent Status updates.
*   **Outputs:** Execution Plans, Delegation Commands, Final Project Reports.
*   **Tools:**
    *   `create_project_plan(requirements)`: Generates a high-level roadmap.
    *   `delegate_task(agent_type, task_payload)`: Sends a task to a specific agent.
    *   `query_agent_status(agent_id)`: Checks if an agent is busy or available.
    *   `update_context(key, value)`: Updates the global project state.

### 1.2 Business Analyst (BA) Agent
*   **Role:** Requirements Engineer.
*   **Goal:** Elicit, analyze, and document software requirements.
*   **Inputs:** Vague user requests, interview transcripts, raw documents.
*   **Outputs:** Software Requirements Specification (SRS), User Stories (JSON), Acceptance Criteria.
*   **Tools:**
    *   `generate_user_stories(requirements)`: Converts text to structured user stories.
    *   `prioritize_backlog(stories)`: Ranks stories using MoSCoW method.
    *   `validate_requirements(srs)`: Checks for completeness and ambiguity.

### 1.3 Architect Agent
*   **Role:** System Designer.
*   **Goal:** Translate requirements into technical specifications and architecture.
*   **Inputs:** SRS, User Stories, Non-functional requirements.
*   **Outputs:** High-Level Design (HLD), API Specifications (OpenAPI), Database Schema (SQL/ERD), Tech Stack Selection.
*   **Tools:**
    *   `generate_hld(srs)`: Creates system architecture diagrams (Mermaid) and descriptions.
    *   `design_api(user_stories)`: Defines API endpoints and data models.
    *   `design_database(entities)`: Generates SQL DDL or ORM models.

### 1.4 Developer Agent
*   **Role:** Senior Software Engineer.
*   **Goal:** Implement features, fix bugs, and refactor code.
*   **Inputs:** HLD, User Stories, API Specs, Existing Codebase.
*   **Outputs:** Source Code files, Unit Tests, Refactoring Reports.
*   **Tools:**
    *   `write_code(spec, language)`: Generates code based on specifications.
    *   `run_unit_tests(code, tests)`: Executes tests and reports results.
    *   `refactor_code(code, strategy)`: Improves code quality without changing behavior.
    *   `read_file(path)`: Reads content from the file system.
    *   `write_file(path, content)`: Writes code to the file system.

### 1.5 QA Agent
*   **Role:** Quality Assurance Engineer.
*   **Goal:** Ensure software quality through comprehensive testing.
*   **Inputs:** SRS, HLD, Source Code.
*   **Outputs:** Test Plans, Test Cases (Manual/Automated), Bug Reports, Coverage Analysis.
*   **Tools:**
    *   `generate_test_cases(requirements)`: Creates positive and negative test scenarios.
    *   `generate_automation_scripts(test_cases)`: Writes Selenium/Playwright/Pytest scripts.
    *   `analyze_coverage(code, tests)`: Estimates test coverage.

### 1.6 Security Agent
*   **Role:** Security Analyst.
*   **Goal:** Identify and mitigate security vulnerabilities.
*   **Inputs:** Source Code, Architecture Diagrams, API Specs.
*   **Outputs:** Vulnerability Report (SAST/DAST), Security Recommendations, Threat Model.
*   **Tools:**
    *   `scan_code(code)`: Simulates a SAST tool to find common vulnerabilities (OWASP Top 10).
    *   `audit_dependencies(requirements_file)`: Checks for known CVEs in dependencies.
    *   `threat_modeling(architecture)`: Identifies potential attack vectors.

### 1.7 DevOps Agent
*   **Role:** Infrastructure & Operations Engineer.
*   **Goal:** Automate deployment, infrastructure provisioning, and CI/CD.
*   **Inputs:** HLD, Tech Stack, Source Code.
*   **Outputs:** IaC Scripts (Terraform/Ansible), Dockerfiles, CI/CD Pipelines (GitHub Actions/Jenkins).
*   **Tools:**
    *   `generate_iac(architecture)`: Creates Terraform/CloudFormation scripts.
    *   `create_dockerfile(tech_stack)`: Generates container configurations.
    *   `generate_pipeline(workflow)`: Creates CI/CD configuration files.

### 1.8 Code Analyst Agent (Legacy Modernization)
*   **Role:** Legacy Code Expert.
*   **Goal:** Understand, document, and explain existing codebases.
*   **Inputs:** Repository Path.
*   **Outputs:** Knowledge Graph (Neo4j), Code Summaries, Dependency Maps.
*   **Tools:**
    *   `parse_repository(path)`: AST parsing of the codebase.
    *   `build_knowledge_graph(ast_data)`: Ingests data into Neo4j.
    *   `query_knowledge_graph(cypher)`: Executes queries against the code graph.
    *   `summarize_module(file_path)`: Generates natural language summaries of code.

---

## 2. Agent Communication Protocol

Agents communicate via a structured messaging system designed for asynchronous, decoupled interaction.

### 2.1 Message Schema
All messages must adhere to the following JSON schema:

```json
{
  "id": "UUID",
  "timestamp": "ISO8601",
  "sender_id": "String (Agent ID)",
  "recipient_id": "String (Agent ID | 'BROADCAST')",
  "conversation_id": "UUID (Thread ID)",
  "type": "Enum (REQUEST | RESPONSE | EVENT | ERROR)",
  "intent": "String (e.g., 'REVIEW_REQUEST', 'TASK_DELEGATION')",
  "payload": {
    "task_id": "String",
    "content": "String (Natural Language or Structured Data)",
    "artifacts": ["List of file paths or URIs"],
    "parameters": "Dictionary"
  },
  "metadata": {
    "priority": "Integer (1-5)",
    "retry_count": "Integer",
    "requires_ack": "Boolean"
  }
}
```

### 2.2 Communication Patterns
1.  **Direct Request-Response:**
    *   Supervisor sends `REQUEST` -> Developer processes -> Developer sends `RESPONSE`.
2.  **Broadcast (Pub-Sub):**
    *   Supervisor sends `EVENT` ("Project Started") -> All Agents receive update.
3.  **Handoff/Chain:**
    *   BA finishes SRS -> Sends `HANDOFF` to Architect -> Architect starts HLD.

---

## 3. Workflow Orchestration Engine

The orchestration engine manages the lifecycle of tasks and the state of the collaboration.

### 3.1 LangGraph Integration
*   **State Object:** A global `SDLCState` object tracks the progress of the project.
    ```python
    class SDLCState(TypedDict):
        project_id: str
        requirements: List[str]
        user_stories: List[UserStory]
        architecture: ArchitectureDoc
        codebase_ref: str
        test_results: TestReport
        current_stage: str
        messages: List[BaseMessage]
    ```
*   **Nodes:** Each agent is wrapped as a Node in the graph.
*   **Edges:** Conditional logic determines the next step (e.g., `if code_review == 'approved' then deploy else refactor`).

### 3.2 Routing Logic
*   The **Supervisor Node** acts as the entry point and main router.
*   It uses an LLM call to decide which worker node (Agent) to call next based on the `SDLCState` and the user's last message.

---

## 4. Technology Stack & Infrastructure

### 4.1 Core Stack
*   **Language:** Python 3.10+
*   **LLM Orchestration:** LangChain, LangGraph
*   **LLM Providers:** OpenAI (GPT-4o), Anthropic (Claude 3.5 Sonnet), Google (Gemini 1.5 Pro) via LiteLLM abstraction layer.

### 4.2 Data Persistence
*   **Relational DB (PostgreSQL):** User management, Project metadata, Task tracking.
*   **Graph DB (Neo4j):** Code knowledge graph for the Code Analyst Agent.
*   **Vector DB (ChromaDB/Pinecone):** Semantic search for long-term memory and RAG.
*   **Cache (Redis):** Session state, Message queue, Pub/Sub.

### 4.3 Infrastructure
*   **Containerization:** Docker, Docker Compose.
*   **API Gateway:** FastAPI.
*   **Frontend:** Streamlit (for MVP), Next.js/React (for Production).
*   **Version Control:** Git integration.

---

## 5. Development Roadmap

### Phase 1: Foundation (Weeks 1-4)
*   **Week 1:** Setup repo, CI/CD, Docker environment. Implement `BaseAgent` class with iteration loops.
*   **Week 2:** Build `AgentRegistry` and `MessageBus` (Redis-backed).
*   **Week 3:** Implement `SupervisorAgent` with basic routing logic using LangGraph.
*   **Week 4:** Develop `ContextManager` and basic Memory systems.

### Phase 2: Core Agents (Weeks 5-8)
*   **Week 5:** Implement `BAAgent` (SRS/User Stories).
*   **Week 6:** Implement `ArchitectAgent` (HLD/API Specs).
*   **Week 7:** Implement `DeveloperAgent` (Code Gen).
*   **Week 8:** Integrate `Reviewer` loops (Self-correction & Peer review).

### Phase 3: Advanced Capabilities (Weeks 9-12)
*   **Week 9:** Setup Neo4j. Implement `CodeAnalystAgent` with AST parsing.
*   **Week 10:** Implement `QAAgent` with regression test generation.
*   **Week 11:** Implement `DevOpsAgent` for IaC generation.
*   **Week 12:** End-to-end integration testing of the full SDLC flow.

### Phase 4: Polish & Scale (Weeks 13-16)
*   **Week 13:** Multi-user support, RBAC, Authentication.
*   **Week 14:** Real-time UI updates (WebSockets).
*   **Week 15:** Performance optimization, caching strategies.
*   **Week 16:** Documentation, Tutorials, Final Release.
