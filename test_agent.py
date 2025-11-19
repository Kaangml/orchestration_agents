#!/usr/bin/env python3
"""Quick test script to verify the orchestration agent setup."""

import asyncio
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent / "src"))

from src.agents import orchestrator
from src.config.logging_config import setup_logging
from src.utils.manager import memory_manager


async def main():
    """Run a simple test of the orchestration system."""
    setup_logging()
    
    print("🚀 Testing Orchestration Agent\n")
    
    # Create a session
    print("Creating session...")
    session = await memory_manager.create_session()
    print(f"✓ Session created: {session.session_id}\n")
    
    # Test task planning
    print("Testing task planning with sample input...")
    test_input = "Create a Python script that reads a CSV file and generates a summary report"
    
    result = await orchestrator.process_user_input(
        session_id=session.session_id,
        user_input=test_input,
    )
    
    print(f"\n📝 Orchestrator Response:")
    print(f"Success: {result.get('success', False)}")
    print(f"Requires Input: {result.get('requires_user_input', False)}")
    print(f"Awaiting Feedback: {result.get('awaiting_feedback', False)}")
    print(f"\nMessage:\n{result.get('message', 'No message')}")
    
    if result.get('task_plan'):
        print(f"\n📋 Task Plan Generated:")
        import json
        print(json.dumps(result['task_plan'], indent=2))
    
    # Load session and verify state
    loaded_session = await memory_manager.get_session(session.session_id)
    print(f"\n💾 Session State:")
    print(f"Messages: {len(loaded_session.conversation_history)}")
    print(f"Tasks: {len(loaded_session.tasks)}")
    
    print("\n✅ Test completed successfully!")


if __name__ == "__main__":
    asyncio.run(main())
