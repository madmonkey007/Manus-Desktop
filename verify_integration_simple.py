"""
Simple PlanningManus integration verification (no emojis)
"""
import asyncio
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))


async def main():
    print("=" * 60)
    print("PlanningManus Integration Test")
    print("=" * 60)

    # Test 1: Import
    print("\n[Test 1] Import PlanningManus...")
    try:
        from app.agent.planning_manus import PlanningManus
        print("[OK] Import successful")
    except Exception as e:
        print(f"[FAIL] Import failed: {e}")
        return

    # Test 2: Create instance
    print("\n[Test 2] Create PlanningManus instance...")
    try:
        agent = await PlanningManus.create()
        print(f"[OK] Instance created: {agent.name}")
        print(f"     - Planning initialized: {agent._planning_initialized}")
        print(f"     - Current phase: {agent._current_phase}")
        print(f"     - Total tools: {len(agent.available_tools.tools)}")
        print(f"     - Tool names: {[t.name for t in agent.available_tools.tools]}")
    except Exception as e:
        print(f"[FAIL] Instance creation failed: {e}")
        import traceback
        traceback.print_exc()
        return

    # Test 3: Check think method override
    print("\n[Test 3] Verify think method override...")
    if 'think' in PlanningManus.__dict__:
        print("[OK] think method overridden by PlanningManus")
    else:
        print("[FAIL] think method not overridden")

    # Test 4: Check helper methods
    print("\n[Test 4] Verify helper methods...")
    methods = ['_auto_init_planning', '_force_read_plan']
    for method in methods:
        if hasattr(agent, method):
            print(f"[OK] {method} exists")
        else:
            print(f"[FAIL] {method} missing")

    # Test 5: Check main.py
    print("\n[Test 5] Verify main.py integration...")
    try:
        with open("main.py", "r", encoding="utf-8") as f:
            content = f.read()
            if "from app.agent.planning_manus import PlanningManus" in content:
                print("[OK] main.py imports PlanningManus")
            else:
                print("[WARN] main.py does not import PlanningManus")

            if "PlanningManus.create()" in content:
                print("[OK] main.py uses PlanningManus.create()")
            else:
                print("[WARN] main.py does not use PlanningManus.create()")
    except Exception as e:
        print(f"[FAIL] Could not check main.py: {e}")

    # Cleanup
    print("\n[Cleanup] Closing agent...")
    await agent.cleanup()
    print("[OK] Agent cleaned up")

    print("\n" + "=" * 60)
    print("INTEGRATION COMPLETE")
    print("=" * 60)

    print("\nUsage:")
    print("  python main.py --prompt \"Create a simple API\"")
    print("\nWhat PlanningManus does:")
    print("  1. Auto-detects complex tasks (3+ steps)")
    print("  2. Forces plan read every 5 steps")
    print("  3. Reminds to save findings every 3 steps")
    print("  4. Auto-injects plan into attention window")


if __name__ == "__main__":
    asyncio.run(main())
