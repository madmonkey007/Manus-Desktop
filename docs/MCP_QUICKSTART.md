# MCP 快速入门指南

## 5 分钟快速开始

### 步骤 1: 启动 OpenManus MCP Server

```bash
# 方式 1: stdio 模式（默认）
python run_mcp_server.py

# 方式 2: SSE 模式（推荐用于 Web 应用）
python run_mcp_server_sse.py --host 0.0.0.0 --port 8000
```

### 步骤 2: 配置 MCP 服务器

创建 `config/mcp.json`：

```json
{
  "mcpServers": {
    "filesystem": {
      "type": "stdio",
      "command": "npx",
      "args": ["-y", "@modelcontextprotocol/server-filesystem", "./workspace"]
    }
  }
}
```

### 步骤 3: 使用 MCP 工具

```python
from app.agent.planning_manus import PlanningManus

# 创建 Agent（会自动连接 MCP 服务器）
agent = await PlanningManus.create()

# 使用 MCP 工具
result = await agent.run("使用 filesystem 工具列出当前目录的文件")
```

## 常见使用场景

### 场景 1: 本地文件操作

使用 Filesystem MCP 服务器操作本地文件：

```json
{
  "mcpServers": {
    "filesystem": {
      "type": "stdio",
      "command": "npx",
      "args": ["-y", "@modelcontextprotocol/server-filesystem", "/path/to/files"]
    }
  }
}
```

### 场景 2: GitHub 操作

使用 GitHub MCP 服务器管理仓库：

```json
{
  "mcpServers": {
    "github": {
      "type": "stdio",
      "command": "npx",
      "args": ["-y", "@modelcontextprotocol/server-github"],
      "env": {
        "GITHUB_TOKEN": "ghp_xxxxx"
      }
    }
  }
}
```

### 场景 3: 网络搜索

使用 Brave Search MCP 服务器搜索网络：

```json
{
  "mcpServers": {
    "brave-search": {
      "type": "stdio",
      "command": "npx",
      "args": ["-y", "@modelcontextprotocol/server-brave-search"],
      "env": {
        "BRAVE_API_KEY": "your-api-key"
      }
    }
  }
}
```

## API 使用示例

### 列出所有 MCP 服务器

```bash
curl http://localhost:8001/api/mcp/servers
```

### 添加新的 MCP 服务器

```bash
curl -X POST http://localhost:8001/api/mcp/servers \
  -H "Content-Type: application/json" \
  -d '{
    "id": "my-server",
    "type": "stdio",
    "command": "python",
    "args": ["-m", "my_mcp_server"],
    "description": "My custom MCP server"
  }'
```

### 删除 MCP 服务器

```bash
curl -X DELETE http://localhost:8001/api/mcp/servers/my-server
```

### 测试服务器连接

```bash
curl -X POST http://localhost:8001/api/mcp/servers/filesystem/test
```

## 创建自定义 MCP 服务器

### 使用 FastMCP（推荐）

```python
# my_server.py
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("My Server")

@mcp.tool()
def hello(name: str) -> str:
    """Say hello to someone"""
    return f"Hello, {name}!"

@mcp.tool()
async def calculate(expression: str) -> float:
    """Calculate a mathematical expression"""
    try:
        return eval(expression)
    except:
        return 0.0

if __name__ == "__main__":
    mcp.run(transport="stdio")
```

### 在 OpenManus 中使用

```json
{
  "mcpServers": {
    "my-server": {
      "type": "stdio",
      "command": "python",
      "args": ["my_server.py"],
      "description": "My custom MCP server"
    }
  }
}
```

## 故障排除

### 问题：无法连接到 MCP 服务器

**解决方案**：

1. 检查服务器是否正在运行：
   ```bash
   # stdio 模式
   python -m app.mcp.server

   # SSE 模式
   curl http://localhost:8000/health
   ```

2. 检查配置文件：
   ```bash
   cat config/mcp.json
   ```

3. 查看日志：
   ```bash
   tail -f logs/mcp.log
   ```

### 问题：工具未出现在 Agent 中

**解决方案**：

1. 确认 Agent 初始化：
   ```python
   agent = await PlanningManus.create()
   ```

2. 检查连接日志：
   ```python
   # 应该看到类似日志
   # INFO: Connected to MCP server filesystem
   ```

3. 验证工具名称：
   - MCP 工具会被重命名为 `mcp_{server_id}_{tool_name}`
   - 例如：`mcp_filesystem_read_file`

### 问题：stdio 模式无法工作

**解决方案**：

1. 确保 Python 路径正确：
   ```bash
   which python
   ```

2. 检查命令参数：
   ```json
   {
     "command": "python",
     "args": ["-m", "app.mcp.server"]
   }
   ```

3. 使用绝对路径：
   ```json
   {
     "command": "/usr/bin/python3",
     "args": ["-m", "app.mcp.server"]
   }
   ```

## 性能优化

### 使用连接池

Agent 会自动保持持久连接，避免重复连接开销。

### 工具缓存

工具列表会被缓存，定期刷新（默认每 5 步）。

### 并发执行

Agent 会自动优化工具调用顺序，支持并发执行。

```python
# Agent 会并发调用这些工具
result = await agent.run("""
1. 读取文件 config.txt
2. 更新 GitHub 仓库
3. 发送 Slack 通知
""")
```

## 安全建议

### 1. 访问控制

- 只连接可信的 MCP 服务器
- 验证服务器 URL
- 使用环境变量存储敏感信息

### 2. 权限管理

- MCP 工具继承 Agent 的权限
- 文件系统工具应该限制访问路径
- API Token 应该有最小权限

### 3. 沙箱隔离

对于不可信的 MCP 服务器，使用 Docker 沙箱：

```bash
docker run -d --name mcp-server my-mcp-server
```

## 下一步

- 📖 阅读完整文档：[MCP_GUIDE.md](./MCP_GUIDE.md)
- 🧪 运行测试：`python test_mcp_integration.py`
- 💡 查看示例：`examples/mcp/`
- 🚀 开始构建：创建你的第一个 MCP 工具

## 常用资源

- [MCP 官方文档](https://modelcontextprotocol.io)
- [FastMCP GitHub](https://github.com/jlowin/fastmcp)
- [OpenManus GitHub](https://github.com/OpenManus/openmanus)

## 获取帮助

- 🐛 [报告问题](https://github.com/OpenManus/openmanus/issues)
- 💬 [讨论](https://github.com/OpenManus/openmanus/discussions)
- 📧 联系支持：support@openmanus.org
