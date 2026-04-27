"""
MCP Deployment Routes
Exposes deployment tools to agents via MCP protocol.

Architecture:
  Agent → MCP Protocol → MCP Tools → Execution APIs
  
This is the CONTROL PLANE - agents discover and invoke tools here.
The EXECUTION PLANE is in deployment_service.py
"""

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from typing import List, Dict, Any, Optional
from src.dev_pilot.integrations.mcp_deployment_tools import (
    mcp_deployment_tools,
    DeploymentContext,
    ProjectType
)
from loguru import logger

router = APIRouter(prefix="/mcp/deploy", tags=["mcp-deployment"])


# ==================== MCP Protocol Models ====================

class MCPToolCall(BaseModel):
    """Standard MCP tool invocation request"""
    tool_name: str
    arguments: Dict[str, Any] = {}


class MCPToolResult(BaseModel):
    """Standard MCP tool result"""
    success: bool
    result: Any
    error: Optional[str] = None


class FullDeploymentRequest(BaseModel):
    """Request for full deployment chain"""
    epic_key: str
    project_name: str
    project_type: str = "gradio"
    files: List[Dict[str, str]] = []


# ==================== MCP Discovery ====================

@router.get("/tools")
async def list_tools():
    """
    MCP Tool Discovery Endpoint.
    Agents call this to discover available deployment tools.
    """
    return {
        "tools": mcp_deployment_tools.get_tool_definitions(),
        "description": "DevPilot Deployment Tools - MCP Control Plane",
        "version": "1.0.0"
    }


# ==================== MCP Tool Invocation ====================

@router.post("/invoke", response_model=MCPToolResult)
async def invoke_tool(request: MCPToolCall):
    """
    MCP Tool Invocation Endpoint.
    Agents call this to execute a specific tool.
    
    This is the CONTROL PLANE - it routes to the right tool,
    which then calls the EXECUTION PLANE (APIs).
    """
    logger.info(f"[MCP] Tool invocation: {request.tool_name}")
    
    try:
        # Route to appropriate tool
        if request.tool_name == "analyze_deployment_target":
            result = await mcp_deployment_tools.analyze_deployment_target(
                project_type=request.arguments.get("project_type", "gradio"),
                has_ui=request.arguments.get("has_ui", True),
                needs_playground=request.arguments.get("needs_playground", True)
            )
        
        elif request.tool_name == "create_repo":
            result = await mcp_deployment_tools.create_repo(
                name=request.arguments.get("name"),
                description=request.arguments.get("description", "Created by DevPilot"),
                private=request.arguments.get("private", False)
            )
        
        elif request.tool_name == "push_code":
            result = await mcp_deployment_tools.push_code(
                owner=request.arguments.get("owner"),
                repo=request.arguments.get("repo"),
                files=request.arguments.get("files", []),
                commit_message=request.arguments.get("commit_message", "Commit from DevPilot")
            )
        
        elif request.tool_name == "deploy_hf":
            result = await mcp_deployment_tools.deploy_hf(
                name=request.arguments.get("name"),
                sdk=request.arguments.get("sdk", "gradio"),
                files=request.arguments.get("files")
            )
        
        elif request.tool_name == "create_jira_deployment_issue":
            result = await mcp_deployment_tools.create_jira_deployment_issue(
                epic_key=request.arguments.get("epic_key"),
                github_url=request.arguments.get("github_url"),
                huggingface_url=request.arguments.get("huggingface_url")
            )
        
        elif request.tool_name == "verify_deployment":
            result = await mcp_deployment_tools.verify_deployment(
                github_url=request.arguments.get("github_url"),
                huggingface_url=request.arguments.get("huggingface_url")
            )
        
        else:
            raise HTTPException(
                status_code=400,
                detail=f"Unknown tool: {request.tool_name}"
            )
        
        return MCPToolResult(
            success=result.get("success", True) if isinstance(result, dict) else True,
            result=result
        )
    
    except Exception as e:
        logger.error(f"[MCP] Tool invocation failed: {e}")
        return MCPToolResult(
            success=False,
            result=None,
            error=str(e)
        )


# ==================== High-Level Deployment Chain ====================

@router.post("/chain")
async def execute_deployment_chain(request: FullDeploymentRequest):
    """
    Execute full deployment chain via MCP.
    
    This is what the UI/agents call for complete deployment.
    It orchestrates: analyze → create_repo → push_code → deploy_hf → jira → verify
    
    The chain uses MCP tools, which internally call execution APIs.
    """
    logger.info(f"[MCP] Starting deployment chain for {request.epic_key}")
    
    # Build context
    context = DeploymentContext(
        epic_key=request.epic_key,
        project_name=request.project_name,
        project_type=ProjectType(request.project_type),
        files=request.files
    )
    
    # If no files provided, create default project files
    if not context.files:
        context.files = [
            {
                "path": "app.py",
                "content": f'''# DevPilot Generated Project: {request.epic_key}
import gradio as gr

def hello(name):
    return f"Hello {{name}}! Welcome to DevPilot."

demo = gr.Interface(
    fn=hello,
    inputs=gr.Textbox(label="Your Name"),
    outputs=gr.Textbox(label="Greeting"),
    title="{request.project_name}",
    description="Generated by DevPilot - AI-Powered SDLC Automation"
)

if __name__ == "__main__":
    demo.launch()
'''
            },
            {
                "path": "requirements.txt",
                "content": "gradio>=4.0.0\npydantic>=2.0.0"
            },
            {
                "path": "README.md",
                "content": f'''# {request.project_name}

Generated by DevPilot - AI-Powered SDLC Automation

## Epic: {request.epic_key}

## Overview
This project was automatically generated through DevPilot's multi-agent system.

## Running Locally
```bash
pip install -r requirements.txt
python app.py
```

## Deployment
- **GitHub**: Version control and CI/CD
- **HuggingFace Spaces**: Live demo playground
'''
            }
        ]
    
    # Execute the chain
    result = await mcp_deployment_tools.full_deployment_chain(context)
    
    return result


# ==================== Individual Tool Shortcuts ====================
# These provide direct access to tools without MCP protocol overhead

@router.post("/github/repo")
async def create_github_repo(name: str, description: str = "Created by DevPilot"):
    """Shortcut to create GitHub repo via MCP tool"""
    return await mcp_deployment_tools.create_repo(name=name, description=description)


@router.post("/github/push")
async def push_to_github(owner: str, repo: str, files: List[Dict[str, str]]):
    """Shortcut to push code via MCP tool"""
    return await mcp_deployment_tools.push_code(owner=owner, repo=repo, files=files)


@router.post("/huggingface/deploy")
async def deploy_to_huggingface(name: str, sdk: str = "gradio", files: List[Dict[str, str]] = None):
    """Shortcut to deploy to HF via MCP tool"""
    return await mcp_deployment_tools.deploy_hf(name=name, sdk=sdk, files=files)


@router.get("/status")
async def mcp_deployment_status():
    """Check MCP deployment tools status"""
    return {
        "mcp_tools_available": len(mcp_deployment_tools.get_tool_definitions()),
        "github_configured": bool(mcp_deployment_tools.github_token),
        "huggingface_configured": bool(mcp_deployment_tools.hf_token),
        "api_base_url": mcp_deployment_tools.api_base_url,
        "status": "ready"
    }
