# DevPilot Copilot Instructions

## Project Overview
DevPilot is an AI-powered SDLC automation platform using **LangGraph** for workflow orchestration and a **multi-agent architecture** for specialized task execution. It transforms requirements into deployed solutions: requirements → user stories → design → code → test → deployment.

## Architecture

### Two Execution Paths
1. **LangGraph Workflow** (`src/dev_pilot/graph/graph_builder.py`) - StateGraph with conditional routing and human-in-the-loop checkpoints at review stages
2. **Multi-Agent System** (`src/dev_pilot/graph/agentic_executor.py`) - Specialized agents (BA, Architect, Developer, QA, DevOps, Security) coordinated via `AgentRegistry` singleton

### Core Patterns
- **State**: All data flows via `SDLCState` TypedDict (`src/dev_pilot/state/sdlc_state.py`) - always set `next_node` field for API routing
- **Agents**: Extend `BaseAgent` (`src/dev_pilot/agents/base_agent.py`), define `AgentCapability`, register with `AgentRegistry`
- **LLMs**: Swap providers via `src/dev_pilot/LLMS/` (Groq, Gemini, OpenAI) - use `.with_structured_output(PydanticModel)` for typed responses
- **Nodes**: Each phase in `src/dev_pilot/nodes/` follows `generate_X` → `review_X` → conditional → (`revise_X` loop or next phase)

### Adding Features

**New Agent:**
```python
# src/dev_pilot/agents/specialized/my_agent.py
class MyAgent(BaseAgent):
    def __init__(self, config: AgentConfig, llm, ...):
        super().__init__(config, llm, ...)
    async def execute_task(self, task: AgentTask) -> AgentMessage:
        # Implementation
```

**New SDLC Node:**
1. Create class in `src/dev_pilot/nodes/` with methods taking/returning `SDLCState`
2. Add nodes and edges in `GraphBuilder.build_sdlc_graph()`
3. Router functions return `"approved"` or `"feedback"` for conditional branching

## Development Commands

```powershell
# Backend (FastAPI on :8000)
python app_api.py

# Streamlit UI
streamlit run app_streamlit.py

# React UI (Next.js on :3000)
cd devpilot-ui && npm install && npm run dev

# Tests with coverage
pytest tests/ -v --cov=src

# Redis for state persistence (optional)
docker run -d -p 6379:6379 redis:7-alpine
```

## API Endpoints
Main app: `src/dev_pilot/api/fastapi_app.py`  
Routes: `jira_workflow_routes.py`, `mcp_routes.py`, `deployment_routes.py`, `poml_routes.py`

Key flows:
- `POST /api/v1/sdlc/start` → returns `task_id`
- `POST /api/v1/sdlc/user_stories` → generates stories
- `POST /api/v1/sdlc/progress_flow` → advances workflow with `status: approved|feedback`

## Integrations
- **Jira Orchestrator** (`src/dev_pilot/orchestration/jira_sdlc_orchestrator.py`): Epic→Stories→Tasks→Subtasks hierarchy, phases map to `SDLCPhase` enum
- **MCP Jira** (`src/dev_pilot/integrations/mcp_jira_integration.py`): Accelerated Jira operations
- **Slack/GitHub/Webhooks**: Base pattern in `src/dev_pilot/integrations/base.py` with `IntegrationConfig`

## Environment Variables (.env)
```env
GEMINI_API_KEY=xxx  # or GROQ_API_KEY, OPENAI_API_KEY
REDIS_URL=redis://localhost:6379  # optional, uses in-memory otherwise
JIRA_DOMAIN=xxx.atlassian.net
JIRA_EMAIL=xxx
JIRA_API_TOKEN=xxx
JIRA_PROJECT_KEY=xxx
```

## Testing Patterns
- Use `pytest-asyncio` for async tests
- Key fixtures in test files, not conftest
- `test_agentic_executor.py` - agent system, `test_integrations.py` - external services
- Artifacts generated in `artifacts/` directory during SDLC runs
