"""
Test Jira-Centric SDLC Workflow

This script tests the complete SDLC workflow using Jira as the central hub.
"""

import asyncio
import os
import sys
import json

# Add parent to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from dotenv import load_dotenv
load_dotenv()

from src.dev_pilot.orchestration.jira_sdlc_orchestrator import (
    JiraSDLCOrchestrator,
    SDLCPhase,
    PhaseStatus
)


async def test_workflow_from_epic():
    """Test starting workflow from existing Epic WD-1"""
    
    print("="*70)
    print("🚀 TESTING JIRA-CENTRIC SDLC WORKFLOW")
    print("="*70)
    
    orchestrator = JiraSDLCOrchestrator()
    
    # Start workflow from existing Epic
    epic_key = "WD-1"
    print(f"\n📋 Starting workflow from Epic: {epic_key}")
    print("-"*70)
    
    try:
        execution = await orchestrator.start_workflow_from_epic(epic_key)
        print(f"✅ Workflow started!")
        print(f"   Execution ID: {execution.execution_id}")
        print(f"   Project: {execution.project_name}")
        print(f"   Current Phase: {execution.current_phase.value}")
        
        # Execute each phase one by one
        phases_to_execute = 3  # Limit to first 3 phases for testing
        
        for i in range(phases_to_execute):
            if execution.current_phase == SDLCPhase.COMPLETED:
                break
                
            print(f"\n{'='*70}")
            print(f"📌 Executing Phase: {execution.current_phase.value.upper()}")
            print(f"{'='*70}")
            
            result = await orchestrator.execute_next_phase(execution.execution_id)
            
            print(f"\n   Status: {result.status.value}")
            print(f"   Jira Issues Created: {len(result.jira_issues)}")
            for issue_key in result.jira_issues:
                print(f"      • {issue_key}")
            
            if result.error:
                print(f"   ❌ Error: {result.error}")
                break
            else:
                print(f"   ✅ Phase completed successfully!")
            
            # Update execution reference
            execution = orchestrator.get_execution(execution.execution_id)
        
        # Print final status
        print(f"\n{'='*70}")
        print("📊 WORKFLOW STATUS")
        print(f"{'='*70}")
        
        final_status = orchestrator.get_execution_status(execution.execution_id)
        print(f"\n   Epic: {final_status.get('epic_key')}")
        print(f"   Current Phase: {final_status.get('current_phase')}")
        print(f"\n   Phases Completed:")
        
        for phase, result in final_status.get('phase_results', {}).items():
            status_icon = "✅" if result['status'] == 'completed' else "❌"
            print(f"      {status_icon} {phase}: {result['status']} ({len(result['jira_issues'])} issues)")
        
        return execution
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return None


async def test_workflow_from_requirements():
    """Test starting workflow from new requirements"""
    
    print("\n" + "="*70)
    print("🆕 TESTING WORKFLOW FROM NEW REQUIREMENTS")
    print("="*70)
    
    orchestrator = JiraSDLCOrchestrator()
    
    project_name = "DevPilot Test Project"
    requirements = """
    Create a task management web application with the following features:
    
    1. User authentication (login/register)
    2. Create, edit, and delete tasks
    3. Task categories and labels
    4. Due date reminders
    5. Dashboard with task statistics
    
    Tech Stack: React, Node.js, MongoDB
    """
    
    print(f"\n📋 Creating new project: {project_name}")
    print("-"*70)
    
    try:
        execution = await orchestrator.start_workflow_from_requirements(
            project_name=project_name,
            requirements=requirements
        )
        
        print(f"✅ Epic created and workflow started!")
        print(f"   Epic Key: {execution.epic_key}")
        print(f"   Execution ID: {execution.execution_id}")
        print(f"   Current Phase: {execution.current_phase.value}")
        
        return execution
        
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()
        return None


async def main():
    """Run tests"""
    
    print("\n" + "#"*70)
    print("#  JIRA-CENTRIC SDLC WORKFLOW TEST SUITE")
    print("#"*70)
    
    # Test 1: Workflow from existing Epic
    execution1 = await test_workflow_from_epic()
    
    # Test 2: Workflow from new requirements (uncomment to test)
    # execution2 = await test_workflow_from_requirements()
    
    print("\n" + "#"*70)
    print("#  TESTS COMPLETED")
    print("#"*70)
    
    if execution1:
        print(f"\n✅ Test 1 (From Epic): SUCCESS")
    else:
        print(f"\n❌ Test 1 (From Epic): FAILED")


if __name__ == "__main__":
    asyncio.run(main())
