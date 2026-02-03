# Git Worktree 管理指南

Git Worktree 允许你在同一仓库中同时检出多个分支到不同目录，非常适合在 Claude Code 中并行处理多个任务。

## 为什么使用 Worktree？

### 传统方式的问题
```bash
# 传统方式 - 需要频繁切换分支
git checkout feature-a
# ... 开发 feature-a ...
git checkout feature-b  # 需要暂存或提交 feature-a 的更改
# ... 开发 feature-b ...
```

### Worktree 方式
```bash
# 使用 Worktree - 同时在多个目录工作
# 主目录: D:\manus\openmanus (main 分支)
# Worktree 1: D:\.zcf\openmanus\feature-a
# Worktree 2: D:\.zcf\openmanus\feature-b
# 三个目录可以同时开发，互不干扰
```

## 快速开始

### 1. 列出所有 Worktree
```bash
# Windows
.zcf\worktree-manager.bat list

# Linux/Mac
bash .zcf/worktree-manager.sh list
```

### 2. 创建新的功能分支
```bash
# Windows
.zcf\worktree-manager.bat create feature/add-new-tool

# Linux/Mac
bash .zcf/worktree-manager.sh create feature/add-new-tool
```

这会：
- 创建新分支 `feature/add-new-tool`
- 在 `..\.zcf\openmanus\feature-add-new-tool` 创建 worktree
- 保持当前目录不变

### 3. 为现有分支创建 Worktree
```bash
# Windows
.zcf\worktree-manager.bat add develop

# Linux/Mac
bash .zcf/worktree-manager.sh add develop
```

### 4. 删除 Worktree
```bash
# Windows
.zcf\worktree-manager.bat remove ..\.zcf\openmanus\feature-add-new-tool

# Linux/Mac
bash .zcf/worktree-manager.sh remove ../.zcf/openmanus/feature-add-new-tool
```

## 使用场景

### 场景 1: 并行开发多个功能
```bash
# 主目录 - 处理 hotfix
cd D:\manus\openmanus
git checkout hotfix/critical-bug

# Worktree 1 - 开发新功能
.zcf\worktree-manager.bat create feature/new-ui
cd ..\.zcf\openmanus\feature-new-ui

# Worktree 2 - 重构代码
.zcf\worktree-manager.bat create refactor/database
cd ..\.zcf\openmanus\refactor-database
```

### 场景 2: 代码审查
```bash
# 主目录 - 继续你的工作
cd D:\manus\openmanus

# Worktree - 审查同事的 PR
.zcf\worktree-manager.bat add pr/colleague-feature
cd ..\.zcf\openmanus\pr-colleague-feature
# 审查代码，运行测试，不影响主目录
```

### 场景 3: 长期分支维护
```bash
# 主目录 - main 分支（最新开发）
cd D:\manus\openmanus

# Worktree 1 - 稳定版本分支
.zcf\worktree-manager.bat add release/v1.0

# Worktree 2 - 长期支持分支
.zcf\worktree-manager.bat add lts/v2.x
```

## Claude Code 中的最佳实践

### 1. 任务隔离
```bash
# 为每个 Claude Code 任务创建独立的 worktree
.zcf\worktree-manager.bat create task/claude-add-logging
.zcf\worktree-manager.bat create task/claude-fix-memory-leak
.zcf\worktree-manager.bat create task/claude-refactor-agent
```

### 2. 实验性功能
```bash
# 创建实验分支，不影响主代码库
.zcf\worktree-manager.bat create experiment/new-agent-architecture
cd ..\.zcf\openmanus\experiment-new-agent-architecture
# ... 实验完成后可以直接删除 worktree
```

### 3. CI/CD 调试
```bash
# 在 worktree 中复现 CI 错误
.zcf\worktree-manager.bat add ci-failed-build
cd ..\.zcf\openmanus\ci-failed-build
# 调试并修复，不影响其他工作
```

## 高级用法

### 查看特定分支的 Worktree
```bash
git worktree list --porcelain | grep "branch refs/heads/feature-"
```

### 清理无效的 Worktree
```bash
# Windows
.zcf\worktree-manager.bat prune

# Linux/Mac
bash .zcf/worktree-manager.sh prune
```

### 在 Worktree 之间共享配置
```bash
# 所有 worktree 共享同一个 .git 目录
# Git hooks、配置等会自动共享
```

## 注意事项

### 1. 不要在多个 Worktree 中检出同一分支
```bash
# ❌ 错误 - 会导致冲突
git worktree add ../wt1 main
git worktree add ../wt2 main  # 错误！

# ✓ 正确 - 不同分支
git worktree add ../wt1 feature-a
git worktree add ../wt2 feature-b
```

### 2. 提交前检查当前分支
```bash
# 在任何 worktree 中，首先确认分支
git branch --show-current
git status
```

### 3. Worktree 路径
- Windows: `..\.zcf\openmanus\<branch-name>`
- Linux/Mac: `../.zcf/openmanus/<branch-name>`

### 4. Claude Code 项目支持
在 `.zcf/` 目录下创建特定于项目的 worktree：
```
.zcf/
├── openmanus/
│   ├── feature-add-tool/
│   ├── refactor-agent/
│   └── experiment-new-arch/
└── other-project/
    └── feature-x/
```

## 常见问题

### Q: Worktree 会占用额外空间吗？
A: 只会复制工作文件，不复制 `.git` 目录，所以空间占用很小。

### Q: 如何在 Worktree 中使用 Claude Code？
A:
```bash
# 切换到 worktree 目录
cd ..\.zcf\openmanus\feature-my-task

# 正常使用 Claude Code
# Claude Code 会在当前目录工作
```

### Q: Worktree 中的提交会影响其他 Worktree 吗？
A: 会，因为所有 worktree 共享同一个 Git 仓库。提交后，其他 worktree 可以看到新提交。

### Q: 如何删除 Worktree 但保留分支？
A:
```bash
# 删除 worktree 但保留分支
git worktree remove ../.zcf/openmanus/feature-x
git branch -d feature-x  # 单独删除分支（如果需要）
```

## 集成到工作流

### Git 别名（可选）
```bash
# 添加到 ~/.gitconfig
[alias]
    wt = worktree
    wt-list = worktree list
    wt-add = worktree add
    wt-remove = worktree remove
```

使用：
```bash
git wt add ../.zcf/openmanus/feature-x -b feature-x
git wt list
```

### 与 VSCode 集成
1. 打开新窗口
2. File -> Open Folder
3. 选择 worktree 目录：`..\.zcf\openmanus\feature-x`
4. 现在可以在两个 VSCode 窗口中同时工作

## 总结

使用 Git Worktree 的好处：
- ✓ 无需切换分支即可并行工作
- ✓ 减少上下文切换成本
- ✓ 更容易进行代码审查和测试
- ✓ 完全隔离的实验环境
- ✓ 与 Claude Code 完美配合

立即开始：
```bash
# Windows
.zcf\worktree-manager.bat list
.zcf\worktree-manager.bat create feature/my-first-worktree

# Linux/Mac
bash .zcf/worktree-manager.sh list
bash .zcf/worktree-manager.sh create feature/my-first-worktree
```
