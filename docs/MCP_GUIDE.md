# MCP (Model Context Protocol) 服务支持指南

## 概述

OpenManus 完整支持 MCP (Model Context Protocol)，这是一个开放标准，用于连接 AI 模型与外部数据源和工具。

## 架构

OpenManus 的 MCP 支持包含三个主要组件：

1. **MCP Server** - 将 OpenManus 的工具暴露为 MCP 服务
2. **MCP Client** - 连接到外部 MCP 服务器并使用其工具
3. **MCP Agent** - 专门的 Agent 用于与 MCP 服务器交互

### 组件架构图

```
┌─────────────────────────────────────────────────────────────┐
│                     OpenManus System                         │
├─────────────────────────────────────────────────────────────┤
│                                                               │
│  ┌──────────────────┐         ┌──────────────────┐          │
│  │   MCP Server     │         │   MCP Client     │          │
│  │  (Exposes Tools) │         │  (Uses Tools)    │          │
│  │                  │         │                  │          │
│  │  • bash          │         │  • Connects to   │          │
│  │  • browser       │         │    external MCP  │          │
│  │  • editor        │         │    servers       │          │
│  │  • terminate     │         │                  │          │
│  └────────┬─────────┘         └────────┬─────────┘          │
│           │                            │                     │
│           │ stdio/SSE                  │ SSE/stdio          │
│           │                            │                     │
│  ┌────────▼────────────────────────────▼─────────┐          │
│  │              SandboxManus Agent                │          │
│  │                                                │          │
│  │  available_tools = [                           │          │
│  │    Local Tools,                                │          │
│  │    MCP Client Tools (from external servers)    │          │
│  │  ]                                             │          │
│  └────────────────────────────────────────────────┘          │
│                                                               │
└─────────────────────────────────────────────────────────────┘
```

## 使用场景

### 场景 1: 作为 MCP Server 运行

将 OpenManus 的工具暴露给其他 MCP 客户端使用。

#### 启动 stdio 模式服务器

```bash
python run_mcp_server.py --transport stdio
```

#### 启动 SSE 模式服务器

```bash
python run_mcp_server_sse.py --host 0.0.0.0 --port 8000
```

#### 可用的工具

当作为 MCP Server 运行时，以下工具可以被客户端调用：

- `bash` - 执行 shell 命令
- `browser` - 浏览器自动化
- `editor` - 文件编辑操作
- `terminate` - 终止会话

### 场景 2: 使用外部 MCP 服务器

在 OpenManus Agent 中使用外部 MCP 服务器的工具。

#### 配置文件

创建或编辑 `config/mcp.json`：

```json
{
  "mcpServers": {
    "filesystem": {
      "type": "stdio",
      "command": "npx",
      "args": ["-y", "@modelcontextprotocol/server-filesystem", "/path/to/files"]
    },
    "github": {
      "type": "stdio",
      "command": "npx",
      "args": ["-y", "@modelcontextprotocol/server-github"]
    },
    "custom-server": {
      "type": "sse",
      "url": "http://localhost:3000/sse"
    }
  }
}
```

#### 在 Agent 中使用

配置完成后，Agent 会自动连接到配置的 MCP 服务器并加载工具：

```python
from app.agent.sandbox_agent import SandboxManus

# 创建 Agent（会自动连接 MCP 服务器）
agent = await SandboxManus.create()

# 运行任务（可以使用所有 MCP 工具）
result = await agent.run("Use the filesystem tool to list files")
```

### 场景 3: 使用 MCP Agent

使用专门的 MCP Agent 与 MCP 服务器交互。

#### 交互式模式

```bash
python run_mcp.py --connection sse --server-url http://localhost:8000/sse --interactive
```

#### 单次执行

```bash
python run_mcp.py --connection stdio --prompt "Execute bash command"
```

## 常用 MCP 服务器

### 官方 MCP 服务器

#### 1. Filesystem Server

文件系统操作工具。

```json
{
  "filesystem": {
    "type": "stdio",
    "command": "npx",
    "args": ["-y", "@modelcontextprotocol/server-filesystem", "/allowed/path"]
  }
}
```

#### 2. GitHub Server

GitHub 仓库操作工具。

```json
{
  "github": {
    "type": "stdio",
    "command": "npx",
    "args": ["-y", "@modelcontextprotocol/server-github"],
    "env": {
      "GITHUB_TOKEN": "your-github-token"
    }
  }
}
```

#### 3. Brave Search Server

网络搜索工具。

```json
{
  "brave-search": {
    "type": "stdio",
    "command": "npx",
    "args": ["-y", "@modelcontextprotocol/server-brave-search"],
    "env": {
      "BRAVE_API_KEY": "your-brave-api-key"
    }
  }
}
```

#### 4. PostgreSQL Server

数据库操作工具。

```json
{
  "postgres": {
    "type": "stdio",
    "command": "npx",
    "args": [
      "-y",
      "@modelcontextprotocol/server-postgres",
      "postgresql://user:password@localhost:5432/mydb"
    ]
  }
}
```

#### 5. Slack Server

Slack 消息操作工具。

```json
{
  "slack": {
    "type": "stdio",
    "command": "npx",
    "args": ["-y", "@modelcontextprotocol/server-slack"],
    "env": {
      "SLACK_READ_TOKEN": "xoxb-your-read-token",
      "SLACK_WRITE_TOKEN": "xoxb-your-write-token"
    }
  }
}
```

### 自定义 MCP 服务器

您可以创建自己的 MCP 服务器并连接到 OpenManus。

#### 创建自定义 MCP 服务器

使用 FastMCP 创建服务器：

```python
# my_mcp_server.py
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("My Custom Server")

@mcp.tool()
def my_tool(param: str) -> str:
    """My custom tool description"""
    return f"Processed: {param}"

if __name__ == "__main__":
    mcp.run(transport="stdio")
```

#### 在 OpenManus 中使用

```json
{
  "my-server": {
    "type": "stdio",
    "command": "python",
    "args": ["my_mcp_server.py"]
  }
}
```

## 高级配置

### 环境变量

某些 MCP 服务器需要环境变量。可以在配置中设置：

```json
{
  "github": {
    "type": "stdio",
    "command": "npx",
    "args": ["-y", "@modelcontextprotocol/server-github"],
    "env": {
      "GITHUB_TOKEN": "ghp_xxxxx",
      "GITHUB_API_URL": "https://api.github.com"
    }
  }
}
```

或者通过 `.env` 文件设置：

```bash
# .env
GITHUB_TOKEN=ghp_xxxxx
BRAVE_API_KEY=your-key
```

### 连接管理

#### 编程式连接

```python
from app.agent.sandbox_agent import SandboxManus

agent = await SandboxManus.create()

# 连接到 SSE 服务器
await agent.connect_mcp_server(
    server_url="http://localhost:8000/sse",
    server_id="my-server"
)

# 连接到 stdio 服务器
await agent.connect_mcp_server(
    server_url="python",
    server_id="my-python-server",
    use_stdio=True,
    stdio_args=["-m", "my_mcp_server"]
)
```

#### 断开连接

```python
# 断开特定服务器
await agent.disconnect_mcp_server("my-server")

# 断开所有服务器
await agent.disconnect_mcp_server()
```

### 工具命名

来自 MCP 服务器的工具会被重命名为格式：`mcp_{server_id}_{original_tool_name}`

例如：
- GitHub 服务器 (`github`) 的 `create_issue` 工具 → `mcp_github_create_issue`
- Filesystem 服务器 (`filesystem`) 的 `read_file` 工具 → `mcp_filesystem_read_file`

## 故障排除

### 连接失败

**问题**: 无法连接到 MCP 服务器

**解决方案**:
1. 检查服务器 URL 是否正确
2. 确认服务器正在运行
3. 检查防火墙设置
4. 查看日志: `tail -f logs/mcp.log`

### 工具未找到

**问题**: MCP 工具未出现在 Agent 中

**解决方案**:
1. 检查 `config/mcp.json` 配置是否正确
2. 确认 MCP 服务器正在运行
3. 检查工具是否正确注册
4. 查看连接日志

### SSE 连接超时

**问题**: SSE 连接经常超时

**解决方案**:
1. 增加超时设置
2. 检查网络稳定性
3. 考虑使用 stdio 模式

## 性能优化

### 连接池

对于频繁使用的 MCP 服务器，Agent 会保持持久连接。

### 工具缓存

MCP 工具列表会被缓存，定期刷新：

```python
# 在 SandboxManus 中
_refresh_tools_interval: int = 5  # 每 5 步刷新一次
```

### 并发执行

Agent 可以并发调用多个 MCP 工具：

```python
# Agent 会自动优化工具调用顺序
result = await agent.run("Create GitHub issue and send Slack notification")
```

## 安全考虑

### 访问控制

- 只连接可信的 MCP 服务器
- 验证服务器 URL
- 使用环境变量存储敏感信息

### 权限管理

- MCP 工具继承 Agent 的权限
- 文件系统工具应该限制访问路径
- API Token 应该有最小权限

### 沙箱隔离

建议使用 Docker 沙箱运行不可信的 MCP 服务器：

```bash
docker run -d --name mcp-server my-mcp-server
```

## 示例项目

### 示例 1: GitHub 自动化

创建一个 Agent，自动管理 GitHub issues：

```python
from app.agent.sandbox_agent import SandboxManus

agent = await SandboxManus.create()

result = await agent.run("""
Create a GitHub issue in repository owner/repo
with title "Bug: Login fails" and description attached to bug_report.txt
""")
```

### 示例 2: 数据库查询

使用 PostgreSQL MCP 服务器查询数据库：

```python
agent = await SandboxManus.create()

result = await agent.run("""
Query the users table and find all users who signed up today
""")
```

### 示例 3: 多服务器协作

同时使用多个 MCP 服务器：

```python
agent = await SandboxManus.create()

result = await agent.run("""
1. Read the file config.txt using filesystem tool
2. Update the GitHub repository using the config
3. Send a Slack notification about the update
""")
```

## API 参考

### MCPClient

连接到 MCP 服务器的客户端类。

#### 方法

- `connect_sse(server_url: str, server_id: str)` - 连接到 SSE 服务器
- `connect_stdio(command: str, args: List[str], server_id: str)` - 连接到 stdio 服务器
- `disconnect(server_id: str)` - 断开连接
- `list_tools()` - 列出可用工具

### MCPServer

MCP 服务器实现类。

#### 方法

- `register_tool(tool: BaseTool)` - 注册工具
- `register_all_tools()` - 注册所有工具
- `run(transport: str)` - 运行服务器

### MCPAgent

专门的 MCP Agent。

#### 属性

- `mcp_clients: MCPClients` - MCP 客户端集合
- `connection_type: str` - 连接类型 (stdio/sse)

#### 方法

- `initialize(connection_type, server_url, command, args)` - 初始化连接
- `run(request: str)` - 运行 Agent

## 相关资源

- [MCP 官方文档](https://modelcontextprotocol.io)
- [MCP Python SDK](https://github.com/modelcontextprotocol/python-sdk)
- [FastMCP 文档](https://github.com/jlowin/fastmcp)
- [OpenManus GitHub](https://github.com/OpenManus/openmanus)

## 贡献

欢迎贡献新的 MCP 服务器集成和示例！

## 许可证

MCP 支持遵循 OpenManus 的许可证。
