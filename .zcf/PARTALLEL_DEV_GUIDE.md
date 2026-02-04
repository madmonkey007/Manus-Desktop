# 🚀 并行开发指南 - Git Worktree 实战

你现在拥有 3 个独立的开发环境，可以同时处理多个任务！

## 📂 当前 Worktree 结构

```
D:\manus\
├── openmanus\                          ← 🏠 主目录 [master]
│   └── 用于稳定开发、日常任务
│
└── .zcf\
    └── openmanus\
        ├── feature-add-new-tool\       ← 🔨 新功能开发 [feature/add-new-tool]
        │   └── 开发新功能、实验性代码
        │
        └── fix-bug-123\                ← 🐛 Bug 修复 [fix/bug-123]
            └── 紧急修复、问题排查
```

## ⚡ 快速开始

### 1. 查看所有 Worktree
```powershell
# 方式 1: 使用 Git 命令
git worktree list

# 方式 2: 使用快速切换脚本
.zcf\goto-worktree.bat list
```

### 2. 快速切换 Worktree
```powershell
# 切换到主目录
.zcf\goto-worktree.bat master

# 切换到新功能分支
.zcf\goto-worktree.bat feature

# 切换到 Bug 修复分支
.zcf\goto-worktree.bat fix
```

## 💡 使用场景

### 场景 1: 在 Claude Code 中同时处理多个任务

```powershell
# 终端 1 - 主目录（当前任务）
cd D:\manus\openmanus
# 在 Claude Code 中处理主任务

# 终端 2 - 新功能开发
.zcf\goto-worktree.bat feature
# 在 Claude Code 中开发新功能

# 终端 3 - Bug 修复
.zcf\goto-worktree.bat fix
# 在 Claude Code 中修复 Bug
```

### 场景 2: 代码审查

```powershell
# 主目录 - 继续你的工作
cd D:\manus\openmanus

# Feature 分支 - 审查新功能
.zcf\goto-worktree.bat feature
# 审查代码、运行测试、不影响主目录
```

### 场景 3: 实验性功能

```powershell
# 在 feature 分支中实验
.zcf\goto-worktree.bat feature

# 尝试新想法、实验性代码
# 如果失败，直接删除 worktree，不影响主分支
```

## 🎯 实战示例

### 示例 1: 开发新功能

```powershell
# 1. 切换到 feature 分支
.zcf\goto-worktree.bat feature

# 2. 查看当前分支
git branch

# 3. 创建新文件
echo "# New Feature" > new-feature.md

# 4. 提交更改
git add .
git commit -m "Add new feature"

# 5. 切回主目录
.zcf\goto-worktree.bat master

# 6. 合并新功能
git merge feature/add-new-tool
```

### 示例 2: 紧急 Bug 修复

```powershell
# 1. 切换到 fix 分支
.zcf\goto-worktree.bat fix

# 2. 修复 bug
# 编辑代码...

# 3. 提交修复
git add .
git commit -m "Fix critical bug"

# 4. 切回主目录
.zcf\goto-worktree.bat master

# 5. 合并修复
git merge fix/bug-123
```

### 示例 3: 并行开发（多任务处理）

**在 VSCode 中：**

1. 打开主目录：`D:\manus\openmanus`
2. File -> Open Folder -> 选择 `D:\.zcf\openmanus\feature-add-new-tool`
3. File -> New Window -> Open Folder -> 选择 `D:\.zcf\openmanus\fix-bug-123`

现在你有 3 个 VSCode 窗口，每个对应一个分支！

## 📊 工作流对比

### 传统方式（单分支）
```
当前任务 → 切换分支 → 保存工作 → 新任务 → 切换分支 → 恢复工作
  ❌ 频繁切换分支
  ❌ 需要暂存/提交未完成的工作
  ❌ 上下文切换成本高
```

### Worktree 方式（多分支并行）
```
主目录: 稳定开发 ─────────────────────────┐
                                        ├─── 同时进行
Feature 分支: 新功能开发 ─────────────────┤
                                        ├─── 互不干扰
Fix 分支: Bug 修复 ───────────────────────┘

  ✅ 无需切换分支
  ✅ 每个任务独立工作区
  ✅ 上下文切换成本为零
```

## 🔧 管理命令

### 查看状态
```powershell
# 查看所有 worktree
git worktree list

# 查看当前 worktree 的分支
git branch --show-current

# 查看当前 worktree 的状态
git status
```

### 创建新 Worktree
```powershell
# 为新功能创建 worktree
git worktree add -b feature/new-feature "../.zcf/openmanus/feature-new-feature"

# 为现有分支创建 worktree
git worktree add "../.zcf/openmanus/existing-branch" existing-branch
```

### 删除 Worktree
```powershell
# 删除 worktree（保留分支）
git worktree remove "../.zcf/openmanus/feature-add-new-tool"

# 删除 worktree 和分支
git worktree remove "../.zcf/openmanus/feature-add-new-tool"
git branch -d feature/add-new-tool
```

### 清理无效 Worktree
```powershell
# 清理已被删除的 worktree
git worktree prune
```

## ⚠️ 重要注意事项

### 1. 不要在多个 Worktree 中检出同一分支
```powershell
# ❌ 错误 - 会导致冲突
git worktree add ../wt1 master
git worktree add ../wt2 master

# ✅ 正确 - 不同分支
git worktree add ../wt1 feature-a
git worktree add ../wt2 feature-b
```

### 2. 提交会同步到所有 Worktree
```powershell
# 在 feature 分支中提交
.zcf\goto-worktree.bat feature
git commit -m "Add feature"

# 在主目录中可以看到这个提交
.zcf\goto-worktree.bat master
git log  # 可以看到 feature 的提交
```

### 3. 每次切换后确认当前分支
```powershell
.zcf\goto-worktree.bat feature
git branch --show-current  # 确认你在正确的分支
git status                 # 查看工作区状态
```

## 🎓 进阶技巧

### 技巧 1: 为每个 Claude Code 会话创建独立分支
```powershell
# 为今天的任务创建分支
git worktree add -b task/2024-02-03-claude-task1 "../.zcf/openmanus/task-2024-02-03-1"
git worktree add -b task/2024-02-03-claude-task2 "../.zcf/openmanus/task-2024-02-03-2"
```

### 技巧 2: 长期支持分支
```powershell
# 为不同版本创建 worktree
git worktree add ../release-v1.0 release/v1.0
git worktree add ../lts-v2.x lts/v2.x
```

### 技巧 3: Git 别名
```powershell
# 添加到 .gitconfig
git config --global alias.wt worktree
git config --global alias.wtl 'worktree list'
git config --global alias.wta 'worktree add'

# 使用
git wtl              # 列出 worktree
git wta -b new ../wt  # 添加 worktree
```

## 📝 快速参考卡片

```
┌─────────────────────────────────────────┐
│  Worktree 快速命令                       │
├─────────────────────────────────────────┤
│  切换主目录:    .zcf\goto-worktree.bat master    │
│  切换功能分支:  .zcf\goto-worktree.bat feature   │
│  切换修复分支:  .zcf\goto-worktree.bat fix       │
│  查看列表:      .zcf\goto-worktree.bat list      │
├─────────────────────────────────────────┤
│  查看状态:      git worktree list                │
│  清理无效:      git worktree prune               │
└─────────────────────────────────────────┘
```

## 🚀 立即开始

现在就试试吧！

```powershell
# 查看你的 worktree
.zcf\goto-worktree.bat list

# 切换到 feature 分支
.zcf\goto-worktree.bat feature

# 创建一个测试文件
echo "Testing feature branch" > test-feature.md

# 提交更改
git add .
git commit -m "Test commit in feature branch"

# 切回主目录
.zcf\goto-worktree.bat master

# 查看日志（可以看到 feature 的提交）
git log --oneline --all --graph
```

祝你开发愉快！🎉
