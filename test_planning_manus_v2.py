"""
PlanningManus V2 vs V1 性能对比测试

测试三个不同复杂度的任务，对比 V1 和 V2 的性能
"""
import asyncio
import time
from datetime import datetime

from app.agent.planning_manus import PlanningManus
from app.agent.planning_manus_v2 import PlanningManusV2


# 测试任务
TEST_TASKS = {
    "simple": "创建一个名为 hello.txt 的文件，内容为 'Hello World'",

    "medium": "创建一个关于冬天的简短童话故事，包含主角、情节和结局",

    "complex": "创建一个个人作品集网站，包含首页、关于、作品和联系四个页面的HTML文件"
}


class PerformanceTracker:
    """性能跟踪器"""

    def __init__(self):
        self.metrics = {
            "v1": {},
            "v2": {}
        }

    def record(self, version: str, task_name: str, metrics: dict):
        """记录性能指标"""
        if version not in self.metrics:
            self.metrics[version] = {}
        self.metrics[version][task_name] = metrics

    def print_comparison(self):
        """打印对比结果"""
        print("\n" + "="*80)
        print("📊 性能对比结果")
        print("="*80)

        for task_name in TEST_TASKS.keys():
            v1_metrics = self.metrics["v1"].get(task_name, {})
            v2_metrics = self.metrics["v2"].get(task_name, {})

            if not v1_metrics or not v2_metrics:
                continue

            print(f"\n🎯 任务: {task_name.upper()}")
            print("-" * 80)

            # 执行时间
            v1_time = v1_metrics.get("duration", 0)
            v2_time = v2_metrics.get("duration", 0)
            time_improvement = ((v1_time - v2_time) / v1_time * 100) if v1_time > 0 else 0

            print(f"⏱️  执行时间:")
            print(f"   V1: {v1_time:.2f}s")
            print(f"   V2: {v2_time:.2f}s")
            print(f"   改进: {time_improvement:+.1f}%")

            # 工具调用次数
            v1_tools = v1_metrics.get("tool_calls", 0)
            v2_tools = v2_metrics.get("tool_calls", 0)

            print(f"\n🔧 工具调用:")
            print(f"   V1: {v1_tools} 次")
            print(f"   V2: {v2_tools} 次")

            # 思考次数（如果有）
            v1_thoughts = v1_metrics.get("thoughts", 0)
            v2_thoughts = v2_metrics.get("thoughts", 0)
            thought_improvement = ((v1_thoughts - v2_thoughts) / v1_thoughts * 100) if v1_thoughts > 0 else 0

            print(f"\n🤔 思考次数:")
            print(f"   V1: {v1_thoughts} 次")
            print(f"   V2: {v2_thoughts} 次")
            print(f"   改进: {thought_improvement:+.1f}%")

            # 效率比
            v1_ratio = v1_thoughts / v1_tools if v1_tools > 0 else 0
            v2_ratio = v2_thoughts / v2_tools if v2_tools > 0 else 0

            print(f"\n📈 效率比 (思考/工具):")
            print(f"   V1: {v1_ratio:.1f}:1")
            print(f"   V2: {v2_ratio:.1f}:1")

            # 产出物数量
            v1_artifacts = v1_metrics.get("artifacts", 0)
            v2_artifacts = v2_metrics.get("artifacts", 0)

            print(f"\n✅ 产出物数量:")
            print(f"   V1: {v1_artifacts}")
            print(f"   V2: {v2_artifacts}")

    def print_summary(self):
        """打印总结"""
        print("\n" + "="*80)
        print("📋 总体总结")
        print("="*80)

        total_v1_time = sum(m.get("duration", 0) for m in self.metrics["v1"].values())
        total_v2_time = sum(m.get("duration", 0) for m in self.metrics["v2"].values())
        total_improvement = ((total_v1_time - total_v2_time) / total_v1_time * 100) if total_v1_time > 0 else 0

        print(f"\n⏱️  总执行时间:")
        print(f"   V1: {total_v1_time:.2f}s")
        print(f"   V2: {total_v2_time:.2f}s")
        print(f"   改进: {total_improvement:+.1f}%")

        print(f"\n✨ 结论:")
        if total_improvement > 30:
            print(f"   🎉 V2 版本性能显著优于 V1！")
        elif total_improvement > 10:
            print(f"   ✅ V2 版本性能优于 V1")
        elif total_improvement > -10:
            print(f"   ⚖️  V2 与 V1 性能相当")
        else:
            print(f"   ⚠️  V2 性能低于 V1，需要优化")


class MetricsCollector:
    """指标收集器"""

    def __init__(self):
        self.tool_calls = 0
        self.thoughts = 0
        self.artifacts = 0
        self.start_time = None
        self.end_time = None

    def start(self):
        """开始收集"""
        self.start_time = time.time()

    def stop(self):
        """停止收集"""
        self.end_time = time.time()

    @property
    def duration(self):
        """获取持续时间"""
        if self.start_time and self.end_time:
            return self.end_time - self.start_time
        return 0

    def to_dict(self):
        """转换为字典"""
        return {
            "duration": self.duration,
            "tool_calls": self.tool_calls,
            "thoughts": self.thoughts,
            "artifacts": self.artifacts
        }


async def test_v1(task_name: str, task: str) -> dict:
    """测试 V1 版本"""
    print(f"\n{'='*80}")
    print(f"🧪 测试 V1 - {task_name}")
    print(f"{'='*80}")
    print(f"任务: {task}")

    metrics = MetricsCollector()
    metrics.start()

    try:
        # 创建 V1 智能体
        agent = await PlanningManus.create()

        # 收集指标（通过 hook）
        original_execute = agent.execute_tool

        async def tracked_execute(command):
            metrics.tool_calls += 1
            result = await original_execute(command)
            return result

        agent.execute_tool = tracked_execute

        # 执行任务
        print(f"\n⏳ 开始执行...")
        result = await agent.run(task)

        metrics.stop()

        # 统计思考次数（估算）
        metrics.thoughts = len(agent.messages) // 2  # 粗略估算

        # 统计产出物（从 plan 文件）
        try:
            from pathlib import Path
            plan_file = Path("data/plans/task_plan.md")
            if plan_file.exists():
                content = plan_file.read_text()
                metrics.artifacts = content.count("✅") + content.count("- [x]")
        except:
            pass

        print(f"✅ 完成")
        print(f"   执行时间: {metrics.duration:.2f}s")
        print(f"   工具调用: {metrics.tool_calls} 次")
        print(f"   思考次数: {metrics.thoughts} 次（估算）")

        return metrics.to_dict()

    except Exception as e:
        print(f"❌ V1 测试失败: {e}")
        metrics.stop()
        return metrics.to_dict()

    finally:
        try:
            await agent.cleanup()
        except:
            pass


async def test_v2(task_name: str, task: str) -> dict:
    """测试 V2 版本"""
    print(f"\n{'='*80}")
    print(f"🧪 测试 V2 - {task_name}")
    print(f"{'='*80}")
    print(f"任务: {task}")

    metrics = MetricsCollector()
    metrics.start()

    try:
        # 创建 V2 智能体
        agent = await PlanningManusV2.create()

        # 收集指标
        original_execute = agent.execute_tool

        async def tracked_execute(command):
            metrics.tool_calls += 1
            result = await original_execute(command)
            return result

        agent.execute_tool = tracked_execute

        # 执行任务
        print(f"\n⏳ 开始执行...")
        result = await agent.run(task)

        metrics.stop()

        # 从世界模型获取指标
        metrics.thoughts = len(agent.world_model.action_history)
        metrics.artifacts = len(agent.world_model.artifacts)

        print(f"✅ 完成")
        print(f"   执行时间: {metrics.duration:.2f}s")
        print(f"   工具调用: {metrics.tool_calls} 次")
        print(f"   思考次数: {metrics.thoughts} 次")
        print(f"   产出物: {metrics.artifacts} 个")

        # 打印世界模型状态
        print(f"\n📊 世界模型状态:")
        print(f"   当前阶段: {agent.world_model.current_phase + 1}/{agent.world_model.total_phases}")
        print(f"   战略意图: {agent.world_model.strategic_intent[:50]}...")
        print(f"   执行模式: {agent.world_model.execution_mode}")

        return metrics.to_dict()

    except Exception as e:
        print(f"❌ V2 测试失败: {e}")
        import traceback
        traceback.print_exc()
        metrics.stop()
        return metrics.to_dict()

    finally:
        try:
            await agent.cleanup()
        except:
            pass


async def run_comparison_test():
    """运行对比测试"""

    print("\n" + "="*80)
    print("🚀 PlanningManus V1 vs V2 性能对比测试")
    print("="*80)
    print(f"开始时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    tracker = PerformanceTracker()

    # 测试每个任务
    for task_name, task in TEST_TASKS.items():
        print(f"\n\n{'#'*80}")
        print(f"# 测试任务: {task_name.upper()}")
        print(f"{'#'*80}")

        # 测试 V1
        v1_metrics = await test_v1(task_name, task)
        tracker.record("v1", task_name, v1_metrics)

        # 等待一下
        await asyncio.sleep(2)

        # 测试 V2
        v2_metrics = await test_v2(task_name, task)
        tracker.record("v2", task_name, v2_metrics)

        # 等待一下
        await asyncio.sleep(2)

    # 打印对比结果
    tracker.print_comparison()
    tracker.print_summary()

    print(f"\n结束时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print("="*80)


if __name__ == "__main__":
    print("""
================================================================================
PlanningManus V1 vs V2 Performance Comparison Test

Test Tasks:
  1. Simple Task - Create a single file
  2. Medium Task - Write a fairy tale
  3. Complex Task - Create a website

Metrics:
  - Execution Time
  - Tool Calls
  - Thought Count
  - Artifacts Count
================================================================================
    """)

    asyncio.run(run_comparison_test())
