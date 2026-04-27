"""
Jira Workflow Service
Central service for all Jira SDLC operations using MCP-Atlassian or direct HTTP fallback
"""

import os
import json
import asyncio
from typing import Dict, List, Optional, Any
from dataclasses import dataclass, asdict
from enum import Enum
from loguru import logger

# MCP SDK imports
try:
    from mcp.client.stdio import stdio_client, StdioServerParameters
    from mcp.client.session import ClientSession
    MCP_AVAILABLE = True
except ImportError:
    MCP_AVAILABLE = False
    logger.warning("MCP SDK not available, some features may be limited")

# Import JiraClient for direct HTTP fallback
try:
    from src.dev_pilot.integrations.jira_client import JiraClient
    JIRA_CLIENT_AVAILABLE = True
except ImportError:
    JIRA_CLIENT_AVAILABLE = False
    logger.warning("JiraClient not available for HTTP fallback")


class IssueType(Enum):
    """Jira issue types for SDLC workflow"""
    EPIC = "Epic"
    STORY = "Story"  # Story type allows parent linkage to Epics in team-managed projects
    TASK = "Task"
    SUBTASK = "Subtask"  # Team-managed projects use "Subtask" (not "Sub-task")
    BUG = "Bug"


class DevPilotLabels:
    """Standard labels for DevPilot tracking and idempotency"""
    PREFIX = "devpilot"
    PHASE_REQUIREMENTS = "phase:requirements"
    PHASE_USER_STORIES = "phase:user_stories"
    PHASE_DESIGN = "phase:design"
    PHASE_DEVELOPMENT = "phase:development"
    PHASE_TESTING = "phase:testing"
    PHASE_SECURITY = "phase:security"
    PHASE_DEPLOYMENT = "phase:deployment"
    
    @classmethod
    def for_phase(cls, phase: str) -> str:
        return f"phase:{phase}"
    
    @classmethod
    def for_execution(cls, execution_id: str) -> str:
        return f"exec:{execution_id[:8]}"


class JiraStatus(Enum):
    """Standard Jira statuses for workflow triggers"""
    TO_DO = "To Do"
    IN_PROGRESS = "In Progress"
    IN_REVIEW = "In Review"
    CODE_REVIEW = "Code Review"
    TESTING = "Testing"
    DONE = "Done"
    BLOCKED = "Blocked"
    
    # Status triggers for phases
    REQUIREMENTS_DONE = "Requirements Done"
    STORIES_READY = "Stories Ready"
    DESIGN_COMPLETE = "Design Complete"
    DEV_COMPLETE = "Development Complete"
    QA_PASSED = "QA Passed"
    READY_FOR_DEPLOY = "Ready for Deploy"


class WorkflowPhase(Enum):
    """SDLC workflow phases"""
    REQUIREMENTS = "requirements"
    USER_STORIES = "user_stories"
    DESIGN = "design"
    DEVELOPMENT = "development"
    TESTING = "testing"
    SECURITY = "security"
    DEPLOYMENT = "deployment"


@dataclass
class JiraIssue:
    """Represents a Jira issue"""
    key: str
    summary: str
    description: str
    issue_type: str
    status: str
    project_key: str
    parent_key: Optional[str] = None
    labels: Optional[List[str]] = None
    priority: Optional[str] = None
    assignee: Optional[str] = None
    story_points: Optional[int] = None
    acceptance_criteria: Optional[str] = None


class JiraWorkflowService:
    """
    Central service for Jira SDLC workflow operations.
    Uses direct HTTP REST API calls (Jira Cloud v3).
    """
    
    def __init__(self, use_http_fallback: bool = True):
        self.jira_url = os.getenv("JIRA_DOMAIN", "")
        self.jira_email = os.getenv("JIRA_EMAIL", "")
        self.jira_api_token = os.getenv("JIRA_API_TOKEN", "")
        self.project_key = os.getenv("JIRA_PROJECT_KEY", "DEV")
        self.mcp_exe_path = os.getenv(
            "MCP_ATLASSIAN_EXE",
            r"C:\Users\Fyzal\AppData\Roaming\Python\Python312\Scripts\mcp-atlassian.exe"
        )
        self.use_http_fallback = use_http_fallback
        self._http_client: Optional[JiraClient] = None
        
        if self.jira_url and not self.jira_url.startswith("http"):
            self.jira_url = f"https://{self.jira_url}"
        
        # Initialize HTTP client (direct REST API — fast and reliable)
        if JIRA_CLIENT_AVAILABLE:
            self._http_client = JiraClient(
                domain=self.jira_url.replace("https://", "").replace("http://", "") if self.jira_url else None,
                email=self.jira_email,
                api_token=self.jira_api_token,
                project_key=self.project_key,
                use_mcp=False  # Use direct HTTP for reliability
            )
            logger.info("[PERF] JiraWorkflowService initialized with direct HTTP (fast)")
    
    async def _call_mcp_tool(self, tool_name: str, arguments: Dict[str, Any]) -> Dict[str, Any]:
        """Execute an MCP tool on the Atlassian server"""
        if not MCP_AVAILABLE:
            return {"success": False, "error": "MCP SDK not available"}
        
        try:
            server_params = StdioServerParameters(
                command=self.mcp_exe_path,
                args=[],
                env={
                    "JIRA_URL": self.jira_url,
                    "JIRA_USERNAME": self.jira_email,
                    "JIRA_API_TOKEN": self.jira_api_token,
                }
            )
            
            async with stdio_client(server_params) as (read, write):
                async with ClientSession(read, write) as session:
                    await session.initialize()
                    result = await session.call_tool(tool_name, arguments=arguments)
                    
                    if result.isError:
                        error_msg = result.content[0].text if result.content else "Unknown error"
                        return {"success": False, "error": error_msg}
                    
                    content = result.content[0].text if result.content else "{}"
                    try:
                        data = json.loads(content)
                    except json.JSONDecodeError:
                        data = content
                    
                    return {"success": True, "data": data}
                    
        except Exception as e:
            logger.error(f"MCP tool call failed: {e}")
            return {"success": False, "error": str(e)}
    
    # ==================== HTTP Fallback Helpers ====================

    async def _http_get(self, path: str) -> Dict[str, Any]:
        """Make an authenticated GET request to the Jira REST API via the HTTP client."""
        if not self._http_client or not self._http_client.base_url:
            return {"success": False, "error": "HTTP Jira client not configured"}
        try:
            client = await self._http_client._get_http_client()
            response = await client.get(
                f"{self._http_client.base_url}{path}",
                headers=self._http_client._get_headers(),
            )
            if response.status_code == 200:
                return {"success": True, "data": response.json()}
            else:
                return {"success": False, "error": f"HTTP {response.status_code}: {response.text}"}
        except Exception as e:
            return {"success": False, "error": f"HTTP fallback error: {e}"}

    async def _http_post(self, path: str, payload: Dict[str, Any]) -> Dict[str, Any]:
        """Make an authenticated POST request to the Jira REST API via the HTTP client."""
        if not self._http_client or not self._http_client.base_url:
            return {"success": False, "error": "HTTP Jira client not configured"}
        try:
            client = await self._http_client._get_http_client()
            response = await client.post(
                f"{self._http_client.base_url}{path}",
                headers=self._http_client._get_headers(),
                json=payload,
            )
            if response.status_code in (200, 201, 204):
                try:
                    data = response.json() if response.text.strip() else {}
                except Exception:
                    data = {}
                return {"success": True, "data": data}
            else:
                return {"success": False, "error": f"HTTP {response.status_code}: {response.text}"}
        except Exception as e:
            return {"success": False, "error": f"HTTP POST fallback error: {e}"}

    # ==================== Core CRUD Operations ====================
    
    async def get_issue(self, issue_key: str) -> Dict[str, Any]:
        """Get a Jira issue by key via direct HTTP REST API"""
        http_result = await self._http_get(f"/issue/{issue_key}")
        if http_result.get("success"):
            data = http_result["data"]
            fields = data.get("fields", {})
            return {
                "success": True,
                "data": {
                    "key": data.get("key", issue_key),
                    "summary": fields.get("summary", ""),
                    "description": fields.get("description"),
                    "status": fields.get("status", {}),
                    "issuetype": fields.get("issuetype", {}),
                },
            }
        return http_result
    
    async def create_issue(
        self,
        summary: str,
        description: str,
        issue_type: IssueType,
        parent_key: Optional[str] = None,
        labels: Optional[List[str]] = None,
        priority: Optional[str] = None,
        custom_fields: Optional[Dict[str, Any]] = None
    ) -> Dict[str, Any]:
        """Create a new Jira issue via direct HTTP REST API
        
        Args:
            parent_key: Parent issue key. Used for:
                - Epic → Story linkage (team-managed projects use 'parent' field)
                - Story → Sub-task linkage
            
        Handles hierarchy fallback:
            If the 'parent' field fails with a hierarchy error (company-managed projects),
            automatically retries using the 'Epic Link' custom field (customfield_10014).
        """
        adf_description = {
            "type": "doc",
            "version": 1,
            "content": [
                {
                    "type": "paragraph",
                    "content": [
                        {"type": "text", "text": description}
                    ]
                }
            ]
        }
        payload = {
            "fields": {
                "project": {"key": self.project_key},
                "summary": summary,
                "description": adf_description,
                "issuetype": {"name": issue_type.value},
            }
        }
        if parent_key:
            payload["fields"]["parent"] = {"key": parent_key}
        if labels:
            payload["fields"]["labels"] = labels
        if priority:
            payload["fields"]["priority"] = {"name": priority}
        
        logger.info(f"[CREATE_ISSUE] Payload: project={self.project_key}, type={issue_type.value}, parent={parent_key}, summary={summary[:60]}")
        http_result = await self._http_post("/issue", payload)
        if http_result.get("success"):
            data = http_result["data"]
            logger.info(f"[CREATE_ISSUE] Success: {data.get('key')}")
            return {
                "success": True,
                "data": {
                    "key": data.get("key"),
                    "id": data.get("id"),
                    "issue": data,
                }
            }
        
        # ── Fallback chain for parent linkage ──
        error_str = http_result.get("error", "")
        is_parent_error = "parent" in error_str.lower() and "valid parent" in error_str.lower()
        if is_parent_error and parent_key and issue_type in (IssueType.STORY, IssueType.TASK):
            # Fallback 1: Epic Link custom field (company-managed projects)
            logger.info(f"[CREATE_ISSUE] 'parent' field rejected — trying Epic Link (customfield_10014) for {parent_key}")
            fallback_payload = dict(payload)
            fallback_payload["fields"] = dict(payload["fields"])
            fallback_payload["fields"].pop("parent", None)
            fallback_payload["fields"]["customfield_10014"] = parent_key
            fb1_result = await self._http_post("/issue", fallback_payload)
            if fb1_result.get("success"):
                data = fb1_result["data"]
                logger.info(f"[CREATE_ISSUE] Success (via Epic Link): {data.get('key')}")
                return {
                    "success": True,
                    "data": {
                        "key": data.get("key"),
                        "id": data.get("id"),
                        "issue": data,
                    }
                }
            logger.warning(f"[CREATE_ISSUE] Epic Link fallback failed: {fb1_result.get('error', 'Unknown')}")

            # Fallback 2: Create without parent, then link via issue link API
            logger.info(f"[CREATE_ISSUE] Trying create-then-link fallback for {parent_key}")
            no_parent_payload = dict(payload)
            no_parent_payload["fields"] = dict(payload["fields"])
            no_parent_payload["fields"].pop("parent", None)
            no_parent_payload["fields"].pop("customfield_10014", None)
            fb2_result = await self._http_post("/issue", no_parent_payload)
            if fb2_result.get("success"):
                data = fb2_result["data"]
                child_key = data.get("key")
                logger.info(f"[CREATE_ISSUE] Created {child_key} (unlinked) — now linking to {parent_key}")
                # Try to link via issue link API
                link_ok = await self._link_issue_to_epic(child_key, parent_key)
                if not link_ok:
                    logger.warning(f"[CREATE_ISSUE] Could not auto-link {child_key} → {parent_key}, but issue was created")
                return {
                    "success": True,
                    "data": {
                        "key": child_key,
                        "id": data.get("id"),
                        "issue": data,
                    }
                }
            logger.error(f"[CREATE_ISSUE] All fallbacks failed: {fb2_result.get('error', 'Unknown')}")
            return fb2_result
        
        logger.error(f"[CREATE_ISSUE] Failed: {http_result.get('error', 'Unknown')}")
        return http_result
    
    # Cached after first successful link — avoids re-trying failed types every call
    _working_link_type: "Optional[str]" = None

    async def _link_issue_to_epic(self, child_key: str, epic_key: str) -> bool:
        """Link a child issue to an epic via the issue link REST API.

        Tries link types in order, skipping ones that are known to always fail:
        - 'Epic-Story Link' → always HTTP 400 (system-managed type, API-blocked)
        - 'Hierarchy' / 'is child of' → HTTP 404 in most Jira Cloud instances
        - 'Relates' → universally available, used as the reliable fallback

        Caches the first working type at class level so subsequent stories in
        the same batch skip straight to it (saves ~3 API calls per story).
        """
        # If we already know what works, use it directly
        if self._working_link_type:
            link_payload = {
                "type": {"name": self._working_link_type},
                "inwardIssue": {"key": epic_key},
                "outwardIssue": {"key": child_key},
            }
            result = await self._http_post("/issueLink", link_payload)
            if result.get("success") or "201" in str(result):
                logger.info(f"[LINK] Linked {child_key} → {epic_key} via '{self._working_link_type}' (cached)")
                return True
            # Cached type stopped working — reset and fall through to discovery
            logger.warning(f"[LINK] Cached type '{self._working_link_type}' failed — rediscovering")
            self.__class__._working_link_type = None

        # Discovery order: skip system-blocked types, try user-defined ones first
        link_type_names = ["Relates", "blocks", "clones"]
        for link_name in link_type_names:
            link_payload = {
                "type": {"name": link_name},
                "inwardIssue": {"key": epic_key},
                "outwardIssue": {"key": child_key},
            }
            result = await self._http_post("/issueLink", link_payload)
            if result.get("success") or "201" in str(result):
                logger.info(f"[LINK] Linked {child_key} → {epic_key} via '{link_name}'")
                self.__class__._working_link_type = link_name  # cache for next stories
                return True
            logger.debug(f"[LINK] '{link_name}' failed: {result.get('error', '')}")
        logger.warning(f"[LINK] Could not link {child_key} → {epic_key} with any known link type")
        return False
    
    async def update_issue(self, issue_key: str, fields: Dict[str, Any]) -> Dict[str, Any]:
        """Update an existing Jira issue via direct HTTP REST API"""
        if not self._http_client or not self._http_client.base_url:
            return {"success": False, "error": "HTTP Jira client not configured"}
        try:
            client = await self._http_client._get_http_client()
            response = await client.put(
                f"{self._http_client.base_url}/issue/{issue_key}",
                headers=self._http_client._get_headers(),
                json={"fields": fields},
            )
            if response.status_code in (200, 204):
                return {"success": True}
            else:
                return {"success": False, "error": f"HTTP {response.status_code}: {response.text}"}
        except Exception as e:
            return {"success": False, "error": f"HTTP PUT error: {e}"}
    
    async def search_issues(self, jql: str, max_results: int = 50) -> Dict[str, Any]:
        """Search for issues using JQL via direct HTTP REST API"""
        payload = {"jql": jql, "maxResults": max_results, "fields": ["summary", "status", "issuetype", "parent", "labels", "description"]}
        post_result = await self._http_post("/search/jql", payload)
        if post_result.get("success"):
            return post_result
        # Fallback: try legacy GET /search (older Jira instances)
        logger.info(f"POST /search/jql failed, trying legacy GET /search")
        import urllib.parse
        encoded_jql = urllib.parse.quote(jql)
        return await self._http_get(f"/search?jql={encoded_jql}&maxResults={max_results}")
    
    async def add_comment(self, issue_key: str, comment: str) -> Dict[str, Any]:
        """Add a comment to an issue via direct HTTP REST API"""
        adf_body = {
            "type": "doc",
            "version": 1,
            "content": [
                {"type": "paragraph", "content": [{"type": "text", "text": comment}]}
            ]
        }
        return await self._http_post(f"/issue/{issue_key}/comment", {"body": adf_body})
    
    async def get_transitions(self, issue_key: str) -> Dict[str, Any]:
        """Get available transitions for an issue via direct HTTP REST API"""
        return await self._http_get(f"/issue/{issue_key}/transitions")
    
    async def transition_issue(self, issue_key: str, transition_id: str) -> Dict[str, Any]:
        """Transition an issue to a new status via direct HTTP REST API"""
        return await self._http_post(
            f"/issue/{issue_key}/transitions",
            {"transition": {"id": transition_id}}
        )
    
    async def create_task(
        self,
        title: str,
        description: str,
        epic_key: str,
        task_type: str = "Task"
    ) -> Dict[str, Any]:
        """
        Create a generic task linked to an Epic.
        Used for design documents, code implementations, etc.
        
        Args:
            title: Task title/summary
            description: Task description/content
            epic_key: The parent Epic key to link to
            task_type: Type of task (default "Task")
            
        Returns:
            Dict with success status and issue data
        """
        try:
            # Add Epic reference to the description
            full_description = f"*Related Epic: {epic_key}*\n\n{description}"
            
            # Create the task issue
            result = await self.create_issue(
                summary=title,
                description=full_description,
                issue_type=IssueType.TASK
            )

            issue_key = None
            if isinstance(result, dict):
                # create_issue wraps the Jira key under result["data"]["key"].
                # Unwrap that layer before looking for the key.
                inner = result.get("data", {}) if isinstance(result.get("data"), dict) else result
                issue_key = (
                    inner.get("key") or
                    (inner.get("issue", {}).get("key") if isinstance(inner.get("issue"), dict) else None) or
                    result.get("key")
                )
            
            if issue_key:
                # Add comment linking back to Epic
                try:
                    await self.add_comment(
                        issue_key,
                        f"This task was generated by DevPilot as part of Epic {epic_key}"
                    )
                except Exception as comment_error:
                    logger.warning(f"Could not add linking comment: {comment_error}")
                
                return {
                    "success": True,
                    "data": {
                        "key": issue_key,
                        "issue": {"key": issue_key}
                    }
                }
            else:
                return {
                    "success": True,
                    "data": result
                }
                
        except Exception as e:
            logger.error(f"Failed to create task: {e}")
            return {
                "success": False,
                "error": str(e)
            }
    
    # ==================== Idempotency Operations ====================
    
    async def find_existing_issue(
        self,
        epic_key: str,
        phase: str,
        title_pattern: Optional[str] = None,
        execution_id: Optional[str] = None
    ) -> Optional[Dict[str, Any]]:
        """
        Check if an issue already exists for this phase/epic combination.
        Used to prevent duplicate issue creation (idempotency).
        
        Args:
            epic_key: The parent Epic key
            phase: The SDLC phase (e.g., 'user_stories')
            title_pattern: Optional title pattern to match
            execution_id: Optional execution ID for exact match
        """
        # Build JQL query for finding existing DevPilot issues
        jql_parts = [
            f'project = {self.project_key}',
            f'text ~ "devpilot"',
        ]
        
        if title_pattern:
            # Escape special characters in title
            safe_pattern = title_pattern.replace('"', '\\"')
            jql_parts.append(f'summary ~ "{safe_pattern}"')
        
        jql = " AND ".join(jql_parts)
        
        result = await self.search_issues(jql, max_results=10)
        
        if not result.get("success"):
            return None
        
        issues = result.get("data", {})
        if isinstance(issues, dict):
            issues = issues.get("issues", [])
        
        # Filter by description containing phase/epic reference
        for issue in issues:
            description = issue.get("fields", {}).get("description", "") or ""
            if epic_key in description and phase in description.lower():
                return issue
        
        return None
    
    async def ensure_issue_exists(
        self,
        summary: str,
        description: str,
        issue_type: IssueType,
        epic_key: str,
        phase: str,
        execution_id: Optional[str] = None,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Idempotent issue creation - creates only if not exists.
        
        Returns existing issue if found, creates new one if not.
        """
        # Check for existing issue
        existing = await self.find_existing_issue(
            epic_key=epic_key,
            phase=phase,
            title_pattern=summary[:30],  # Use first 30 chars for matching
            execution_id=execution_id
        )
        
        if existing:
            issue_key = existing.get("key")
            logger.info(f"Found existing issue: {issue_key}, skipping creation")
            return {
                "success": True,
                "data": {"issue": existing, "key": issue_key},
                "existing": True
            }
        
        # Create new issue
        result = await self.create_issue(
            summary=summary,
            description=description,
            issue_type=issue_type,
            **kwargs
        )
        
        if result.get("success"):
            result["existing"] = False
        
        return result
    
    async def safe_create_issue(
        self,
        summary: str,
        description: str,
        issue_type: IssueType,
        idempotency_key: str,
        **kwargs
    ) -> Dict[str, Any]:
        """
        Create issue with idempotency based on a unique key.
        The idempotency key is embedded in the description.
        """
        # Add idempotency marker to description
        enhanced_description = f"{description}\n\n---\n_DevPilot ID: {idempotency_key}_"
        
        # Check if issue with this ID already exists
        jql = f'project = {self.project_key} AND text ~ "{idempotency_key}"'
        existing = await self.search_issues(jql, max_results=1)
        
        if existing.get("success"):
            issues = existing.get("data", {})
            if isinstance(issues, dict):
                issues = issues.get("issues", [])
            if issues:
                issue = issues[0]
                logger.info(f"Issue already exists with ID {idempotency_key}: {issue.get('key')}")
                return {
                    "success": True,
                    "data": {"issue": issue, "key": issue.get("key")},
                    "existing": True
                }
        
        # Create new issue
        return await self.create_issue(
            summary=summary,
            description=enhanced_description,
            issue_type=issue_type,
            **kwargs
        )
    
    # ==================== Status-Driven Operations ====================
    
    async def get_phase_ready_issues(self, target_phase: str) -> Dict[str, Any]:
        """
        Get issues that are ready for a specific phase based on their status.
        This enables status-driven orchestration.
        
        Status → Phase Mapping:
        - "Requirements Done" → USER_STORIES phase can start
        - "Stories Ready" → DESIGN phase can start
        - "Design Complete" → DEVELOPMENT phase can start
        - "Code Review" → TESTING phase can start
        - "QA Passed" → SECURITY phase can start
        - "Ready for Deploy" → DEPLOYMENT phase can start
        """
        status_triggers = {
            "user_stories": ["Requirements Done", "Done"],
            "design": ["Stories Ready", "To Do"],
            "development": ["Design Complete", "To Do"],
            "testing": ["Code Review", "In Progress"],
            "security": ["QA Passed", "Done"],
            "deployment": ["Ready for Deploy", "Done"]
        }
        
        trigger_statuses = status_triggers.get(target_phase, [])
        if not trigger_statuses:
            return {"success": False, "error": f"Unknown phase: {target_phase}"}
        
        # Build JQL for status check
        status_jql = " OR ".join([f'status = "{s}"' for s in trigger_statuses])
        jql = f'project = {self.project_key} AND ({status_jql})'
        
        return await self.search_issues(jql, max_results=50)
    
    async def detect_ready_phases(self, epic_key: str) -> Dict[str, bool]:
        """
        Detect which phases are ready to execute based on Jira status.
        Returns a dict of phase -> is_ready.
        """
        ready_phases = {}
        
        # Get epic status
        epic_result = await self.get_issue(epic_key)
        if not epic_result.get("success"):
            return ready_phases
        
        epic_status = epic_result.get("data", {}).get("fields", {}).get("status", {}).get("name", "")
        
        # Check user stories phase
        ready_phases["user_stories"] = epic_status in ["Done", "Requirements Done", "To Do", "In Progress"]
        
        # Get all child issues
        jql = f'project = {self.project_key} AND "Epic Link" = {epic_key} OR parent = {epic_key}'
        children_result = await self.search_issues(jql, max_results=100)
        
        if children_result.get("success"):
            issues = children_result.get("data", {})
            if isinstance(issues, dict):
                issues = issues.get("issues", [])
            
            stories_done = 0
            stories_total = 0
            design_done = 0
            dev_done = 0
            
            for issue in issues:
                status = issue.get("fields", {}).get("status", {}).get("name", "")
                summary = issue.get("fields", {}).get("summary", "")
                
                if "[US-" in summary or "User Story" in summary:
                    stories_total += 1
                    if status == "Done":
                        stories_done += 1
                elif "[Design]" in summary:
                    if status == "Done":
                        design_done += 1
                elif "[Dev]" in summary:
                    if status in ["Done", "Code Review"]:
                        dev_done += 1
            
            # Determine phase readiness
            ready_phases["design"] = stories_total > 0
            ready_phases["development"] = design_done > 0
            ready_phases["testing"] = dev_done > 0
            ready_phases["security"] = dev_done > 0
            ready_phases["deployment"] = stories_done == stories_total and stories_total > 0
        
        return ready_phases
    
    async def ensure_transition(
        self,
        issue_key: str,
        target_status: str
    ) -> Dict[str, Any]:
        """
        Ensure an issue reaches the target status.
        Finds and executes the appropriate transition.
        """
        # Get current status
        issue_result = await self.get_issue(issue_key)
        if not issue_result.get("success"):
            return issue_result
        
        current_status = issue_result.get("data", {}).get("fields", {}).get("status", {}).get("name", "")
        
        if current_status == target_status:
            return {"success": True, "message": f"Already at status: {target_status}"}
        
        # Get available transitions
        transitions_result = await self.get_transitions(issue_key)
        if not transitions_result.get("success"):
            return transitions_result
        
        transitions = transitions_result.get("data", [])
        if isinstance(transitions, dict):
            transitions = transitions.get("transitions", [])
        
        # Find transition to target status
        for transition in transitions:
            if transition.get("to", {}).get("name") == target_status or transition.get("name") == target_status:
                return await self.transition_issue(issue_key, str(transition.get("id")))
        
        return {"success": False, "error": f"No transition found to status: {target_status}"}
    
    # ==================== Phase Gate Validation ====================
    
    async def validate_phase_gate(self, epic_key: str, phase: str) -> Dict[str, Any]:
        """
        Validate if a phase gate is passed before advancing.
        
        Phase Gates:
        - user_stories: Epic has requirements (description not empty)
        - design: All stories have acceptance criteria
        - development: Design tasks completed
        - testing: Code review done
        - security: No critical bugs open
        - deployment: All tests passed, no critical bugs
        """
        gate_rules = {
            "user_stories": self._validate_user_stories_gate,
            "design": self._validate_design_gate,
            "development": self._validate_development_gate,
            "testing": self._validate_testing_gate,
            "security": self._validate_security_gate,
            "deployment": self._validate_deployment_gate,
        }
        
        validator = gate_rules.get(phase)
        if not validator:
            return {"passed": True, "message": "No gate validation for this phase"}
        
        return await validator(epic_key)
    
    async def _validate_user_stories_gate(self, epic_key: str) -> Dict[str, Any]:
        """Validate: Epic has requirements"""
        result = await self.get_issue(epic_key)
        if not result.get("success"):
            return {"passed": False, "message": f"Cannot fetch Epic: {result.get('error')}"}
        
        description = result.get("data", {}).get("fields", {}).get("description", "")
        if not description or len(description) < 50:
            return {"passed": False, "message": "Epic must have detailed requirements (description)"}
        
        return {"passed": True, "message": "Requirements present in Epic"}
    
    async def _validate_design_gate(self, epic_key: str) -> Dict[str, Any]:
        """Validate: All stories have acceptance criteria"""
        jql = f'project = {self.project_key} AND "Epic Link" = {epic_key}'
        result = await self.search_issues(jql, max_results=50)
        
        if not result.get("success"):
            return {"passed": False, "message": "Cannot fetch stories"}
        
        issues = result.get("data", {})
        if isinstance(issues, dict):
            issues = issues.get("issues", [])
        
        for issue in issues:
            description = issue.get("fields", {}).get("description", "") or ""
            if "Acceptance Criteria" not in description:
                return {
                    "passed": False,
                    "message": f"Story {issue.get('key')} missing acceptance criteria"
                }
        
        return {"passed": True, "message": "All stories have acceptance criteria"}
    
    async def _validate_development_gate(self, epic_key: str) -> Dict[str, Any]:
        """Validate: Design tasks are complete"""
        jql = f'project = {self.project_key} AND summary ~ "[Design]"'
        result = await self.search_issues(jql, max_results=50)
        
        if not result.get("success"):
            return {"passed": True, "message": "No design tasks found, proceeding"}
        
        issues = result.get("data", {})
        if isinstance(issues, dict):
            issues = issues.get("issues", [])
        
        for issue in issues:
            status = issue.get("fields", {}).get("status", {}).get("name", "")
            if status not in ["Done", "Closed"]:
                return {
                    "passed": False,
                    "message": f"Design task {issue.get('key')} not complete (status: {status})"
                }
        
        return {"passed": True, "message": "All design tasks complete"}
    
    async def _validate_testing_gate(self, epic_key: str) -> Dict[str, Any]:
        """Validate: Dev tasks in code review or done"""
        jql = f'project = {self.project_key} AND summary ~ "[Dev]"'
        result = await self.search_issues(jql, max_results=50)
        
        if not result.get("success"):
            return {"passed": True, "message": "No dev tasks found"}
        
        issues = result.get("data", {})
        if isinstance(issues, dict):
            issues = issues.get("issues", [])
        
        for issue in issues:
            status = issue.get("fields", {}).get("status", {}).get("name", "")
            if status not in ["Done", "Code Review", "In Review", "Closed"]:
                return {
                    "passed": False,
                    "message": f"Dev task {issue.get('key')} not ready for testing (status: {status})"
                }
        
        return {"passed": True, "message": "Dev tasks ready for testing"}
    
    async def _validate_security_gate(self, epic_key: str) -> Dict[str, Any]:
        """Validate: No critical bugs open"""
        jql = f'project = {self.project_key} AND type = Bug AND priority = Critical AND status != Done'
        result = await self.search_issues(jql, max_results=10)
        
        if not result.get("success"):
            return {"passed": True, "message": "Cannot check bugs, proceeding"}
        
        issues = result.get("data", {})
        if isinstance(issues, dict):
            issues = issues.get("issues", [])
        
        if issues:
            return {
                "passed": False,
                "message": f"{len(issues)} critical bugs still open"
            }
        
        return {"passed": True, "message": "No critical bugs open"}
    
    async def _validate_deployment_gate(self, epic_key: str) -> Dict[str, Any]:
        """Validate: All tests passed, no critical bugs"""
        # Check for critical bugs
        bugs_check = await self._validate_security_gate(epic_key)
        if not bugs_check.get("passed"):
            return bugs_check
        
        # Check test tasks
        jql = f'project = {self.project_key} AND summary ~ "[Test]"'
        result = await self.search_issues(jql, max_results=50)
        
        if result.get("success"):
            issues = result.get("data", {})
            if isinstance(issues, dict):
                issues = issues.get("issues", [])
            
            for issue in issues:
                status = issue.get("fields", {}).get("status", {}).get("name", "")
                if status not in ["Done", "Passed", "Closed"]:
                    return {
                        "passed": False,
                        "message": f"Test {issue.get('key')} not passed (status: {status})"
                    }
        
        return {"passed": True, "message": "Ready for deployment"}
    
    # ==================== SDLC Workflow Operations ====================
    
    async def create_requirement_epic(
        self,
        title: str,
        requirements: str,
        labels: Optional[List[str]] = None
    ) -> Dict[str, Any]:
        """
        Phase 1: Create a requirement as an Epic
        """
        description = f"""
h2. Project Requirements

{requirements}

h3. Generated by DevPilot AI
This Epic was automatically created from requirements analysis.
        """
        
        all_labels = ["devpilot", "requirements"] + (labels or [])
        
        result = await self.create_issue(
            summary=title,
            description=description,
            issue_type=IssueType.EPIC,
            labels=all_labels,
            priority="High"
        )
        
        if result.get("success"):
            logger.info(f"Created requirement Epic: {result.get('data', {}).get('key')}")
        
        return result
    
    @staticmethod
    def _text_to_adf_content(text: str) -> List[Dict[str, Any]]:
        """Convert plain text paragraphs into ADF paragraph nodes.
        Splits on blank lines so each paragraph is a separate ADF block."""
        blocks: List[Dict[str, Any]] = []
        for para in text.split("\n\n"):
            para = para.strip()
            if not para:
                continue
            # Multi-line paragraph: join inner newlines with hardBreak
            lines = para.split("\n")
            inline_content: List[Dict[str, Any]] = []
            for i, line in enumerate(lines):
                line = line.strip()
                if not line:
                    continue
                if inline_content:
                    inline_content.append({"type": "hardBreak"})
                inline_content.append({"type": "text", "text": line})
            if inline_content:
                blocks.append({"type": "paragraph", "content": inline_content})
        return blocks

    def _build_story_adf(self, user_story: str, acceptance_criteria: str) -> Dict[str, Any]:
        """Build a proper ADF document for a user story description."""
        content: List[Dict[str, Any]] = []
        # Heading: User Story
        content.append({
            "type": "heading", "attrs": {"level": 2},
            "content": [{"type": "text", "text": "User Story"}]
        })
        content.extend(self._text_to_adf_content(user_story))
        # Heading: Acceptance Criteria
        content.append({
            "type": "heading", "attrs": {"level": 2},
            "content": [{"type": "text", "text": "Acceptance Criteria"}]
        })
        content.extend(self._text_to_adf_content(acceptance_criteria))
        # Footer
        content.append({
            "type": "heading", "attrs": {"level": 3},
            "content": [{"type": "text", "text": "Generated by DevPilot AI"}]
        })
        # Ensure we always have at least one block
        if not content:
            content.append({"type": "paragraph", "content": [{"type": "text", "text": "(no description)"}]})
        return {"type": "doc", "version": 1, "content": content}

    async def create_user_story(
        self,
        title: str,
        user_story: str,
        acceptance_criteria: str,
        epic_key: str,
        story_points: Optional[int] = None
    ) -> Dict[str, Any]:
        """
        Phase 2: Create a User Story linked to an Epic.
        Uses proper ADF (Atlassian Document Format) for the description.
        """
        adf_description = self._build_story_adf(user_story, acceptance_criteria)

        # Build payload directly with ADF (bypass create_issue's plain-text wrapping)
        payload = {
            "fields": {
                "project": {"key": self.project_key},
                "summary": title,
                "description": adf_description,
                "issuetype": {"name": IssueType.STORY.value},
                "parent": {"key": epic_key},
                "labels": ["devpilot", "user-story"],
            }
        }

        logger.info(f"[CREATE_STORY] project={self.project_key}, epic={epic_key}, title={title[:60]}")
        result = await self._http_post("/issue", payload)

        if result.get("success"):
            data = result["data"]
            story_key = data.get("key")
            logger.info(f"[CREATE_STORY] Success: {story_key}")
            final = {"success": True, "data": {"key": story_key, "id": data.get("id"), "issue": data}}
        else:
            error_str = result.get("error", "")
            logger.warning(f"[CREATE_STORY] Primary attempt failed: {error_str[:300]}")

            # ── Fallback 1: Epic Link custom field ──
            is_parent_error = "parent" in error_str.lower() and ("valid" in error_str.lower() or "hierarchy" in error_str.lower())
            if is_parent_error:
                logger.info(f"[CREATE_STORY] Trying Epic Link (customfield_10014) fallback for {epic_key}")
                fb = dict(payload)
                fb["fields"] = dict(payload["fields"])
                fb["fields"].pop("parent", None)
                fb["fields"]["customfield_10014"] = epic_key
                result = await self._http_post("/issue", fb)
                if result.get("success"):
                    data = result["data"]
                    logger.info(f"[CREATE_STORY] Success (Epic Link): {data.get('key')}")
                    final = {"success": True, "data": {"key": data.get("key"), "id": data.get("id"), "issue": data}}
                else:
                    logger.warning(f"[CREATE_STORY] Epic Link fallback failed: {result.get('error', '')[:200]}")
                    # ── Fallback 2: no parent, then link ──
                    fb2 = dict(payload)
                    fb2["fields"] = dict(payload["fields"])
                    fb2["fields"].pop("parent", None)
                    fb2["fields"].pop("customfield_10014", None)
                    result = await self._http_post("/issue", fb2)
                    if result.get("success"):
                        data = result["data"]
                        child_key = data.get("key")
                        logger.info(f"[CREATE_STORY] Created {child_key} (unlinked) — linking to {epic_key}")
                        await self._link_issue_to_epic(child_key, epic_key)
                        final = {"success": True, "data": {"key": child_key, "id": data.get("id"), "issue": data}}
                    else:
                        final = result
            else:
                final = result

        if final.get("success") and story_points:
            issue_key = final.get("data", {}).get("key")
            if issue_key:
                await self.update_issue(issue_key, {"customfield_10016": story_points})

        return final
    
    async def create_user_stories_batch(
        self,
        stories: List[Dict[str, Any]],
        epic_key: str,
        max_parallel: int = 10,
        max_retries: int = 3
    ) -> Dict[str, Any]:
        """
        Create multiple user stories in parallel for SPEED (5-10x faster).
        
        Features:
        - Parallel execution with configurable concurrency
        - Automatic retry of failed stories
        - Detailed success/failure tracking
        
        Args:
            stories: List of story dicts with keys: title, description, acceptance_criteria, story_points
            epic_key: Epic key to link stories to
            max_parallel: Maximum parallel requests (default: 10)
            max_retries: Maximum retry attempts for failed stories (default: 3)
        
        Returns:
            Dict with created_issues, failed_stories, and timing info
        """
        import asyncio
        import time
        
        start_time = time.time()
        logger.info(f"[PERF] Batch creating {len(stories)} user stories (max_parallel={max_parallel})")
        
        results = {
            "total": len(stories),
            "succeeded": 0,
            "failed": 0,
            "created_issues": [],
            "failed_stories": [],
            "retries_used": 0,
            "duration_ms": 0
        }
        
        # ── Pre-flight check: verify API connectivity + epic existence ──
        logger.info(f"[PREFLIGHT] Verifying Jira API access and epic {epic_key}")
        preflight = await self._http_get(f"/issue/{epic_key}?fields=summary,issuetype")
        if not preflight.get("success"):
            pf_err = preflight.get("error", "Unknown")
            logger.error(f"[PREFLIGHT] Failed — cannot reach Jira or epic {epic_key} not found: {pf_err}")
            return {
                "total": len(stories), "succeeded": 0, "failed": len(stories),
                "created_issues": [], "failed_stories": stories,
                "retries_used": 0, "duration_ms": 0,
                "error": f"Pre-flight check failed: {pf_err}. Verify Jira credentials, project key, and epic {epic_key}."
            }
        pf_data = preflight.get("data", {})
        logger.info(f"[PREFLIGHT] OK — epic {epic_key}: {pf_data.get('fields', {}).get('summary', '?')}")

        last_error = ""

        async def create_single_story(story: Dict[str, Any]) -> Dict[str, Any]:
            """Create a single story and return result with original story data."""
            nonlocal last_error
            try:
                result = await self.create_user_story(
                    title=story.get("title", ""),
                    user_story=story.get("description", ""),
                    acceptance_criteria=story.get("acceptance_criteria", ""),
                    epic_key=epic_key,
                    story_points=story.get("story_points")
                )
                success = result.get("success", False)
                if not success:
                    err_detail = result.get('error') or result.get('message') or 'Unknown error'
                    last_error = err_detail
                    logger.warning(f"[BATCH] Story '{story.get('title', '?')[:50]}' failed: {err_detail[:300]}")
                return {"success": success, "result": result, "story": story}
            except Exception as e:
                last_error = str(e)
                logger.error(f"[BATCH] Exception creating '{story.get('title')}': {e}")
                return {"success": False, "error": str(e), "story": story}
        
        # Process stories in parallel batches
        pending_stories = list(stories)
        retry_count = 0
        
        while pending_stories and retry_count <= max_retries:
            if retry_count > 0:
                # Exponential backoff: 2s, 4s, 8s to avoid 429 rate-limiting
                backoff_seconds = 2 ** retry_count
                logger.info(f"[RETRY] Attempt {retry_count}/{max_retries} for {len(pending_stories)} failed stories (backoff {backoff_seconds}s)")
                await asyncio.sleep(backoff_seconds)
                results["retries_used"] = retry_count
            
            # Split into batches for parallel execution
            batches = [pending_stories[i:i + max_parallel] for i in range(0, len(pending_stories), max_parallel)]
            failed_this_round = []
            
            for batch_idx, batch in enumerate(batches):
                logger.info(f"[PERF] Processing batch {batch_idx + 1}/{len(batches)} ({len(batch)} stories)")
                
                # Create tasks for parallel execution
                tasks = [create_single_story(story) for story in batch]
                
                # Execute in parallel
                batch_results = await asyncio.gather(*tasks, return_exceptions=True)
                
                # Process results
                for result in batch_results:
                    if isinstance(result, Exception):
                        # Gather returned an exception
                        failed_this_round.append(batch[batch_results.index(result)])
                    elif result.get("success"):
                        # Successfully created
                        data = result.get("result", {}).get("data", {})
                        if isinstance(data, dict):
                            story_key = data.get("issue", {}).get("key") or data.get("key")
                        else:
                            story_key = None
                        if story_key:
                            results["created_issues"].append(story_key)
                            results["succeeded"] += 1
                            logger.info(f"Created story: {story_key}")
                    else:
                        # Failed - add to retry list
                        failed_this_round.append(result.get("story"))
            
            # Update pending for next retry round
            pending_stories = failed_this_round
            retry_count += 1
        
        # Any remaining failures after all retries
        results["failed"] = len(pending_stories)
        results["failed_stories"] = pending_stories
        
        end_time = time.time()
        results["duration_ms"] = int((end_time - start_time) * 1000)
        
        logger.info(f"[PERF] Batch creation complete: {results['succeeded']}/{results['total']} succeeded in {results['duration_ms']}ms")
        
        if results["failed"] > 0:
            logger.warning(f"[PERF] {results['failed']} stories failed after {max_retries} retries")
            if last_error:
                results["error"] = f"{results['failed']} stories failed. Last Jira error: {last_error[:500]}"
                logger.error(f"[PERF] Last Jira error detail: {last_error[:500]}")
        
        return results
    
    async def create_design_task(
        self,
        title: str,
        design_content: str,
        story_key: str
    ) -> Dict[str, Any]:
        """
        Phase 3: Create a Design sub-task under a Story
        """
        description = f"""
h2. Technical Design

{design_content}

h3. Generated by DevPilot AI
        """
        
        return await self.create_issue(
            summary=f"[Design] {title}",
            description=description,
            issue_type=IssueType.SUBTASK,
            parent_key=story_key,
            labels=["devpilot", "design"]
        )
    
    async def create_development_task(
        self,
        title: str,
        task_description: str,
        story_key: str,
        code_snippet: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Phase 4: Create a Development Task
        """
        description = f"""
h2. Development Task

{task_description}

{f'''h2. Code Implementation

{{code:language=python}}
{code_snippet}
{{code}}
''' if code_snippet else ''}

h3. Generated by DevPilot AI
        """
        
        return await self.create_issue(
            summary=f"[Dev] {title}",
            description=description,
            issue_type=IssueType.TASK,
            parent_key=story_key,
            labels=["devpilot", "development"]
        )
    
    async def create_test_case(
        self,
        title: str,
        test_content: str,
        story_key: str,
        test_type: str = "unit"
    ) -> Dict[str, Any]:
        """
        Phase 5: Create a Test Case sub-task
        """
        description = f"""
h2. Test Case - {test_type.upper()}

{test_content}

h3. Generated by DevPilot AI
        """
        
        return await self.create_issue(
            summary=f"[Test] {title}",
            description=description,
            issue_type=IssueType.SUBTASK,
            parent_key=story_key,
            labels=["devpilot", "testing", f"test-{test_type}"]
        )
    
    async def create_bug(
        self,
        title: str,
        description: str,
        related_issue_key: str,
        priority: str = "Medium",
        is_security: bool = False
    ) -> Dict[str, Any]:
        """
        Create a Bug issue (from testing or security review)
        """
        labels = ["devpilot", "bug"]
        if is_security:
            labels.append("security")
            priority = "Critical"
        
        bug_description = f"""
h2. Bug Report

{description}

h3. Related Issue
{related_issue_key}

h3. Generated by DevPilot AI
        """
        
        return await self.create_issue(
            summary=f"[Bug] {title}",
            description=bug_description,
            issue_type=IssueType.BUG,
            labels=labels,
            priority=priority
        )
    
    async def create_deployment_task(
        self,
        title: str,
        deployment_plan: str,
        story_keys: List[str]
    ) -> Dict[str, Any]:
        """
        Phase 7: Create a Deployment Task
        """
        related_stories = "\n".join([f"* {key}" for key in story_keys])
        
        description = f"""
h2. Deployment Plan

{deployment_plan}

h2. Related Stories
{related_stories}

h3. Generated by DevPilot AI
        """
        
        return await self.create_issue(
            summary=f"[Deploy] {title}",
            description=description,
            issue_type=IssueType.TASK,
            labels=["devpilot", "deployment"]
        )
    
    # ==================== Workflow Status Operations ====================
    
    async def get_epic_with_stories(self, epic_key: str) -> Dict[str, Any]:
        """Get an Epic with all its linked Stories"""
        epic_result = await self.get_issue(epic_key)
        if not epic_result.get("success"):
            return epic_result
        
        # Search for stories linked to this epic
        jql = f'"Epic Link" = {epic_key} OR parent = {epic_key}'
        stories_result = await self.search_issues(jql)
        
        return {
            "success": True,
            "epic": epic_result.get("data"),
            "stories": stories_result.get("data", []) if stories_result.get("success") else []
        }
    
    async def get_workflow_status(self, epic_key: str) -> Dict[str, Any]:
        """Get the current workflow status for a project (Epic)"""
        result = await self.get_epic_with_stories(epic_key)
        if not result.get("success"):
            return result
        
        epic = result.get("epic", {})
        stories = result.get("stories", [])
        
        # Calculate status counts
        status_counts = {}
        for story in stories:
            status = story.get("fields", {}).get("status", {}).get("name", "Unknown")
            status_counts[status] = status_counts.get(status, 0) + 1
        
        total_stories = len(stories)
        done_stories = status_counts.get("Done", 0)
        progress = (done_stories / total_stories * 100) if total_stories > 0 else 0
        
        return {
            "success": True,
            "epic_key": epic_key,
            "epic_summary": epic.get("fields", {}).get("summary"),
            "total_stories": total_stories,
            "status_breakdown": status_counts,
            "progress_percent": round(progress, 1),
            "phase": self._determine_phase(status_counts, total_stories)
        }
    
    def _determine_phase(self, status_counts: Dict[str, int], total: int) -> str:
        """Determine current workflow phase based on story statuses"""
        if total == 0:
            return WorkflowPhase.REQUIREMENTS.value
        
        done = status_counts.get("Done", 0)
        in_progress = status_counts.get("In Progress", 0)
        
        if done == total:
            return WorkflowPhase.DEPLOYMENT.value
        elif done > total * 0.7:
            return WorkflowPhase.TESTING.value
        elif in_progress > 0:
            return WorkflowPhase.DEVELOPMENT.value
        else:
            return WorkflowPhase.USER_STORIES.value
    
    async def advance_to_next_status(self, issue_key: str) -> Dict[str, Any]:
        """Advance an issue to the next logical status"""
        transitions_result = await self.get_transitions(issue_key)
        if not transitions_result.get("success"):
            return transitions_result
        
        transitions = transitions_result.get("data", [])
        
        # Priority order for transitions
        priority_transitions = ["In Progress", "Done", "Resolved", "Closed"]
        
        for target_status in priority_transitions:
            for transition in transitions:
                if transition.get("name") == target_status:
                    return await self.transition_issue(issue_key, transition.get("id"))
        
        return {"success": False, "error": "No suitable transition found"}
    
    async def get_project_board(self) -> Dict[str, Any]:
        """Get the project board with all issues organized by status"""
        jql = f'project = {self.project_key} ORDER BY created DESC'
        result = await self.search_issues(jql, max_results=100)
        
        if not result.get("success"):
            return result
        
        raw_data = result.get("data", [])
        # HTTP REST API returns {"issues": [...]}, MCP may return the list directly
        if isinstance(raw_data, dict) and "issues" in raw_data:
            issues = raw_data["issues"]
        elif isinstance(raw_data, list):
            issues = raw_data
        else:
            issues = []
        
        # Organize by status
        board = {
            "To Do": [],
            "In Progress": [],
            "Done": []
        }
        
        for issue in issues:
            status = issue.get("fields", {}).get("status", {}).get("name", "To Do")
            if status not in board:
                board[status] = []
            board[status].append({
                "key": issue.get("key"),
                "summary": issue.get("fields", {}).get("summary"),
                "type": issue.get("fields", {}).get("issuetype", {}).get("name"),
                "assignee": issue.get("fields", {}).get("assignee", {}).get("displayName") if issue.get("fields", {}).get("assignee") else None
            })
        
        return {"success": True, "board": board}


# Global instance
jira_workflow = JiraWorkflowService()
