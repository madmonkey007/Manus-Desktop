"""
Simple test for PlanningManus V2
"""
import asyncio
import time

from app.agent.planning_manus_v2_fixed import PlanningManusV2


async def test_v2():
    """Test V2 with a simple task"""

    print("="*80)
    print("PlanningManus V2 - Quick Test")
    print("="*80)

    # Simple task
    task = "Create a file named hello.txt with content 'Hello World'"

    print(f"\nTask: {task}")

    # Create agent
    print("\nCreating agent...")
    agent = await PlanningManusV2.create()

    # Track metrics
    start_time = time.time()
    tool_calls = 0

    original_execute = agent.execute_tool

    async def tracked_execute(command):
        nonlocal tool_calls
        tool_calls += 1
        print(f"  [{tool_calls}] Tool: {command.function.name if command.function else 'unknown'}")
        result = await original_execute(command)
        return result

    agent.execute_tool = tracked_execute

    # Run task
    print("\nExecuting task...")
    try:
        result = await agent.run(task)

        duration = time.time() - start_time

        print(f"\nTask completed!")
        print(f"  Duration: {duration:.2f}s")
        print(f"  Tool calls: {tool_calls}")
        print(f"  Actions: {len(agent.world_model.action_history)}")
        print(f"  Artifacts: {len(agent.world_model.artifacts)}")
        print(f"  Current phase: {agent.world_model.current_phase + 1}/{agent.world_model.total_phases}")
        print(f"  Execution mode: {agent.world_model.execution_mode}")

        # Print artifacts
        print(f"\nArtifacts created:")
        for artifact in agent.world_model.artifacts:
            print(f"  - {artifact.path} ({artifact.type})")

        # Print action history
        print(f"\nAction history:")
        for i, action in enumerate(agent.world_model.action_history, 1):
            print(f"  {i}. {action.tool} - {action.reflection}")

        print("\n" + "="*80)
        print("TEST SUCCESSFUL")
        print("="*80)

    except Exception as e:
        print(f"\nERROR: {e}")
        import traceback
        traceback.print_exc()

    finally:
        await agent.cleanup()


if __name__ == "__main__":
    print("\nStarting PlanningManus V2 test...\n")
    asyncio.run(test_v2())
