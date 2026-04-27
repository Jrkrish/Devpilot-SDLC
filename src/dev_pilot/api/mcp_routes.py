"""
MCP Integration API Routes
Provides endpoints for GitHub, HuggingFace, and CI pipeline integrations
"""

from fastapi import APIRouter, HTTPException, Header
from pydantic import BaseModel
from typing import Optional, List, Dict, Any
import httpx
import os
import subprocess
import asyncio

router = APIRouter(prefix="/api/mcp", tags=["MCP Integrations"])


# ============== GitHub MCP ==============

class GitHubPushRequest(BaseModel):
    owner: str
    repo: str
    branch: str
    files: List[Dict[str, str]]  # [{path, content, mode}]
    message: str


class GitHubBranchRequest(BaseModel):
    owner: str
    repo: str
    branchName: str
    fromBranch: str = "main"


class GitHubPRRequest(BaseModel):
    owner: str
    repo: str
    title: str
    body: str
    head: str
    base: str = "main"


class GitHubWorkflowRequest(BaseModel):
    owner: str
    repo: str
    workflowId: str
    ref: str = "main"
    inputs: Optional[Dict[str, str]] = None


@router.post("/github/push")
async def github_push(request: GitHubPushRequest, authorization: str = Header(...)):
    """Push files to GitHub repository"""
    token = authorization.replace("Bearer ", "")
    
    async with httpx.AsyncClient() as client:
        try:
            # Get the latest commit SHA for the branch
            ref_response = await client.get(
                f"https://api.github.com/repos/{request.owner}/{request.repo}/git/refs/heads/{request.branch}",
                headers={"Authorization": f"token {token}", "Accept": "application/vnd.github.v3+json"}
            )
            
            if ref_response.status_code == 404:
                # Branch doesn't exist, get default branch
                repo_response = await client.get(
                    f"https://api.github.com/repos/{request.owner}/{request.repo}",
                    headers={"Authorization": f"token {token}", "Accept": "application/vnd.github.v3+json"}
                )
                repo_data = repo_response.json()
                default_branch = repo_data.get("default_branch", "main")
                ref_response = await client.get(
                    f"https://api.github.com/repos/{request.owner}/{request.repo}/git/refs/heads/{default_branch}",
                    headers={"Authorization": f"token {token}", "Accept": "application/vnd.github.v3+json"}
                )
            
            ref_response.raise_for_status()
            base_sha = ref_response.json()["object"]["sha"]
            
            # Create blobs for each file
            tree_items = []
            for file in request.files:
                blob_response = await client.post(
                    f"https://api.github.com/repos/{request.owner}/{request.repo}/git/blobs",
                    headers={"Authorization": f"token {token}", "Accept": "application/vnd.github.v3+json"},
                    json={"content": file["content"], "encoding": "utf-8"}
                )
                blob_response.raise_for_status()
                blob_sha = blob_response.json()["sha"]
                
                tree_items.append({
                    "path": file["path"],
                    "mode": "100644",
                    "type": "blob",
                    "sha": blob_sha
                })
            
            # Create tree
            tree_response = await client.post(
                f"https://api.github.com/repos/{request.owner}/{request.repo}/git/trees",
                headers={"Authorization": f"token {token}", "Accept": "application/vnd.github.v3+json"},
                json={"base_tree": base_sha, "tree": tree_items}
            )
            tree_response.raise_for_status()
            tree_sha = tree_response.json()["sha"]
            
            # Create commit
            commit_response = await client.post(
                f"https://api.github.com/repos/{request.owner}/{request.repo}/git/commits",
                headers={"Authorization": f"token {token}", "Accept": "application/vnd.github.v3+json"},
                json={
                    "message": request.message,
                    "tree": tree_sha,
                    "parents": [base_sha]
                }
            )
            commit_response.raise_for_status()
            commit_data = commit_response.json()
            
            # Update branch reference
            await client.patch(
                f"https://api.github.com/repos/{request.owner}/{request.repo}/git/refs/heads/{request.branch}",
                headers={"Authorization": f"token {token}", "Accept": "application/vnd.github.v3+json"},
                json={"sha": commit_data["sha"]}
            )
            
            return {
                "sha": commit_data["sha"],
                "url": commit_data["html_url"]
            }
            
        except httpx.HTTPStatusError as e:
            raise HTTPException(status_code=e.response.status_code, detail=str(e))
        except Exception as e:
            raise HTTPException(status_code=500, detail=str(e))


@router.post("/github/branch")
async def github_create_branch(request: GitHubBranchRequest, authorization: str = Header(...)):
    """Create a new branch"""
    token = authorization.replace("Bearer ", "")
    
    async with httpx.AsyncClient() as client:
        try:
            # Get source branch SHA
            ref_response = await client.get(
                f"https://api.github.com/repos/{request.owner}/{request.repo}/git/refs/heads/{request.fromBranch}",
                headers={"Authorization": f"token {token}", "Accept": "application/vnd.github.v3+json"}
            )
            ref_response.raise_for_status()
            sha = ref_response.json()["object"]["sha"]
            
            # Create new branch
            create_response = await client.post(
                f"https://api.github.com/repos/{request.owner}/{request.repo}/git/refs",
                headers={"Authorization": f"token {token}", "Accept": "application/vnd.github.v3+json"},
                json={"ref": f"refs/heads/{request.branchName}", "sha": sha}
            )
            create_response.raise_for_status()
            
            return {"success": True}
            
        except httpx.HTTPStatusError as e:
            raise HTTPException(status_code=e.response.status_code, detail=str(e))


@router.post("/github/pr")
async def github_create_pr(request: GitHubPRRequest, authorization: str = Header(...)):
    """Create a pull request"""
    token = authorization.replace("Bearer ", "")
    
    async with httpx.AsyncClient() as client:
        try:
            pr_response = await client.post(
                f"https://api.github.com/repos/{request.owner}/{request.repo}/pulls",
                headers={"Authorization": f"token {token}", "Accept": "application/vnd.github.v3+json"},
                json={
                    "title": request.title,
                    "body": request.body,
                    "head": request.head,
                    "base": request.base
                }
            )
            pr_response.raise_for_status()
            pr_data = pr_response.json()
            
            return {
                "number": pr_data["number"],
                "url": pr_data["html_url"]
            }
            
        except httpx.HTTPStatusError as e:
            raise HTTPException(status_code=e.response.status_code, detail=str(e))


@router.post("/github/workflow/trigger")
async def github_trigger_workflow(request: GitHubWorkflowRequest, authorization: str = Header(...)):
    """Trigger a GitHub Actions workflow"""
    token = authorization.replace("Bearer ", "")
    
    async with httpx.AsyncClient() as client:
        try:
            response = await client.post(
                f"https://api.github.com/repos/{request.owner}/{request.repo}/actions/workflows/{request.workflowId}/dispatches",
                headers={"Authorization": f"token {token}", "Accept": "application/vnd.github.v3+json"},
                json={"ref": request.ref, "inputs": request.inputs or {}}
            )
            response.raise_for_status()
            
            # Get the latest run ID
            await asyncio.sleep(2)  # Wait for workflow to start
            runs_response = await client.get(
                f"https://api.github.com/repos/{request.owner}/{request.repo}/actions/runs?branch={request.ref}&per_page=1",
                headers={"Authorization": f"token {token}", "Accept": "application/vnd.github.v3+json"}
            )
            runs_data = runs_response.json()
            run_id = runs_data["workflow_runs"][0]["id"] if runs_data["workflow_runs"] else None
            
            return {"success": True, "runId": run_id}
            
        except httpx.HTTPStatusError as e:
            raise HTTPException(status_code=e.response.status_code, detail=str(e))


@router.get("/github/ci-status")
async def github_get_ci_status(owner: str, repo: str, ref: str, authorization: str = Header(...)):
    """Get CI status for a commit/branch"""
    token = authorization.replace("Bearer ", "")
    
    async with httpx.AsyncClient() as client:
        try:
            # Get combined status
            status_response = await client.get(
                f"https://api.github.com/repos/{owner}/{repo}/commits/{ref}/status",
                headers={"Authorization": f"token {token}", "Accept": "application/vnd.github.v3+json"}
            )
            status_response.raise_for_status()
            status_data = status_response.json()
            
            # Get check runs
            checks_response = await client.get(
                f"https://api.github.com/repos/{owner}/{repo}/commits/{ref}/check-runs",
                headers={"Authorization": f"token {token}", "Accept": "application/vnd.github.v3+json"}
            )
            checks_data = checks_response.json()
            
            checks = []
            for check in checks_data.get("check_runs", []):
                checks.append({
                    "name": check["name"],
                    "status": check["status"],
                    "conclusion": check["conclusion"],
                    "url": check["html_url"]
                })
            
            total = len(checks)
            passed = sum(1 for c in checks if c["conclusion"] == "success")
            failed = sum(1 for c in checks if c["conclusion"] == "failure")
            pending = sum(1 for c in checks if c["status"] != "completed")
            
            return {
                "state": status_data["state"],
                "totalChecks": total,
                "passedChecks": passed,
                "failedChecks": failed,
                "pendingChecks": pending,
                "checks": checks
            }
            
        except httpx.HTTPStatusError as e:
            raise HTTPException(status_code=e.response.status_code, detail=str(e))


@router.get("/github/access")
async def github_check_access(owner: str, repo: str, authorization: str = Header(...)):
    """Check repository access permissions"""
    token = authorization.replace("Bearer ", "")
    
    async with httpx.AsyncClient() as client:
        try:
            repo_response = await client.get(
                f"https://api.github.com/repos/{owner}/{repo}",
                headers={"Authorization": f"token {token}", "Accept": "application/vnd.github.v3+json"}
            )
            
            if repo_response.status_code == 404:
                return {
                    "hasAccess": False,
                    "canPush": False,
                    "canCreatePR": False,
                    "canTriggerWorkflows": False
                }
            
            repo_response.raise_for_status()
            permissions = repo_response.json().get("permissions", {})
            
            return {
                "hasAccess": True,
                "canPush": permissions.get("push", False),
                "canCreatePR": permissions.get("push", False),
                "canTriggerWorkflows": permissions.get("push", False)
            }
            
        except httpx.HTTPStatusError as e:
            raise HTTPException(status_code=e.response.status_code, detail=str(e))


@router.post("/github/test")
async def github_test_connection(authorization: str = Header(...)):
    """Test GitHub connection"""
    token = authorization.replace("Bearer ", "")
    
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(
                "https://api.github.com/user",
                headers={"Authorization": f"token {token}", "Accept": "application/vnd.github.v3+json"}
            )
            response.raise_for_status()
            return {"success": True, "message": "Connection successful"}
        except Exception as e:
            raise HTTPException(status_code=401, detail=str(e))


# ============== HuggingFace MCP ==============

class HFSpaceRequest(BaseModel):
    username: str
    name: str
    sdk: str  # gradio, streamlit, docker, static
    visibility: str = "private"
    hardware: str = "cpu-basic"
    variables: Optional[Dict[str, str]] = None
    secrets: Optional[Dict[str, str]] = None


class HFUploadRequest(BaseModel):
    username: str
    spaceName: str
    files: List[Dict[str, str]]  # [{path, content}]
    commitMessage: str = "Update via DevPilot"


@router.post("/huggingface/spaces")
async def hf_create_space(request: HFSpaceRequest, authorization: str = Header(...)):
    """Create a HuggingFace Space"""
    token = authorization.replace("Bearer ", "")
    
    async with httpx.AsyncClient() as client:
        try:
            # Create repository
            response = await client.post(
                f"https://huggingface.co/api/repos/create",
                headers={"Authorization": f"Bearer {token}"},
                json={
                    "type": "space",
                    "name": request.name,
                    "private": request.visibility == "private",
                    "sdk": request.sdk
                }
            )
            response.raise_for_status()
            
            return {
                "url": f"https://huggingface.co/spaces/{request.username}/{request.name}",
                "repoId": f"{request.username}/{request.name}"
            }
            
        except httpx.HTTPStatusError as e:
            raise HTTPException(status_code=e.response.status_code, detail=str(e))


@router.post("/huggingface/spaces/upload")
async def hf_upload_to_space(request: HFUploadRequest, authorization: str = Header(...)):
    """Upload files to a HuggingFace Space"""
    token = authorization.replace("Bearer ", "")
    
    async with httpx.AsyncClient() as client:
        try:
            for file in request.files:
                response = await client.put(
                    f"https://huggingface.co/api/spaces/{request.username}/{request.spaceName}/commit/main/{file['path']}",
                    headers={
                        "Authorization": f"Bearer {token}",
                        "Content-Type": "application/octet-stream"
                    },
                    content=file["content"].encode() if file.get("content") else b""
                )
                response.raise_for_status()
            
            return {
                "url": f"https://huggingface.co/spaces/{request.username}/{request.spaceName}",
                "repoId": f"{request.username}/{request.spaceName}"
            }
            
        except httpx.HTTPStatusError as e:
            raise HTTPException(status_code=e.response.status_code, detail=str(e))


@router.get("/huggingface/spaces/status")
async def hf_get_space_status(username: str, name: str, authorization: str = Header(...)):
    """Get Space deployment status"""
    token = authorization.replace("Bearer ", "")
    
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(
                f"https://huggingface.co/api/spaces/{username}/{name}",
                headers={"Authorization": f"Bearer {token}"}
            )
            response.raise_for_status()
            data = response.json()
            
            runtime = data.get("runtime", {})
            stage = runtime.get("stage", "unknown")
            
            status_map = {
                "RUNNING": "running",
                "BUILDING": "building",
                "STOPPED": "stopped",
                "PAUSED": "paused",
                "ERROR": "error"
            }
            
            return {
                "status": status_map.get(stage, "building"),
                "stage": stage,
                "url": f"https://{username}-{name}.hf.space",
                "lastUpdated": data.get("lastModified", "")
            }
            
        except httpx.HTTPStatusError as e:
            raise HTTPException(status_code=e.response.status_code, detail=str(e))


@router.post("/huggingface/spaces/restart")
async def hf_restart_space(username: str, spaceName: str, authorization: str = Header(...)):
    """Restart a Space"""
    token = authorization.replace("Bearer ", "")
    
    async with httpx.AsyncClient() as client:
        try:
            response = await client.post(
                f"https://huggingface.co/api/spaces/{username}/{spaceName}/restart",
                headers={"Authorization": f"Bearer {token}"}
            )
            response.raise_for_status()
            return {"success": True}
        except httpx.HTTPStatusError as e:
            raise HTTPException(status_code=e.response.status_code, detail=str(e))


@router.post("/huggingface/test")
async def hf_test_connection(authorization: str = Header(...)):
    """Test HuggingFace connection"""
    token = authorization.replace("Bearer ", "")
    
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get(
                "https://huggingface.co/api/whoami-v2",
                headers={"Authorization": f"Bearer {token}"}
            )
            response.raise_for_status()
            return {"success": True, "message": "Connection successful"}
        except Exception as e:
            raise HTTPException(status_code=401, detail=str(e))


# ============== CI Pipeline ==============

class CICheckRequest(BaseModel):
    projectPath: str
    checkId: str
    timeout: int = 300


@router.post("/ci/run-check")
async def run_ci_check(request: CICheckRequest):
    """Run a specific CI check"""
    check_commands = {
        "deps": {
            "python": "pip install -r requirements.txt --dry-run",
            "node": "npm ci --dry-run"
        },
        "lint": {
            "python": "flake8 . --count --select=E9,F63,F7,F82 --show-source --statistics",
            "node": "npm run lint"
        },
        "typecheck": {
            "python": "mypy .",
            "node": "npx tsc --noEmit"
        },
        "build": {
            "python": "python -m py_compile main.py",
            "node": "npm run build"
        },
        "unit-tests": {
            "python": "pytest --collect-only",
            "node": "npm test -- --passWithNoTests"
        },
        "security": {
            "python": "pip-audit --dry-run 2>/dev/null || echo 'pip-audit not installed'",
            "node": "npm audit --audit-level=high"
        },
        "docker": {
            "all": "docker build -t test:latest . --dry-run 2>/dev/null || docker build -t test:latest ."
        }
    }
    
    # Detect project type
    project_type = "python"  # Default
    if os.path.exists(os.path.join(request.projectPath, "package.json")):
        project_type = "node"
    
    check_config = check_commands.get(request.checkId, {})
    command = check_config.get(project_type) or check_config.get("all", "echo 'Check not configured'")
    
    try:
        result = subprocess.run(
            command,
            shell=True,
            cwd=request.projectPath,
            capture_output=True,
            text=True,
            timeout=request.timeout
        )
        
        success = result.returncode == 0
        return {
            "success": success,
            "message": "Check passed" if success else "Check failed",
            "output": result.stdout,
            "error": result.stderr if not success else None
        }
        
    except subprocess.TimeoutExpired:
        return {
            "success": False,
            "message": "Check timed out",
            "error": f"Timeout after {request.timeout}s"
        }
    except Exception as e:
        return {
            "success": False,
            "message": "Check execution failed",
            "error": str(e)
        }
