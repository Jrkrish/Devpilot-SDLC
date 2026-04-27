"""
Quick test for user story creation
"""

import asyncio
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from dotenv import load_dotenv
load_dotenv()

from src.dev_pilot.integrations.jira_workflow_service import JiraWorkflowService, IssueType


async def test_create_story():
    """Test creating a single story in Jira"""
    
    print("="*60)
    print("Testing direct story creation via MCP")
    print("="*60)
    
    service = JiraWorkflowService()
    
    # Try to create a simple story
    print(f"\nProject Key: {service.project_key}")
    print(f"Creating test story...")
    
    result = await service.create_issue(
        summary="[TEST] DevPilot User Story Test",
        description="As a user, I want to test the Jira integration so that I can verify it works.",
        issue_type=IssueType.STORY,
        labels=["devpilot", "test"]
    )
    
    print(f"\nResult: {result}")
    
    if result.get("success"):
        data = result.get("data", {})
        print(f"\n✅ Story created successfully!")
        print(f"   Key: {data.get('key')}")
        print(f"   ID: {data.get('id')}")
    else:
        print(f"\n❌ Failed: {result.get('error')}")
    
    return result


async def main():
    await test_create_story()


if __name__ == "__main__":
    asyncio.run(main())
