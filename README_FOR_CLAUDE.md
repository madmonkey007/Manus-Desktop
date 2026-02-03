# 🤖 Claude Code - Master Branch

## ⚠️ 重要提示
**你当前在 Master 主分支！**

## 📍 当前位置
- **分支**: master
- **工作目录**: 主目录
- **主要任务**: 稳定版开发、集成测试

## 🚀 给 Claude Code 的指令

当你在这个项目工作时：

### 1. 首先确认当前分支
```powershell
git branch --show-current
```

### 2. 根据任务选择分支

| 任务类型 | 应该使用的分支 | 切换命令 |
|---------|--------------|----------|
| 前端开发 | frontend | `.zcf\goto-worktree.bat frontend` |
| 后端开发 | backend（待创建）| `.zcf\goto-worktree.bat backend` |
| 稳定开发 | master | 当前分支 ✓ |
| Bug 修复 | fix/bug-123 | `.zcf\goto-worktree.bat fix` |

### 3. Worktree 结构

```
D:\manus\openmanus\                    ← [master] 你在这里
D:\manus\.zcf\openmanus\frontend       ← [frontend] 前端开发
D:\manus\.zcf\openmanus\fix-bug-123    ← [fix] Bug 修复
```

### 4. 切换到其他分支

```powershell
# 前端分支
.zcf\goto-worktree.bat frontend

# 或使用 Git 命令
cd D:\manus\.zcf\openmanus\frontend
```

## 📂 项目结构

### 前端文件
```
app/static/
├── manus.html       # 主界面
├── manus.js         # JavaScript
├── manus.css        # 样式
└── login.html       # 登录页
```

### 后端文件
```
app/
├── agent/           # Agent 代码
├── tool/            # 工具代码
├── llm.py           # LLM 接口
├── config.py        # 配置
└── flow/            # 流程控制
```

## 🔄 工作流程

### 开发新功能
```powershell
# 1. 确定任务类型
#    - 前端？ → 去 frontend 分支
#    - 后端？ → 去backend 分支（待创建）
#    - 稳定开发？ → 留在 master

# 2. 切换到对应分支
.zcf\goto-worktree.bat frontend

# 3. 进行开发
# ... 编辑代码 ...

# 4. 提交更改
git commit -am "描述更改"

# 5. 合并到 master（可选）
.zcf\goto-worktree.bat master
git merge frontend
```

### 集成测试
```powershell
# 在 master 分支进行
git merge frontend    # 合并前端更改
git merge backend     # 合并后端更改

# 运行测试
pytest

# 提交集成版本
git commit -m "Integration: Merge frontend and backend"
```

## 🎯 当前分支的任务

**Master 分支应该用于：**
- ✅ 集成测试
- ✅ 合并其他分支的更改
- ✅ 稳定版开发
- ✅ 发布准备

**Master 分支不应该用于：**
- ❌ 实验性功能
- ❌ 大规模重构
- ❌ 不稳定的代码

## 📊 查看所有分支

```powershell
# 查看本地分支
git branch

# 查看所有 worktree
git worktree list

# 查看远程分支（如果有）
git branch -r
```

## 🔗 快速命令

```powershell
# 切换分支
.zcf\goto-worktree.bat frontend
.zcf\goto-worktree.bat master
.zcf\goto-worktree.bat list

# 查看状态
git status
git log --oneline --all --graph

# 同步更改
git merge frontend
git merge master
```

## 📚 相关文档

- `.zcf\QUICKSTART.md` - 快速开始
- `.zcf\PARTALLEL_DEV_GUIDE.md` - 并行开发指南
- `.zcf\SYNC_GUIDE.md` - 分支同步指南
- `.zcf\FRONTEND_GUIDE.md` - 前端开发指南
- `CLAUDE.md` - 项目架构说明

## ⚠️ 重要提醒

1. **确认当前分支** - 在工作前先运行 `git branch --show-current`
2. **选择正确分支** - 前端去 frontend，后端去 backend
3. **频繁提交** - 小步快跑，便于合并
4. **及时同步** - 定期合并其他分支的更改

---
**当前分支**: master
**当前目录**: D:\manus\openmanus
**最后更新**: 2025-02-03
