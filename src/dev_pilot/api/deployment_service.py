"""
Deployment Service
Handles GitHub and HuggingFace deployments using official APIs
"""

import os
import base64
import httpx
from typing import List, Dict, Optional
from dataclasses import dataclass
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

router = APIRouter(prefix="/deploy", tags=["deployment"])

# Get tokens from environment
GITHUB_TOKEN = os.getenv("GITHUB_PERSONAL_ACCESS_TOKEN", "")
HF_TOKEN = os.getenv("HF_TOKEN", "")


class FileToCommit(BaseModel):
    path: str
    content: str


class GitHubCreateRepoRequest(BaseModel):
    name: str
    description: Optional[str] = "Created by DevPilot"
    private: bool = False


class GitHubPushFilesRequest(BaseModel):
    owner: str
    repo: str
    files: List[FileToCommit]
    commit_message: str = "Initial commit from DevPilot"
    branch: str = "main"


class HuggingFaceCreateSpaceRequest(BaseModel):
    name: str
    sdk: str = "gradio"
    private: bool = False


class HuggingFaceUploadFilesRequest(BaseModel):
    owner: str
    space: str
    files: List[FileToCommit]


# ============== GitHub API ==============

@router.post("/github/create-repo")
async def create_github_repo(request: GitHubCreateRepoRequest):
    """Create a new GitHub repository"""
    if not GITHUB_TOKEN:
        raise HTTPException(status_code=500, detail="GITHUB_PERSONAL_ACCESS_TOKEN not configured")
    
    async with httpx.AsyncClient() as client:
        # Get authenticated user
        user_response = await client.get(
            "https://api.github.com/user",
            headers={
                "Authorization": f"token {GITHUB_TOKEN}",
                "Accept": "application/vnd.github.v3+json",
                "User-Agent": "DevPilot"
            }
        )
        
        if user_response.status_code != 200:
            raise HTTPException(status_code=401, detail="Invalid GitHub token")
        
        user_data = user_response.json()
        username = user_data["login"]
        
        # Check if repo exists
        check_response = await client.get(
            f"https://api.github.com/repos/{username}/{request.name}",
            headers={
                "Authorization": f"token {GITHUB_TOKEN}",
                "Accept": "application/vnd.github.v3+json",
                "User-Agent": "DevPilot"
            }
        )
        
        if check_response.status_code == 200:
            existing = check_response.json()
            return {
                "success": True,
                "html_url": existing["html_url"],
                "clone_url": existing["clone_url"],
                "owner": username,
                "repo": request.name,
                "created": False,
                "message": "Repository already exists"
            }
        
        # Create new repo
        create_response = await client.post(
            "https://api.github.com/user/repos",
            headers={
                "Authorization": f"token {GITHUB_TOKEN}",
                "Accept": "application/vnd.github.v3+json",
                "Content-Type": "application/json",
                "User-Agent": "DevPilot"
            },
            json={
                "name": request.name,
                "description": request.description,
                "private": request.private,
                "auto_init": True
            }
        )
        
        if create_response.status_code not in [200, 201]:
            error = create_response.json()
            raise HTTPException(status_code=create_response.status_code, 
                              detail=error.get("message", "Failed to create repository"))
        
        repo_data = create_response.json()
        return {
            "success": True,
            "html_url": repo_data["html_url"],
            "clone_url": repo_data["clone_url"],
            "owner": username,
            "repo": request.name,
            "created": True,
            "message": "Repository created successfully"
        }


@router.post("/github/push-files")
async def push_files_to_github(request: GitHubPushFilesRequest):
    """Push multiple files to a GitHub repository"""
    if not GITHUB_TOKEN:
        raise HTTPException(status_code=500, detail="GITHUB_PERSONAL_ACCESS_TOKEN not configured")
    
    async with httpx.AsyncClient() as client:
        headers = {
            "Authorization": f"token {GITHUB_TOKEN}",
            "Accept": "application/vnd.github.v3+json",
            "User-Agent": "DevPilot"
        }
        
        # Get default branch ref
        ref_response = await client.get(
            f"https://api.github.com/repos/{request.owner}/{request.repo}/git/ref/heads/{request.branch}",
            headers=headers
        )
        
        if ref_response.status_code != 200:
            # Try master branch
            ref_response = await client.get(
                f"https://api.github.com/repos/{request.owner}/{request.repo}/git/ref/heads/master",
                headers=headers
            )
            if ref_response.status_code != 200:
                raise HTTPException(status_code=404, detail="Could not find default branch")
            request.branch = "master"
        
        ref_data = ref_response.json()
        base_sha = ref_data["object"]["sha"]
        
        # Create blobs for each file
        tree_items = []
        for file in request.files:
            blob_response = await client.post(
                f"https://api.github.com/repos/{request.owner}/{request.repo}/git/blobs",
                headers={**headers, "Content-Type": "application/json"},
                json={
                    "content": base64.b64encode(file.content.encode()).decode(),
                    "encoding": "base64"
                }
            )
            
            if blob_response.status_code in [200, 201]:
                blob_data = blob_response.json()
                tree_items.append({
                    "path": file.path,
                    "mode": "100644",
                    "type": "blob",
                    "sha": blob_data["sha"]
                })
        
        if not tree_items:
            raise HTTPException(status_code=500, detail="Failed to create any file blobs")
        
        # Create tree
        tree_response = await client.post(
            f"https://api.github.com/repos/{request.owner}/{request.repo}/git/trees",
            headers={**headers, "Content-Type": "application/json"},
            json={
                "base_tree": base_sha,
                "tree": tree_items
            }
        )
        
        if tree_response.status_code not in [200, 201]:
            raise HTTPException(status_code=500, detail="Failed to create tree")
        
        tree_data = tree_response.json()
        
        # Create commit
        commit_response = await client.post(
            f"https://api.github.com/repos/{request.owner}/{request.repo}/git/commits",
            headers={**headers, "Content-Type": "application/json"},
            json={
                "message": request.commit_message,
                "tree": tree_data["sha"],
                "parents": [base_sha]
            }
        )
        
        if commit_response.status_code not in [200, 201]:
            raise HTTPException(status_code=500, detail="Failed to create commit")
        
        commit_data = commit_response.json()
        
        # Update branch ref
        update_response = await client.patch(
            f"https://api.github.com/repos/{request.owner}/{request.repo}/git/refs/heads/{request.branch}",
            headers={**headers, "Content-Type": "application/json"},
            json={"sha": commit_data["sha"]}
        )
        
        if update_response.status_code != 200:
            raise HTTPException(status_code=500, detail="Failed to update branch reference")
        
        return {
            "success": True,
            "commit_sha": commit_data["sha"],
            "files_committed": len(tree_items),
            "branch": request.branch,
            "message": f"Successfully pushed {len(tree_items)} files"
        }


# ============== HuggingFace API ==============

@router.post("/huggingface/create-space")
async def create_huggingface_space(request: HuggingFaceCreateSpaceRequest):
    """Create a new HuggingFace Space"""
    if not HF_TOKEN:
        raise HTTPException(status_code=500, detail="HF_TOKEN not configured")
    
    async with httpx.AsyncClient() as client:
        # Get authenticated user
        user_response = await client.get(
            "https://huggingface.co/api/whoami-v2",
            headers={"Authorization": f"Bearer {HF_TOKEN}"}
        )
        
        if user_response.status_code != 200:
            raise HTTPException(status_code=401, detail="Invalid HuggingFace token")
        
        user_data = user_response.json()
        username = user_data["name"]
        
        # Check if space exists
        check_response = await client.get(
            f"https://huggingface.co/api/spaces/{username}/{request.name}",
            headers={"Authorization": f"Bearer {HF_TOKEN}"}
        )
        
        if check_response.status_code == 200:
            return {
                "success": True,
                "url": f"https://huggingface.co/spaces/{username}/{request.name}",
                "owner": username,
                "space": request.name,
                "created": False,
                "message": "Space already exists"
            }
        
        # Create new space
        create_response = await client.post(
            "https://huggingface.co/api/repos/create",
            headers={
                "Authorization": f"Bearer {HF_TOKEN}",
                "Content-Type": "application/json"
            },
            json={
                "type": "space",
                "name": request.name,
                "sdk": request.sdk,
                "private": request.private
            }
        )
        
        if create_response.status_code not in [200, 201]:
            error = create_response.json()
            raise HTTPException(status_code=create_response.status_code,
                              detail=error.get("error", "Failed to create space"))
        
        return {
            "success": True,
            "url": f"https://huggingface.co/spaces/{username}/{request.name}",
            "owner": username,
            "space": request.name,
            "sdk": request.sdk,
            "created": True,
            "message": "Space created successfully"
        }


@router.post("/huggingface/upload-files")
async def upload_files_to_huggingface(request: HuggingFaceUploadFilesRequest):
    """Upload files to a HuggingFace Space"""
    if not HF_TOKEN:
        raise HTTPException(status_code=500, detail="HF_TOKEN not configured")
    
    repo_id = f"{request.owner}/{request.space}"
    uploaded_count = 0
    
    async with httpx.AsyncClient() as client:
        for file in request.files:
            # Use the upload API
            try:
                upload_response = await client.put(
                    f"https://huggingface.co/api/spaces/{repo_id}/blob/main/{file.path}",
                    headers={
                        "Authorization": f"Bearer {HF_TOKEN}",
                        "Content-Type": "application/octet-stream"
                    },
                    content=file.content.encode()
                )
                
                if upload_response.status_code in [200, 201]:
                    uploaded_count += 1
            except Exception as e:
                print(f"Failed to upload {file.path}: {e}")
                continue
    
    return {
        "success": uploaded_count > 0,
        "files_uploaded": uploaded_count,
        "total_files": len(request.files),
        "space": repo_id,
        "message": f"Uploaded {uploaded_count}/{len(request.files)} files"
    }


@router.get("/status")
async def get_deployment_status():
    """Check deployment service status and token configuration"""
    return {
        "github_configured": bool(GITHUB_TOKEN),
        "huggingface_configured": bool(HF_TOKEN),
        "status": "ready" if GITHUB_TOKEN and HF_TOKEN else "missing_tokens"
    }
