# 🎨 Claude Code - Frontend Branch

## ⚠️ 重要提示
**你当前在 Frontend 分支！**

## 📍 当前位置
- **分支**: frontend
- **工作目录**: Frontend Worktree
- **主要任务**: 前端开发

## 🚀 快速指令

### 给 Claude Code 的明确指令：
```
你正在 Frontend 分支工作。请：
1. 只修改前端相关文件（app/static/ 目录）
2. 不要修改后端代码（app/agent/, app/tool/ 等）
3. 测试时使用浏览器打开 HTML 文件
4. 提交时使用 "Frontend:" 前缀
```

## 📂 你应该编辑的文件

### ✅ 可以修改：
- `app/static/manus.html` - 主界面
- `app/static/manus.js` - JavaScript 逻辑
- `app/static/manus.css` - 样式
- `app/static/login.html` - 登录页
- `app/static/simple.html` - 简化版
- `app/static/styles.css` - 通用样式

### ❌ 不要修改：
- `app/agent/` - Agent 代码（后端）
- `app/tool/` - 工具代码（后端）
- `app/llm.py` - LLM 接口（后端）
- `app/config.py` - 配置（后端）

## 🔄 与主分支同步

### 查看主分支的更新
```powershell
git fetch origin
git log origin/master --oneline -5
```

### 同步主分支的更改
```powershell
git merge master
```

### 提交前端更改
```powershell
git add app/static/
git commit -m "Frontend: 描述你的更改"
```

## 🎯 常见任务

### 1. 修改 UI
```powershell
# 编辑 HTML
code app/static/manus.html

# 编辑样式
code app/static/manus.css

# 测试
start app/static/manus.html
```

### 2. 添加新功能
```powershell
# 编辑 JavaScript
code app/static/manus.js

# 在 HTML 中添加元素
code app/static/manus.html
```

### 3. 调试前端
```powershell
# 打开浏览器
start app/static/manus.html

# 按 F12 打开开发者工具
# 查看 Console 和 Network
```

## 📊 分支状态

```powershell
# 查看当前分支
git branch --show-current

# 查看未提交的更改
git status

# 查看提交历史
git log --oneline -5
```

## 🔗 相关分支

- **master**: 主分支（稳定版）
- **backend**: 后端分支（待创建）
- **frontend**: 当前分支（前端）

## 📝 提交规范

使用清晰的前缀：
- `Frontend: Update UI style`
- `Frontend: Add new feature`
- `Frontend: Fix layout issue`
- `Frontend: Refactor JavaScript`

---
**提醒**: 你在 Frontend worktree 中，所有更改都在这个分支上。
