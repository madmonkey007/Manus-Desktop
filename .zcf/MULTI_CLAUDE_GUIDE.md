# 🤖 多 Claude 窗口协作指南

## 🎯 场景
你有多个 Claude Code 窗口，每个窗口专注于不同的分支：
- **Claude 窗口 1**: Frontend 分支（前端开发）
- **Claude 窗口 2**: Backend 分支（后端开发）
- **Claude 窗口 3**: Master 分支（主分支）

## 📋 如何让新 Claude 窗口知道使用哪个分支

### 方法 1: 在切换目录时提供上下文（推荐）✅

**对于 Frontend 分支：**
```
请切换到 Frontend 分支工作：
cd D:\manus\.zcf\openmanus\frontend

你正在 Frontend 分支工作，请：
1. 只修改前端文件（app/static/ 目录）
2. 查看当前分支的说明：cat README_FOR_CLAUDE.md
3. 提交时使用 "Frontend:" 前缀
```

**对于 Backend 分支：**
```
请切换到 Backend 分支工作：
cd D:\manus\.zcf\openmanus\backend

你正在 Backend 分支工作，请：
1. 只修改后端文件（app/agent/, app/tool/ 等）
2. 查看当前分支的说明：cat README_FOR_CLAUDE.md
3. 提交时使用 "Backend:" 前缀
```

**对于 Master 分支：**
```
请切换到 Master 分支工作：
cd D:\manus\openmanus

你正在 Master 主分支，请：
1. 首先运行: git branch --show-current
2. 查看 CLAUDE.md 中的分支指南
3. 用于集成测试和稳定开发
```

### 方法 2: 使用 README_FOR_CLAUDE.md 文件

每个 worktree 都有 `README_FOR_CLAUDE.md` 文件，告诉 Claude：

**Frontend worktree 的 README：**
```powershell
cd D:\manus\.zcf\openmanus\frontend
cat README_FOR_CLAUDE.md
```

**Master worktree 的 README：**
```powershell
cd D:\manus\openmanus
cat README_FOR_CLAUDE.md
```

### 方法 3: 在 Claude.md 中查看分支信息

主 `CLAUDE.md` 文件顶部有完整的分支列表：

```powershell
# 在项目根目录
cat CLAUDE.md

# 查看 "🚨 重要：首先确认当前分支！"
```

## 🚀 快速启动模板

### 模板 1: 启动 Frontend Claude

**复制以下内容给新的 Claude 窗口：**

```
我需要你作为前端开发助手。

工作目录：D:\manus\.zcf\openmanus\frontend
分支：frontend

你的任务：
1. 首先运行：git branch --show-current（确认在 frontend 分支）
2. 查看 README_FOR_CLAUDE.md 了解分支详情
3. 专注于前端文件：app/static/manus.html, manus.js, manus.css
4. 不要修改后端代码

请开始工作。
```

### 模板 2: 启动 Backend Claude

**复制以下内容给新的 Claude 窗口：**

```
我需要你作为后端开发助手。

工作目录：D:\manus\openmanus（或 backend worktree）
分支：master（或 backend）

你的任务：
1. 首先运行：git branch --show-current（确认分支）
2. 查看 README_FOR_CLAUDE.md 了解分支详情
3. 专注于后端代码：app/agent/, app/tool/, app/llm.py
4. 不要修改前端文件

请开始工作。
```

### 模板 3: 启动 Master Claude（集成测试）

**复制以下内容给新的 Claude 窗口：**

```
我需要你作为集成测试助手。

工作目录：D:\manus\openmanus
分支：master

你的任务：
1. 首先运行：git branch --show-current（确认在 master）
2. 查看 CLAUDE.md 顶部了解分支结构
3. 合并其他分支的更改进行集成测试
4. 运行 pytest 测试

请开始工作。
```

## 📊 分支结构图

```
Claude Window 1          Claude Window 2          Claude Window 3
     ↓                        ↓                        ↓
Frontend Worktree       Backend Worktree         Master Worktree
     ↓                        ↓                        ↓
D:\.zcf\openmanus\     D:\.zcf\openmanus\      D:\manus\openmanus\
frontend                backend                  (master)
     ↓                        ↓                        ↓
app/static/             app/agent/              所有文件
manus.html              manus.py                pytest
manus.js                tool/                   合并测试
manus.css
```

## 🔄 工作流程示例

### 场景：同时开发前端和后端

```powershell
# === Terminal 1: Frontend Claude ===
cd D:\manus\.zcf\openmanus\frontend
# 启动 Claude 窗口，使用模板 1

# === Terminal 2: Backend Claude ===
cd D:\manus\openmanus
# 启动 Claude 窗口，使用模板 2

# === Terminal 3: Master Claude ===
# 稍后启动，用于集成
```

### 开发流程

**1. Frontend Claude 修改 UI**
```powershell
# Frontend 窗口
code app/static/manus.js
git commit -am "Frontend: Add new UI feature"
```

**2. Backend Claude 修改 API**
```powershell
# Backend 窗口
code app/llm.py
git commit -am "Backend: Add new API endpoint"
```

**3. Master Claude 集成**
```powershell
# Master 窗口
git merge frontend
git merge backend
pytest
git commit -m "Integration: Merge frontend and backend"
```

## 💡 最佳实践

### ✅ 推荐做法

1. **每个 Claude 窗口明确任务**
   ```
   Frontend Claude: "只修改 app/static/"
   Backend Claude: "只修改 app/agent/, app/tool/"
   Master Claude: "集成测试，不修改代码"
   ```

2. **使用提交前缀区分**
   ```powershell
   Frontend: git commit -m "Frontend: Update UI"
   Backend: git commit -m "Backend: Add API"
   Master: git commit -m "Integration: Merge changes"
   ```

3. **频繁同步**
   ```powershell
   # 定期合并到 master
   git checkout master
   git merge frontend
   git merge backend
   ```

### ❌ 避免做法

1. **不要让多个 Claude 修改同一文件**
2. **不要在错误的分支上工作**
3. **不要忘记提交后就合并**

## 🎯 快速检查清单

### 在给新 Claude 窗口任务前

- [ ] 确认目标分支（frontend/backend/master）
- [ ] 提供正确的工作目录路径
- [ ] 说明 Claude 应该编辑哪些文件
- [ ] 提醒查看 README_FOR_CLAUDE.md
- [ ] 设置提交前缀规范

### Claude 开始工作时

- [ ] 运行 `git branch --show-current` 确认分支
- [ ] 读取 `README_FOR_CLAUDE.md` 了解限制
- [ ] 查看相关文件结构
- [ ] 开始按规范工作

## 📝 示例对话

### 启动 Frontend Claude

**你：**
```
我需要你在 Frontend 分支工作。
请切换到：D:\manus\.zcf\openmanus\frontend
先运行：git branch --show-current 和 cat README_FOR_CLAUDE.md
```

**Claude：**
```
确认在 frontend 分支。
已阅读 README_FOR_CLAUDE.md。
我将专注于：
- app/static/manus.html
- app/static/manus.js
- app/static/manus.css

准备开始工作。
```

### 启动 Backend Claude

**你：**
```
我需要你在后端工作。
工作目录：D:\manus\openmanus（master 分支）
先运行：git branch --show-current
查看：CLAUDE.md 的分支指南
```

**Claude：**
```
确认在 master 分支。
已查看 CLAUDE.md。
我将在后端开发：
- app/agent/
- app/tool/
- app/llm.py

准备开始工作。
```

## 🚀 立即开始

### 创建你的多 Claude 环境

**步骤 1: 启动 Frontend Claude**
```powershell
# 打开新的 Claude Code 窗口
# 复制模板 1 的内容
```

**步骤 2: 启动 Backend Claude**
```powershell
# 打开另一个新的 Claude Code 窗口
# 复制模板 2 的内容
```

**步骤 3: 开始并行开发**
```powershell
# 两个 Claude 同时工作
# Frontend: 修改 UI
# Backend: 修改 API
```

**步骤 4: 集成（可选）**
```powershell
# 在 master 分支合并
.zcf\goto-worktree.bat master
git merge frontend
git merge backend
```

---

## 📚 相关文档

- `CLAUDE.md` - 主项目指南（顶部有分支信息）
- `README_FOR_CLAUDE.md` - 当前分支说明（每个 worktree）
- `.zcf\FRONTEND_GUIDE.md` - 前端开发完整指南
- `.zcf\SYNC_GUIDE.md` - 分支同步指南
- `.zcf\PARTALLEL_DEV_GUIDE.md` - 并行开发指南

---

**总结：新 Claude 窗口需要三件事**
1. ✅ 正确的工作目录（cd 命令）
2. ✅ 明确的任务范围（前端/后端/集成）
3. ✅ 查看分支说明（README_FOR_CLAUDE.md）
