#!/usr/bin/env python3
"""
Agent 诊断脚本 - 检查为什么 Agent 立即退出
"""
import asyncio
import sys
sys.path.insert(0, '/app/OpenManus')

from app.agent.planning_manus import PlanningManus
from app.logger import logger

async def main():
    print("="*60)
    print("AGENT 诊断开始")
    print("="*60)

    # 创建 agent
    agent = await PlanningManus.create()

    print(f"\n✅ Agent 创建成功")
    print(f"   - max_steps: {agent.max_steps}")
    print(f"   - current_step: {agent.current_step}")
    print(f"   - state: {agent.state}")

    # 添加测试消息
    test_message = "创建一个简单的Python待办事项管理脚本"
    agent.messages = [test_message]

    print(f"\n📝 添加测试消息: {test_message}")

    # 调用 think() 方法
    print(f"\n🧠 调用 think() 方法...")
    try:
        result = await agent.think()
        print(f"   - think() 返回值: {result}")
        print(f"   - 类型: {type(result)}")
    except Exception as e:
        print(f"   ❌ 错误: {e}")
        import traceback
        traceback.print_exc()

    print(f"\n✅ 诊断完成")
    print("="*60)

if __name__ == "__main__":
    asyncio.run(main())
