# 🔄 Worktree 同步完全指南

## 理解 Worktree 同步机制

### 📊 核心概念

```
共享的 Git 仓库
        │
   ┌────┴────┬────────────┐
   ▼         ▼            ▼
Worktree 1 Worktree 2  Worktree 3
[master]  [feature]    [fix]
   │         │            │
   └────┬────┴────────────┘
        │
    所有 worktree 能看到
    彼此的提交（提交后）
```

### 🎯 关键规则

| 场景 | 是否自动同步 | 说明 |
|------|-------------|------|
| **提交** | ✅ 是 | 提交后，所有 worktree 能立即看到新提交 |
| **未提交的更改** | ❌ 否 | 每个工作区独立，互不可见 |
| **分支切换** | ✅ 是 | 所有 worktree 共享分支信息 |
| **文件合并** | ❌ 否 | 需要手动 `git merge` |

## 实战场景

### 场景 1: 提交自动同步

```powershell
# === Terminal 1: Feature 分支 ===
.zcf\goto-worktree.bat feature
echo "# New Feature" > feature.md
git add .
git commit -m "Add feature"
# ✅ 提交完成，所有 worktree 现在都能看到这个提交

# === Terminal 2: Master 分支 ===
.zcf\goto-worktree.bat master
git log --oneline --all
# ✅ 可以看到 feature 分支的最新提交！
```

**关键点：** 提交后的代码会立即在所有 worktree 中可见，但文件不会自动出现在工作区。

### 场景 2: 合并分支同步文件

```powershell
# === Terminal 1: Feature 分支 ===
.zcf\goto-worktree.bat feature
echo "# Feature Code" > feature.py
git add .
git commit -m "Add feature.py"

# === Terminal 2: Master 分支 ===
.zcf\goto-worktree.bat master

# 查看当前文件（没有 feature.py）
ls

# 合并 feature 分支
git merge feature/add-new-tool

# 现在可以看到 feature.py 了
ls
```

**关键点：** 需要合并分支才能将其他分支的文件同步到当前工作区。

### 场景 3: 并行开发后合并

```powershell
# === Worktree 1: Master ===
.zcf\goto-worktree.bat master
echo "# Main changes" > main.py
git add .
git commit -m "Update main.py"

# === Worktree 2: Feature ===
.zcf\goto-worktree.bat feature
echo "# Feature changes" > feature.py
git add .
git commit -m "Add feature.py"

# === 合并到 Master ===
.zcf\goto-worktree.bat master
git merge feature/add-new-tool
# ✅ 现在有两个文件：main.py 和 feature.py
```

## 🔄 常用同步命令

### 1. 查看所有分支的提交

```powershell
# 查看所有分支的提交历史
git log --oneline --all --graph

# 查看某个分支的提交
git log --oneline feature/add-new-tool

# 查看分支关系
git branch -vv
```

### 2. 合并分支

```powershell
# 合并 feature 分支到当前分支
git merge feature/add-new-tool

# 合并但不自动提交（用于解决冲突）
git merge feature/add-new-tool --no-commit

# 放弃合并
git merge --abort
```

### 3. 变基（Rebase）

```powershell
# 将当前分支的更改放到 feature 分支之上
git rebase feature/add-new-tool

# 交互式变基（修改历史）
git rebase -i HEAD~3
```

### 4. 拉取远程更改

```powershell
# 如果有远程仓库
git pull origin master
git fetch origin
```

## ⚡ 实用同步策略

### 策略 1: 定期合并到 Master

```powershell
# 在 feature 分支工作一段时间后
.zcf\goto-worktree.bat feature
# ... 开发工作 ...
git commit -am "Feature progress"

# 切换到 master，同步最新更改
.zcf\goto-worktree.bat master
git merge feature/add-new-tool
# ✅ 现在 master 有了最新的功能
```

### 策略 2: 保持 Feature 分支更新

```powershell
# 在 feature 分支工作
.zcf\goto-worktree.bat feature

# 定期从 master 拉取最新更改
git fetch origin  # 如果有远程
git merge master

# 或者使用 rebase（更干净的历史）
git rebase master
```

### 策略 3: 多 Worktree 并行工作后统一合并

```powershell
# === Worktree 1: Feature A ===
.zcf\goto-worktree.bat feature
# ... 开发功能 A ...
git commit -am "Complete feature A"

# === Worktree 2: Feature B ===
# 创建新的 worktree
git worktree add -b feature/b "../.zcf/openmanus/feature-b"
.zcf\goto-worktree.bat feature-b  # 需要先更新脚本
# ... 开发功能 B ...
git commit -am "Complete feature B"

# === Master: 统一合并 ===
.zcf\goto-worktree.bat master
git merge feature/add-new-tool    # 合并功能 A
git merge feature/b              # 合并功能 B
```

## 🚨 处理合并冲突

### 当发生冲突时

```powershell
# 尝试合并
.zcf\goto-worktree.bat master
git merge feature/add-new-tool

# 如果有冲突
# Auto-merging file.py
# CONFLICT (content): Merge conflict in file.py

# 查看冲突文件
git status

# 解决冲突（编辑文件）
# 编辑 file.py，解决 <<<<<<< 和 >>>>>>> 之间的冲突

# 标记为已解决
git add file.py

# 完成合并
git commit
```

### 使用合并工具

```powershell
# 配置合并工具
git config --global merge.tool vscode
git config --global mergetool.vscode.cmd "code --wait $MERGED"

# 使用合并工具
git mergetool
```

## 📋 实战工作流示例

### 示例 1: 开发新功能并合并

```powershell
# 1. 在 feature 分支开发
.zcf\goto-worktree.bat feature
echo "def new_feature():" > feature.py
echo "    pass" >> feature.py
git add .
git commit -m "Add new feature"

# 2. 切换到 master，查看提交（已同步）
.zcf\goto-worktree.bat master
git log --oneline --all
# ✅ 可以看到 feature 的提交

# 3. 合并 feature 到 master
git merge feature/add-new-tool

# 4. 查看文件
ls
# ✅ 现在有 feature.py 了
```

### 示例 2: 修复 Bug 并同步到所有分支

```powershell
# 1. 在 fix 分支修复 bug
.zcf\goto-worktree.bat fix
echo "Bug fixed" > fix.log
git add .
git commit -m "Fix critical bug"

# 2. 合并到 master
.zcf\goto-worktree.bat master
git merge fix/bug-123

# 3. 合并到 feature（如果 feature 也需要这个修复）
.zcf\goto-worktree.bat feature
git merge fix/bug-123

# ✅ 所有分支都有 bug 修复了
```

### 示例 3: 查看 Remote 状态（如果有远程仓库）

```powershell
# 在 master 分支
.zcf\goto-worktree.bat master

# 查看远程分支
git branch -r

# 拉取远程更改
git fetch origin

# 查看远程提交
git log --oneline origin/master

# 合并远程更改
git merge origin/master
```

## 🎓 最佳实践

### ✅ 推荐做法

1. **频繁提交** - 小步快跑，便于同步
   ```powershell
   git commit -am "Small progress"
   ```

2. **定期同步** - 避免 divergence 太大
   ```powershell
   git merge master  # 定期合并主分支
   ```

3. **查看状态** - 经常检查分支状态
   ```powershell
   git status
   git log --oneline --all --graph
   ```

4. **使用有意义的提交信息** - 便于追踪同步
   ```powershell
   git commit -m "Feature: Add user authentication"
   git commit -m "Fix: Resolve login bug"
   git commit -m "Merge: Sync feature branch"
   ```

### ❌ 避免做法

1. **不要在多个 worktree 中同时修改同一文件**
   ```powershell
   # ❌ 避免
   # Worktree 1: 修改 app.py
   # Worktree 2: 同时修改 app.py
   # 会导致合并冲突
   ```

2. **不要在 worktree 中进行未提交的工作就切换**
   ```powershell
   # ❌ 避免
   .zcf\goto-worktree.bat feature
   echo "work" > file.txt  # 未提交
   .zcf\goto-worktree.bat master  # 更改会保留在 feature
   ```

3. **不要删除正在使用的 worktree**
   ```powershell
   # ❌ 避免
   # 在 feature worktree 中工作
   # 然后在另一个终端删除这个 worktree
   ```

## 🔄 快速参考

```powershell
# 查看所有分支的提交
git log --oneline --all --graph

# 查看当前状态
git status
git branch --show-current

# 合并分支
git merge feature/add-new-tool

# 放弃合并
git merge --abort

# 查看分支差异
git diff master feature/add-new-tool

# 查看合并历史
git log --oneline --merges
```

## 🎯 总结

**Worktree 同步的核心：**

1. **提交 = 自动同步** - 提交后的代码在所有 worktree 可见
2. **工作区 = 独立** - 未提交的更改不会同步
3. **合并 = 手动** - 需要主动合并分支来同步文件
4. **查看 = 实时** - `git log --all` 可以看到所有分支的提交

**记住：**
- ✅ 提交后，其他 worktree 立即能看到新提交
- ❌ 未提交的更改，其他 worktree 看不到
- 🔄 要同步文件，使用 `git merge`
- 📊 要查看所有提交，使用 `git log --all`
