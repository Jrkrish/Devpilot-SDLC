"""
Test to find available Jira issue types and project info
"""

import asyncio
import os
import sys
import json

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from dotenv import load_dotenv
load_dotenv()

from src.dev_pilot.integrations.jira_workflow_service import JiraWorkflowService


async def test_get_projects():
    """Get available projects and issue types"""
    
    print("="*60)
    print("Getting Jira project info")
    print("="*60)
    
    service = JiraWorkflowService()
    
    # Call jira_get_projects
    print("\n1. Getting projects...")
    result = await service._call_mcp_tool("jira_get_projects", {})
    
    if result.get("success"):
        print(f"\n✅ Projects:")
        data = result.get("data", {})
        if isinstance(data, str):
            data = json.loads(data)
        print(json.dumps(data, indent=2)[:1000])
    else:
        print(f"❌ Error: {result.get('error')}")
    
    # Get issue WD-1 to see what issue type it uses
    print("\n2. Getting issue WD-1 to check issue types...")
    result = await service._call_mcp_tool("jira_get_issue", {"issue_key": "WD-1"})
    
    if result.get("success"):
        data = result.get("data", {})
        if isinstance(data, str):
            data = json.loads(data)
        print(f"\n   WD-1 Issue Type: {data.get('issuetype', data.get('issue_type', 'unknown'))}")
        print(f"\n   Full data: {json.dumps(data, indent=2)[:500]}")
    else:
        print(f"❌ Error: {result.get('error')}")
    
    # Try creating with "Task" instead of "Story"
    print("\n3. Trying to create with 'Task' issue type...")
    result = await service._call_mcp_tool("jira_create_issue", {
        "project_key": service.project_key,
        "summary": "[TEST] DevPilot Task Test",
        "description": "Testing task creation",
        "issue_type": "Task"
    })
    
    if result.get("success"):
        print(f"✅ Task created: {result.get('data')}")
    else:
        print(f"❌ Error: {result.get('error')}")


async def main():
    await test_get_projects()


if __name__ == "__main__":
    asyncio.run(main())
