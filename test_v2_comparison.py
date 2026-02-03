"""
PlanningManus 性能对比测试
对比 V1, V2-fixed, V2-direct 三个版本
"""
import asyncio
import sys
from pathlib import Path
import time

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent))

from app.agent.planning_manus import PlanningManus as PlanningManusV1
from app.agent.planning_manus_v2_fixed import PlanningManusV2
from app.agent.planning_manus_v2_direct import PlanningManusV2Direct
from app.logger import logger


async def test_version(agent_class, version_name, task):
    """测试单个版本"""

    print(f"\n{'=' * 60}")
    print(f"Testing {version_name}")
    print(f"{'=' * 60}\n")

    # 清理旧文件
    import os
    for f in ["workspace/task_plan.md", "workspace/findings.md", "workspace/hello.txt"]:
        if os.path.exists(f):
            os.remove(f)

    # 创建 agent
    agent = await agent_class.create()

    # 记录开始时间
    start_time = time.time()

    try:
        # 执行任务
        result = await agent.run(task)

        # 计算耗时
        elapsed = time.time() - start_time

        # 收集指标
        metrics = {
            "version": version_name,
            "elapsed": elapsed,
            "success": result is not None,
        }

        # V2 特有指标
        if hasattr(agent, 'world_model'):
            metrics["actions"] = len(agent.world_model.action_history)
            metrics["artifacts"] = len(agent.world_model.artifacts)
            metrics["mode"] = agent.world_model.execution_mode
        else:
            metrics["actions"] = "N/A"
            metrics["artifacts"] = "N/A"
            metrics["mode"] = "N/A"

        return metrics

    except Exception as e:
        print(f"[ERROR] {version_name} failed: {e}")
        return {
            "version": version_name,
            "elapsed": time.time() - start_time,
            "success": False,
            "error": str(e)
        }


async def run_comparison():
    """运行完整对比测试"""

    print("\n" + "=" * 60)
    print("[*] PlanningManus Performance Comparison Test")
    print("=" * 60)

    # 测试任务：简单文件创建
    task = 'Create a file named "hello.txt" with content "Hello World"'

    print(f"\n[*] Task: {task}")
    print(f"[*] Target: <30s, 5-8 actions\n")

    results = {}

    # 测试 V2 Direct（最快版本）
    print("\n[1/3] Testing V2 Direct (Optimized)...")
    results["v2_direct"] = await test_version(
        PlanningManusV2Direct,
        "V2 Direct",
        task
    )
    await asyncio.sleep(2)

    # 测试 V2 Fixed
    print("\n[2/3] Testing V2 Fixed...")
    results["v2_fixed"] = await test_version(
        PlanningManusV2,
        "V2 Fixed",
        task
    )
    await asyncio.sleep(2)

    # 测试 V1（基准）
    print("\n[3/3] Testing V1 (Baseline)...")
    results["v1"] = await test_version(
        PlanningManusV1,
        "V1 (Original)",
        task
    )

    # 输出对比结果
    print("\n" + "=" * 60)
    print("[*] COMPARISON RESULTS")
    print("=" * 60)

    print(f"\n{'Version':<20} {'Time':<10} {'Actions':<10} {'Status':<10}")
    print("-" * 60)

    for key in ["v2_direct", "v2_fixed", "v1"]:
        if key in results:
            r = results[key]
            status = "PASS" if r["success"] else "FAIL"
            actions = r.get("actions", "N/A")
            if actions == "N/A":
                actions = "-"
            print(f"{r['version']:<20} {r['elapsed']:.1f}s      {actions:<10} {status:<10}")

    # 性能分析
    print("\n" + "=" * 60)
    print("[*] PERFORMANCE ANALYSIS")
    print("=" * 60)

    if "v1" in results and "v2_direct" in results:
        v1_time = results["v1"]["elapsed"]
        v2_direct_time = results["v2_direct"]["elapsed"]
        time_improvement = ((v1_time - v2_direct_time) / v1_time) * 100

        print(f"\n[*] V2 Direct vs V1:")
        print(f"    Time: {v1_time:.1f}s -> {v2_direct_time:.1f}s ({time_improvement:.1f}% faster)")

        if isinstance(results["v2_direct"].get("actions"), int):
            v2_actions = results["v2_direct"]["actions"]
            print(f"    Actions: ~20+ -> {v2_actions} (~{(1 - v2_actions/20)*100:.1f}% reduction)")

    # 目标达成评估
    print("\n" + "=" * 60)
    print("[*] TARGET ACHIEVEMENT")
    print("=" * 60)

    target_time = 30
    target_actions_min = 5
    target_actions_max = 8

    if "v2_direct" in results and results["v2_direct"]["success"]:
        r = results["v2_direct"]
        time_ok = r["elapsed"] < target_time
        actions_ok = target_actions_min <= r.get("actions", 99) <= target_actions_max

        print(f"\n[*] V2 Direct Performance:")
        print(f"    Time: {r['elapsed']:.1f}s (target: <{target_time}s) - {'[PASS]' if time_ok else '[FAIL]'}")
        print(f"    Actions: {r.get('actions', 'N/A')} (target: {target_actions_min}-{target_actions_max}) - {'[PASS]' if actions_ok else '[FAIL]'}")

        if time_ok and actions_ok:
            print(f"\n[SUCCESS] ALL TARGETS ACHIEVED!")
        elif time_ok or actions_ok:
            print(f"\n[WARN] PARTIAL SUCCESS")
        else:
            print(f"\n[FAIL] TARGETS NOT MET")

    print("\n" + "=" * 60 + "\n")

    return results


if __name__ == "__main__":
    asyncio.run(run_comparison())
