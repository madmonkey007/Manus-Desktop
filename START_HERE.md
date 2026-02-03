# 🚀 OpenManus 快速启动指南

## 📋 前置要求检查

1. **Python 3.12+** 已安装
   - 检查：在命令行运行 `python --version` 或 `python3 --version`
   - 下载：https://www.python.org/downloads/

2. **pip** 包管理器已安装
   - 检查：运行 `python -m pip --version`

## 🔧 配置状态

✅ **配置文件已就绪**：`config/config.toml`
- 主模型：deepseek-chat
- 视觉模型：qwen3-vl-32b-instruct
- API 端点：http://10.141.103.6:3000/v1

## 🎯 启动步骤

### 方式一：一键启动（推荐）

双击运行以下批处理文件之一：

1. **`setup_and_run.bat`** - 自动安装依赖并启动（首次使用）
2. **`quick_start.bat`** - 快速启动（已安装依赖）

### 方式二：手动启动

打开命令行（CMD 或 PowerShell），执行：

```bash
# 1. 切换到项目目录
cd D:\manus\openmanus

# 2. 安装依赖（首次运行）
python -m pip install -r requirements.txt

# 3. 启动项目
python main.py
```

## 📱 使用方式

### 1. 命令行模式（推荐初次使用）

运行 `python main.py` 后：
- 在终端直接输入你的指令
- 例如：`帮我创建一个待办事项应用`
- 按 `Ctrl+C` 停止

### 2. Web UI 模式

启动后访问：**http://localhost:8001/ui**

功能：
- 💬 交互式聊天界面
- 📁 实时文件浏览和编辑
- 📊 任务执行日志查看
- 🖥️ VNC 远程桌面（如果启用）

### 3. 其他模式

```bash
# MCP 工具版本
python run_mcp.py

# 多 Agent 工作流版本（实验性）
python run_flow.py
```

## 🔍 常见问题

### Q1: "python 不是内部或外部命令"
**解决**：安装 Python 并添加到系统 PATH

### Q2: 依赖安装失败
**解决**：
```bash
# 升级 pip
python -m pip install --upgrade pip

# 重新安装
python -m pip install -r requirements.txt --no-cache-dir
```

### Q3: 浏览器自动化不工作
**解决**：安装 Playwright 浏览器
```bash
python -m playwright install chromium
```

### Q4: API 连接失败
**解决**：
1. 检查 `config/config.toml` 中的 API 配置
2. 确保 API 服务器（http://10.141.103.6:3000）可访问
3. 验证 API 密钥是否有效

### Q5: Web UI 加载失败
**解决**：
1. 确认服务已正常启动（看到 "Uvicorn running on..." 消息）
2. 浏览器访问 http://localhost:8001/ui
3. 检查浏览器控制台是否有错误
4. 尝试清除浏览器缓存

## 📚 更多资源

- **README**: 查看 `README_zh.md` 了解完整功能
- **技术文档**: 查看 `TECHNOLOGY_STACK.md` 了解架构
- **GitHub**: https://github.com/FoundationAgents/OpenManus
- **社区**: 加入 Discord 或飞书交流群

## 💡 快速测试

启动成功后，可以尝试这些指令：

```
1. 帮我写一个计算斐波那契数列的 Python 脚本
2. 创建一个简单的 HTML 网页，包含标题和按钮
3. 搜索一下最新的 AI 新闻并总结
4. 帮我分析一下这个项目的文件结构
```

## ⚙️ 高级配置

### 更换 LLM 模型

编辑 `config/config.toml`，修改 `[llm]` 部分：

```toml
[llm]
model = "gpt-4o"
base_url = "https://api.openai.com/v1"
api_key = "your-api-key"
```

支持的模型提供商：
- OpenAI (GPT-4o, o1, o3-mini)
- Anthropic (Claude 3.5/3.7 Sonnet)
- DeepSeek
- Qwen
- Ollama (本地部署)
- 其他兼容 OpenAI API 的服务

### 启用数据分析 Agent

编辑 `config/config.toml`：

```toml
[runflow]
use_data_analysis_agent = true
```

然后运行 `python run_flow.py`

---

**祝你使用愉快！** 🎉

如有问题，请查看日志文件或访问项目 GitHub Issues 页面。
