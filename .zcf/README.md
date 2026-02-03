# Claude Code 项目 - Git Worktree 管理

这个目录包含用于在 Claude Code 项目中管理多个 Git Worktree 的脚本和指南。

## 📁 目录结构

```
.zcf/
├── worktree-manager.sh      # Linux/Mac 管理脚本
├── worktree-manager.bat     # Windows 管理脚本
├── WORKTREE_GUIDE.md        # 详细使用指南
└── README.md                # 本文件
```

## 🚀 快速开始

### 前提条件
- 项目必须是 Git 仓库
- Git 版本 >= 2.17.0（支持 worktree 功能）

### 初始化 Git 仓库（如果还没有）

```bash
# 在项目根目录
cd D:\manus\openmanus
git init
git add .
git commit -m "Initial commit"
```

### 基本命令

#### Windows 用户
```batch
REM 列出所有 worktree
.zcf\worktree-manager.bat list

REM 创建新的功能分支
.zcf\worktree-manager.bat create feature/my-new-feature

REM 为现有分支创建 worktree
.zcf\worktree-manager.bat add main

REM 删除 worktree
.zcf\worktree-manager.bat remove ..\.zcf\openmanus\feature-my-new-feature

REM 清理无效的 worktree
.zcf\worktree-manager.bat prune
```

#### Linux/Mac 用户
```bash
# 列出所有 worktree
bash .zcf/worktree-manager.sh list

# 创建新的功能分支
bash .zcf/worktree-manager.sh create feature/my-new-feature

# 为现有分支创建 worktree
bash .zcf/worktree-manager.sh add main

# 删除 worktree
bash .zcf/worktree-manager.sh remove ../.zcf/openmanus/feature-my-new-feature

# 清理无效的 worktree
bash .zcf/worktree-manager.sh prune
```

## 📖 使用场景

### 1. 并行开发多个功能

当你在使用 Claude Code 开发时，可能需要同时处理多个不相关的任务：

```bash
# 主目录 - 当前正在开发的任务
cd D:\manus\openmanus

# 创建 worktree 1 - 新功能开发
.zcf\worktree-manager.bat create feature/add-user-auth

# 创建 worktree 2 - Bug 修复
.zcf\worktree-manager.bat create fix/login-error

# 创建 worktree 3 - 代码重构
.zcf\worktree-manager.bat create refactor/database-connection
```

现在你可以在 4 个不同的目录中同时工作，互不干扰！

### 2. 代码审查

```bash
# 主目录 - 继续你的工作
cd D:\manus\openmanus

# Worktree - 审查同事的 PR
.zcf\worktree-manager.bat add pr/feature-123
cd ..\.zcf\openmanus\pr-feature-123

# 在 Claude Code 中审查代码
# 运行测试，检查代码，不影响主目录的工作
```

### 3. 实验性功能

```bash
# 创建实验分支，安全地尝试新想法
.zcf\worktree-manager.bat create experiment/new-ai-model
cd ..\.zcf\openmanus\experiment-new-ai-model

# 在 Claude Code 中实验
# 如果失败，直接删除 worktree 即可
# 如果成功，可以合并回主分支
```

## 🎯 Claude Code 工作流

### 推荐的工作流

1. **为每个 Claude Code 会话创建独立分支**
   ```batch
   .zcf\worktree-manager.bat create task/claude-2024-02-03-add-logging
   cd ..\.zcf\openmanus\task-claude-2024-02-03-add-logging
   ```

2. **在 Worktree 中使用 Claude Code**
   ```batch
   # 切换到 worktree
   cd ..\.zcf\openmanus\task-claude-2024-02-03-add-logging

   # 正常使用 Claude Code
   # Claude Code 会在当前目录工作
   ```

3. **完成后合并或删除**
   ```batch
   # 如果成功，合并回主分支
   cd D:\manus\openmanus
   git merge task/claude-2024-02-03-add-logging

   # 删除 worktree
   .zcf\worktree-manager.bat remove ..\.zcf\openmanus\task-claude-2024-02-03-add-logging
   ```

## 📂 Worktree 路径说明

Worktree 会被创建在项目平级的 `.zcf/` 目录下：

```
D:\manus\
├── openmanus\                    # 主仓库 (main 分支)
└── .zcf\
    └── openmanus\                # Worktree 基础目录
        ├── feature-add-tool\     # worktree 1 (feature/add-tool 分支)
        ├── fix-bug-123\          # worktree 2 (fix/bug-123 分支)
        └── refactor-code\        # worktree 3 (refactor/code 分支)
```

这种结构的优点：
- ✓ 与主项目目录平行，易于管理
- ✓ 清晰的命名约定
- ✓ 多个项目可以在同一个 `.zcf/` 下管理

## ⚠️ 注意事项

### 1. 分支隔离
不要在多个 worktree 中检出同一个分支：
```batch
REM ❌ 错误
.zcf\worktree-manager.bat add main
.zcf\worktree-manager.bat add main  # 错误！会导致冲突

REM ✓ 正确
.zcf\worktree-manager.bat add main
.zcf\worktree-manager.bat create feature-new  # 创建新分支
```

### 2. 提交同步
所有 worktree 共享同一个 Git 仓库，提交会同步：
```batch
REM 在 worktree 1 中提交
cd ..\.zcf\openmanus\feature-new
git commit -m "Add new feature"

REM 在主目录中可以看到这个提交
cd D:\manus\openmanus
git log  # 可以看到 worktree 1 的提交
```

### 3. 删除前确认
删除 worktree 前确保工作已保存或合并：
```batch
REM 检查未提交的更改
cd ..\.zcf\openmanus\feature-new
git status

REM 删除 worktree（会删除目录但保留分支）
cd D:\manus\openmanus
.zcf\worktree-manager.bat remove ..\.zcf\openmanus\feature-new
```

## 🔧 高级用法

### Git 别名
将以下内容添加到 `.git/config` 或 `~/.gitconfig`：

```ini
[alias]
    wt = worktree
    wt-list = worktree list
    wt-add = worktree add
    wt-remove = worktree remove
    wt-prune = worktree prune
```

使用：
```bash
git wt list
git wt add ../.zcf/openmanus/feature-x -b feature-x
```

### 与 VSCode 集成
1. 打开 VSCode
2. File -> Open Folder
3. 选择 worktree 目录：`..\.zcf\openmanus\feature-x`
4. 现在可以在多个 VSCode 窗口中同时工作

### Claude Code + Worktree 工作流示例

```batch
REM 1. 主目录 - 日常开发
cd D:\manus\openmanus

REM 2. 创建任务 worktree
.zcf\worktree-manager.bat create task/improve-performance
cd ..\.zcf\openmanus\task-improve-performance

REM 3. 在 Claude Code 中工作
REM 启动 Claude Code，让它改进性能
REM 所有更改都在这个 worktree 中

REM 4. 测试
pytest tests/

REM 5. 如果满意，合并回主分支
cd D:\manus\openmanus
git merge task/improve-performance

REM 6. 清理
.zcf\worktree-manager.bat remove ..\.zcf\openmanus\task-improve-performance
```

## 📚 更多资源

- 详细指南：查看 `WORKTREE_GUIDE.md`
- Git 官方文档：https://git-scm.com/docs/git-worktree
- Claude Code 文档：https://claude.ai/code

## 🤝 贡献

如果脚本的改进建议，欢迎提交 Issue 或 PR！

## 📄 许可

与主项目保持一致
