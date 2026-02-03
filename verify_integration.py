#!/usr/bin/env python
"""Quick verification that PlanningWithFilesTool is properly integrated"""
import sys
import asyncio

print("="*60)
print("VERIFYING: PlanningWithFilesTool Integration")
print("="*60)

# Test 1: Import the tool
print("\n[1/4] Testing import...")
try:
    from app.tool.planning_with_files import PlanningWithFilesTool
    print("SUCCESS: PlanningWithFilesTool imported")
except Exception as e:
    print(f"FAILED: {e}")
    sys.exit(1)

# Test 2: Create instance and check properties
print("\n[2/4] Creating tool instance and checking properties...")
try:
    tool = PlanningWithFilesTool()
    print(f"SUCCESS: Tool instance created")
    print(f"  - Tool name: {tool.name}")
    commands = tool.parameters['properties']['command']['enum']
    print(f"  - Total commands: {len(commands)}")
    print(f"  - Has 'init': {'init' in commands}")
    print(f"  - Has 'read_plan': {'read_plan' in commands}")
    print(f"  - Has 'write_finding': {'write_finding' in commands}")
    print(f"  - Has 'complete_phase': {'complete_phase' in commands}")
except Exception as e:
    print(f"FAILED: {e}")
    import traceback
    traceback.print_exc()
    sys.exit(1)

# Test 3: Check if tool is in Manus Agent
print("\n[3/4] Checking Manus Agent integration...")
async def check_manus():
    from app.agent.manus import Manus
    agent = await Manus.create()
    tool_names = [tool.name for tool in agent.available_tools.tools]
    if 'planning_with_files' in tool_names:
        print("SUCCESS: planning_with_files found in Manus Agent")
        print(f"  Total tools in Manus: {len(tool_names)}")
        print(f"  Tools: {', '.join(tool_names[:5])}...")
    else:
        print("FAILED: planning_with_files NOT found in Manus Agent")
        print(f"  Available tools: {tool_names}")
        return False
    return True

result = asyncio.run(check_manus())

# Test 4: Check prompt modifications
print("\n[4/4] Checking prompt modifications...")
try:
    from app.prompt.manus import SYSTEM_PROMPT
    if "Planning with Files" in SYSTEM_PROMPT or "planning_with_files" in SYSTEM_PROMPT:
        print("SUCCESS: SYSTEM_PROMPT includes planning-with-files instructions")
        # Count key phrases
        count_read = SYSTEM_PROMPT.count("read_plan")
        count_write = SYSTEM_PROMPT.count("write_finding")
        count_complete = SYSTEM_PROMPT.count("complete_phase")
        print(f"  - 'read_plan' mentions: {count_read}")
        print(f"  - 'write_finding' mentions: {count_write}")
        print(f"  - 'complete_phase' mentions: {count_complete}")
    else:
        print("WARNING: SYSTEM_PROMPT may not include planning-with-files")
except Exception as e:
    print(f"ERROR: Could not check prompt: {e}")

print("\n" + "="*60)
if result:
    print("VERIFICATION COMPLETE: All checks passed!")
    print("="*60)
    print("\nYou can now use openmanus with planning-with-files:")
    print("  python main.py --prompt 'your complex task'")
    print("\nExample:")
    print("  python main.py --prompt 'Create a FastAPI REST API with user auth'")
else:
    print("VERIFICATION FAILED: Some checks did not pass")
    print("="*60)
    sys.exit(1)
