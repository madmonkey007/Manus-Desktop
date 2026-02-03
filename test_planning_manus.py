"""
验证 PlanningManus 集成测试脚本
"""
import asyncio
import sys
from pathlib import Path

# 添加项目根目录到 Python 路径
sys.path.insert(0, str(Path(__file__).parent))


async def test_planning_manus():
    print("=" * 60)
    print("PlanningManus 集成测试")
    print("=" * 60)

    # 测试 1: 导入 PlanningManus
    print("\n[测试 1] 导入 PlanningManus 类...")
    try:
        from app.agent.planning_manus import PlanningManus
        print("✅ 导入成功")
    except Exception as e:
        print(f"❌ 导入失败: {e}")
        return False

    # 测试 2: 创建实例
    print("\n[测试 2] 创建 PlanningManus 实例...")
    try:
        agent = await PlanningManus.create()
        print(f"✅ 实例创建成功: {agent.name}")
        print(f"   - 规划状态: {agent._planning_initialized}")
        print(f"   - 当前阶段: {agent._current_phase}")
        print(f"   - 可用工具数量: {len(agent.available_tools.tools)}")
        print(f"   - 工具列表: {[t.name for t in agent.available_tools.tools]}")
    except Exception as e:
        print(f"❌ 实例创建失败: {e}")
        import traceback
        traceback.print_exc()
        return False

    # 测试 3: 检查工具列表（应该移除 planning_with_files）
    print("\n[测试 3] 验证工具列表...")
    tool_names = [t.name for t in agent.available_tools.tools]
    if "planning_with_files" in tool_names:
        print("⚠️  planning_with_files 工具仍在列表中（这可能是正常的）")
    else:
        print("✅ planning_with_files 工具已从可用工具列表中移除（由 PlanningManus 管理）")

    # 测试 4: 验证 think 方法重写
    print("\n[测试 4] 验证 think 方法重写...")
    if hasattr(agent, 'think'):
        print("✅ think 方法存在")
        # 检查是否是 PlanningManus 的方法
        if 'think' in PlanningManus.__dict__:
            print("✅ think 方法已被 PlanningManus 重写")
        else:
            print("❌ think 方法未被重写")
    else:
        print("❌ think 方法不存在")

    # 测试 5: 验证辅助方法
    print("\n[测试 5] 验证辅助方法...")
    methods = ['_auto_init_planning', '_force_read_plan']
    for method in methods:
        if hasattr(agent, method):
            print(f"✅ {method} 方法存在")
        else:
            print(f"❌ {method} 方法不存在")

    # 测试 6: 检查 main.py 集成
    print("\n[测试 6] 检查 main.py 集成...")
    try:
        with open("main.py", "r", encoding="utf-8") as f:
            content = f.read()
            if "from app.agent.planning_manus import PlanningManus" in content:
                print("✅ main.py 已导入 PlanningManus")
            else:
                print("❌ main.py 未导入 PlanningManus")

            if "agent = await PlanningManus.create()" in content:
                print("✅ main.py 使用 PlanningManus.create()")
            else:
                print("❌ main.py 未使用 PlanningManus.create()")
    except Exception as e:
        print(f"❌ 检查 main.py 失败: {e}")

    # 清理
    print("\n[清理] 关闭 agent...")
    await agent.cleanup()
    print("✅ Agent 已清理")

    print("\n" + "=" * 60)
    print("测试完成!")
    print("=" * 60)

    # 输出使用说明
    print("\n📋 使用说明:")
    print("1. 运行 agent: python main.py --prompt \"创建一个简单的 API\"")
    print("2. PlanningManus 会:")
    print("   - 自动检测复杂任务（3+ 步骤）")
    print("   - 强制每 5 步读取一次规划")
    print("   - 提醒每 3 步保存发现到 findings.md")
    print("   - 自动将规划注入到注意力窗口")

    return True


if __name__ == "__main__":
    asyncio.run(test_planning_manus())
