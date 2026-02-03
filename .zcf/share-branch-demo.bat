@echo off
REM 分支共享演示 - 展示如何让别人使用你的分支

set "PROJECT_ROOT=D:\manus\openmanus"

echo.
echo ========================================
echo   分支共享演示
echo ========================================
echo.
echo 这个脚本演示如何：
echo   1. 创建新分支
echo   2. 推送到远程（如果配置了）
echo   3. 别人如何获取和使用
echo.
echo ========================================
echo.

pause

echo.
echo [步骤 1] 创建一个示例分支...
echo.
cd /d "%PROJECT_ROOT%"
git checkout -b demo/shared-branch

echo.
echo [步骤 2] 在分支中创建一个文件...
echo.
echo This is a shared branch demo > demo-file.txt
git add demo-file.txt
git commit -m "Demo: Add shared branch file"

echo.
echo [步骤 3] 查看当前分支...
echo.
git branch --show-current
git log --oneline -3

echo.
echo ========================================
echo.
echo ✅ 你的分支已创建！
echo.
echo 现在别人可以通过以下方式使用：
echo.
echo ┌─────────────────────────────────────┐
echo │ 方法 1: 直接 Checkout（推荐）        │
echo ├─────────────────────────────────────┤
echo │ git fetch origin                    │
echo │ git checkout demo/shared-branch     │
echo └─────────────────────────────────────┘
echo.
echo ┌─────────────────────────────────────┐
echo │ 方法 2: 创建 Worktree               │
echo ├─────────────────────────────────────┤
echo │ git fetch origin                    │
echo │ git worktree add -b demo/shared     │
echo │   "../.zcf/openmanus/demo-shared"   │
echo │   origin/demo/shared-branch         │
echo └─────────────────────────────────────┘
echo.
echo ┌─────────────────────────────────────┐
echo │ 方法 3: 基于你的分支创建新分支        │
echo ├─────────────────────────────────────┤
echo │ git fetch origin                    │
echo │ git checkout -b my-feature          │
echo │   origin/demo/shared-branch         │
echo └─────────────────────────────────────┘
echo.
echo ========================================
echo.

REM 询问是否推送（如果配置了远程仓库）
echo 如果你有配置远程仓库（GitHub/GitLab），现在可以推送：
echo.
echo   git remote -v                    # 查看远程仓库
echo   git push -u origin demo/shared-branch
echo.
echo ========================================
echo.

pause

echo.
echo [步骤 4] 切回 master 分支...
echo.
git checkout master

echo.
echo ========================================
echo   演示完成！
echo ========================================
echo.
echo 你已经创建了 demo/shared-branch 分支。
echo.
echo 查看详细指南:
echo   cat .zcf\SHARE_BRANCH_GUIDE.md
echo.
pause
