@echo off
REM 快速切换到不同的 Worktree
REM 用法: goto-worktree.bat [master|feature|fix]

set "PROJECT_ROOT=D:\manus\openmanus"
set "WORKTREE_BASE=D:\manus\.zcf\openmanus"

set "TARGET=%~1"

if "%TARGET%"=="" goto help
if "%TARGET%"=="master" goto master
if "%TARGET%"=="main" goto master
if "%TARGET%"=="feature" goto feature
if "%TARGET%"=="fix" goto fix
if "%TARGET%"=="frontend" goto frontend
if "%TARGET%"=="backend" goto backend
if "%TARGET%"=="list" goto list
goto help

:master
echo [切换] 主目录 (master 分支)
cd /d "%PROJECT_ROOT%"
git branch --show-current
goto end

:feature
echo [切换] 新功能开发分支
cd /d "%WORKTREE_BASE%\feature-add-new-tool"
git branch --show-current
goto end

:fix
echo [切换] Bug 修复分支
cd /d "%WORKTREE_BASE%\fix-bug-123"
git branch --show-current
goto end

:frontend
echo [切换] 前端开发分支
cd /d "%WORKTREE_BASE%\frontend"
git branch --show-current
goto end

:backend
echo [切换] 后端开发分支
cd /d "%WORKTREE_BASE%\backend"
git branch --show-current
goto end

:list
echo.
echo ========== 活跃的 Worktree ==========
git worktree list
echo.
goto end

:help
echo Git Worktree 快速切换工具
echo.
echo 用法: goto-worktree.bat [选项]
echo.
echo 选项:
echo   master    - 切换到主目录 (稳定版)
echo   frontend  - 切换到前端开发分支
echo   backend   - 切换到后端开发分支
echo   feature   - 切换到新功能开发分支
echo   fix       - 切换到 Bug 修复分支
echo   list      - 列出所有 worktree
echo.
echo 示例:
echo   goto-worktree.bat master
echo   goto-worktree.bat frontend
echo   goto-worktree.bat backend
echo   goto-worktree.bat list
echo.

:end
