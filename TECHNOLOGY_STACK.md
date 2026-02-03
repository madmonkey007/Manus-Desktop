# OpenManus 技术栈全面梳理

## 📋 项目概述

**OpenManus** 是一个开源的通用 AI Agent 框架，由 MetaGPT 团队开发，可在 3 小时内原型化实现。支持多种工具集成、浏览器自动化、MCP 协议扩展等。

---

## 🐍 1. 后端核心语言与框架

### 主要技术
- **Python 3.12+** - 主要开发语言
- **FastAPI** - Web 框架，提供 REST API 和 SSE 流式响应
- **Pydantic** - 数据验证和-settings管理
- **Uvicorn** - ASGI 服务器
- **asyncio/async** - 异步编程模型

### 核心依赖 (requirements.txt)
```python
# Web 框架
fastapi~=0.115.11
uvicorn~=0.34.0

# 数据验证
pydantic~=2.10.6
pydantic_core~=2.27.2

# LLM 集成
openai~=1.66.3
tiktoken~=0.9.0  # Token 计数

# 异步支持
aiofiles~=24.1.0
httpx>=0.27.0  # HTTP 客户端

# 日志与工具
loguru~=0.7.3
structlog~=24.4.0
tenacity~=9.0.0  # 重试机制
colorama~=0.4.6
pyyaml~=6.0.2
```

---

## 🤖 2. AI Agent 框架

### Agent 架构 (app/agent/)
```
BaseAgent (抽象基类)
  ├── Manus (主 Agent，支持 MCP)
  ├── ToolCallAgent (工具调用 Agent)
  ├── Browser (浏览器自动化 Agent)
  ├── DataAnalysis (数据分析 Agent)
  ├── SWE (软件工程 Agent)
  ├── SandboxAgent (沙箱 Agent)
  └── MCPAgent (MCP 协议 Agent)
```

### 核心特性
- **ReAct 模式** - 推理与行动循环
- **状态管理** - IDLE → RUNNING → FINISHED/ERROR
- **内存管理** - 消息历史和上下文
- **最大步数限制** - 防止无限循环
- **卡住检测** - 重复响应检测和恢复

### LLM 集成 (app/llm.py)
```python
# 支持多种 LLM 提供商
- OpenAI (GPT-4o, GPT-4o-mini, o1, o3-mini)
- Anthropic (Claude 3.5, 3.7)
- Azure OpenAI
- Amazon Bedrock
- Ollama (本地部署)
- 自定义 API (如 Jiekou.AI)

# 核心功能
- Token 计数与限制 (tiktoken)
- 流式响应
- 重试机制 (tenacity)
- 多模态支持 (图像输入)
```

---

## 🛠️ 3. 工具系统 (Tools)

### 核心工具 (app/tool/)
```
文件操作:
├── str_replace_editor - 文件查看/创建/编辑/可视化创建
├── python_execute - Python 代码执行
└── file_operators - 文件操作抽象层

浏览器自动化:
├── browser_use_tool - 基于 browser-use 库
├── computer_use_tool - 计算机使用工具
└── web_search - 网络搜索 (多引擎支持)

搜索工具 (app/tool/search/):
├── google_search
├── baidu_search
├── duckduckgo_search
└── bing_search

MCP 工具:
├── mcp - MCP 客户端工具
└── app/mcp/server.py - MCP 服务器

沙箱工具 (app/tool/sandbox/):
├── sb_files_tool
├── sb_shell_tool
├── sb_browser_tool
└── sb_vision_tool

其他:
├── ask_human - 人工介入
├── terminate - 终止执行
├── crawl4ai - 网页爬取
├── create_chat_completion - LLM 调用
└── chart_visualization - 数据可视化
```

### 工具基类 (app/tool/base.py)
```python
class BaseTool(ABC, BaseModel):
    name: str
    description: str
    parameters: Optional[dict]
    
    async def execute(**kwargs) -> ToolResult:
        """执行工具逻辑"""
```

---

## 🌐 4. 浏览器自动化

### 主要技术
- **browser-use** - 基于 Playwright 的高级浏览器自动化库
- **Playwright** - 底层浏览器控制 (已安装 chromium)
- **BrowserContextHelper** - OpenManus 自定义的浏览器上下文管理

### 功能特性
- 导航 (go_to_url)
- 元素交互 (click, input_text, select)
- 内容提取
- 滚动控制
- Tab 管理
- 截图和视觉反馈

---

## 🔌 5. MCP (Model Context Protocol)

### 支持的连接类型
- **SSE** - Server-Sent Events 连接
- **Stdio** - 标准输入输出连接

### 实现位置
- `app/tool/mcp.py` - MCP 工具客户端
- `app/mcp/server.py` - MCP 服务器实现
- `app/mcp/client.py` - MCP 客户端管理

### 功能
- 动态工具发现
- 服务器连接管理
- 工具注册到 Agent

---

## 🐳 6. 沙箱与容器化

### Docker 基础设施
```dockerfile
# 基础镜像
FROM python:3.12-slim-bookworm

# 系统依赖
- Xvfb (虚拟显示)
- x11vnc (VNC 服务器)
- fluxbox (窗口管理器)
- novnc (Web VNC)
- websockify
- supervisor
```

### Docker Compose 服务
```yaml
services:
  manus:
    ports:
      - "8001:8001"  # FastAPI 服务
      - "6080:6080"  # noVNC Web 界面
    environment:
      - ONEAPI_BASE_URL  # LLM API 代理
    volumes:
      - ./app:/app/OpenManus/app
      - ./workspace:/app/OpenManus/workspace
      - ./logs:/app/OpenManus/logs
      - ./config:/app/OpenManus/config
```

### 沙箱类型
- **Docker 沙箱** - 隔离的执行环境
- **Daytona 沙箱** - 远程云沙箱服务
- **本地执行** - 直接在主机执行

---

## 🎨 7. 前端界面

### 技术栈
```html
<!-- 纯静态 HTML/CSS/JS -->
- HTML5
- CSS3 (Flexbox/Grid)
- Vanilla JavaScript (ES6+)
- Marked.js (Markdown 渲染)
- Inter 字体 (Google Fonts)
```

### 核心文件
- `app/static/manus.html` - 主页面结构
- `app/static/manus.css` - 样式定义
- `app/static/manus.js` - 前端逻辑

### UI 组件
- 侧边栏 (会话列表)
- 聊天区域 (消息展示)
- 右侧面板 (多标签页)
  - 日志标签
  - 文件编辑器标签 (卡片式列表 + 全屏编辑)
  - 预览标签 (VNC iframe)

### 特性
- 响应式布局 (可调整列宽)
- SSE 实时更新
- 文件卡片展示 (文件名 + 创建时间)
- 全屏文件编辑器 overlay

---

## 📡 8. Web API 与通信

### FastAPI 端点 (app/proxy.py)
```python
# 页面路由
GET /ui - 主界面

# SSE 流式 API
GET /manus/run_sse?prompt=&sid= - 启动 Agent 执行

# 文件系统 API
GET /fs/list?sid= - 列出生成的文件
GET /fs/view?path=&sid= - 查看文件内容

# 健康检查
GET /health - 服务健康状态
```

### 通信协议
- **SSE (Server-Sent Events)** - 实时流式推送
- **REST** - 文件操作 API
- **WebSocket** - VNC (通过 noVNC)

---

## 📊 9. 数据可视化与图表

### 依赖库
- **matplotlib** - 基础图表
- **numpy** - 数值计算
- **datasets** - 数据集管理
- **Pillow** - 图像处理

### 实现位置
- `app/tool/chart_visualization/` - 图表工具集
  - data_visualization.py
  - chart_prepare.py
  - python_execute.py

---

## 🔒 10. 配置管理

### 配置文件
- `config/config.toml` - 主配置 (LLM, 浏览器, 搜索, MCP)
- `config/config.example.toml` - 配置示例
- `config/mcp.json` - MCP 服务器配置

### 配置项
```toml
[llm]
model = "claude-3-7-sonnet-20250219"
base_url = "https://api.anthropic.com/v1/"
api_key = "YOUR_API_KEY"

[llm.vision]  # 视觉模型配置

[browser]  # 浏览器配置
headless = false
disable_security = true

[search]  # 搜索配置
engine = "Google"
fallback_engines = ["DuckDuckGo", "Baidu", "Bing"]

[sandbox]  # 沙箱配置
use_sandbox = false
memory_limit = "1g"

[mcp]  # MCP 配置
server_reference = "app.mcp.server"
```

---

## 🧪 11. 测试框架

### 测试依赖
- **pytest** - 测试框架
- **pytest-asyncio** - 异步测试支持

### 测试目录
- `tests/sandbox/` - 沙箱测试
  - test_sandbox.py
  - test_sandbox_manager.py
  - test_docker_terminal.py
  - test_client.py

---

## 📦 12. 其他重要依赖

### 云服务集成
- **boto3** - AWS S3/ Bedrock
- **docker** - Docker SDK
- **daytona-sdk** - Daytona 云沙箱

### 数据处理
- **beautifulsoup4** - HTML 解析
- **crawl4ai** - AI 网页爬取
- **googlesearch-python** - Google 搜索

### ML/AI
- **gymnasium** - 强化学习环境
- **huggingface-hub** - Hugging Face 集成

### 协议支持
- **mcp** - Model Context Protocol
- **A2A Protocol** - Agent-to-Agent (protocol/a2a/)

---

## 🚀 13. 启动方式

### 运行入口
```bash
# 1. 基础命令行版本
python main.py --prompt "你的指令"

# 2. 多 Agent 工作流版本
python run_flow.py

# 3. MCP 工具版本
python run_mcp.py

# 4. MCP 服务器版本
python run_mcp_server.py

# 5. Web UI 版本
# 启动: python main.py
# 访问: http://localhost:8001/ui

# 6. Docker 部署
docker-compose up --build
```

---

## 📁 14. 项目结构

```
OpenManus/
├── app/
│   ├── agent/          # Agent 实现
│   ├── config.py       # 配置管理
│   ├── flow/           # 工作流
│   ├── llm.py          # LLM 封装
│   ├── logger.py       # 日志
│   ├── mcp/            # MCP 协议
│   ├── prompt/         # 提示词模板
│   ├── proxy.py        # FastAPI 应用
│   ├── sandbox/        # 沙箱实现
│   ├── schema.py       # 数据模式
│   ├── static/         # 前端资源
│   └── tool/           # 工具集
├── config/             # 配置文件
├── protocol/           # 协议实现
├── tests/              # 测试
├── workspace/          # 工作目录
├── Dockerfile          # Docker 镜像
├── docker-compose.yml  # Docker编排
├── main.py            # 主入口
├── requirements.txt   # Python 依赖
└── run_flow.py        # 工作流入口
```

---

## 🎯 技术栈总结

| 类别 | 技术 |
|------|------|
| **语言** | Python 3.12+ |
| **Web 框架** | FastAPI + Uvicorn |
| **前端** | Vanilla HTML/CSS/JS |
| **AI 框架** | 自研 Agent 框架 (ReAct) |
| **LLM 集成** | OpenAI 兼容 API (多提供商) |
| **浏览器自动化** | Playwright + browser-use |
| **容器化** | Docker + Docker Compose |
| **VNC/可视化** | Xvfb + x11vnc + noVNC |
| **协议** | MCP, A2A, SSE |
| **数据验证** | Pydantic |
| **异步** | asyncio |
| **测试** | pytest |

这是一个功能完整、技术现代的 AI Agent 开发框架，兼顾了开发效率和系统稳定性。
