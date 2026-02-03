# 🤝 分支共享指南 - 如何让别人使用你的分支

## 📋 场景概述

| 场景 | 是否需要远程仓库 | 复杂度 |
|------|-----------------|--------|
| **场景 1** | ✅ 有 GitHub/GitLab | ⭐ 简单 |
| **场景 2** | ❌ 无远程仓库 | ⭐⭐ 中等 |
| **场景 3** | Worktree 协作 | ⭐⭐⭐ 需要 |

---

## 🌟 场景 1: 有远程仓库（推荐）

### 步骤 1: 你创建并推送分支

```powershell
# === 你的操作 ===

# 1. 创建新分支
git checkout -b feature/my-awesome-feature

# 或使用 worktree
git worktree add -b feature/my-awesome-feature "../.zcf/openmanus/feature-my-awesome"

# 2. 在分支中进行开发
# ... 编辑代码 ...
git add .
git commit -m "Add awesome feature"

# 3. 推送到远程仓库
git push -u origin feature/my-awesome-feature

# ✅ 现在你的分支在远程仓库中了
```

### 步骤 2: 别人获取并使用你的分支

```powershell
# === 别人的操作 ===

# 方法 A: 直接获取分支（推荐）
git fetch origin
git checkout feature/my-awesome-feature

# 方法 B: 创建 worktree
git worktree add -b feature/my-awesome-feature "../.zcf/openmanus/feature-my-awesome" origin/feature/my-awesome-feature

# 方法 C: 查看所有远程分支
git branch -r
git checkout -b feature/my-awesome-feature origin/feature/my-awesome-feature
```

### 详细演示

#### 你的操作：
```powershell
# 1. 切换到前端分支（或创建新分支）
.zcf\goto-worktree.bat frontend
# 或
git checkout -b feature/new-ui

# 2. 进行修改
echo "New UI Feature" > new-feature.txt
git add .
git commit -m "Add new UI feature"

# 3. 推送到远程
git remote -v  # 查看远程仓库
git push -u origin frontend
# 或
git push -u origin feature/new-ui
```

#### 别人的操作：
```powershell
# 1. 首先获取远程更新
git fetch origin

# 2. 查看所有分支（包括远程分支）
git branch -a
# 你会看到：
# remotes/origin/frontend
# remotes/origin/feature/new-ui

# 3. 检出你的分支
# 方法 1: 直接 checkout
git checkout frontend
# 或
git checkout feature/new-ui

# 方法 2: 创建 worktree
git worktree add -b frontend "../.zcf/openmanus/frontend-edy" origin/frontend
git worktree add -b feature/new-ui "../.zcf/openmanus/feature-new-ui" origin/feature/new-ui

# 4. 现在可以在你的分支基础上工作
ls
git log --oneline
```

---

## 📂 场景 2: 无远程仓库（本地协作）

### 方法 1: 共享 Git 仓库（网络共享）

```powershell
# === 假设你们通过网络共享文件夹访问 ===

# 你的电脑: D:\manus\openmanus
# 别人的电脑: \\your-computer\shared\openmanus

# 别人的操作：
# 1. 访问共享的 Git 仓库
cd \\your-computer\shared\openmanus

# 2. 查看所有分支
git branch -a

# 3. 检出你的分支
git checkout frontend

# 4. 创建 worktree
git worktree add "../.zcf/openmanus/frontend-edy" frontend
```

### 方法 2: 导出补丁文件

```powershell
# === 你的操作 ===

# 1. 创建补丁文件
git format-patch -1 --stdout > my-feature.patch
# 或创建多个补丁
git format-patch -3  # 最近 3 个提交

# 2. 分享 .patch 文件给同事

# === 别人的操作 ===

# 1. 应用补丁
git apply my-feature.patch
# 或
git am my-feature.patch

# 2. 查看更改
git log --oneline
```

### 方法 3: 创建 Bundle 文件

```powershell
# === 你的操作 ===

# 1. 创建 bundle 文件（包含整个仓库或特定分支）
git bundle create my-branch.bundle frontend

# 2. 分享 .bundle 文件

# === 别人的操作 ===

# 1. 从 bundle 创建分支
git clone my-branch.bundle my-branch-repo
cd my-branch-repo

# 或在现有仓库中
git fetch my-branch.bundle frontend:frontend
git checkout frontend
```

---

## 🌳 场景 3: Worktree 协作（高级）

### 别人如何为你的分支创建 Worktree

```powershell
# === 别人的操作 ===

# 假设你已经推送了 frontend 分支到远程

# 1. 首先获取远程更新
git fetch origin

# 2. 查看可用的远程分支
git branch -r
# 输出:
# origin/master
# origin/frontend
# origin/feature/add-new-tool

# 3. 为你的分支创建 worktree
git worktree add -b frontend "../.zcf/openmanus/frontend-edy" origin/frontend

# 4. 切换到这个 worktree
cd ../.zcf/openmanus/frontend-edy

# 5. 查看你的提交
git log --oneline
ls
```

### 实际例子

#### 你创建 frontend 分支：
```powershell
# 你的操作
.zcf\goto-worktree.bat frontend
echo "# Frontend Changes" > frontend-changes.md
git add .
git commit -m "Frontend: Add new UI components"
git push -u origin frontend
```

#### 别人使用你的 frontend 分支：
```powershell
# 别人的操作

# 1. 获取远程分支
git fetch origin

# 2. 查看你的提交
git log origin/frontend --oneline

# 3. 创建 worktree
git worktree add -b frontend-edy "../.zcf/openmanus/frontend-edy" origin/frontend

# 4. 或直接 checkout（不创建 worktree）
git checkout -b frontend-edy origin/frontend

# 5. 在你的基础上继续开发
cd ../.zcf/openmanus/frontend-edy
echo "# Edy's additions" > edy-features.md
git add .
git commit -m "Edy: Add additional features"

# 6. 推送到他们自己的分支
git push -u origin frontend-edy
```

---

## 🔧 实用命令参考

### 查看所有分支
```powershell
# 本地分支
git branch

# 远程分支
git branch -r

# 所有分支
git branch -a

# 带详细信息的分支
git branch -vv
```

### 同步远程分支
```powershell
# 获取所有远程更新
git fetch origin

# 获取特定分支
git fetch origin frontend

# 获取并合并
git pull origin frontend
```

### 创建基于远程的分支
```powershell
# 方法 1: 直接 checkout（自动跟踪）
git checkout frontend

# 方法 2: 明确指定远程分支
git checkout -b frontend origin/frontend

# 方法 3: 创建 worktree
git worktree add -b frontend "../.zcf/openmanus/frontend" origin/frontend
```

### 查看分支差异
```powershell
# 查看本地和远程的差异
git diff master origin/frontend

# 查看分支历史
git log origin/frontend --oneline

# 比较两个分支
git diff origin/frontend origin/master
```

---

## 📊 协作流程图

```
┌─────────────────┐
│   你的电脑      │
├─────────────────┤
│ 1. 创建分支     │
│    frontend     │
│ 2. 开发功能     │
│ 3. 推送远程     │
└────────┬────────┘
         │ git push
         ↓
┌─────────────────┐
│ GitHub/GitLab   │
│  origin/frontend│
└────────┬────────┘
         │ git fetch
         ↓
┌─────────────────┐
│  同事的电脑     │
├─────────────────┤
│ 1. 获取更新     │
│    git fetch    │
│ 2. 查看分支     │
│    git branch -r│
│ 3. 创建 worktree│
│ 4. 在基础上开发 │
└─────────────────┘
```

---

## 💡 最佳实践

### ✅ 推荐做法

1. **推送前先拉取**
   ```powershell
   git fetch origin
   git rebase origin/master
   git push
   ```

2. **使用有意义的分支名**
   ```powershell
   # ✅ 好的分支名
   feature/user-authentication
   fix/login-bug-123
   frontend/dark-mode

   # ❌ 避免使用
   test
   temp
   xyz
   ```

3. **添加分支描述**
   ```powershell
   # 在 GitHub/GitLab 上添加分支描述
   # 让别人知道这个分支的用途
   ```

4. **定期同步**
   ```powershell
   # 定期从主分支拉取更新
   git fetch origin
   git merge origin/master
   ```

### ❌ 避免做法

1. **不要推送未测试的代码**
2. **不要在共享分支上进行强制推送**
   ```powershell
   # ❌ 危险操作
   git push -f origin frontend
   ```

3. **不要在别人的分支上直接提交**
   ```powershell
   # ❌ 不要这样做
   git checkout frontend-edy
   # 在 Edy 的分支上提交

   # ✅ 应该这样做
   git checkout -b my-feature-edy frontend-edy
   # 在自己的分支上开发
   ```

---

## 🎯 快速参考卡片

```
┌──────────────────────────────────────────┐
│  分支共享快速命令                          │
├──────────────────────────────────────────┤
│  你推送分支:                               │
│    git checkout -b feature/new            │
│    git push -u origin feature/new         │
├──────────────────────────────────────────┤
│  别人获取分支:                             │
│    git fetch origin                       │
│    git checkout feature/new               │
├──────────────────────────────────────────┤
│  别人创建 worktree:                       │
│    git worktree add -b feature/new        │
│      "../.zcf/openmanus/feature-new"      │
│      origin/feature/new                   │
├──────────────────────────────────────────┤
│  查看远程分支:                             │
│    git branch -r                          │
│    git branch -a                          │
└──────────────────────────────────────────┘
```

---

## 📝 总结

### 如果有远程仓库（GitHub/GitLab）：
```powershell
# 你: 创建并推送
git checkout -b frontend
git push -u origin frontend

# 别人: 获取并使用
git fetch origin
git checkout frontend
# 或
git worktree add -b frontend "../.zcf/openmanus/frontend" origin/frontend
```

### 如果没有远程仓库：
```powershell
# 你: 导出补丁
git format-patch -1 --stdout > feature.patch

# 别人: 应用补丁
git apply feature.patch
```

### Worktree 协作：
```powershell
# 别人: 为你的分支创建 worktree
git fetch origin
git worktree add -b your-branch-name "../.zcf/openmanus/your-branch" origin/your-branch-name
```

---

**需要帮助设置远程仓库吗？或者想学习更高级的协作技巧？** 🚀
