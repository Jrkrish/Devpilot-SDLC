"""
Test Jira Workflow Service with MCP-Atlassian
"""

import asyncio
import os
import sys
import json

from dotenv import load_dotenv
load_dotenv()

# Add parent directory to path for imports
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.dev_pilot.integrations.jira_workflow_service import JiraWorkflowService


async def test_get_issue():
    """Test fetching an issue from Jira"""
    service = JiraWorkflowService()
    
    print("="*60)
    print("Testing Jira Workflow Service - MCP-Atlassian")
    print("="*60)
    print(f"\nJira URL: {service.jira_url}")
    print(f"Project Key: {service.project_key}")
    print(f"MCP Executable: {service.mcp_exe_path}")
    
    print("\n" + "-"*60)
    print("Fetching issue WD-1...")
    print("-"*60)
    
    result = await service.get_issue("WD-1")
    
    if result.get("success"):
        print("\n✅ Issue retrieved successfully!")
        data = result.get("data", {})
        
        if isinstance(data, str):
            data = json.loads(data)
        
        # Handle nested structure if present
        if "fields" in data:
            fields = data.get("fields", {})
            print(f"\n📋 Issue Key: {data.get('key', 'N/A')}")
            print(f"📌 Summary: {fields.get('summary', 'N/A')}")
            print(f"📊 Status: {fields.get('status', {}).get('name', 'N/A')}")
            print(f"🏷️  Type: {fields.get('issuetype', {}).get('name', 'N/A')}")
            print(f"\n📝 Description:")
            print("-"*40)
            desc = fields.get('description', 'No description')
            if isinstance(desc, dict):
                # Handle Atlassian Document Format (ADF)
                print(json.dumps(desc, indent=2))
            else:
                print(desc or "No description")
        else:
            # Flat structure
            print(f"\n📋 Issue Data:")
            print(json.dumps(data, indent=2))
    else:
        print(f"\n❌ Failed to get issue: {result.get('error')}")
    
    return result


async def test_search_issues():
    """Test searching for issues"""
    service = JiraWorkflowService()
    
    print("\n" + "-"*60)
    print("Searching for all project issues...")
    print("-"*60)
    
    jql = f'project = {service.project_key} ORDER BY created DESC'
    result = await service.search_issues(jql, max_results=10)
    
    if result.get("success"):
        data = result.get("data", {})
        if isinstance(data, str):
            data = json.loads(data)
        
        issues = data.get("issues", data) if isinstance(data, dict) else data
        if isinstance(issues, list):
            print(f"\n✅ Found {len(issues)} issues:")
            for issue in issues[:5]:  # Show first 5
                key = issue.get("key", "N/A")
                summary = issue.get("fields", {}).get("summary", "N/A")
                status = issue.get("fields", {}).get("status", {}).get("name", "N/A")
                print(f"  • {key}: {summary} [{status}]")
        else:
            print(f"\n✅ Data: {data}")
    else:
        print(f"\n❌ Search failed: {result.get('error')}")
    
    return result


async def main():
    """Run tests"""
    try:
        # Test 1: Get single issue
        await test_get_issue()
        
        # Test 2: Search issues
        await test_search_issues()
        
        print("\n" + "="*60)
        print("✅ Tests completed!")
        print("="*60)
        
    except Exception as e:
        print(f"\n❌ Error during testing: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())

if __name__ == "__main__":
    asyncio.run(test_get_issue())
