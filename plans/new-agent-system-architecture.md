# New Agentic SDLC System Architecture

**Version:** 1.0  
**Status:** Draft  
**Created:** 2025-12-30

---

## 1. Executive Summary

This document defines the architecture for a next-generation, AI-driven Software Development Life Cycle (SDLC) system. Unlike traditional linear automation tools, this system is built as a **Multi-Agent System (MAS)** where autonomous agents collaborate, negotiate, and iteratively refine their work to deliver high-quality software.

The architecture draws inspiration from advanced patterns such as **Agent-to-Agent (A2A) protocols**, **Iterative Refinement Loops**, and **Knowledge Graph-based Code Understanding**.

---

## 2. High-Level Architecture

The system is organized into five distinct layers:

```mermaid
graph TD
    User[User / External Systems] <--> InterfaceLayer
    
    subgraph "DevPilot Agentic Platform"
        InterfaceLayer[Interface Layer (API / UI / Webhooks)]
        
        subgraph "Orchestration Layer"
            Supervisor[Supervisor Agent]
            Registry[Agent Registry & Discovery]
            Router[Message Router]
        end
        
        subgraph "Agent Fabric (Collaboration Layer)"
            BA[Business Analyst]
            Arch[Architect]
            Dev[Developer]
            QA[QA & Test]
            Sec[Security]
            Ops[DevOps]
            Review[Reviewer]
        end
        
        subgraph "Shared Services"
            Memory[Context & Memory Manager]
            Knowledge[Knowledge Graph (Neo4j)]
            Tools[Tool Execution Sandbox]
        end
        
        subgraph "Infrastructure Layer"
            LLM[LLM Gateway (Multi-Model)]
            DB[(PostgreSQL / Redis)]
            Vector[(Vector Store)]
            FS[File System / Git]
        end
    end
    
    InterfaceLayer <--> Supervisor
    Supervisor <--> Router
    Router <--> Agent Fabric
    Agent Fabric <--> Shared Services
    Shared Services <--> Infrastructure Layer
```

---

## 3. Core Components

### 3.1 Orchestration Layer
The "Brain" of the system, responsible for high-level planning and delegation.

-   **Supervisor Agent**:
    -   **Role**: Project Manager & Lead Orchestrator.
    -   **Responsibilities**: Decomposes user requests into high-level plans, delegates tasks to specialized agents, monitors progress, and handles escalations.
    -   **Logic**: Uses a dynamic state graph (LangGraph) to adapt the workflow based on agent feedback.

-   **Agent Registry & Discovery**:
    -   **Role**: Dynamic directory of available agents and their capabilities.
    -   **Function**: Allows agents to find peers for collaboration (e.g., "Find an agent capable of reviewing Python code").
    -   **Data**: Stores "Agent Cards" describing capabilities, input/output schemas, and endpoints.

### 3.2 Agent Fabric (The Workforce)
A collection of specialized agents, each with a specific persona, toolset, and responsibility.

#### **Base Agent Architecture**
Every agent inherits from a robust `BaseAgent` class that provides:
1.  **Iterative Execution Loop**: `Think -> Act -> Critique -> Refine`.
2.  **Communication Interface**: Standardized protocol for sending/receiving messages.
3.  **Memory Access**: Short-term (conversation) and Long-term (vector/knowledge graph) memory.
4.  **Tool Use**: Safe execution of external tools (CLI, API, File I/O).

#### **Specialized Agents**

| Agent Type | Role | Key Capabilities |
| :--- | :--- | :--- |
| **Business Analyst (BA)** | Requirements Engineer | Elicit requirements, generate User Stories, prioritize backlog. |
| **Architect** | System Designer | Create HLD, define tech stack, design API specs & DB schemas. |
| **Developer** | Implementation Specialist | Write code, refactor legacy code, fix bugs. |
| **QA Engineer** | Quality Assurance | Generate test plans, write regression tests, analyze coverage. |
| **Security Engineer** | Security Analyst | SAST/DAST analysis, vulnerability scanning, code auditing. |
| **DevOps Engineer** | Infrastructure Specialist | Generate IaC (Terraform/Ansible), CI/CD pipelines, deployment plans. |
| **Code Analyst** | Legacy Code Expert | Parse AST, build Knowledge Graphs, answer "Chat with Code" queries. |

### 3.3 Shared Services

-   **Context Manager**: Manages the global state of the project (SRS, HLD, Codebase path).
-   **Knowledge Graph Service (Neo4j)**: Stores the structural understanding of the codebase (Classes, Functions, Dependencies) to enable deep reasoning.
-   **Tool Sandbox**: A secure environment for agents to execute code and shell commands without risking the host system.

---

## 4. Communication Protocol

Agents communicate using a structured **Agent-to-Agent (A2A)** protocol.

**Message Structure:**
```json
{
  "id": "msg_uuid",
  "sender": "agent_id",
  "recipient": "agent_id | broadcast",
  "intent": "REQUEST | RESPONSE | REVIEW_REQUEST | FEEDBACK | HANDOFF",
  "payload": {
    "task_id": "task_123",
    "content": "...",
    "artifacts": ["path/to/file.py"]
  },
  "metadata": {
    "priority": "high",
    "iteration": 1,
    "context_id": "proj_abc"
  }
}
```

**Key Interactions:**
1.  **Delegation**: Supervisor sends `REQUEST` to BA Agent.
2.  **Peer Review**: Developer sends `REVIEW_REQUEST` to Security Agent.
3.  **Feedback**: Security Agent sends `FEEDBACK` with list of vulnerabilities.
4.  **Refinement**: Developer iterates and sends updated `REVIEW_REQUEST`.

---

## 5. Workflow Patterns

### 5.1 Iterative Refinement Loop
Instead of a single-shot execution, agents operate in a loop:
1.  **Draft**: Agent generates initial artifact (e.g., Code).
2.  **Review**: Agent requests review (Self-Correction or Peer Review).
3.  **Critique**: Reviewer provides structured feedback.
4.  **Refine**: Agent improves artifact based on feedback.
5.  **Finalize**: Loop exits when quality threshold is met.

### 5.2 Dynamic Handoffs
Workflows are not hardcoded linear paths.
*Example*: If the **Developer** realizes the **Design** is flawed, they can send a `REQUEST` back to the **Architect** to update the HLD, rather than just failing.

---

## 6. Technology Stack

-   **Language**: Python 3.10+
-   **Orchestration**: LangGraph (for stateful, cyclic graphs)
-   **LLM Framework**: LangChain
-   **LLM Providers**: OpenAI (GPT-4o), Anthropic (Claude 3.5), Google (Gemini 1.5) via LiteLLM
-   **Database**:
    -   **Relational**: PostgreSQL (User data, Project metadata)
    -   **Graph**: Neo4j (Code Knowledge Graph)
    -   **Vector**: ChromaDB / Pinecone (Semantic Search)
    -   **Cache**: Redis (State persistence, Pub/Sub)
-   **API**: FastAPI
-   **UI**: Streamlit (Prototype) / Next.js (Production)

---

## 7. Implementation Roadmap

### Phase 1: Foundation (Weeks 1-4)
-   [ ] Setup Project Structure & CI/CD.
-   [ ] Implement `BaseAgent` with Iteration Loop.
-   [ ] Build `AgentRegistry` and `MessageBus`.
-   [ ] Implement `SupervisorAgent` with basic delegation.

### Phase 2: Core Agents (Weeks 5-8)
-   [ ] Implement `BAAgent` (SRS generation).
-   [ ] Implement `ArchitectAgent` (HLD generation).
-   [ ] Implement `DeveloperAgent` (Code generation).
-   [ ] Integrate `Reviewer` loops.

### Phase 3: Advanced Capabilities (Weeks 9-12)
-   [ ] Integrate Neo4j for `CodeAnalysisAgent`.
-   [ ] Implement `QAAgent` with regression testing.
-   [ ] Implement `DevOpsAgent` for IaC.

### Phase 4: Polish & Scale (Weeks 13-16)
-   [ ] Multi-user support & RBAC.
-   [ ] Real-time UI with WebSocket updates.
-   [ ] Comprehensive E2E testing.
