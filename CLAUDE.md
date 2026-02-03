# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

---

## 🚨 重要：首先确认当前分支！

**在开始任何工作前，请运行：**
```powershell
git branch --show-current
git worktree list
```

### 📊 当前可用的分支（Worktree）

| 分支 | 用途 | 切换命令 |
|------|------|----------|
| **master** | 主分支（稳定版）| 当前位置 ✓ |
| **frontend** | 前端开发 | `.zcf\goto-worktree.bat frontend` |
| **fix/bug-123** | Bug 修复 | `.zcf\goto-worktree.bat fix` |
| **feature/add-new-tool** | 功能开发 | 使用 git 命令 |

### 🎯 根据任务选择分支

- **前端任务**（HTML/CSS/JS）→ 切换到 `frontend` 分支
- **后端任务**（Python/Agent/Tool）→ 切换到 `backend` 分支（待创建）或留在 `master`
- **Bug 修复** → 切换到 `fix` 分支
- **稳定开发** → 留在 `master`

### 🔄 快速切换分支
```powershell
# 查看所有分支
.zcf\goto-worktree.bat list

# 切换到前端分支
.zcf\goto-worktree.bat frontend

# 切换回主分支
.zcf\goto-worktree.bat master
```

---

## 项目概述

OpenManus 是一个通用的 AI Agent 框架，能够使用多种工具解决复杂任务。它支持通过规划工作流、浏览器自动化、代码执行等方式来完成用户需求。

## 核心架构

### 入口点

项目有三种主要的运行模式：

1. **`python main.py`** - PlanningManus Agent（默认推荐）
   - 强制执行规划工作流
   - 支持命令行参数：`--prompt "your prompt"`

2. **`python run_flow.py`** - 多 Agent 协作模式
   - 使用 FlowFactory 创建多 agent 工作流
   - 支持在 `config.toml` 中启用 DataAnalysis Agent

3. **`python run_mcp.py`** - MCP (Model Context Protocol) Agent
   - 支持通过 MCP 协议连接外部工具服务器
   - 参数：`-c stdio|sse`, `-i` (交互模式), `-p "prompt"`

### Agent 层级

所有 Agent 继承自 `app/agent/base.py:BaseAgent`：

- **`BaseAgent`** - 提供状态管理、内存管理、step-based 执行循环
- **`ReActAgent`** (`app/agent/react.py`) - ReAct (Reasoning + Acting) 模式
- **`ToolCallAgent`** (`app/agent/toolcall.py`) - 处理工具/函数调用的基类
- **`Manus`** (`app/agent/manus.py`) - 通用 Agent，集成文件操作、bash、浏览器、搜索等工具
- **`PlanningManus`** (`app/agent/planning_manus.py`) - 增强版 Manus，强制执行规划工作流
- **`MCPAgent`** (`app/agent/mcp.py`) - 通过 MCP 协议连接外部工具
- **`DataAnalysis`** (`app/agent/data_analysis.py`) - 数据分析专用 Agent
- **`SandboxAgent`** (`app/agent/sandbox_agent.py`) - 在 Docker 沙箱中执行代码

### 工具系统

工具定义在 `app/tool/` 目录，所有工具继承自 `BaseTool`：

- **文件操作** - `str_replace_editor.py`: ReadFile, OverwriteFile, Grep, ListDirectory
- **命令执行** - `bash.py`: Bash shell 命令
- **浏览器** - `browser_use_tool.py`, `computer_use_tool.py`, `crawl4ai.py`
- **搜索** - `web_search.py`: Google, DuckDuckGo, Baidu, Bing
- **规划工具** - `planning.py`, `planning_with_files.py`: EnterPlanMode, ExitPlanMode, TaskTask
- **技能工具** - `skill_tools.py`: 动态加载和执行外部技能脚本

### Flow 系统

Flow 用于协调多个 Agent 的协作：

- **`BaseFlow`** (`app/flow/base.py`) - Flow 抽象基类
- **`PlanningFlow`** (`app/flow/planning.py`) - 规划工作流
- **`FlowFactory`** (`app/flow/flow_factory.py`) - 创建不同类型的 Flow

## 常用命令

### 安装依赖

```bash
# 方法 1: 使用 conda
conda create -n open_manus python=3.12
conda activate open_manus
pip install -r requirements.txt

# 方法 2: 使用 uv（推荐）
uv pip install -r requirements.txt

# 安装浏览器自动化工具（可选）
playwright install
```

### 运行项目

```bash
# 运行 PlanningManus Agent（默认）
python main.py
python main.py --prompt "your prompt"

# 运行多 Agent 协作模式
python run_flow.py

# 运行 MCP Agent
python run_mcp.py                    # 默认模式
python run_mcp.py -i                # 交互模式
python run_mcp.py -c sse            # 使用 SSE 连接
python run_mcp.py -p "your prompt"  # 单次执行
```

### 代码质量检查

```bash
# 运行 pre-commit 检查（在提交 PR 前必须执行）
pre-commit run --all-files

# 手动运行各个检查工具
black .                # 代码格式化
autoflake .            # 移除未使用的导入
isort .                # 导入排序
```

### 运行测试

```bash
# 运行所有测试
pytest

# 运行特定测试
pytest tests/test_backend_logic.py
pytest tests/sandbox/test_sandbox.py

# 运行测试并显示详细输出
pytest -v

# 运行测试并显示覆盖率
pytest --cov=app tests/
```

## 配置文件

### `config/config.toml`

主配置文件（从 `config/config.example.toml` 复制）：

```toml
# LLM 配置
[llm]
model = "gpt-4o"
base_url = "https://api.openai.com/v1"
api_key = "sk-..."
max_tokens = 4096
temperature = 0.0

# 视觉模型（可选）
[llm.vision]
model = "gpt-4o"
base_url = "https://api.openai.com/v1"
api_key = "sk-..."

# 浏览器配置（可选）
[browser]
headless = false
disable_security = true

# 搜索配置（可选）
[search]
engine = "Google"
fallback_engines = ["DuckDuckGo", "Baidu", "Bing"]
lang = "en"
country = "us"

# Sandbox 配置（可选）
[sandbox]
use_sandbox = false
image = "python:3.12-slim"
work_dir = "/workspace"

# Run Flow 配置（可选）
[runflow]
use_data_analysis_agent = false

# MCP 配置（可选）
[mcp]
server_reference = "app.mcp.server"

# 压缩配置（可选）
[compaction]
auto = true
max_input_tokens = null
output_reserve_tokens = 2048
```

### `config/mcp.json`

MCP 服务器配置文件（用于 MCP Agent）：

```json
{
  "mcpServers": {
    "server-name": {
      "type": "stdio" | "sse",
      "command": "python",
      "args": ["-m", "app.mcp.server"],
      "url": "http://127.0.0.1:8000/sse"
    }
  }
}
```

## 代码结构

```
openmanus/
├── app/
│   ├── agent/          # Agent 实现
│   ├── config.py       # 配置管理（单例模式）
│   ├── flow/           # 多 Agent 协作流程
│   ├── llm.py          # LLM 接口（OpenAI/Azure/Anthropic/Google）
│   ├── mcp/            # MCP 协议实现
│   ├── prompt/         # 系统提示词
│   ├── sandbox/        # Docker 沙箱
│   ├── schema.py       # 数据模型（Message, Memory, Role, etc.）
│   ├── static/         # 前端静态文件
│   ├── tool/           # 工具实现
│   └── utils/          # 工具函数
├── config/             # 配置文件
├── logs/               # 日志文件
├── tests/              # 测试文件
├── workspace/          # Agent 工作目录
├── main.py             # 默认入口（PlanningManus）
├── run_flow.py         # 多 Agent 入口
├── run_mcp.py          # MCP Agent 入口
└── requirements.txt    # Python 依赖
```

## 重要概念

### Memory 和 Message

- **`Message`** - 表示对话消息（支持 user/assistant/system/tool 角色）
- **`Memory`** - Agent 的内存，管理消息历史（支持自动压缩）

### Agent 状态

Agent 有四种状态（`AgentState` enum）：
- `IDLE` - 空闲，可以运行新任务
- `RUNNING` - 正在执行任务
- `FINISHED` - 任务完成
- `ERROR` - 出现错误

### Hooks 系统

PlanningManus 支持 Hooks，允许在特定事件发生时执行自定义代码：

- **PreToolUse** - 工具执行前调用
- **PostToolUse** - 工具执行后调用
- **Stop** - Agent 会话结束时调用

示例：
```python
agent = await PlanningManus.create()
agent.register_pre_tool_use_hook(my_pre_tool_hook)
agent.register_post_tool_use_hook(my_post_tool_hook)
agent.register_stop_hook(my_stop_hook)
```

### Compaction（内存压缩）

当对话历史过长时，Agent 会自动压缩内存：
- 保留重要的系统消息（规则、约束）
- 保留最近的几条消息
- 生成对话摘要并持久化

## 开发注意事项

1. **Python 版本** - 项目要求 Python 3.12+

2. **添加新工具**：
   - 继承 `app/tool/base.py:BaseTool`
   - 在 `app/tool/__init__.py` 中导出
   - 在 Agent 的 `available_tools` 中注册

3. **添加新 Agent**：
   - 继承 `BaseAgent` 或其子类（如 `ToolCallAgent`）
   - 实现 `step()` 方法
   - 在 `FlowFactory` 中注册（如果使用 Flow）

4. **提交代码前**：
   - 运行 `pre-commit run --all-files`
   - 确保所有测试通过
   - 遵循现有代码风格

5. **LLM 配置**：
   - 支持多个 LLM 配置（default, vision, 等）
   - 使用 `LLM(config_name="xxx")` 指定配置
   - Agent 默认使用 name 作为 config_name

6. **工作目录**：
   - Agent 的工作目录默认在 `workspace/` 下
   - 每个任务会有独立的工作空间（使用 hash 命名）
