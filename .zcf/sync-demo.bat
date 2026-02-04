@echo off
REM Git Worktree 同步演示脚本
REM 演示如何在不同的 worktree 之间同步代码

set "PROJECT_ROOT=D:\manus\openmanus"
set "WORKTREE_BASE=D:\manus\.zcf\openmanus"

echo.
echo ========================================
echo   Git Worktree 同步演示
echo ========================================
echo.
echo 当前 Worktree 结构：
echo.
echo   📁 %PROJECT_ROOT% [master]
echo   📁 %WORKTREE_BASE%\feature-add-new-tool [feature/add-new-tool]
echo   📁 %WORKTREE_BASE%\fix-bug-123 [fix/bug-123]
echo.
echo ========================================
echo.

pause

echo.
echo [步骤 1] 在 feature 分支创建一个新文件...
echo.
cd /d "%WORKTREE_BASE%\feature-add-new-tool"
echo # Feature Development > feature-file.md
git add feature-file.md
git commit -m "Add feature file"

echo.
echo [步骤 2] 切换到 master 分支，查看是否能看到 feature 的提交...
echo.
cd /d "%PROJECT_ROOT%"
echo.
echo === Master 分支的提交历史 ===
git log --oneline --all --graph -10

echo.
echo [步骤 3] 在 master 分支创建一个文件...
echo.
echo # Master Branch > master-file.md
git add master-file.md
git commit -m "Add master file"

echo.
echo [步骤 4] 切换到 feature 分支，查看是否能看到 master 的提交...
echo.
cd /d "%WORKTREE_BASE%\feature-add-new-tool"
echo.
echo === Feature 分支的提交历史 ===
git log --oneline --all --graph -10

echo.
echo [步骤 5] 同步 master 的更改到 feature 分支...
echo.
echo 当前状态：
git status
echo.
echo 执行: git merge master
git merge master --no-edit

echo.
echo [步骤 6] 验证同步结果...
echo.
echo 当前分支的文件：
dir /b *.md

echo.
echo ========================================
echo   演示完成！
echo ========================================
echo.
echo 你已经看到：
echo   1. 提交会自动在所有 worktree 中可见
echo   2. 未合并的分支不会看到其他分支的更改
echo   3. 需要使用 git merge 来同步分支
echo.
pause
