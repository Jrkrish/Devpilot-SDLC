"""
Test Jira Push Speed - Compare Sequential vs Parallel Batch Creation

This script tests the speed of the new parallel batch creation vs sequential.
"""

import asyncio
import time
import sys
import os

# Add src to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), 'src'))

from src.dev_pilot.integrations.jira_workflow_service import JiraWorkflowService
from loguru import logger

# Configure logger
logger.remove()
logger.add(sys.stdout, format="{time:HH:mm:ss} | {level} | {message}", level="INFO")


# Sample user stories for testing
SAMPLE_STORIES = [
    {
        "title": "US-001: User Login with Email",
        "description": "As a user, I want to login with my email and password so that I can access my account.",
        "acceptance_criteria": "- Email validation\n- Password must be 8+ characters\n- Show error on invalid credentials",
        "story_points": 3
    },
    {
        "title": "US-002: User Registration",
        "description": "As a new user, I want to register an account so that I can use the platform.",
        "acceptance_criteria": "- Collect name, email, password\n- Email verification required\n- Password strength indicator",
        "story_points": 5
    },
    {
        "title": "US-003: Password Reset",
        "description": "As a user, I want to reset my password if I forget it.",
        "acceptance_criteria": "- Send reset link via email\n- Link expires in 24 hours\n- Require new password confirmation",
        "story_points": 3
    },
    {
        "title": "US-004: User Profile Management",
        "description": "As a user, I want to update my profile information.",
        "acceptance_criteria": "- Edit name, avatar, bio\n- Change email with verification\n- Update notification preferences",
        "story_points": 5
    },
    {
        "title": "US-005: Dashboard Overview",
        "description": "As a user, I want to see a dashboard with key metrics and recent activity.",
        "acceptance_criteria": "- Show summary cards\n- Display recent activity feed\n- Quick action buttons",
        "story_points": 8
    },
]


async def test_sequential_creation(jira: JiraWorkflowService, epic_key: str, stories: list) -> dict:
    """Test sequential story creation (old method)."""
    logger.info("=" * 60)
    logger.info("TESTING SEQUENTIAL CREATION (Old Method)")
    logger.info("=" * 60)
    
    start_time = time.time()
    created_issues = []
    failed = 0
    
    for i, story in enumerate(stories, 1):
        logger.info(f"Creating story {i}/{len(stories)}: {story['title'][:40]}...")
        try:
            result = await jira.create_user_story(
                title=story["title"],
                user_story=story["description"],
                acceptance_criteria=story["acceptance_criteria"],
                epic_key=epic_key,
                story_points=story.get("story_points")
            )
            if result.get("success"):
                key = result.get("data", {}).get("key") or result.get("data", {}).get("issue", {}).get("key")
                if key:
                    created_issues.append(key)
                    logger.info(f"  ✓ Created: {key}")
            else:
                failed += 1
                logger.error(f"  ✗ Failed: {result.get('message')}")
        except Exception as e:
            failed += 1
            logger.error(f"  ✗ Error: {e}")
    
    end_time = time.time()
    duration_ms = int((end_time - start_time) * 1000)
    
    result = {
        "method": "SEQUENTIAL",
        "total": len(stories),
        "succeeded": len(created_issues),
        "failed": failed,
        "duration_ms": duration_ms,
        "avg_per_story_ms": duration_ms // len(stories) if stories else 0,
        "created_issues": created_issues
    }
    
    logger.info(f"\nSEQUENTIAL RESULTS:")
    logger.info(f"  Total: {result['total']} stories")
    logger.info(f"  Succeeded: {result['succeeded']}")
    logger.info(f"  Failed: {result['failed']}")
    logger.info(f"  Duration: {result['duration_ms']}ms ({result['duration_ms']/1000:.2f}s)")
    logger.info(f"  Avg per story: {result['avg_per_story_ms']}ms")
    
    return result


async def test_batch_creation(jira: JiraWorkflowService, epic_key: str, stories: list) -> dict:
    """Test parallel batch story creation (new method)."""
    logger.info("=" * 60)
    logger.info("TESTING PARALLEL BATCH CREATION (New Method)")
    logger.info("=" * 60)
    
    start_time = time.time()
    
    result = await jira.create_user_stories_batch(
        stories=stories,
        epic_key=epic_key,
        max_parallel=10,
        max_retries=3
    )
    
    end_time = time.time()
    duration_ms = int((end_time - start_time) * 1000)
    
    # Override with our timing (more accurate)
    result["duration_ms"] = duration_ms
    result["method"] = "PARALLEL BATCH"
    result["avg_per_story_ms"] = duration_ms // len(stories) if stories else 0
    
    logger.info(f"\nPARALLEL BATCH RESULTS:")
    logger.info(f"  Total: {result['total']} stories")
    logger.info(f"  Succeeded: {result['succeeded']}")
    logger.info(f"  Failed: {result['failed']}")
    logger.info(f"  Retries used: {result.get('retries_used', 0)}")
    logger.info(f"  Duration: {result['duration_ms']}ms ({result['duration_ms']/1000:.2f}s)")
    logger.info(f"  Avg per story: {result['avg_per_story_ms']}ms")
    
    return result


async def run_speed_test(epic_key: str, num_stories: int = 5):
    """Run the speed comparison test."""
    
    logger.info("=" * 60)
    logger.info("JIRA PUSH SPEED TEST")
    logger.info("=" * 60)
    logger.info(f"Epic Key: {epic_key}")
    logger.info(f"Number of stories: {num_stories}")
    
    # Initialize Jira service
    jira = JiraWorkflowService()
    
    # Prepare stories (duplicate sample if needed)
    stories = []
    for i in range(num_stories):
        base_story = SAMPLE_STORIES[i % len(SAMPLE_STORIES)].copy()
        base_story["title"] = f"[Test {i+1}] {base_story['title']}"
        stories.append(base_story)
    
    logger.info(f"\nPrepared {len(stories)} test stories")
    
    # Test 1: Sequential creation
    logger.info("\n" + "=" * 60)
    seq_result = await test_sequential_creation(jira, epic_key, stories[:num_stories//2] if num_stories > 2 else stories[:1])
    
    # Test 2: Parallel batch creation  
    logger.info("\n" + "=" * 60)
    batch_result = await test_batch_creation(jira, epic_key, stories[num_stories//2:] if num_stories > 2 else stories[1:])
    
    # Comparison
    logger.info("\n" + "=" * 60)
    logger.info("SPEED COMPARISON")
    logger.info("=" * 60)
    
    seq_per_story = seq_result["avg_per_story_ms"]
    batch_per_story = batch_result["avg_per_story_ms"]
    
    if batch_per_story > 0:
        speedup = seq_per_story / batch_per_story
        logger.info(f"\n  Sequential: {seq_per_story}ms per story")
        logger.info(f"  Parallel:   {batch_per_story}ms per story")
        logger.info(f"\n  🚀 SPEEDUP: {speedup:.1f}x FASTER!")
        
        # Estimate for larger batches
        logger.info(f"\n  Estimated times for 10 stories:")
        logger.info(f"    Sequential: ~{seq_per_story * 10 / 1000:.1f}s")
        logger.info(f"    Parallel:   ~{batch_per_story * 10 / 1000:.1f}s")
    
    # Cleanup info
    all_created = seq_result.get("created_issues", []) + batch_result.get("created_issues", [])
    if all_created:
        logger.info(f"\n  Created issues (you may want to delete these):")
        for key in all_created:
            logger.info(f"    - {key}")
    
    return {
        "sequential": seq_result,
        "parallel": batch_result,
        "speedup": speedup if batch_per_story > 0 else 0
    }


async def run_batch_only_test(epic_key: str, num_stories: int = 5):
    """Run only the batch test (faster for validation)."""
    
    logger.info("=" * 60)
    logger.info("JIRA BATCH PUSH SPEED TEST")
    logger.info("=" * 60)
    logger.info(f"Epic Key: {epic_key}")
    logger.info(f"Number of stories: {num_stories}")
    
    # Initialize Jira service
    jira = JiraWorkflowService()
    
    # Prepare stories
    stories = []
    for i in range(num_stories):
        base_story = SAMPLE_STORIES[i % len(SAMPLE_STORIES)].copy()
        base_story["title"] = f"[SpeedTest-{i+1}] {base_story['title']}"
        stories.append(base_story)
    
    logger.info(f"\nCreating {len(stories)} stories in parallel batch mode...")
    
    # Run batch test
    result = await test_batch_creation(jira, epic_key, stories)
    
    # Summary
    logger.info("\n" + "=" * 60)
    logger.info("SUMMARY")
    logger.info("=" * 60)
    logger.info(f"  Stories: {result['total']}")
    logger.info(f"  Succeeded: {result['succeeded']}")
    logger.info(f"  Failed: {result['failed']}")
    logger.info(f"  Total time: {result['duration_ms']}ms ({result['duration_ms']/1000:.2f}s)")
    logger.info(f"  Avg per story: {result['avg_per_story_ms']}ms")
    
    if result['succeeded'] > 0:
        logger.info(f"\n  ✅ Created issues:")
        for key in result.get("created_issues", []):
            logger.info(f"    - {key}")
    
    return result


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Test Jira push speed")
    parser.add_argument("epic_key", help="Jira Epic key (e.g., WD-1, DEV-1)")
    parser.add_argument("-n", "--num-stories", type=int, default=5, help="Number of stories to create (default: 5)")
    parser.add_argument("--compare", action="store_true", help="Compare sequential vs parallel (creates 2x stories)")
    
    args = parser.parse_args()
    
    if args.compare:
        asyncio.run(run_speed_test(args.epic_key, args.num_stories))
    else:
        asyncio.run(run_batch_only_test(args.epic_key, args.num_stories))
