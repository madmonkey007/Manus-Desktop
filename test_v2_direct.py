"""
测试 PlanningManusV2Direct - 激进优化版本
"""
import asyncio
import sys
from pathlib import Path

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent))

from app.agent.planning_manus_v2_direct import PlanningManusV2Direct
from app.logger import logger


async def test_v2_direct():
    """测试 V2 Direct 版本"""

    print("=" * 60)
    print("Testing PlanningManusV2Direct - Aggressive Optimization")
    print("=" * 60)

    # 简单任务：创建单个文件
    task = 'Create a file named "hello.txt" with content "Hello World"'

    print(f"\n[*] Task: {task}")
    print(f"\n{'=' * 60}\n")

    # 创建 agent
    agent = await PlanningManusV2Direct.create()

    # 记录开始时间
    import time
    start_time = time.time()

    try:
        # 执行任务
        result = await agent.run(task)

        # 计算耗时
        elapsed = time.time() - start_time

        # 输出结果
        print(f"\n{'=' * 60}")
        print("[*] Test Results:")
        print(f"{'=' * 60}")
        print(f"[*] Execution time: {elapsed:.1f}s")
        print(f"[*] Artifacts created: {len(agent.world_model.artifacts)}")
        print(f"[*] Actions taken: {len(agent.world_model.action_history)}")
        print(f"[*] Execution mode: {agent.world_model.execution_mode}")
        print(f"[*] Target file: {agent._target_file}")

        # 列出所有产出物
        if agent.world_model.artifacts:
            print(f"\n[*] Artifacts:")
            for artifact in agent.world_model.artifacts:
                print(f"  - {artifact.path} ({artifact.status})")

        # 列出所有行动
        if agent.world_model.action_history:
            print(f"\n[*] Actions:")
            for i, action in enumerate(agent.world_model.action_history, 1):
                print(f"  {i}. {action.tool} at {action.timestamp.strftime('%H:%M:%S')}")

        # 性能评估
        print(f"\n{'=' * 60}")
        print("[*] Performance Metrics:")
        print(f"{'=' * 60}")

        action_count = len(agent.world_model.action_history)
        if action_count <= 8:
            print(f"[SUCCESS] EXCELLENT: {action_count} actions (target: 5-8)")
        elif action_count <= 12:
            print(f"[WARN] GOOD: {action_count} actions (target: 5-8)")
        else:
            print(f"[FAIL] NEEDS IMPROVEMENT: {action_count} actions (target: 5-8)")

        if elapsed < 30:
            print(f"[SUCCESS] EXCELLENT: {elapsed:.1f}s (target: <30s)")
        elif elapsed < 60:
            print(f"[WARN] GOOD: {elapsed:.1f}s (target: <30s)")
        else:
            print(f"[FAIL] SLOW: {elapsed:.1f}s (target: <30s)")

        print(f"\n{'=' * 60}\n")

        return {
            "elapsed": elapsed,
            "actions": action_count,
            "artifacts": len(agent.world_model.artifacts),
            "mode": agent.world_model.execution_mode
        }

    except Exception as e:
        print(f"\n[ERROR] Error during test: {e}")
        import traceback
        traceback.print_exc()
        return None


async def run_comparison():
    """运行对比测试"""

    print("\n" + "=" * 60)
    print("[*] Running Comparison Test")
    print("=" * 60 + "\n")

    results = {}

    # 测试 V2 Direct
    print("Testing V2 Direct...")
    results["v2_direct"] = await test_v2_direct()

    # 等待一下
    await asyncio.sleep(2)

    # 输出对比结果
    if results["v2_direct"]:
        print("\n" + "=" * 60)
        print("[*] Final Results:")
        print("=" * 60)
        print(f"V2 Direct: {results['v2_direct']['actions']} actions, {results['v2_direct']['elapsed']:.1f}s")

        # 与目标对比
        target_actions = 5-8
        target_time = 30

        print(f"\n[*] Target: 5-8 actions, <30s")
        print(f"[*] Status: ", end="")

        if (5 <= results["v2_direct"]["actions"] <= 8 and
            results["v2_direct"]["elapsed"] < target_time):
            print("[SUCCESS] ALL TARGETS MET!")
        elif results["v2_direct"]["actions"] <= 12:
            print("[WARN] CLOSE TO TARGET")
        else:
            print("[FAIL] NEEDS FURTHER OPTIMIZATION")

    print("\n" + "=" * 60 + "\n")


if __name__ == "__main__":
    asyncio.run(run_comparison())
