"""
快速性能对比 - 仅测试 V2 Direct
"""
import asyncio
import sys
import os
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from app.agent.planning_manus_v2_direct import PlanningManusV2Direct


async def quick_test():
    """快速测试 V2 Direct"""

    # 清理
    for f in ["workspace/task_plan.md", "workspace/findings.md", "workspace/hello.txt"]:
        if os.path.exists(f):
            os.remove(f)

    # 创建 agent
    agent = await PlanningManusV2Direct.create()

    # 任务
    task = 'Create a file named "hello.txt" with content "Hello World"'

    print("=" * 60)
    print("V2 Direct Quick Test")
    print("=" * 60)
    print(f"\nTask: {task}\n")

    # 执行
    start = time.time()
    result = await agent.run(task)
    elapsed = time.time() - start

    # 结果
    actions = len(agent.world_model.action_history)
    artifacts = len(agent.world_model.artifacts)

    print("=" * 60)
    print("Results:")
    print("=" * 60)
    print(f"Time: {elapsed:.1f}s")
    print(f"Actions: {actions}")
    print(f"Artifacts: {artifacts}")
    print(f"Mode: {agent.world_model.execution_mode}")
    print()

    # 评估
    if actions <= 8 and elapsed < 30:
        print("[SUCCESS] All targets achieved!")
    elif actions <= 12:
        print("[GOOD] Close to target")
    else:
        print("[INFO] Needs improvement")

    print("\n" + "=" * 60 + "\n")

    return {
        "time": elapsed,
        "actions": actions,
        "artifacts": artifacts
    }


if __name__ == "__main__":
    asyncio.run(quick_test())
