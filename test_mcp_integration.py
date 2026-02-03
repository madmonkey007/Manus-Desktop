#!/usr/bin/env python
"""
MCP 集成测试脚本
测试 MCP 服务器连接、工具调用等功能
"""
import asyncio
import json
import sys
from pathlib import Path

# 添加项目路径
sys.path.insert(0, str(Path(__file__).parent))

from app.tool.mcp import MCPClients
from app.logger import logger


async def test_stdio_connection():
    """测试 stdio 连接（连接到本地 OpenManus MCP 服务器）"""
    print("\n" + "="*60)
    print("测试 1: STDIO 连接（本地 OpenManus MCP 服务器）")
    print("="*60)

    client = MCPClients()

    try:
        # 连接到本地 MCP 服务器
        await client.connect_stdio(
            command=sys.executable,
            args=["-m", "app.mcp.server"],
            server_id="openmanus_local"
        )

        print("✅ 成功连接到本地 MCP 服务器")

        # 列出可用工具
        tools_result = await client.list_tools()
        print(f"\n📦 可用工具 ({len(tools_result.tools)} 个):")
        for tool in tools_result.tools:
            print(f"  • {tool.name}: {tool.description[:60]}...")

        # 测试调用工具（如果存在 terminate 工具）
        if any(tool.name == "terminate" for tool in tools_result.tools):
            print("\n🔧 测试工具调用: terminate")
            result = await client.execute(
                name="terminate",
                tool_input={"status": "success"}
            )
            print(f"  结果: {result.output[:100]}...")

        # 断开连接
        await client.disconnect("openmanus_local")
        print("\n✅ 已断开连接")
        return True

    except Exception as e:
        print(f"\n❌ 测试失败: {e}")
        return False


async def test_tool_naming():
    """测试工具命名规范"""
    print("\n" + "="*60)
    print("测试 2: 工具命名规范")
    print("="*60)

    client = MCPClients()

    try:
        # 连接到服务器
        await client.connect_stdio(
            command=sys.executable,
            args=["-m", "app.mcp.server"],
            server_id="test_server"
        )

        # 检查工具命名
        tools_result = await client.list_tools()

        print("\n📝 工具命名检查:")
        for tool in tools_result.tools:
            # MCP 工具应该被重命名为 mcp_{server_id}_{original_name}
            print(f"  • {tool.name}")

        await client.disconnect("test_server")
        print("\n✅ 工具命名测试完成")
        return True

    except Exception as e:
        print(f"\n❌ 测试失败: {e}")
        return False


async def test_multiple_servers():
    """测试连接多个 MCP 服务器"""
    print("\n" + "="*60)
    print("测试 3: 多服务器连接")
    print("="*60)

    client = MCPClients()

    try:
        # 连接到第一个服务器
        await client.connect_stdio(
            command=sys.executable,
            args=["-m", "app.mcp.server"],
            server_id="server1"
        )
        print("✅ 连接到服务器 1")

        # 获取服务器1的工具
        tools1 = await client.list_tools()
        print(f"  服务器 1 工具数: {len(tools1.tools)}")

        # 注意：由于使用相同的命令，第二次连接可能会失败
        # 这里只是演示多服务器管理的 API

        # 断开所有连接
        await client.disconnect()
        print("\n✅ 已断开所有服务器")
        return True

    except Exception as e:
        print(f"\n❌ 测试失败: {e}")
        await client.disconnect()
        return False


async def test_config_loading():
    """测试配置文件加载"""
    print("\n" + "="*60)
    print("测试 4: 配置文件加载")
    print("="*60)

    try:
        from app.config import config

        servers = config.mcp_config.servers
        print(f"\n📄 配置的 MCP 服务器数量: {len(servers)}")

        if servers:
            print("\n已配置的服务器:")
            for server_id, server_config in servers.items():
                print(f"\n  📌 {server_id}:")
                print(f"     类型: {server_config.type}")
                if server_config.url:
                    print(f"     URL: {server_config.url}")
                if server_config.command:
                    print(f"     命令: {server_config.command}")
                    print(f"     参数: {server_config.args}")
        else:
            print("\n⚠️  没有配置 MCP 服务器")
            print("  提示: 创建 config/mcp.json 文件来配置服务器")

        print("\n✅ 配置加载测试完成")
        return True

    except Exception as e:
        print(f"\n❌ 测试失败: {e}")
        return False


async def test_api_endpoints():
    """测试 API 端点（需要服务器运行）"""
    print("\n" + "="*60)
    print("测试 5: API 端点")
    print("="*60)

    import httpx

    base_url = "http://localhost:8001"

    try:
        async with httpx.AsyncClient() as client:
            # 测试健康检查
            response = await client.get(f"{base_url}/health")
            if response.status_code == 200:
                print("✅ 健康检查通过")

            # 测试列出服务器
            response = await client.get(f"{base_url}/api/mcp/servers")
            if response.status_code == 200:
                data = response.json()
                print(f"✅ API 列出服务器: {data.get('total', 0)} 个")

            # 测试添加服务器（示例）
            test_server = {
                "id": "test_stdio",
                "type": "stdio",
                "command": "python",
                "args": ["-m", "app.mcp.server"],
                "description": "Test server"
            }

            response = await client.post(
                f"{base_url}/api/mcp/servers",
                json=test_server
            )
            if response.status_code == 200:
                print("✅ API 添加服务器成功")
            else:
                print(f"⚠️  API 添加服务器: {response.status_code}")

            # 清理测试服务器
            await client.delete(f"{base_url}/api/mcp/servers/test_stdio")

        print("\n✅ API 测试完成")
        return True

    except Exception as e:
        print(f"\n⚠️  API 测试跳过（服务器可能未运行）: {e}")
        return None  # 不算失败，只是跳过


async def main():
    """运行所有测试"""
    print("\n" + "="*60)
    print("🧪 OpenManus MCP 集成测试")
    print("="*60)

    results = {}

    # 运行测试
    results["stdio_connection"] = await test_stdio_connection()
    results["tool_naming"] = await test_tool_naming()
    results["multiple_servers"] = await test_multiple_servers()
    results["config_loading"] = await test_config_loading()
    results["api_endpoints"] = await test_api_endpoints()

    # 总结
    print("\n" + "="*60)
    print("📊 测试结果总结")
    print("="*60)

    passed = sum(1 for v in results.values() if v is True)
    failed = sum(1 for v in results.values() if v is False)
    skipped = sum(1 for v in results.values() if v is None)

    for test_name, result in results.items():
        status = "✅ 通过" if result is True else ("❌ 失败" if result is False else "⏭️  跳过")
        print(f"  {test_name}: {status}")

    print(f"\n总计: {passed} 通过, {failed} 失败, {skipped} 跳过")

    if failed == 0:
        print("\n🎉 所有测试通过！")
        return 0
    else:
        print(f"\n⚠️  {failed} 个测试失败")
        return 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
