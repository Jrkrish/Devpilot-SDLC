from fastapi import FastAPI, HTTPException, Depends, Request, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
import os
import asyncio
import json
from typing import Optional, List, Dict, Any
from dotenv import load_dotenv
load_dotenv()
from functools import lru_cache
from pydantic import BaseModel
from src.dev_pilot.LLMS.groqllm import GroqLLM
from src.dev_pilot.LLMS.geminillm import GeminiLLM
from src.dev_pilot.graph.graph_builder import GraphBuilder
from src.dev_pilot.graph.graph_executor import GraphExecutor
from src.dev_pilot.graph.agentic_executor import AgenticGraphExecutor
from src.dev_pilot.dto.sdlc_request import SDLCRequest
from src.dev_pilot.dto.sdlc_response import SDLCResponse
from src.dev_pilot.integrations.jira_client import jira_client, JiraClient
from src.dev_pilot.integrations.mcp_jira_integration import MCPJiraIntegration, mcp_jira_client
from src.dev_pilot.integrations.base import IntegrationConfig
from src.dev_pilot.integrations.jira_integration import JiraIntegration
from src.dev_pilot.api.jira_workflow_routes import router as jira_workflow_router
from src.dev_pilot.api.mcp_routes import router as mcp_router
from src.dev_pilot.api.deployment_routes import router as deployment_router
from src.dev_pilot.api.deployment_service import router as deployment_service_router
from src.dev_pilot.api.mcp_deployment_routes import router as mcp_deployment_router
from src.dev_pilot.api.poml_routes import router as poml_router
from src.dev_pilot.orchestration.jira_sdlc_orchestrator import jira_orchestrator
import uvicorn
from contextlib import asynccontextmanager
from src.dev_pilot.utils.logging_config import setup_logging
from loguru import logger

## Setup logging level
setup_logging(log_level="DEBUG")

gemini_models = [
    "gemini-3-pro-preview",
    "gemini-3-flash-preview",
    "gemini-2.5-flash-image",
    "gemini-3-pro-image-preview"
]

# Design/image-capable models (for design documents, diagrams, etc.)
gemini_design_models = [
    "gemini-3-pro-image-preview",
    "gemini-2.5-flash-image"
]

# Updated Groq models - only currently active models (Feb 2026)
groq_models = [
    "llama-3.3-70b-versatile",
    "meta-llama/llama-4-scout-17b-16e-instruct",
    "qwen/qwen3-32b",
]


# ============ New Request/Response Models for Agent API ============

class CreateProjectRequest(BaseModel):
    """Request to create a new project."""
    project_name: str
    requirements: Optional[List[str]] = None
    use_agents: bool = True


class ProjectResponse(BaseModel):
    """Response for project operations."""
    status: str
    project_id: Optional[str] = None
    task_id: Optional[str] = None
    message: str
    data: Optional[Dict[str, Any]] = None


class ApproveStageRequest(BaseModel):
    """Request to approve a stage."""
    feedback: Optional[str] = None


class RejectStageRequest(BaseModel):
    """Request to reject a stage with feedback."""
    feedback: str


class AgentStatusResponse(BaseModel):
    """Response for agent status."""
    agents: Dict[str, Any]
    system_status: Dict[str, Any]


# ============ WebSocket Connection Manager ============

class ConnectionManager:
    """Manages WebSocket connections for real-time updates."""
    
    def __init__(self):
        self.active_connections: List[WebSocket] = []
        self.task_subscriptions: Dict[str, List[WebSocket]] = {}
    
    async def connect(self, websocket: WebSocket, task_id: Optional[str] = None):
        await websocket.accept()
        self.active_connections.append(websocket)
        if task_id:
            if task_id not in self.task_subscriptions:
                self.task_subscriptions[task_id] = []
            self.task_subscriptions[task_id].append(websocket)
    
    def disconnect(self, websocket: WebSocket, task_id: Optional[str] = None):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
        if task_id and task_id in self.task_subscriptions:
            if websocket in self.task_subscriptions[task_id]:
                self.task_subscriptions[task_id].remove(websocket)
    
    async def broadcast(self, message: dict):
        for connection in self.active_connections:
            try:
                await connection.send_json(message)
            except Exception:
                pass
    
    async def send_to_task(self, task_id: str, message: dict):
        if task_id in self.task_subscriptions:
            for connection in self.task_subscriptions[task_id]:
                try:
                    await connection.send_json(message)
                except Exception:
                    pass


ws_manager = ConnectionManager()

def load_app():
     uvicorn.run(app, host="0.0.0.0", port=8000)

class Settings:
    def __init__(self):
        self.GEMINI_API_KEY = os.getenv("GEMINI_API_KEY")
        self.GROQ_API_KEY = os.getenv("GROQ_API_KEY")
        # Jira Integration
        self.JIRA_DOMAIN = os.getenv("JIRA_DOMAIN")
        self.JIRA_EMAIL = os.getenv("JIRA_EMAIL")
        self.JIRA_API_TOKEN = os.getenv("JIRA_API_TOKEN")
        self.JIRA_PROJECT_KEY = os.getenv("JIRA_PROJECT_KEY")
        
        # Jira integration (optional)
        self.jira_enabled = False
        self.jira_integration = None
        
        jira_domain = os.getenv("JIRA_DOMAIN")
        jira_email = os.getenv("JIRA_EMAIL")
        jira_token = os.getenv("JIRA_API_TOKEN")
        jira_project = os.getenv("JIRA_PROJECT_KEY", "DEV")
        
        if all([jira_domain, jira_email, jira_token]):
            try:
                jira_config = IntegrationConfig(
                    name="jira",
                    integration_type="jira",
                    base_url=f"https://{jira_domain}",
                    api_token=jira_token,
                    settings={
                        "email": jira_email,
                        "project_key": jira_project
                    }
                )
                self.jira_integration = JiraIntegration(jira_config)
                self.jira_enabled = True
                logger.info(f"✅ Jira integration enabled for project: {jira_project}")
            except Exception as e:
                logger.warning(f"Jira integration disabled: {e}")
        else:
            logger.info("ℹ️ Jira integration disabled (missing JIRA_DOMAIN, JIRA_EMAIL, or JIRA_API_TOKEN)")        

@lru_cache()
def get_settings():
    return Settings()

def validate_api_keys(settings: Settings = Depends(get_settings)):
    required_keys = {
        'GROQ_API_KEY': settings.GROQ_API_KEY,
    }
    
    missing_keys = [key for key, value in required_keys.items() if not value]
    if missing_keys:
        raise HTTPException(
            status_code=500,
            detail=f"Missing required API keys: {', '.join(missing_keys)}"
        )
    return settings


# Initialize the LLM and GraphBuilder instances once and store them in the app state
@asynccontextmanager
async def lifespan(app: FastAPI):
    settings = get_settings()
    
    # ── Build LLM with multi-model fallback chain ──
    # Use ChatGroq directly (not GroqLLM wrapper) so we can set max_retries=0
    # to fail fast on 429 and let LangChain's fallback chain switch models instantly
    from langchain_groq import ChatGroq
    groq_primary = ChatGroq(
        api_key=settings.GROQ_API_KEY,
        model="llama-3.3-70b-versatile",
        timeout=30,
        max_retries=0,  # Fail fast on 429 → trigger fallback immediately
    )
    
    fallbacks = []
    
    # Fallback 1: Llama-4 Scout 17B (separate TPD quota, strong reasoning)
    try:
        fb1 = ChatGroq(
            api_key=settings.GROQ_API_KEY,
            model="meta-llama/llama-4-scout-17b-16e-instruct",
            timeout=60,
            max_retries=0,  # Fail fast → next fallback
        )
        fallbacks.append(fb1)
        logger.info("Fallback #1: Groq llama-4-scout-17b (separate TPD quota)")
    except Exception as e:
        logger.warning(f"Could not init llama-4-scout fallback: {e}")
    
    # Fallback 2: Qwen3-32B (separate TPD quota, good at structured output)
    try:
        fb2 = ChatGroq(
            api_key=settings.GROQ_API_KEY,
            model="qwen/qwen3-32b",
            timeout=60,
            max_retries=0,  # Fail fast → next fallback
        )
        fallbacks.append(fb2)
        logger.info("Fallback #2: Groq qwen3-32b (separate TPD quota)")
    except Exception as e:
        logger.warning(f"Could not init qwen3-32b fallback: {e}")
    
    # Fallback 3: Gemini (different provider entirely — last resort)
    if settings.GEMINI_API_KEY:
        try:
            from langchain_google_genai import ChatGoogleGenerativeAI
            fb3 = ChatGoogleGenerativeAI(
                model="gemini-2.0-flash",
                google_api_key=settings.GEMINI_API_KEY,
                max_retries=1,
                request_timeout=30,
            )
            fallbacks.append(fb3)
            logger.info("Fallback #3: Gemini gemini-2.0-flash")
        except Exception as e:
            logger.warning(f"Could not init Gemini fallback: {e}")
    
    # Assemble the fallback chain
    if fallbacks:
        llm = groq_primary.with_fallbacks(fallbacks)
        logger.info(f"LLM fallback chain: llama-3.3-70b → {len(fallbacks)} fallback(s)")
    else:
        llm = groq_primary
        logger.info("LLM: Groq llama-3.3-70b-versatile (no fallbacks available)")

    # ── VS Code LM Proxy — All Phases Use Gemini 3.1 Pro Preview ──
    # All SDLC phases route through Gemini 3.1 Pro Preview via VS Code LM API:
    #   User Stories & Coding → Gemini 3.1 Pro Preview
    #   Design               → Gemini 3.1 Pro Preview
    #   Testing              → Gemini 3.1 Pro Preview
    try:
        from src.dev_pilot.LLMS.vscode_lm_proxy import get_vscode_lm_proxy

        vscode_vendor = "copilot"
        vscode_model_id = "gemini-3.1-pro-preview"

        # User Stories & Coding: Gemini 3.1 Pro Preview
        stories_coding_proxy = get_vscode_lm_proxy(vendor=vscode_vendor, model_id=vscode_model_id)
        if stories_coding_proxy:
            llm = stories_coding_proxy.with_fallbacks([llm])
            logger.info("✅ VS Code LM: Gemini 3.1 Pro Preview → User Stories & Coding (PRIMARY)")

        # Design: Gemini 3.1 Pro Preview
        design_proxy = get_vscode_lm_proxy(vendor=vscode_vendor, model_id=vscode_model_id)
        if design_proxy:
            design_llm = design_proxy.with_fallbacks([llm])
            logger.info("✅ VS Code LM: Gemini 3.1 Pro Preview → Design (PRIMARY)")
        else:
            design_llm = llm

        # Testing: Gemini 3.1 Pro Preview
        testing_proxy = get_vscode_lm_proxy(vendor=vscode_vendor, model_id=vscode_model_id)
        if testing_proxy:
            testing_llm = testing_proxy.with_fallbacks([llm])
            logger.info("✅ VS Code LM: Gemini 3.1 Pro Preview → Testing (PRIMARY)")
        else:
            testing_llm = llm

    except Exception as e:
        logger.warning(f"VS Code LM Proxy not configured, using Groq/Gemini chain: {e}")
        design_llm = llm
        testing_llm = llm
    
    # Legacy graph setup — each phase gets its own model
    fast_testing = os.getenv("FAST_TESTING", "false").lower() == "true"
    graph_builder = GraphBuilder(llm=llm, design_llm=design_llm, testing_llm=testing_llm, fast_testing=fast_testing)
    graph = graph_builder.setup_graph()
    graph_executor = GraphExecutor(graph)
    
    # New agentic executor (with fallback to legacy graph)
    agentic_executor = AgenticGraphExecutor(
        llm=llm,
        use_agents=True,
        fallback_graph=graph,
    )
    
    app.state.llm = llm
    app.state.graph = graph
    app.state.graph_executor = graph_executor
    app.state.agentic_executor = agentic_executor
    
    # Initialize Jira SDLC Orchestrator with LLM + phase-specific LLMs
    jira_orchestrator.set_llm(llm)
    jira_orchestrator.design_llm = design_llm
    jira_orchestrator.testing_llm = testing_llm
    app.state.design_llm = design_llm
    app.state.testing_llm = testing_llm
    app.state.jira_orchestrator = jira_orchestrator
    logger.info("Jira SDLC Orchestrator initialized with LLM + design/testing LLMs")
    
    # Initialize Jira integration if configured
    jira_integration = None
    if settings.JIRA_DOMAIN and settings.JIRA_EMAIL and settings.JIRA_API_TOKEN:
        try:
            jira_config = IntegrationConfig(
                name="jira",
                base_url=f"https://{settings.JIRA_DOMAIN}",
                api_token=settings.JIRA_API_TOKEN,
                project_key=settings.JIRA_PROJECT_KEY,
                settings={"email": settings.JIRA_EMAIL}
            )
            jira_integration = JiraIntegration(jira_config)
            await jira_integration.connect()
            logger.info(f"Jira integration initialized for project {settings.JIRA_PROJECT_KEY}")
        except Exception as e:
            logger.warning(f"Failed to initialize Jira integration: {e}")
    
    app.state.jira = jira_integration
    
    logger.info("Application initialized with both legacy and agentic executors")
    yield
    
    # Clean up resources
    if app.state.jira:
        await app.state.jira.disconnect()
    app.state.llm = None
    app.state.graph = None
    app.state.graph_executor = None
    app.state.agentic_executor = None
    app.state.jira = None

app = FastAPI(
    title="DevPilot API",
    description="AI-powered SDLC API using Langgraph",
    version="1.0.0",
    lifespan=lifespan
)

logger.info("Application starting up...")

# Configure CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, replace with specific origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include Jira SDLC Workflow Router
app.include_router(jira_workflow_router)

# Include MCP Integration Router
app.include_router(mcp_router)

# Include Deployment Router (new unified pipeline)
app.include_router(deployment_router)

# Include Deployment Service Router (GitHub & HuggingFace)
app.include_router(deployment_service_router)

# Include MCP Deployment Router (Control Plane for Agent Deployment)
app.include_router(mcp_deployment_router)

# Include POML Orchestration Router (Prompt Orchestration Markup Language)
app.include_router(poml_router)

# Include Code Execution & Preview Router
from src.dev_pilot.api.execution_routes import router as execution_router
app.include_router(execution_router)

# Include Design Compilation & Preview Router
from src.dev_pilot.api.design_routes import router as design_router
app.include_router(design_router)

# Include HLD Design Workflow Router (LangGraph-based HLD generation)
from src.dev_pilot.api.hld_workflow_routes import router as hld_workflow_router
app.include_router(hld_workflow_router)

@app.get("/")
async def root():
    return {
        "message": "Welcome to DevPilot API",
        "docs_url": "/docs",
        "redoc_url": "/redoc"
    }

@app.post("/api/v1/sdlc/start", response_model=SDLCResponse)
async def start_sdlc(
    sdlc_request: SDLCRequest,
    settings: Settings = Depends(validate_api_keys)
    ):

    try:
        graph_executor = app.state.graph_executor
        
        if isinstance (graph_executor, GraphExecutor) == False:
            raise Exception("Graph Executor not initialized")
        
        graph_response = graph_executor.start_workflow(sdlc_request.project_name)
        
        logger.debug(f"Start Workflow Response: {graph_response}")
        
        # Create Jira Epic for the project
        if settings.jira_enabled and settings.jira_integration:
            try:
                epic_result = await settings.jira_integration.create_epic(
                    project_name=sdlc_request.project_name,
                    summary=f"[DevPilot] {sdlc_request.project_name}",
                    description=f"SDLC project managed by DevPilot AI\n\nTask ID: {graph_response['task_id']}"
                )
                if epic_result.success:
                    logger.info(f"✅ Created Jira Epic: {epic_result.data.get('key')}")
                    # Store epic key in state for later use
                    if isinstance(graph_response.get('state'), dict):
                        graph_response['state']['jira_epic_key'] = epic_result.data.get('key')
            except Exception as e:
                logger.error(f"Failed to create Jira epic: {e}")
        
        # Serialize the state properly
        state_dict = graph_response.get("state", {})
        if isinstance(state_dict, dict):
            # Convert Pydantic models to dicts
            serialized_state = {}
            for key, value in state_dict.items():
                if hasattr(value, "model_dump"):
                    serialized_state[key] = value.model_dump()
                else:
                    serialized_state[key] = value
        else:
            serialized_state = state_dict
        
        return SDLCResponse(
            status="success",
            message="SDLC process started successfully",
            task_id=graph_response["task_id"],
            state=serialized_state
        )
    
    except Exception as e:
        error_response = SDLCResponse(
            status="error",
            message="Failed to start the process",
            error=str(e)
        )
        return JSONResponse(status_code=500, content=error_response.model_dump())
    
    
@app.post("/api/v1/sdlc/user_stories", response_model=SDLCResponse)
async def start_sdlc(
    sdlc_request: SDLCRequest,
    settings: Settings = Depends(validate_api_keys)
    ):

    try:
        graph_executor = app.state.graph_executor
        
        if isinstance (graph_executor, GraphExecutor) == False:
            raise Exception("Graph Executor not initialized")
        
        graph_response = graph_executor.generate_stories(sdlc_request.task_id, sdlc_request.requirements)
        
        logger.debug(f"Generate Stories Response: {graph_response}")
        logger.debug(f"Response type: {type(graph_response)}")
        
        # Create Jira Tasks for each requirement
        if settings.jira_enabled and settings.jira_integration and sdlc_request.requirements:
            try:
                state = graph_response.get('state', {})
                epic_key = state.get('jira_epic_key') if isinstance(state, dict) else None
                
                for i, requirement in enumerate(sdlc_request.requirements, 1):
                    try:
                        task_result = await settings.jira_integration.create_story(
                            summary=f"Requirement {i}: {requirement[:100]}",
                            description=requirement,
                            story_type="Task",
                            epic_key=epic_key
                        )
                        if task_result.success:
                            logger.info(f"✅ Created Jira Task: {task_result.data.get('key')}")
                    except Exception as e:
                        logger.error(f"Failed to create Jira task for requirement {i}: {e}")
            except Exception as e:
                logger.error(f"Failed to sync requirements to Jira: {e}")
        
        # Serialize the state properly with recursive handling
        state_dict = graph_response.get("state", {})
        logger.debug(f"State dict type: {type(state_dict)}")
        logger.debug(f"State dict keys: {state_dict.keys() if isinstance(state_dict, dict) else 'Not a dict'}")
        
        def serialize_value(value, path="root"):
            """Recursively serialize Pydantic models and other non-JSON-serializable objects."""
            # Check if it's a Pydantic model (has model_dump method)
            if hasattr(value, "model_dump") and callable(getattr(value, "model_dump", None)):
                # It's a Pydantic model - convert to dict using mode='json' for better serialization
                logger.debug(f"Converting Pydantic model at {path}: {type(value).__name__}")
                try:
                    dumped = value.model_dump(mode='json')
                    # Recursively process the dumped dict to catch any nested callables
                    return serialize_value(dumped, f"{path}(dumped)")
                except Exception as e:
                    logger.error(f"Failed to dump Pydantic model at {path}: {e}")
                    try:
                        dumped = value.model_dump()
                        return serialize_value(dumped, f"{path}(dumped_fallback)")
                    except Exception as e2:
                        logger.error(f"Fallback model_dump also failed at {path}: {e2}")
                        return str(value)
            elif callable(value):
                # Skip functions, methods, and other callable objects
                logger.warning(f"Skipping callable object at {path}: {type(value).__name__}")
                return None
            elif isinstance(value, dict):
                # Recursively serialize dictionary values, filtering out None results
                result = {}
                for k, v in value.items():
                    serialized = serialize_value(v, f"{path}.{k}")
                    if serialized is not None or v is None:  # Keep explicit None values
                        result[k] = serialized
                return result
            elif isinstance(value, (list, tuple)):
                # Recursively serialize list/tuple items, filtering out None results
                result = []
                for idx, item in enumerate(value):
                    serialized = serialize_value(item, f"{path}[{idx}]")
                    if serialized is not None or item is None:
                        result.append(serialized)
                return result
            elif isinstance(value, (str, int, float, bool, type(None))):
                # Already JSON-serializable
                return value
            else:
                # Try to convert to string as fallback
                logger.warning(f"Attempting string conversion for type at {path}: {type(value)}")
                try:
                    return str(value)
                except Exception:
                    logger.warning(f"Could not serialize {type(value)} at {path}, skipping")
                    return None
        
        if isinstance(state_dict, dict):
            # Convert all Pydantic models to dicts recursively
            serialized_state = {}
            for key, value in state_dict.items():
                logger.debug(f"Processing key: {key}, value type: {type(value)}")
                try:
                    serialized_state[key] = serialize_value(value)
                    logger.debug(f"Successfully serialized {key}")
                except Exception as se:
                    logger.error(f"Failed to serialize {key}: {se}", exc_info=True)
                    raise
        else:
            serialized_state = state_dict
        
        logger.debug(f"Serialized state keys: {serialized_state.keys() if isinstance(serialized_state, dict) else 'Not a dict'}")
        
        # Auto-sync to Jira if configured
        if app.state.jira:
            try:
                user_stories = serialized_state.get('user_stories', {}).get('user_stories', [])
                if user_stories:
                    logger.info(f"Auto-syncing {len(user_stories)} user stories to Jira...")
                    for story in user_stories:
                        try:
                            await app.state.jira.create_issue(
                                summary=story.get('title', 'Untitled Story'),
                                description=story.get('description', ''),
                                issue_type='Story',
                                labels=['devpilot', 'user-story', 'auto-synced']
                            )
                        except Exception as story_err:
                            logger.warning(f"Failed to sync story to Jira: {story_err}")
                    logger.info(f"Successfully synced user stories to Jira project {app.state.jira.project_key}")
            except Exception as jira_err:
                logger.warning(f"Jira auto-sync failed: {jira_err}")
        
        # Manually construct response dict to avoid Pydantic serialization issues
        response_dict = {
            "status": "success",
            "message": "User Stories generated successfully",
            "task_id": graph_response["task_id"],
            "state": serialized_state,
            "error": None
        }
        
        logger.debug(f"Manually created response dict")
        
        # Use json.dumps to test serialization before returning
        try:
            json.dumps(response_dict)
            logger.debug(f"Response is JSON serializable")
            return JSONResponse(content=response_dict)
        except TypeError as json_err:
            logger.error(f"Response still not JSON serializable: {json_err}", exc_info=True)
            # Log the problematic keys
            for key, value in response_dict.items():
                try:
                    json.dumps({key: value})
                    logger.debug(f"Key '{key}' is serializable")
                except TypeError as e:
                    logger.error(f"Key '{key}' is NOT serializable: {e}")
            raise
    
    except Exception as e:
        logger.error(f"Failed to generate user stories: {e}", exc_info=True)
        error_response = SDLCResponse(
            status="error",
            message="Failed to generate user stories",
            error=str(e)
        )
        return JSONResponse(status_code=500, content=error_response.model_dump())
    

@app.post("/api/v1/sdlc/progress_flow", response_model=SDLCResponse)
async def progress_sdlc(
    sdlc_request: SDLCRequest,
    settings: Settings = Depends(validate_api_keys)
    ):

    try:

        graph_executor = app.state.graph_executor
        
        if isinstance (graph_executor, GraphExecutor) == False:
            raise Exception("Graph Executor not initialized")
        
        graph_response = graph_executor.graph_review_flow(
            sdlc_request.task_id, 
            sdlc_request.status, 
            sdlc_request.feedback,
            sdlc_request.next_node)
        
        logger.debug(f"Flow Node: {sdlc_request.next_node}")
        logger.debug(f"Progress Flow Response: {graph_response}")
        
        # Serialize the state properly
        state_dict = graph_response.get("state", {})
        if isinstance(state_dict, dict):
            # Convert Pydantic models to dicts
            serialized_state = {}
            for key, value in state_dict.items():
                if hasattr(value, "model_dump"):
                    serialized_state[key] = value.model_dump()
                else:
                    serialized_state[key] = value
        else:
            serialized_state = state_dict
        
        return SDLCResponse(
            status="success",
            message="Flow progressed successfully to next step",
            task_id=graph_response["task_id"],
            state=serialized_state
        )
    
    except Exception as e:
        logger.error(f"Failed to progress flow: {e}", exc_info=True)
        error_response = SDLCResponse(
            status="error",
            message="Failed to progress the flow",
            error=str(e)
        )
        return JSONResponse(status_code=500, content=error_response.model_dump())


# ============ API v2: Agent-Based Endpoints ============

@app.post("/api/v2/projects", response_model=ProjectResponse)
async def create_project_v2(
    request: CreateProjectRequest,
    settings: Settings = Depends(validate_api_keys)
):
    """
    Create a new project using the multi-agent system.
    
    This endpoint uses the new agentic executor which leverages
    specialized AI agents for each phase of the SDLC.
    """
    try:
        agentic_executor = app.state.agentic_executor
        
        if not isinstance(agentic_executor, AgenticGraphExecutor):
            raise Exception("Agentic Executor not initialized")
        
        # Start workflow
        result = agentic_executor.start_workflow(request.project_name)
        
        # If requirements provided, generate stories immediately
        if request.requirements:
            result = agentic_executor.generate_stories(
                result["task_id"],
                request.requirements
            )
        
        # Notify via WebSocket
        await ws_manager.broadcast({
            "type": "project_created",
            "task_id": result["task_id"],
            "project_name": request.project_name,
        })
        
        return ProjectResponse(
            status="success",
            task_id=result["task_id"],
            message="Project created successfully with agent system",
            data={"state": result.get("state", {})}
        )
        
    except Exception as e:
        logger.error(f"Failed to create project: {e}")
        return JSONResponse(
            status_code=500,
            content=ProjectResponse(
                status="error",
                message=f"Failed to create project: {str(e)}"
            ).model_dump()
        )


@app.get("/api/v2/projects/{task_id}/status", response_model=ProjectResponse)
async def get_project_status_v2(
    task_id: str,
    settings: Settings = Depends(validate_api_keys)
):
    """Get the current status of a project."""
    try:
        agentic_executor = app.state.agentic_executor
        
        if not isinstance(agentic_executor, AgenticGraphExecutor):
            raise Exception("Agentic Executor not initialized")
        
        result = agentic_executor.get_updated_state(task_id)
        session_info = agentic_executor.get_session_info(task_id)
        
        return ProjectResponse(
            status="success",
            task_id=task_id,
            message="Project status retrieved",
            data={
                "state": result.get("state", {}),
                "session": session_info,
                "using_agents": agentic_executor.is_using_agents(),
            }
        )
        
    except Exception as e:
        logger.error(f"Failed to get project status: {e}")
        return JSONResponse(
            status_code=500,
            content=ProjectResponse(
                status="error",
                message=f"Failed to get status: {str(e)}"
            ).model_dump()
        )


@app.post("/api/v2/projects/{task_id}/approve", response_model=ProjectResponse)
async def approve_stage_v2(
    task_id: str,
    request: ApproveStageRequest,
    settings: Settings = Depends(validate_api_keys)
):
    """Approve the current stage and progress to the next."""
    try:
        agentic_executor = app.state.agentic_executor
        
        if not isinstance(agentic_executor, AgenticGraphExecutor):
            raise Exception("Agentic Executor not initialized")
        
        # Get current state to determine review type
        current = agentic_executor.get_updated_state(task_id)
        state = current.get("state", {})
        next_node = state.get("next_node", "")
        
        result = agentic_executor.graph_review_flow(
            task_id=task_id,
            status="approved",
            feedback=request.feedback,
            review_type=next_node,
        )
        
        # Notify via WebSocket
        await ws_manager.send_to_task(task_id, {
            "type": "stage_approved",
            "task_id": task_id,
            "stage": next_node,
        })
        
        return ProjectResponse(
            status="success",
            task_id=task_id,
            message=f"Stage '{next_node}' approved",
            data={"state": result.get("state", {})}
        )
        
    except Exception as e:
        logger.error(f"Failed to approve stage: {e}")
        return JSONResponse(
            status_code=500,
            content=ProjectResponse(
                status="error",
                message=f"Failed to approve: {str(e)}"
            ).model_dump()
        )


@app.post("/api/v2/projects/{task_id}/reject", response_model=ProjectResponse)
async def reject_stage_v2(
    task_id: str,
    request: RejectStageRequest,
    settings: Settings = Depends(validate_api_keys)
):
    """Reject the current stage with feedback for revision."""
    try:
        agentic_executor = app.state.agentic_executor
        
        if not isinstance(agentic_executor, AgenticGraphExecutor):
            raise Exception("Agentic Executor not initialized")
        
        # Get current state to determine review type
        current = agentic_executor.get_updated_state(task_id)
        state = current.get("state", {})
        next_node = state.get("next_node", "")
        
        result = agentic_executor.graph_review_flow(
            task_id=task_id,
            status="feedback",
            feedback=request.feedback,
            review_type=next_node,
        )
        
        # Notify via WebSocket
        await ws_manager.send_to_task(task_id, {
            "type": "stage_rejected",
            "task_id": task_id,
            "stage": next_node,
            "feedback": request.feedback,
        })
        
        return ProjectResponse(
            status="success",
            task_id=task_id,
            message=f"Stage '{next_node}' rejected for revision",
            data={"state": result.get("state", {})}
        )
        
    except Exception as e:
        logger.error(f"Failed to reject stage: {e}")
        return JSONResponse(
            status_code=500,
            content=ProjectResponse(
                status="error",
                message=f"Failed to reject: {str(e)}"
            ).model_dump()
        )


@app.get("/api/v2/agents/status")
async def get_agents_status(
    settings: Settings = Depends(validate_api_keys)
):
    """Get status of all agents in the system."""
    try:
        agentic_executor = app.state.agentic_executor
        
        if not isinstance(agentic_executor, AgenticGraphExecutor):
            return {
                "status": "legacy_mode",
                "message": "Running in legacy mode without agents",
                "agents": {}
            }
        
        status = agentic_executor.get_agent_status()
        
        return {
            "status": "success",
            "using_agents": agentic_executor.is_using_agents(),
            "system_status": status,
        }
        
    except Exception as e:
        logger.error(f"Failed to get agent status: {e}")
        return JSONResponse(
            status_code=500,
            content={"status": "error", "message": str(e)}
        )


# ============ WebSocket Endpoint for Real-Time Updates ============

@app.websocket("/ws/agents")
async def websocket_agents(websocket: WebSocket):
    """
    WebSocket endpoint for real-time agent updates.
    
    Clients can subscribe to receive updates about:
    - Agent status changes
    - Workflow progress
    - Stage completions
    """
    await ws_manager.connect(websocket)
    try:
        while True:
            # Receive messages from client
            data = await websocket.receive_json()
            
            # Handle subscription to specific task
            if data.get("action") == "subscribe" and data.get("task_id"):
                task_id = data["task_id"]
                if task_id not in ws_manager.task_subscriptions:
                    ws_manager.task_subscriptions[task_id] = []
                if websocket not in ws_manager.task_subscriptions[task_id]:
                    ws_manager.task_subscriptions[task_id].append(websocket)
                await websocket.send_json({
                    "type": "subscribed",
                    "task_id": task_id,
                })
            
            # Handle unsubscribe
            elif data.get("action") == "unsubscribe" and data.get("task_id"):
                task_id = data["task_id"]
                if task_id in ws_manager.task_subscriptions:
                    if websocket in ws_manager.task_subscriptions[task_id]:
                        ws_manager.task_subscriptions[task_id].remove(websocket)
                await websocket.send_json({
                    "type": "unsubscribed",
                    "task_id": task_id,
                })
            
            # Handle status request
            elif data.get("action") == "get_status":
                agentic_executor = app.state.agentic_executor
                if isinstance(agentic_executor, AgenticGraphExecutor):
                    status = agentic_executor.get_agent_status()
                    await websocket.send_json({
                        "type": "status",
                        "data": status,
                    })
                else:
                    await websocket.send_json({
                        "type": "status",
                        "data": {"mode": "legacy"},
                    })
            
            # Echo ping for keepalive
            elif data.get("action") == "ping":
                await websocket.send_json({"type": "pong"})
                
    except WebSocketDisconnect:
        ws_manager.disconnect(websocket)
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
        ws_manager.disconnect(websocket)


@app.websocket("/ws/projects/{task_id}")
async def websocket_project(websocket: WebSocket, task_id: str):
    """
    WebSocket endpoint for project-specific updates.
    
    Automatically subscribes to updates for the given task_id.
    """
    await ws_manager.connect(websocket, task_id)
    try:
        # Send initial state
        agentic_executor = app.state.agentic_executor
        if isinstance(agentic_executor, AgenticGraphExecutor):
            result = agentic_executor.get_updated_state(task_id)
            await websocket.send_json({
                "type": "initial_state",
                "task_id": task_id,
                "state": result.get("state", {}),
            })
        
        while True:
            data = await websocket.receive_json()
            
            # Handle ping
            if data.get("action") == "ping":
                await websocket.send_json({"type": "pong"})
            
            # Handle refresh request
            elif data.get("action") == "refresh":
                if isinstance(agentic_executor, AgenticGraphExecutor):
                    result = agentic_executor.get_updated_state(task_id)
                    await websocket.send_json({
                        "type": "state_update",
                        "task_id": task_id,
                        "state": result.get("state", {}),
                    })
                    
    except WebSocketDisconnect:
        ws_manager.disconnect(websocket, task_id)
    except Exception as e:
        logger.error(f"WebSocket error for task {task_id}: {e}")
        ws_manager.disconnect(websocket, task_id)


# ============ Workflow Step Execution Endpoint ============

# Server-side step context cache — stores outputs from each step keyed by execution_id
# so subsequent steps can reference prior step results (proper chaining)
_step_context_cache: Dict[str, Dict[str, str]] = {}


class ExecuteStepRequest(BaseModel):
    """Request to execute a single testing/workflow step via LLM."""
    step_name: str
    input_data: Dict[str, Any] = {}


@app.post("/workflow/{execution_id}/execute-step")
async def execute_workflow_step(execution_id: str, request: ExecuteStepRequest):
    """
    Execute a single testing workflow step using the LLM with full step chaining.
    
    Each step's output is cached server-side. Subsequent steps automatically
    receive all prior step outputs as context, ensuring proper data flow:
      Step 1 (requirement_analysis) → feeds into Step 2
      Step 2 (test_case_writing) → feeds into Step 3
      Step 3 (sandbox_environment) → independent setup
      Step 4 (manual_testing) → feeds into Step 5+8
      Step 5 (automation_testing) → feeds into Step 8
      Step 6 (security_testing) → feeds into Step 8
      Step 7 (performance_testing) → feeds into Step 8
      Step 8 (bug_reporting) → uses all prior outputs
    """
    from datetime import datetime
    
    llm = app.state.llm
    if not llm:
        raise HTTPException(status_code=503, detail="LLM not initialised")

    # Initialise context cache for this execution
    if execution_id not in _step_context_cache:
        _step_context_cache[execution_id] = {}
    ctx = _step_context_cache[execution_id]

    epic = request.input_data.get("epic_key", "EPIC")
    design_doc = request.input_data.get("design_doc", "")
    code_output = request.input_data.get("code_output", "")
    
    # Retrieve prior step outputs from cache
    prior_req_analysis = ctx.get("requirement_analysis", "")
    prior_test_cases = ctx.get("test_case_writing", "")
    prior_manual = ctx.get("manual_testing", "")
    prior_automation = ctx.get("automation_testing", "")
    prior_security = ctx.get("security_testing", "")
    prior_performance = ctx.get("performance_testing", "")

    prompts = {
        "requirement_analysis": f"""You are a Principal QA Architect. Analyse the project artifacts and produce a comprehensive Requirement Analysis with RTM and Risk Heatmap.

## Epic: {epic}
## Design Document / SRS:
{design_doc[:5000]}
## Generated Code:
{code_output[:5000]}

### Deliverables:
1. Requirements Traceability Matrix (RTM): | REQ-ID | Requirement | Source | Risk Level | Test Types | Priority |
2. Risk Heatmap: | Risk Area | Likelihood | Impact | Score | Mitigation |
3. Test Strategy — testing types needed (unit, integration, E2E, contract, security, performance)
4. Entry/exit criteria, scope, environment requirements
5. Test data strategy and compliance standards (OWASP, WCAG, GDPR)""",

        "test_case_writing": f"""You are a QA Test Architect. Write comprehensive test cases in BDD/Gherkin format AND structured tables.

## Requirement Analysis (from Step 1):
{prior_req_analysis[:5000]}
## Code Under Test:
{code_output[:4000]}

### Deliverables:
A. BDD/Gherkin Scenarios (5-8 key acceptance tests)
B. Structured Test Case Table: | TC-ID | Title | Priority | Type | Steps | Expected Result | Data | REQ Trace |
C. Data-driven test tables for parametrized testing
- 20+ test cases: happy path, negative, boundary, concurrency, security, API contract, accessibility
- Priorities: P0 (showstopper) through P3 (low)""",

        "sandbox_environment": f"""You are a DevOps/QA Infrastructure Engineer. Design the complete sandbox test environment.

## Requirement Analysis (from Step 1):
{prior_req_analysis[:3000]}
## Code Under Test:
{code_output[:4000]}

### Deliverables:
1. Dockerfile (multi-stage build for testing)
2. docker-compose.test.yml (app + DB + Redis + mock services)
3. Environment variables (.env.test)
4. Test data seeding scripts (Factory Boy / Faker)
5. WireMock mappings for external API mocks
6. Kubernetes sandbox manifest (namespace isolation)
7. Cleanup/teardown script
8. Environment matrix table: | Environment | Purpose | Infra | Data | Lifecycle |""",

        "manual_testing": f"""You are a Manual QA Tester. Execute structured test cases AND perform exploratory testing sessions.

## Test Cases (from Step 2):
{prior_test_cases[:6000]}
## Code Under Test:
{code_output[:3000]}

### Deliverables:
A. Structured Execution Report: | TC-ID | Title | Status | Actual | Evidence | Duration |
   Use: ✅ PASS, ❌ FAIL, ⚠️ BLOCKED, ⏭️ SKIPPED
B. Exploratory Testing Sessions (charter-based, time-boxed)
C. Accessibility Quick Audit (keyboard nav, screen reader, contrast, ARIA)
D. Summary: Total / Passed / Failed / Blocked / Pass Rate% / Exploratory Findings""",

        "automation_testing": f"""You are a Test Automation Architect. Generate enterprise automation suite with CI/CD integration.

## Test Cases (from Step 2):
{prior_test_cases[:4000]}
## Manual Testing Defects (from Step 4):
{prior_manual[:3000]}
## Code Under Test:
{code_output[:4000]}

### Deliverables:
A. Unit Tests (pytest with fixtures, parametrize, mocking)
B. Integration Tests (cross-module and database)
C. E2E API Tests (Playwright/httpx)
D. conftest.py shared fixtures
E. GitHub Actions CI pipeline (.github/workflows/test.yml)
F. pytest.ini configuration with markers (smoke, regression, e2e, security)
G. Test Suite Summary: | Suite | Count | Duration | When to Run |
H. Estimated code coverage percentage""",

        "security_testing": f"""You are a Security Testing Engineer. Perform comprehensive SAST/DAST security analysis.

## Code Under Test:
{code_output[:5000]}
## Design Document:
{design_doc[:2000]}

### Deliverables:
A. SAST Findings: | SEC-ID | OWASP Category | Severity | File:Line | CWE | Remediation |
B. Bandit/Semgrep configuration files
C. DAST Testing: | DAST-ID | Test | Method | Payload | Expected | Risk |
   (SQL injection, XSS, CSRF, CORS, auth bypass, IDOR, rate limiting)
D. Dependency CVE Audit: | Package | Version | CVE | Severity | Fixed In |
E. Secrets Detection results
F. Security Score Card (0-10 per category, weighted overall score)
G. Security Verdict: PASS / CONDITIONAL PASS / FAIL""",

        "performance_testing": f"""You are a Performance Testing Engineer. Design load test scripts with SLA validation.

## Code Under Test:
{code_output[:4000]}
## Design Document:
{design_doc[:2000]}

### Deliverables:
A. k6 Load Test Script (smoke, load, stress, spike, soak scenarios)
B. Locust locustfile.py (Python alternative)
C. SLA Table: | Metric | Target | Warning | Critical | Measured |
   (p50/p95/p99 latency, error rate, RPS, CPU, memory)
D. Test Scenarios: | Scenario | VUs | Duration | Ramp | Purpose |
E. Monitoring/Alerting (Prometheus rules, Grafana dashboard)
F. Capacity Planning: | Load Level | Infra | Cost | Notes |
G. Performance Verdict: PASS / CONDITIONAL PASS / FAIL""",

        "bug_reporting": f"""You are a QA Lead. Compile a comprehensive bug report and quality gate evaluation from ALL testing phases.

## Manual Testing Results (Step 4):
{prior_manual[:3000]}
## Automation Testing Results (Step 5):
{prior_automation[:2500]}
## Security Testing Results (Step 6):
{prior_security[:2500]}
## Performance Testing Results (Step 7):
{prior_performance[:2500]}
## Original Test Cases (Step 2):
{prior_test_cases[:2000]}

### Deliverables:
A. Bug Registry: | BUG-ID | Title | Source | Severity | Priority | Category | Status |
B. Detailed Bug Cards (for Critical/Major): Steps, Expected, Actual, Root Cause, Fix
C. Quality Gate Evaluation: | Gate | Criterion | Target | Actual | Status |
   (Coverage ≥ 80%, 0 critical bugs, security pass, p95 < 500ms)
D. Release Readiness Checklist
E. Bug Summary: | Severity | Count | Category Breakdown |
F. **Go/No-Go Verdict**: APPROVED / CONDITIONAL_PASS / NEEDS_FIXES
G. Recommendations (immediate fixes + tech debt + process improvements)""",
    }

    prompt = prompts.get(request.step_name)
    if not prompt:
        raise HTTPException(status_code=400, detail=f"Unknown step: {request.step_name}")

    try:
        t_start = datetime.now()
        response = llm.invoke(prompt)
        content = response.content if hasattr(response, 'content') else str(response)
        duration = round((datetime.now() - t_start).total_seconds(), 1)
        
        # Cache this step's output for subsequent steps
        ctx[request.step_name] = content
        
        logger.info(f"Step '{request.step_name}' completed for {execution_id} in {duration}s")
        
        return {
            "output": content,
            "step": request.step_name,
            "execution_id": execution_id,
            "duration_s": duration,
            "cached_steps": list(ctx.keys()),
        }
    except Exception as e:
        logger.error(f"Step execution error ({request.step_name}): {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============ Jira Proxy Endpoints (CORS-free) ============

class JiraConfigRequest(BaseModel):
    """Request to configure Jira"""
    domain: str
    email: str
    apiToken: str
    projectKey: str


class JiraIssueRequest(BaseModel):
    """Request to create Jira issue"""
    summary: str
    description: str
    issueType: str = "Task"
    priority: str = "Medium"
    labels: Optional[List[str]] = None


class JiraCreateIssueRequest(BaseModel):
    """Combined request for creating Jira issue"""
    config: JiraConfigRequest
    issue: JiraIssueRequest


@app.post("/api/v1/jira/test-connection")
async def jira_test_connection(config: JiraConfigRequest):
    """Test Jira connection using MCP Atlassian (proxied to avoid CORS)"""
    try:
        client = MCPJiraIntegration(
            domain=config.domain,
            email=config.email,
            api_token=config.apiToken,
            project_key=config.projectKey
        )
        result = await client.test_connection()
        await client.close()
        return result
    except Exception as e:
        logger.error(f"MCP Jira test connection failed: {e}")
        return {
            "success": False,
            "message": f"Error: {str(e)}"
        }


@app.post("/api/v1/jira/create-issue")
async def jira_create_issue(request: JiraCreateIssueRequest):
    """Create Jira issue using MCP Atlassian (proxied to avoid CORS)"""
    try:
        client = MCPJiraIntegration(
            domain=request.config.domain,
            email=request.config.email,
            api_token=request.config.apiToken,
            project_key=request.config.projectKey
        )
        result = await client.create_issue(
            summary=request.issue.summary,
            description=request.issue.description,
            issue_type=request.issue.issueType,
            priority=request.issue.priority,
            labels=request.issue.labels
        )
        await client.close()
        return result
    except Exception as e:
        logger.error(f"MCP Jira create issue failed: {e}")
        return {
            "success": False,
            "message": f"Error: {str(e)}"
        }


@app.post("/api/v1/jira/create-requirement")
async def jira_create_requirement(
    config: JiraConfigRequest,
    requirement: Dict[str, str]
):
    """Create requirement issue in Jira"""
    try:
        client = JiraClient(
            domain=config.domain,
            email=config.email,
            api_token=config.apiToken,
            project_key=config.projectKey
        )
        result = await client.create_requirement_issue(requirement["text"])
        return result
    except Exception as e:
        logger.error(f"Jira create requirement failed: {e}")
        return {
            "success": False,
            "message": f"Error: {str(e)}"
        }


@app.post("/api/v1/jira/create-user-story")
async def jira_create_user_story(
    config: JiraConfigRequest,
    story: Dict[str, Any]
):
    """Create user story issue in Jira"""
    try:
        client = JiraClient(
            domain=config.domain,
            email=config.email,
            api_token=config.apiToken,
            project_key=config.projectKey
        )
        result = await client.create_user_story_issue(
            title=story["title"],
            description=story["description"],
            acceptance_criteria=story.get("acceptanceCriteria", [])
        )
        return result
    except Exception as e:
        logger.error(f"Jira create user story failed: {e}")
        return {
            "success": False,
            "message": f"Error: {str(e)}"
        }


# ============ Health Check Endpoint ============

@app.get("/health")
async def health_check():
    """Health check endpoint."""
    agentic_executor = getattr(app.state, 'agentic_executor', None)
    jira_integration = getattr(app.state, 'jira', None)
    
    return {
        "status": "healthy",
        "version": "2.0.0",
        "features": {
            "legacy_executor": app.state.graph_executor is not None,
            "agentic_executor": agentic_executor is not None,
            "using_agents": agentic_executor.is_using_agents() if agentic_executor else False,
            "jira_integration": jira_integration is not None,
            "jira_project": jira_integration.project_key if jira_integration else None,
        }
    }


# ============ Jira Integration Endpoints ============

@app.get("/api/v1/jira/status")
async def jira_status():
    """Get Jira integration status."""
    jira = app.state.jira
    
    if not jira:
        return {
            "enabled": False,
            "message": "Jira integration not configured. Set JIRA_DOMAIN, JIRA_EMAIL, JIRA_API_TOKEN in .env"
        }
    
    return {
        "enabled": True,
        "project_key": jira.project_key,
        "base_url": jira.base_url,
        "connected": jira._session is not None,
    }


@app.post("/api/v1/jira/sync/{task_id}")
async def sync_to_jira(
    task_id: str,
    settings: Settings = Depends(validate_api_keys)
):
    """Manually sync a task's user stories to Jira."""
    jira = app.state.jira
    
    if not jira:
        return JSONResponse(
            status_code=400,
            content={"error": "Jira integration not enabled"}
        )
    
    try:
        # Get current state
        agentic_executor = app.state.agentic_executor
        result = agentic_executor.get_updated_state(task_id)
        state = result.get("state", {})
        
        user_stories = state.get('user_stories', {}).get('user_stories', [])
        
        if not user_stories:
            return {"status": "no_stories", "message": "No user stories found to sync"}
        
        synced_count = 0
        failed_count = 0
        
        for story in user_stories:
            try:
                await jira.create_issue(
                    summary=story.get('title', 'Untitled Story'),
                    description=story.get('description', ''),
                    issue_type='Story',
                    labels=['devpilot', 'user-story', task_id]
                )
                synced_count += 1
            except Exception as err:
                logger.error(f"Failed to sync story: {err}")
                failed_count += 1
        
        return {
            "status": "success",
            "synced": synced_count,
            "failed": failed_count,
            "total": len(user_stories),
            "project_key": jira.project_key,
        }
        
    except Exception as e:
        logger.error(f"Jira sync failed: {e}")
        return JSONResponse(
            status_code=500,
            content={"error": str(e)}
        )
