"""
V2 Direct 多场景测试套件
测试不同类型的任务以验证任务分诊和性能
"""
import asyncio
import sys
import os
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from app.agent.planning_manus_v2_direct import PlanningManusV2Direct
from app.logger import logger


async def test_scenario(scenario_name, task, expected_mode, cleanup_files=None):
    """测试单个场景"""

    print(f"\n{'=' * 60}")
    print(f"Scenario: {scenario_name}")
    print(f"{'=' * 60}")
    print(f"Task: {task}")
    print(f"Expected Mode: {expected_mode}\n")

    # 清理
    cleanup_files = cleanup_files or []
    for f in cleanup_files:
        file_path = f"workspace/{f}"
        if os.path.exists(file_path):
            os.remove(file_path)

    # 创建 agent
    agent = await PlanningManusV2Direct.create()

    # 执行
    start = time.time()
    try:
        result = await agent.run(task)
        elapsed = time.time() - start

        # 结果
        mode = agent.world_model.execution_mode
        actions = len(agent.world_model.action_history)
        artifacts = len(agent.world_model.artifacts)

        print(f"\nResults:")
        print(f"  Mode: {mode}")
        print(f"  Time: {elapsed:.1f}s")
        print(f"  Actions: {actions}")
        print(f"  Artifacts: {artifacts}")

        # 验证
        mode_match = mode == expected_mode
        performance_ok = elapsed < 30 and actions <= 8

        if mode_match:
            print(f"  ✓ Mode detection: {'PASS' if mode_match else 'FAIL'}")
        else:
            print(f"  ✗ Mode detection: Expected {expected_mode}, got {mode}")

        if performance_ok:
            print(f"  ✓ Performance: {'PASS' if performance_ok else 'FAIL'}")
        else:
            print(f"  ✗ Performance: Time={elapsed:.1f}s, Actions={actions}")

        status = "PASS" if (mode_match and performance_ok) else "PARTIAL"
        print(f"\n  Overall: {status}")

        return {
            "scenario": scenario_name,
            "mode": mode,
            "expected_mode": expected_mode,
            "mode_match": mode_match,
            "elapsed": elapsed,
            "actions": actions,
            "artifacts": artifacts,
            "performance_ok": performance_ok,
            "status": status
        }

    except Exception as e:
        print(f"\n  ERROR: {e}")
        return {
            "scenario": scenario_name,
            "status": "ERROR",
            "error": str(e)
        }


async def run_multiscenario_test():
    """运行多场景测试"""

    print("\n" + "=" * 60)
    print("[*] V2 Direct Multi-Scenario Test Suite")
    print("=" * 60)

    scenarios = [
        {
            "name": "Simple TXT File Creation",
            "task": 'Create a file named "hello.txt" with content "Hello World"',
            "expected_mode": "direct",
            "cleanup": ["hello.txt", "task_plan.md"]
        },
        {
            "name": "Markdown File Creation",
            "task": 'Create a file named "README.md" with content "# My Project"',
            "expected_mode": "direct",
            "cleanup": ["README.md", "task_plan.md"]
        },
        {
            "name": "Python File Creation",
            "task": 'Create a file named "script.py" with content "print(\'Hello\')"',
            "expected_mode": "direct",
            "cleanup": ["script.py", "task_plan.md"]
        },
        {
            "name": "JSON File Creation",
            "task": 'Create a file named "config.json" with content \'{"key": "value"}\'',
            "expected_mode": "direct",
            "cleanup": ["config.json", "task_plan.md"]
        },
        {
            "name": "Complex Task (Should not be direct)",
            "task": 'Create a complete web application with React and Node.js backend',
            "expected_mode": "structured",
            "cleanup": ["task_plan.md"]
        },
    ]

    results = []

    for i, scenario in enumerate(scenarios, 1):
        print(f"\n[{i}/{len(scenarios)}] Testing: {scenario['name']}")

        result = await test_scenario(
            scenario['name'],
            scenario['task'],
            scenario['expected_mode'],
            scenario['cleanup']
        )

        results.append(result)

        # 等待一下
        await asyncio.sleep(2)

    # 汇总结果
    print("\n" + "=" * 60)
    print("[*] TEST SUMMARY")
    print("=" * 60)

    print(f"\n{'Scenario':<30} {'Mode':<10} {'Match':<6} {'Perf':<6} {'Status':<10}")
    print("-" * 70)

    pass_count = 0
    partial_count = 0
    error_count = 0

    for r in results:
        if r["status"] == "ERROR":
            print(f"{r['scenario']:<30} {'ERROR':<10} {'-':<6} {'-':<6} {'ERROR':<10}")
            error_count += 1
        else:
            mode_check = "✓" if r["mode_match"] else "✗"
            perf_check = "✓" if r["performance_ok"] else "✗"
            print(f"{r['scenario']:<30} {r['mode']:<10} {mode_check:<6} {perf_check:<6} {r['status']:<10}")

            if r["status"] == "PASS":
                pass_count += 1
            else:
                partial_count += 1

    print("\n" + "=" * 60)
    print(f"Total: {len(results)} | Pass: {pass_count} | Partial: {partial_count} | Error: {error_count}")
    print("=" * 60 + "\n")

    return results


if __name__ == "__main__":
    asyncio.run(run_multiscenario_test())
