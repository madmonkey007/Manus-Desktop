# ✅ Worktree 并行开发环境已就绪！

## 🎉 恭喜！你现在拥有 3 个独立的开发环境

```
📁 D:\manus\openmanus\                      ← 主目录 [master 分支]
📁 D:\manus\.zcf\openmanus\feature-add-new-tool  ← 功能开发 [feature/add-new-tool]
📁 D:\manus\.zcf\openmanus\fix-bug-123            ← Bug 修复 [fix/bug-123]
```

## 🚀 立即开始（3 条命令）

### 1️⃣ 查看所有 Worktree
```powershell
git worktree list
```

### 2️⃣ 快速切换 Worktree
```powershell
# 切换到主目录
.zcf\goto-worktree.bat master

# 切换到功能开发分支
.zcf\goto-worktree.bat feature

# 切换到 Bug 修复分支
.zcf\goto-worktree.bat fix
```

### 3️⃣ 验证当前分支
```powershell
git branch --show-current
git status
```

## 📚 文档指南

| 文档 | 说明 |
|------|------|
| `.zcf\QUICKSTART.md` | 本文件 - 快速开始 |
| `.zcf\PARTALLEL_DEV_GUIDE.md` | 并行开发完整指南 |
| `.zcf\WORKTREE_GUIDE.md` | Worktree 详细指南 |
| `.zcf\README.md` | Worktree 管理器说明 |

## 💡 常见操作

### 创建新 Worktree
```powershell
git worktree add -b feature/new-name "../.zcf/openmanus/feature-new-name"
```

### 删除 Worktree
```powershell
git worktree remove "../.zcf/openmanus/feature-add-new-tool"
```

### 清理无效 Worktree
```powershell
git worktree prune
```

## 🎯 推荐工作流

### 在 Claude Code 中使用
```powershell
# 终端 1 - 主任务
cd D:\manus\openmanus
# 使用 Claude Code 处理主任务

# 终端 2 - 新功能
.zcf\goto-worktree.bat feature
# 使用 Claude Code 开发新功能

# 终端 3 - Bug 修复
.zcf\goto-worktree.bat fix
# 使用 Claude Code 修复 Bug
```

### 在 VSCode 中使用
1. 打开主目录：`D:\manus\openmanus`
2. File -> Open Folder -> `D:\manus\.zcf\openmanus\feature-add-new-tool`
3. File -> New Window -> Open Folder -> `D:\manus\.zcf\openmanus\fix-bug-123`

现在你有 3 个 VSCode 窗口，每个对应一个分支！

## ⚡ 测试一下

```powershell
# 切换到 feature 分支
.zcf\goto-worktree.bat feature

# 创建测试文件
echo "Feature development" > test.txt

# 提交
git add .
git commit -m "Test feature branch"

# 查看提交历史
git log --oneline

# 切回主目录
.zcf\goto-worktree.bat master

# 查看完整历史（包含 feature 分支的提交）
git log --oneline --all --graph
```

## 🎓 下一步

- 阅读 `.zcf\PARTALLEL_DEV_GUIDE.md` 了解更多用法
- 为每个 Claude Code 任务创建独立的 worktree
- 在不同 worktree 中并行处理多个任务
- 享受无干扰的并行开发体验！

祝你开发愉快！🚀
