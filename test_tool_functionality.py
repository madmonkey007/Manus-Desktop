#!/usr/bin/env python
"""Simple functional test of PlanningWithFilesTool"""
import asyncio
import os
import sys

async def test_tool():
    """Test the planning_with_files tool functionality"""
    from app.tool.planning_with_files import PlanningWithFilesTool

    print("="*60)
    print("FUNCTIONAL TEST: PlanningWithFilesTool")
    print("="*60)

    tool = PlanningWithFilesTool()

    # Test 1: Initialize plan
    print("\n[Test 1] Initializing plan...")
    result = await tool.execute(
        command="init",
        goal="Test goal: Create a simple API",
        phases=[
            "Phase 1: Design",
            "Phase 2: Implement",
            "Phase 3: Test"
        ]
    )

    if result.error:
        print(f"FAILED: {result.error}")
        return False
    print(f"SUCCESS: {result.output[:100]}...")

    # Check files were created
    if not os.path.exists(tool.TASK_PLAN_FILE):
        print(f"FAILED: {tool.TASK_PLAN_FILE} not created")
        return False
    print(f"SUCCESS: {tool.TASK_PLAN_FILE} created")

    # Test 2: Read plan
    print("\n[Test 2] Reading plan...")
    result = await tool.execute(command="read_plan")
    if result.error:
        print(f"FAILED: {result.error}")
        return False
    print(f"SUCCESS: Plan read successfully")
    print(f"Content preview: {result.output[:150]}...")

    # Test 3: Write finding
    print("\n[Test 3] Writing finding...")
    result = await tool.execute(
        command="write_finding",
        finding="Test discovery: FastAPI is awesome",
        category="Discovery"
    )
    if result.error:
        print(f"FAILED: {result.error}")
        return False
    print(f"SUCCESS: {result.output[:100]}...")

    # Test 4: Complete phase
    print("\n[Test 4] Completing phase 1...")
    result = await tool.execute(
        command="complete_phase",
        phase_num=1
    )
    if result.error:
        print(f"FAILED: {result.error}")
        return False
    print(f"SUCCESS: {result.output[:100]}...")

    # Test 5: Get status
    print("\n[Test 5] Getting status...")
    result = await tool.execute(command="get_status")
    if result.error:
        print(f"FAILED: {result.error}")
        return False
    print(f"SUCCESS: {result.output}")

    print("\n" + "="*60)
    print("ALL TESTS PASSED!")
    print("="*60)

    # Show file contents
    print("\nGenerated files:")
    print(f"\n--- {tool.TASK_PLAN_FILE} ---")
    with open(tool.TASK_PLAN_FILE, 'r') as f:
        print(f.read()[:300])

    print(f"\n--- {tool.FINDINGS_FILE} ---")
    with open(tool.FINDINGS_FILE, 'r') as f:
        print(f.read()[:200])

    return True

if __name__ == "__main__":
    try:
        result = asyncio.run(test_tool())
        sys.exit(0 if result else 1)
    except Exception as e:
        print(f"\nERROR: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
