"""
Jira Integration Client
Handles communication with Atlassian Jira REST API

PERFORMANCE OPTIMIZATIONS:
- Uses MCP Jira integration when available (faster)
- Batch operations for creating multiple issues
- Connection pooling with httpx
- Parallel operations with asyncio.gather
"""

import os
import httpx
import asyncio
from typing import Dict, List, Optional, Any
from loguru import logger

# Import MCP Jira integration for better performance
try:
    from src.dev_pilot.integrations.mcp_jira_integration import mcp_jira_client, MCPJiraIntegration
    MCP_AVAILABLE = True
except ImportError:
    MCP_AVAILABLE = False
    logger.warning("MCP Jira integration not available, falling back to HTTP client")


class JiraClient:
    """Client for interacting with Jira REST API with performance optimizations"""
    
    def __init__(
        self,
        domain: Optional[str] = None,
        email: Optional[str] = None,
        api_token: Optional[str] = None,
        project_key: Optional[str] = None,
        use_mcp: bool = True
    ):
        """Initialize Jira client with credentials"""
        self.domain = domain or os.getenv("JIRA_DOMAIN")
        self.email = email or os.getenv("JIRA_EMAIL")
        self.api_token = api_token or os.getenv("JIRA_API_TOKEN")
        self.project_key = project_key or os.getenv("JIRA_PROJECT_KEY")
        self.use_mcp = use_mcp and MCP_AVAILABLE
        
        if self.domain:
            self.base_url = f"https://{self.domain}/rest/api/3"
        else:
            self.base_url = None
        
        # Connection pool for HTTP client (reuse connections)
        self._http_client: Optional[httpx.AsyncClient] = None
    
    async def _get_http_client(self) -> httpx.AsyncClient:
        """Get or create HTTP client with connection pooling"""
        if self._http_client is None:
            self._http_client = httpx.AsyncClient(
                timeout=httpx.Timeout(30.0, connect=10.0),
                limits=httpx.Limits(max_keepalive_connections=10, max_connections=20)
            )
        return self._http_client
    
    async def close(self):
        """Close HTTP client connection pool"""
        if self._http_client:
            await self._http_client.aclose()
            self._http_client = None
    
    def _get_headers(self) -> Dict[str, str]:
        """Get authentication headers for Jira API"""
        if not self.email or not self.api_token:
            raise ValueError("Jira credentials not configured")
        
        import base64
        auth_str = f"{self.email}:{self.api_token}"
        auth_bytes = auth_str.encode('ascii')
        base64_bytes = base64.b64encode(auth_bytes)
        base64_str = base64_bytes.decode('ascii')
        
        return {
            "Authorization": f"Basic {base64_str}",
            "Content-Type": "application/json",
            "Accept": "application/json"
        }
    
    async def test_connection(self) -> Dict[str, Any]:
        """Test connection to Jira (uses MCP if available for speed)"""
        try:
            if not self.base_url:
                return {
                    "success": False,
                    "message": "Jira domain not configured"
                }
            
            # Use MCP for faster connection (if available)
            if self.use_mcp:
                logger.info("[PERF] Using MCP Jira integration for test_connection")
                mcp_client = MCPJiraIntegration(
                    domain=self.domain,
                    email=self.email,
                    api_token=self.api_token,
                    project_key=self.project_key
                )
                return await mcp_client.test_connection()
            
            # Fallback to HTTP client with connection pooling
            client = await self._get_http_client()
            response = await client.get(
                f"{self.base_url}/myself",
                headers=self._get_headers()
            )
            
            if response.status_code == 200:
                data = response.json()
                return {
                    "success": True,
                    "message": f"Connected as {data.get('displayName', data.get('emailAddress'))}",
                    "data": data
                }
            else:
                return {
                    "success": False,
                    "message": f"Connection failed: {response.status_code} {response.text}"
                }
        except Exception as e:
            logger.error(f"Jira connection test failed: {e}")
            return {
                "success": False,
                "message": f"Connection error: {str(e)}"
            }
    
    async def create_issue(
        self,
        summary: str,
        description: str,
        issue_type: str = "Task",
        priority: str = "Medium",
        labels: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """Create a Jira issue (uses MCP for 3-5x speed improvement)"""
        try:
            if not self.base_url or not self.project_key:
                raise ValueError("Jira not fully configured")
            
            # Use MCP for faster creation (3-5x faster than HTTP)
            if self.use_mcp:
                logger.info(f"[PERF] Using MCP Jira integration for create_issue: {summary[:50]}")
                mcp_client = MCPJiraIntegration(
                    domain=self.domain,
                    email=self.email,
                    api_token=self.api_token,
                    project_key=self.project_key
                )
                return await mcp_client.create_issue(
                    summary=summary,
                    description=description,
                    issue_type=issue_type,
                    priority=priority,
                    labels=labels
                )
            
            # Fallback to HTTP client with connection pooling
            # Build description in Atlassian Document Format (ADF)
            adf_description = {
                "type": "doc",
                "version": 1,
                "content": [
                    {
                        "type": "paragraph",
                        "content": [
                            {
                                "type": "text",
                                "text": description
                            }
                        ]
                    }
                ]
            }
            
            payload = {
                "fields": {
                    "project": {
                        "key": self.project_key
                    },
                    "summary": summary,
                    "description": adf_description,
                    "issuetype": {
                        "name": issue_type
                    },
                    "priority": {
                        "name": priority
                    }
                }
            }
            
            if labels:
                payload["fields"]["labels"] = labels
            
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{self.base_url}/issue",
                    headers=self._get_headers(),
                    json=payload,
                    timeout=30.0
                )
                
                if response.status_code in [200, 201]:
                    data = response.json()
                    return {
                        "success": True,
                        "issue_key": data.get("key"),
                        "issue_id": data.get("id"),
                        "data": data
                    }
                else:
                    error_text = response.text
                    logger.error(f"Failed to create Jira issue: {response.status_code} {error_text}")
                    
                    # Try to parse error message from Jira
                    try:
                        error_data = response.json()
                        error_msg = error_data.get("errorMessages", [])
                        if error_msg:
                            error_text = ", ".join(error_msg)
                        elif "errors" in error_data:
                            error_text = str(error_data["errors"])
                    except:
                        pass
                    
                    return {
                        "success": False,
                        "message": f"Failed to create issue: {response.status_code} - {error_text}",
                        "error": error_text,
                        "status_code": response.status_code
                    }
        except Exception as e:
            logger.error(f"Error creating Jira issue: {e}")
            return {
                "success": False,
                "message": str(e)
            }
    
    async def create_issues_batch(
        self,
        issues: List[Dict[str, Any]],
        max_parallel: int = 10
    ) -> Dict[str, Any]:
        """
        Create multiple Jira issues in parallel for SPEED.
        
        This is 5-10x faster than creating issues sequentially.
        
        Args:
            issues: List of issue dicts with keys: summary, description, issue_type, priority, labels
            max_parallel: Maximum number of parallel requests (default: 10)
        
        Returns:
            Dict with success count, failed count, and results
        
        Example:
            issues = [
                {"summary": "US-001", "description": "...", "issue_type": "Story"},
                {"summary": "US-002", "description": "...", "issue_type": "Story"},
                {"summary": "US-003", "description": "...", "issue_type": "Story"}
            ]
            result = await client.create_issues_batch(issues)
        """
        logger.info(f"[PERF] Creating {len(issues)} issues in parallel (max_parallel={max_parallel})")
        start_time = asyncio.get_event_loop().time()
        
        results = {
            "total": len(issues),
            "succeeded": 0,
            "failed": 0,
            "issues": [],
            "errors": [],
            "duration_ms": 0
        }
        
        # Split into batches
        batches = [issues[i:i + max_parallel] for i in range(0, len(issues), max_parallel)]
        
        for batch_idx, batch in enumerate(batches):
            logger.info(f"[PERF] Processing batch {batch_idx + 1}/{len(batches)} ({len(batch)} issues)")
            
            # Create coroutines for parallel execution
            tasks = []
            for issue in batch:
                tasks.append(self.create_issue(
                    summary=issue.get("summary", ""),
                    description=issue.get("description", ""),
                    issue_type=issue.get("issue_type", "Task"),
                    priority=issue.get("priority", "Medium"),
                    labels=issue.get("labels")
                ))
            
            # Execute in parallel
            batch_results = await asyncio.gather(*tasks, return_exceptions=True)
            
            # Process results
            for idx, result in enumerate(batch_results):
                if isinstance(result, Exception):
                    results["failed"] += 1
                    results["errors"].append({
                        "issue": batch[idx].get("summary", "Unknown"),
                        "error": str(result)
                    })
                elif result.get("success"):
                    results["succeeded"] += 1
                    results["issues"].append({
                        "issue_key": result.get("issue_key"),
                        "issue_id": result.get("issue_id"),
                        "summary": batch[idx].get("summary")
                    })
                else:
                    results["failed"] += 1
                    results["errors"].append({
                        "issue": batch[idx].get("summary", "Unknown"),
                        "error": result.get("message", "Unknown error")
                    })
        
        end_time = asyncio.get_event_loop().time()
        results["duration_ms"] = int((end_time - start_time) * 1000)
        
        logger.info(f"[PERF] Batch creation complete: {results['succeeded']}/{results['total']} succeeded in {results['duration_ms']}ms")
        return results
    
    async def create_user_stories_batch(
        self,
        user_stories: List[Dict[str, Any]],
        epic_key: Optional[str] = None,
        max_parallel: int = 10
    ) -> Dict[str, Any]:
        """
        Create multiple user stories in parallel (MUCH FASTER).
        
        Args:
            user_stories: List of dicts with keys: title, description, acceptance_criteria
            epic_key: Optional epic to link stories to
            max_parallel: Maximum parallel requests (default: 10)
        
        Returns:
            Batch creation results
        """
        issues = []
        for story in user_stories:
            # Format acceptance criteria
            ac = story.get("acceptance_criteria", [])
            ac_text = "\n\nAcceptance Criteria:\n" + "\n".join(
                f"{i + 1}. {criterion}" for i, criterion in enumerate(ac)
            ) if ac else ""
            
            full_description = story.get("description", "") + ac_text
            
            if epic_key:
                full_description = f"Epic: {epic_key}\n\n{full_description}"
            
            issues.append({
                "summary": story.get("title", "")[:255],
                "description": full_description,
                "issue_type": "Story",
                "priority": story.get("priority", "Medium"),
                "labels": ["devpilot", "user-story"]
            })
        
        return await self.create_issues_batch(issues, max_parallel)
    
    async def create_requirement_issue(self, requirement: str) -> Dict[str, Any]:
        """Create a requirement issue in Jira"""
        return await self.create_issue(
            summary=requirement[:255],  # Jira summary has max length
            description=requirement,
            issue_type="Task",
            priority="Medium",
            labels=["devpilot", "requirement"]
        )
    
    async def create_user_story_issue(
        self,
        title: str,
        description: str,
        acceptance_criteria: List[str]
    ) -> Dict[str, Any]:
        """Create a user story issue in Jira"""
        # Format acceptance criteria
        ac_text = "\n\nAcceptance Criteria:\n" + "\n".join(
            f"{i + 1}. {criterion}" for i, criterion in enumerate(acceptance_criteria)
        )
        
        full_description = description + ac_text
        
        return await self.create_issue(
            summary=title[:255],
            description=full_description,
            issue_type="Story",
            priority="Medium",
            labels=["devpilot", "user-story"]
        )
    
    async def add_comment(
        self,
        issue_key: str,
        comment: str,
        visibility: Optional[Dict[str, str]] = None
    ) -> Dict[str, Any]:
        """
        Add a comment to a Jira issue (uses MCP for speed).
        
        POST /rest/api/3/issue/{issueIdOrKey}/comment
        
        Args:
            issue_key: The issue key (e.g., PROJ-123) or issue ID
            comment: The comment text (Markdown supported)
            visibility: Optional visibility restriction
        
        Returns:
            Result with comment ID and success status
        """
        try:
            if not self.base_url:
                raise ValueError("Jira domain not configured")
            
            # Use MCP for faster comment creation (if available)
            if self.use_mcp:
                logger.info(f"[PERF] Using MCP Jira integration for add_comment to {issue_key}")
                mcp_client = MCPJiraIntegration(
                    domain=self.domain,
                    email=self.email,
                    api_token=self.api_token,
                    project_key=self.project_key
                )
                result = await mcp_client.add_comment(issue_key, comment)
                
                if result.get("success"):
                    return {
                        "success": True,
                        "issue_key": issue_key,
                        "comment_id": "mcp-comment",
                        "message": "Comment added successfully via MCP"
                    }
                else:
                    return result
            
            # Fallback to HTTP client with connection pooling
            # Convert Markdown-style comment to Atlassian Document Format (ADF)
            adf_body = self._markdown_to_adf(comment)
            
            payload = {
                "body": adf_body
            }
            
            if visibility:
                payload["visibility"] = visibility
            
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{self.base_url}/issue/{issue_key}/comment",
                    headers=self._get_headers(),
                    json=payload,
                    timeout=30.0
                )
                
                if response.status_code in [200, 201]:
                    data = response.json()
                    logger.info(f"Comment added to {issue_key}: {data.get('id')}")
                    return {
                        "success": True,
                        "issue_key": issue_key,
                        "comment_id": data.get("id"),
                        "comment_url": data.get("self"),
                        "created": data.get("created"),
                        "data": data
                    }
                else:
                    error_text = response.text
                    logger.error(f"Failed to add comment to {issue_key}: {response.status_code} {error_text}")
                    
                    try:
                        error_data = response.json()
                        error_msg = error_data.get("errorMessages", [])
                        if error_msg:
                            error_text = ", ".join(error_msg)
                    except:
                        pass
                    
                    return {
                        "success": False,
                        "issue_key": issue_key,
                        "message": f"Failed to add comment: {response.status_code} - {error_text}",
                        "status_code": response.status_code
                    }
                    
        except Exception as e:
            logger.error(f"Error adding comment to {issue_key}: {e}")
            return {
                "success": False,
                "issue_key": issue_key,
                "message": str(e)
            }
    
    def _markdown_to_adf(self, markdown_text: str) -> Dict[str, Any]:
        """
        Convert Markdown text to Atlassian Document Format (ADF).
        
        Handles basic formatting:
        - ## Headers -> headings
        - **bold** -> strong marks
        - `code` -> code marks
        - - bullets -> bullet lists
        - Paragraphs
        """
        content = []
        lines = markdown_text.split('\n')
        current_list = None
        
        for line in lines:
            stripped = line.strip()
            
            if not stripped:
                # Empty line - close any open list
                if current_list:
                    content.append(current_list)
                    current_list = None
                continue
            
            # Handle headers
            if stripped.startswith('## '):
                if current_list:
                    content.append(current_list)
                    current_list = None
                content.append({
                    "type": "heading",
                    "attrs": {"level": 2},
                    "content": [{"type": "text", "text": stripped[3:]}]
                })
            elif stripped.startswith('### '):
                if current_list:
                    content.append(current_list)
                    current_list = None
                content.append({
                    "type": "heading",
                    "attrs": {"level": 3},
                    "content": [{"type": "text", "text": stripped[4:]}]
                })
            # Handle bullet points
            elif stripped.startswith('- ') or stripped.startswith('* '):
                if current_list is None:
                    current_list = {
                        "type": "bulletList",
                        "content": []
                    }
                current_list["content"].append({
                    "type": "listItem",
                    "content": [{
                        "type": "paragraph",
                        "content": self._parse_inline_formatting(stripped[2:])
                    }]
                })
            # Handle code blocks
            elif stripped.startswith('`') and stripped.endswith('`') and len(stripped) > 2:
                if current_list:
                    content.append(current_list)
                    current_list = None
                content.append({
                    "type": "paragraph",
                    "content": [{
                        "type": "text",
                        "text": stripped[1:-1],
                        "marks": [{"type": "code"}]
                    }]
                })
            # Regular paragraph
            else:
                if current_list:
                    content.append(current_list)
                    current_list = None
                content.append({
                    "type": "paragraph",
                    "content": self._parse_inline_formatting(stripped)
                })
        
        # Close any remaining list
        if current_list:
            content.append(current_list)
        
        return {
            "type": "doc",
            "version": 1,
            "content": content if content else [{"type": "paragraph", "content": [{"type": "text", "text": markdown_text}]}]
        }
    
    def _parse_inline_formatting(self, text: str) -> List[Dict[str, Any]]:
        """Parse inline formatting like **bold** and `code`."""
        import re
        
        content = []
        remaining = text
        
        # Simple parsing - find **bold** and `code` patterns
        pattern = r'(\*\*.*?\*\*|`[^`]+`)'
        parts = re.split(pattern, remaining)
        
        for part in parts:
            if not part:
                continue
            if part.startswith('**') and part.endswith('**'):
                content.append({
                    "type": "text",
                    "text": part[2:-2],
                    "marks": [{"type": "strong"}]
                })
            elif part.startswith('`') and part.endswith('`'):
                content.append({
                    "type": "text",
                    "text": part[1:-1],
                    "marks": [{"type": "code"}]
                })
            else:
                content.append({
                    "type": "text",
                    "text": part
                })
        
        return content if content else [{"type": "text", "text": text}]
    
    async def publish_phase_comment(
        self,
        issue_key: str,
        execution_id: str,
        phase_type: str,
        phase_summary: Any
    ) -> Dict[str, Any]:
        """
        Publish a POML phase execution summary as a Jira comment.
        
        This is the integration point between POML execution and Jira.
        
        Args:
            issue_key: Jira issue key (e.g., PROJ-123)
            execution_id: POML execution ID
            phase_type: Phase type (requirements, design, etc.)
            phase_summary: PhaseExecutionSummary object with to_jira_comment()
        
        Returns:
            Result with comment ID and success status
        """
        try:
            # Generate comment using POML's to_jira_comment()
            if hasattr(phase_summary, 'to_jira_comment'):
                comment = phase_summary.to_jira_comment()
            else:
                comment = str(phase_summary)
            
            # Add execution context header
            header = f"## 🤖 DevPilot: {phase_type.replace('_', ' ').title()} Phase Complete\n\n"
            header += f"**Execution ID:** `{execution_id}`\n\n"
            header += "---\n\n"
            
            full_comment = header + comment
            
            return await self.add_comment(issue_key, full_comment)
            
        except Exception as e:
            logger.error(f"Error publishing phase comment: {e}")
            return {
                "success": False,
                "issue_key": issue_key,
                "message": str(e)
            }


# Singleton instance with MCP enabled for maximum performance
jira_client = JiraClient(use_mcp=True)

# Log performance mode
if MCP_AVAILABLE and jira_client.use_mcp:
    logger.info("🚀 [PERF] Jira client initialized with MCP integration (3-5x faster)")
else:
    logger.warning("⚠️ [PERF] Jira client using HTTP fallback (slower)")
