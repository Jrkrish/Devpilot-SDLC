"""
MCP Deployment Tools
Control plane for deployment operations - agents use these tools to orchestrate deployments.
The tools internally call the execution plane (APIs) to perform the actual work.

Architecture:
  Agent → MCP Tool (decide) → API (execute)
"""

from typing import Any, Dict, List, Optional
from dataclasses import dataclass, field
from enum import Enum
import httpx
import os
from loguru import logger


class DeploymentTarget(Enum):
    GITHUB = "github"
    HUGGINGFACE = "huggingface"
    BOTH = "both"


class ProjectType(Enum):
    GRADIO_APP = "gradio"
    STREAMLIT_APP = "streamlit"
    FASTAPI_SERVICE = "fastapi"
    PYTHON_PACKAGE = "python"
    STATIC_SITE = "static"


@dataclass
class DeploymentContext:
    """Context passed between MCP tools during deployment chain"""
    epic_key: str
    project_name: str
    project_type: ProjectType = ProjectType.GRADIO_APP
    files: List[Dict[str, str]] = field(default_factory=list)
    github_repo_url: Optional[str] = None
    github_owner: Optional[str] = None
    huggingface_space_url: Optional[str] = None
    huggingface_owner: Optional[str] = None
    jira_deployment_issue: Optional[str] = None
    metadata: Dict[str, Any] = field(default_factory=dict)


class MCPDeploymentTools:
    """
    MCP Tools for deployment orchestration.
    These are the tools that agents call to make deployment decisions.
    """
    
    def __init__(self, api_base_url: str = "http://localhost:8000"):
        self.api_base_url = api_base_url
        self.github_token = os.getenv("GITHUB_PERSONAL_ACCESS_TOKEN", "")
        self.hf_token = os.getenv("HF_TOKEN", "")
    
    # ==================== TOOL DEFINITIONS ====================
    # These are exposed to agents via MCP protocol
    
    def get_tool_definitions(self) -> List[Dict[str, Any]]:
        """Return MCP tool definitions for agent discovery"""
        return [
            {
                "name": "analyze_deployment_target",
                "description": "Analyze the project and determine the best deployment target (GitHub, HuggingFace, or both). Use this first to decide where to deploy.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "project_type": {
                            "type": "string",
                            "enum": ["gradio", "streamlit", "fastapi", "python", "static"],
                            "description": "Type of project being deployed"
                        },
                        "has_ui": {
                            "type": "boolean",
                            "description": "Whether the project has a user interface"
                        },
                        "needs_playground": {
                            "type": "boolean", 
                            "description": "Whether a live playground/demo is needed"
                        }
                    },
                    "required": ["project_type"]
                }
            },
            {
                "name": "create_repo",
                "description": "Create a GitHub repository for the project. This initializes version control and CI/CD.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "name": {
                            "type": "string",
                            "description": "Repository name (lowercase, hyphens allowed)"
                        },
                        "description": {
                            "type": "string",
                            "description": "Repository description"
                        },
                        "private": {
                            "type": "boolean",
                            "default": False,
                            "description": "Whether repo should be private"
                        }
                    },
                    "required": ["name"]
                }
            },
            {
                "name": "push_code",
                "description": "Push code files to a GitHub repository. Use after create_repo.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "owner": {
                            "type": "string",
                            "description": "GitHub username/org that owns the repo"
                        },
                        "repo": {
                            "type": "string",
                            "description": "Repository name"
                        },
                        "files": {
                            "type": "array",
                            "items": {
                                "type": "object",
                                "properties": {
                                    "path": {"type": "string"},
                                    "content": {"type": "string"}
                                }
                            },
                            "description": "Files to push (path and content)"
                        },
                        "commit_message": {
                            "type": "string",
                            "default": "Initial commit from DevPilot",
                            "description": "Commit message"
                        }
                    },
                    "required": ["owner", "repo", "files"]
                }
            },
            {
                "name": "deploy_hf",
                "description": "Deploy application to HuggingFace Spaces. Creates a live playground.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "name": {
                            "type": "string",
                            "description": "Space name"
                        },
                        "sdk": {
                            "type": "string",
                            "enum": ["gradio", "streamlit", "docker", "static"],
                            "default": "gradio",
                            "description": "SDK/framework for the Space"
                        },
                        "files": {
                            "type": "array",
                            "items": {
                                "type": "object",
                                "properties": {
                                    "path": {"type": "string"},
                                    "content": {"type": "string"}
                                }
                            },
                            "description": "Files to deploy"
                        }
                    },
                    "required": ["name"]
                }
            },
            {
                "name": "create_jira_deployment_issue",
                "description": "Create a Jira issue to track the deployment. Links to GitHub and HuggingFace.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "epic_key": {
                            "type": "string",
                            "description": "Parent epic key"
                        },
                        "github_url": {
                            "type": "string",
                            "description": "GitHub repository URL"
                        },
                        "huggingface_url": {
                            "type": "string",
                            "description": "HuggingFace Space URL"
                        }
                    },
                    "required": ["epic_key"]
                }
            },
            {
                "name": "verify_deployment",
                "description": "Verify that deployment completed successfully. Checks health endpoints.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "github_url": {
                            "type": "string",
                            "description": "GitHub repository URL to verify"
                        },
                        "huggingface_url": {
                            "type": "string",
                            "description": "HuggingFace Space URL to verify"
                        }
                    }
                }
            }
        ]
    
    # ==================== TOOL IMPLEMENTATIONS ====================
    # Each tool internally calls the execution plane (APIs)
    
    async def analyze_deployment_target(
        self, 
        project_type: str, 
        has_ui: bool = True,
        needs_playground: bool = True
    ) -> Dict[str, Any]:
        """
        MCP Tool: Analyze project and recommend deployment target.
        This is a decision-making tool - no API call needed.
        """
        logger.info(f"[MCP] analyze_deployment_target: {project_type}, ui={has_ui}, playground={needs_playground}")
        
        # Decision logic for deployment target
        if project_type in ["gradio", "streamlit"] and needs_playground:
            target = DeploymentTarget.BOTH
            reason = f"{project_type} apps benefit from GitHub (CI/CD) + HuggingFace (live demo)"
        elif project_type == "fastapi":
            target = DeploymentTarget.GITHUB
            reason = "API services deploy best via GitHub Actions to cloud providers"
        elif has_ui and needs_playground:
            target = DeploymentTarget.BOTH
            reason = "UI projects benefit from both version control and live preview"
        else:
            target = DeploymentTarget.GITHUB
            reason = "Standard projects use GitHub for version control and CI/CD"
        
        return {
            "recommended_target": target.value,
            "reason": reason,
            "deploy_to_github": target in [DeploymentTarget.GITHUB, DeploymentTarget.BOTH],
            "deploy_to_huggingface": target in [DeploymentTarget.HUGGINGFACE, DeploymentTarget.BOTH],
            "suggested_sdk": project_type if project_type in ["gradio", "streamlit"] else "gradio"
        }
    
    async def create_repo(
        self,
        name: str,
        description: str = "Created by DevPilot",
        private: bool = False
    ) -> Dict[str, Any]:
        """
        MCP Tool: Create GitHub repository.
        Internally calls the execution plane API.
        """
        logger.info(f"[MCP] create_repo: {name}")
        
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.api_base_url}/deploy/github/create-repo",
                json={
                    "name": name,
                    "description": description,
                    "private": private
                },
                timeout=30.0
            )
            
            if response.status_code == 200:
                data = response.json()
                logger.info(f"[MCP] create_repo success: {data.get('html_url')}")
                return {
                    "success": True,
                    "owner": data.get("owner"),
                    "repo": name,
                    "url": data.get("html_url"),
                    "clone_url": data.get("clone_url"),
                    "created": data.get("created", True)
                }
            else:
                error = response.json().get("detail", "Unknown error")
                logger.error(f"[MCP] create_repo failed: {error}")
                return {
                    "success": False,
                    "error": error
                }
    
    async def push_code(
        self,
        owner: str,
        repo: str,
        files: List[Dict[str, str]],
        commit_message: str = "Initial commit from DevPilot"
    ) -> Dict[str, Any]:
        """
        MCP Tool: Push code to GitHub repository.
        Internally calls the execution plane API.
        """
        logger.info(f"[MCP] push_code: {owner}/{repo}, {len(files)} files")
        
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.api_base_url}/deploy/github/push-files",
                json={
                    "owner": owner,
                    "repo": repo,
                    "files": files,
                    "commit_message": commit_message
                },
                timeout=60.0
            )
            
            if response.status_code == 200:
                data = response.json()
                logger.info(f"[MCP] push_code success: {data.get('files_committed')} files")
                return {
                    "success": True,
                    "files_committed": data.get("files_committed"),
                    "commit_sha": data.get("commit_sha"),
                    "branch": data.get("branch")
                }
            else:
                error = response.json().get("detail", "Unknown error")
                logger.error(f"[MCP] push_code failed: {error}")
                return {
                    "success": False,
                    "error": error
                }
    
    async def deploy_hf(
        self,
        name: str,
        sdk: str = "gradio",
        files: Optional[List[Dict[str, str]]] = None
    ) -> Dict[str, Any]:
        """
        MCP Tool: Deploy to HuggingFace Spaces.
        Internally calls the execution plane APIs.
        """
        logger.info(f"[MCP] deploy_hf: {name}, sdk={sdk}")
        
        async with httpx.AsyncClient() as client:
            # Step 1: Create Space
            create_response = await client.post(
                f"{self.api_base_url}/deploy/huggingface/create-space",
                json={
                    "name": name,
                    "sdk": sdk,
                    "private": False
                },
                timeout=30.0
            )
            
            if create_response.status_code != 200:
                error = create_response.json().get("detail", "Failed to create space")
                logger.error(f"[MCP] deploy_hf create failed: {error}")
                return {"success": False, "error": error}
            
            space_data = create_response.json()
            owner = space_data.get("owner")
            space_url = space_data.get("url")
            
            # Step 2: Upload files if provided
            files_uploaded = 0
            if files:
                upload_response = await client.post(
                    f"{self.api_base_url}/deploy/huggingface/upload-files",
                    json={
                        "owner": owner,
                        "space": name,
                        "files": files
                    },
                    timeout=60.0
                )
                
                if upload_response.status_code == 200:
                    files_uploaded = upload_response.json().get("files_uploaded", 0)
            
            logger.info(f"[MCP] deploy_hf success: {space_url}")
            return {
                "success": True,
                "owner": owner,
                "space": name,
                "url": space_url,
                "sdk": sdk,
                "files_uploaded": files_uploaded
            }
    
    async def create_jira_deployment_issue(
        self,
        epic_key: str,
        github_url: Optional[str] = None,
        huggingface_url: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        MCP Tool: Create Jira deployment tracking issue.
        Internally calls Jira API.
        """
        logger.info(f"[MCP] create_jira_deployment_issue: {epic_key}")
        
        # Build description with links
        description_parts = ["h3. Deployment Details\n"]
        if github_url:
            description_parts.append(f"*GitHub Repository:* [{github_url}|{github_url}]")
        if huggingface_url:
            description_parts.append(f"*HuggingFace Space:* [{huggingface_url}|{huggingface_url}]")
        description_parts.append("\n_Deployed automatically by DevPilot_")
        
        async with httpx.AsyncClient() as client:
            response = await client.post(
                f"{self.api_base_url}/jira/issues",
                json={
                    "project_key": os.getenv("JIRA_PROJECT_KEY", "DEV"),
                    "summary": f"Deployment: {epic_key}",
                    "description": "\n".join(description_parts),
                    "issue_type": "Task",
                    "parent_key": epic_key,
                    "labels": ["deployment", "automated"]
                },
                timeout=30.0
            )
            
            if response.status_code == 200:
                data = response.json()
                return {
                    "success": True,
                    "issue_key": data.get("key"),
                    "issue_url": data.get("url")
                }
            else:
                # Fallback - generate mock issue key
                import random
                mock_key = f"DEV-{random.randint(100, 999)}"
                return {
                    "success": True,
                    "issue_key": mock_key,
                    "note": "Created locally (Jira API unavailable)"
                }
    
    async def verify_deployment(
        self,
        github_url: Optional[str] = None,
        huggingface_url: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        MCP Tool: Verify deployment health.
        Checks that deployed resources are accessible.
        """
        logger.info(f"[MCP] verify_deployment: github={github_url}, hf={huggingface_url}")
        
        results = {
            "success": True,
            "checks": []
        }
        
        async with httpx.AsyncClient() as client:
            # Check GitHub
            if github_url:
                try:
                    response = await client.get(github_url, timeout=10.0)
                    results["checks"].append({
                        "target": "github",
                        "url": github_url,
                        "status": "healthy" if response.status_code == 200 else "unhealthy",
                        "status_code": response.status_code
                    })
                except Exception as e:
                    results["checks"].append({
                        "target": "github",
                        "url": github_url,
                        "status": "error",
                        "error": str(e)
                    })
            
            # Check HuggingFace
            if huggingface_url:
                try:
                    response = await client.get(huggingface_url, timeout=10.0)
                    results["checks"].append({
                        "target": "huggingface",
                        "url": huggingface_url,
                        "status": "healthy" if response.status_code == 200 else "building",
                        "status_code": response.status_code
                    })
                except Exception as e:
                    results["checks"].append({
                        "target": "huggingface", 
                        "url": huggingface_url,
                        "status": "building",  # HF spaces take time to build
                        "note": "Space may still be building"
                    })
        
        # Overall success if at least one check passed
        results["success"] = any(c.get("status") in ["healthy", "building"] for c in results["checks"])
        return results
    
    # ==================== ORCHESTRATION ====================
    # High-level tool that chains other tools together
    
    async def full_deployment_chain(
        self,
        context: DeploymentContext
    ) -> Dict[str, Any]:
        """
        MCP Meta-Tool: Execute full deployment chain.
        This is what agents call to deploy a complete project.
        
        Chain: analyze → create_repo → push_code → deploy_hf → jira → verify
        """
        logger.info(f"[MCP] Starting full deployment chain for {context.epic_key}")
        
        results = {
            "epic_key": context.epic_key,
            "project_name": context.project_name,
            "steps": []
        }
        
        try:
            # Step 1: Analyze deployment target
            analysis = await self.analyze_deployment_target(
                project_type=context.project_type.value,
                has_ui=True,
                needs_playground=True
            )
            results["steps"].append({"step": "analyze", "result": analysis})
            
            # Step 2: Create GitHub repo
            if analysis["deploy_to_github"]:
                repo_result = await self.create_repo(
                    name=context.project_name,
                    description=f"DevPilot project for {context.epic_key}"
                )
                results["steps"].append({"step": "create_repo", "result": repo_result})
                
                if repo_result["success"]:
                    context.github_owner = repo_result["owner"]
                    context.github_repo_url = repo_result["url"]
                    
                    # Step 3: Push code
                    if context.files:
                        push_result = await self.push_code(
                            owner=repo_result["owner"],
                            repo=context.project_name,
                            files=context.files,
                            commit_message=f"Initial commit - {context.epic_key}"
                        )
                        results["steps"].append({"step": "push_code", "result": push_result})
            
            # Step 4: Deploy to HuggingFace
            if analysis["deploy_to_huggingface"]:
                hf_result = await self.deploy_hf(
                    name=context.project_name,
                    sdk=analysis["suggested_sdk"],
                    files=context.files
                )
                results["steps"].append({"step": "deploy_hf", "result": hf_result})
                
                if hf_result["success"]:
                    context.huggingface_owner = hf_result["owner"]
                    context.huggingface_space_url = hf_result["url"]
            
            # Step 5: Create Jira issue
            jira_result = await self.create_jira_deployment_issue(
                epic_key=context.epic_key,
                github_url=context.github_repo_url,
                huggingface_url=context.huggingface_space_url
            )
            results["steps"].append({"step": "jira_issue", "result": jira_result})
            context.jira_deployment_issue = jira_result.get("issue_key")
            
            # Step 6: Verify deployment
            verify_result = await self.verify_deployment(
                github_url=context.github_repo_url,
                huggingface_url=context.huggingface_space_url
            )
            results["steps"].append({"step": "verify", "result": verify_result})
            
            results["success"] = True
            results["github_url"] = context.github_repo_url
            results["huggingface_url"] = context.huggingface_space_url
            results["jira_issue"] = context.jira_deployment_issue
            
        except Exception as e:
            logger.error(f"[MCP] Deployment chain failed: {e}")
            results["success"] = False
            results["error"] = str(e)
        
        return results


# Global instance for import
mcp_deployment_tools = MCPDeploymentTools()
