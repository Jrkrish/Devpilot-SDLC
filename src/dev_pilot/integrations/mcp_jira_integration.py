"""
MCP Atlassian Integration
Uses MCP protocol to communicate with mcp-atlassian server
"""

import os
import asyncio
from typing import Dict, List, Optional, Any
from loguru import logger

# MCP SDK imports
try:
    from mcp.client.stdio import stdio_client, StdioServerParameters
    from mcp.client.session import ClientSession
    MCP_AVAILABLE = True  # mcp-atlassian.exe is available
except ImportError:
    MCP_AVAILABLE = False

# Always use Atlassian Python API
from atlassian import Jira


class MCPJiraIntegration:
    """Integration with Jira using MCP Atlassian server"""
    
    def __init__(
        self,
        domain: Optional[str] = None,
        email: Optional[str] = None,
        api_token: Optional[str] = None,
        project_key: Optional[str] = None
    ):
        """Initialize MCP Jira integration"""
        self.domain = domain or os.getenv("JIRA_DOMAIN")
        self.email = email or os.getenv("JIRA_EMAIL")
        self.api_token = api_token or os.getenv("JIRA_API_TOKEN")
        self.project_key = project_key or os.getenv("JIRA_PROJECT_KEY")
        
        self.jira_url = f"https://{self.domain}" if self.domain else None
        self.jira: Optional[Jira] = None
        
        # Initialize Atlassian Python API client
        if self.jira_url and self.email and self.api_token:
            self.jira = Jira(
                url=self.jira_url,
                username=self.email,
                password=self.api_token,
                cloud=True
            )
    
    async def _call_mcp_server(self, tool_name: str, arguments: Dict[str, Any]) -> Any:
        """Call MCP Atlassian server tool"""
        if not MCP_AVAILABLE:
            raise RuntimeError("MCP SDK not available")
        
        # Configure the MCP server with direct executable path
        server_params = StdioServerParameters(
            command="C:\\Users\\Fyzal\\AppData\\Roaming\\Python\\Python312\\Scripts\\mcp-atlassian.exe",
            args=[],
            env={
                "JIRA_URL": self.jira_url or "",
                "JIRA_USERNAME": self.email or "",
                "JIRA_API_TOKEN": self.api_token or "",
            }
        )
        
        # Connect to server and call tool
        async with stdio_client(server_params) as (read, write):
            async with ClientSession(read, write) as session:
                await session.initialize()
                
                # Call the tool
                result = await session.call_tool(tool_name, arguments=arguments)
                return result
    
    async def test_connection(self) -> Dict[str, Any]:
        """Test Jira connection using MCP"""
        try:
            if not self.jira_url:
                return {
                    "success": False,
                    "message": "Jira domain not configured"
                }
            
            if MCP_AVAILABLE:
                # Use MCP server
                result = await self._call_mcp_server(
                    "jira_get_current_user",
                    arguments={}
                )
                
                if result.isError:
                    return {
                        "success": False,
                        "message": f"Connection failed: {result.content[0].text if result.content else 'Unknown error'}"
                    }
                
                user_data = result.content[0].text if result.content else "{}"
                
                return {
                    "success": True,
                    "message": "Connected successfully via MCP",
                    "data": user_data
                }
            else:
                # Fallback to direct API
                if not self.jira:
                    return {"success": False, "message": "Jira client not initialized"}
                
                myself = self.jira.myself()
                return {
                    "success": True,
                    "message": f"Connected as {myself.get('displayName', myself.get('emailAddress'))}",
                    "data": myself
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
        """Create a Jira issue using MCP"""
        try:
            if not self.jira_url or not self.project_key:
                raise ValueError("Jira not fully configured")
            
            if MCP_AVAILABLE:
                # Prepare fields for MCP
                fields = {
                    "project": {"key": self.project_key},
                    "summary": summary,
                    "description": description,
                    "issuetype": {"name": issue_type},
                    "priority": {"name": priority}
                }
                
                if labels:
                    fields["labels"] = labels
                
                # Call MCP tool
                result = await self._call_mcp_server(
                    "jira_create_issue",
                    arguments={"fields": fields}
                )
                
                if result.isError:
                    error_msg = result.content[0].text if result.content else "Unknown error"
                    logger.error(f"Failed to create Jira issue via MCP: {error_msg}")
                    return {
                        "success": False,
                        "message": f"Failed to create issue: {error_msg}"
                    }
                
                issue_data = result.content[0].text if result.content else "{}"
                
                return {
                    "success": True,
                    "message": "Issue created successfully via MCP",
                    "data": issue_data
                }
            else:
                # Fallback to direct API
                if not self.jira:
                    return {"success": False, "message": "Jira client not initialized"}
                
                fields = {
                    "project": {"key": self.project_key},
                    "summary": summary,
                    "description": description,
                    "issuetype": {"name": issue_type},
                    "priority": {"name": priority}
                }
                
                if labels:
                    fields["labels"] = labels
                
                issue = self.jira.create_issue(fields=fields)
                
                return {
                    "success": True,
                    "issue_key": issue.get("key"),
                    "issue_id": issue.get("id"),
                    "data": issue
                }
            
        except Exception as e:
            logger.error(f"Error creating Jira issue: {e}")
            return {
                "success": False,
                "message": str(e)
            }
    
    async def search_issues(self, jql: str, max_results: int = 50) -> Dict[str, Any]:
        """Search Jira issues using JQL"""
        try:
            session = await self._get_session()
            
            result = await session.call_tool(
                "jira_search",
                arguments={
                    "jql": jql,
                    "maxResults": max_results
                }
            )
            
            if result.isError:
                return {
                    "success": False,
                    "message": f"Search failed: {result.errorMessage}"
                }
            
            return {
                "success": True,
                "data": result.content[0].text if result.content else "[]"
            }
            
        except Exception as e:
            logger.error(f"Error searching Jira issues: {e}")
            return {
                "success": False,
                "message": str(e)
            }
    
    async def get_issue(self, issue_key: str) -> Dict[str, Any]:
        """Get details of a specific Jira issue using MCP"""
        try:
            if MCP_AVAILABLE:
                # Use MCP server
                result = await self._call_mcp_server(
                    "jira_get_issue",
                    arguments={"issue_key": issue_key}
                )
                
                if result.isError:
                    error_msg = result.content[0].text if result.content else "Unknown error"
                    return {
                        "success": False,
                        "message": f"Failed to get issue: {error_msg}"
                    }
                
                return {
                    "success": True,
                    "data": result.content[0].text if result.content else "{}"
                }
            else:
                # Fallback to direct API
                if not self.jira:
                    return {"success": False, "message": "Jira client not initialized"}
                
                issue = self.jira.issue(issue_key)
                return {
                    "success": True,
                    "data": issue
                }
            
        except Exception as e:
            logger.error(f"Error getting Jira issue: {e}")
            return {
                "success": False,
                "message": str(e)
            }
    
    async def update_issue(
        self,
        issue_key: str,
        fields: Dict[str, Any]
    ) -> Dict[str, Any]:
        """Update a Jira issue"""
        try:
            session = await self._get_session()
            
            result = await session.call_tool(
                "jira_update_issue",
                arguments={
                    "issueKey": issue_key,
                    "fields": fields
                }
            )
            
            if result.isError:
                return {
                    "success": False,
                    "message": f"Failed to update issue: {result.errorMessage}"
                }
            
            return {
                "success": True,
                "message": "Issue updated successfully"
            }
            
        except Exception as e:
            logger.error(f"Error updating Jira issue: {e}")
            return {
                "success": False,
                "message": str(e)
            }
    
    async def transition_issue(
        self,
        issue_key: str,
        transition_name: str
    ) -> Dict[str, Any]:
        """Transition a Jira issue to a new status"""
        try:
            session = await self._get_session()
            
            result = await session.call_tool(
                "jira_transition_issue",
                arguments={
                    "issueKey": issue_key,
                    "transitionName": transition_name
                }
            )
            
            if result.isError:
                return {
                    "success": False,
                    "message": f"Failed to transition issue: {result.errorMessage}"
                }
            
            return {
                "success": True,
                "message": f"Issue transitioned to {transition_name}"
            }
            
        except Exception as e:
            logger.error(f"Error transitioning Jira issue: {e}")
            return {
                "success": False,
                "message": str(e)
            }
    
    async def add_comment(
        self,
        issue_key: str,
        comment: str
    ) -> Dict[str, Any]:
        """Add a comment to a Jira issue"""
        try:
            session = await self._get_session()
            
            result = await session.call_tool(
                "jira_add_comment",
                arguments={
                    "issueKey": issue_key,
                    "comment": comment
                }
            )
            
            if result.isError:
                return {
                    "success": False,
                    "message": f"Failed to add comment: {result.errorMessage}"
                }
            
            return {
                "success": True,
                "message": "Comment added successfully"
            }
            
        except Exception as e:
            logger.error(f"Error adding comment to Jira issue: {e}")
            return {
                "success": False,
                "message": str(e)
            }
    
    async def close(self):
        """Close connections"""
        # Nothing to clean up when using atlassian-python-api directly
        pass


# Global instance
mcp_jira_client = MCPJiraIntegration()
