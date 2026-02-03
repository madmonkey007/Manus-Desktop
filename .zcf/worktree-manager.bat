@echo off
REM Git Worktree Manager for Claude Code Projects (Windows)
REM 用法: worktree-manager.bat [command] [args]

setlocal enabledelayedexpansion

REM 配置
set "PROJECT_NAME=openmanus"
set "WORKTREE_BASE=..\..\.zcf\%PROJECT_NAME%"

REM 获取命令
set "COMMAND=%~1"
shift

if "%COMMAND%"=="" goto help
if "%COMMAND%"=="help" goto help
if "%COMMAND%"=="--help" goto help
if "%COMMAND%"=="-h" goto help

if "%COMMAND%"=="create" goto create
if "%COMMAND%"=="add" goto add
if "%COMMAND%"=="list" goto list
if "%COMMAND%"=="remove" goto remove
if "%COMMAND%"=="clean" goto clean
if "%COMMAND%"=="prune" goto prune

echo [错误] 未知命令: %COMMAND%
goto help

:ensure_base_dir
if not exist "%WORKTREE_BASE%" (
    mkdir "%WORKTREE_BASE%"
    echo [√] 创建 worktree 基础目录: %WORKTREE_BASE%
)
exit /b

:create
if "%~1"=="" (
    echo [错误] 请提供分支名称
    exit /b 1
)

call :ensure_base_dir

set "BRANCH_NAME=%~1"
set "WORKTREE_PATH=%WORKTREE_BASE%\%BRANCH_NAME%"

echo [创建] 新的 worktree 和分支: %BRANCH_NAME%
echo.

git worktree add -b "%BRANCH_NAME%" "%WORKTREE_PATH%"

if %errorlevel% equ 0 (
    echo.
    echo [√] Worktree 创建成功!
    echo   路径: %WORKTREE_PATH%
    echo   分支: %BRANCH_NAME%
    echo.
    echo [提示] 使用以下命令切换到新的 worktree:
    echo   cd /d "%WORKTREE_PATH%"
) else (
    echo [错误] Worktree 创建失败
)
exit /b

:add
if "%~1"=="" (
    echo [错误] 请提供分支名称
    exit /b 1
)

call :ensure_base_dir

set "BRANCH=%~1"
set "WORKTREE_PATH=%WORKTREE_BASE%\%BRANCH%"

echo [添加] 为分支 '%BRANCH%' 创建 worktree
echo.

git worktree add "%WORKTREE_PATH%" "%BRANCH%"

if %errorlevel% equ 0 (
    echo.
    echo [√] Worktree 创建成功!
    echo   路径: %WORKTREE_PATH%
    echo   分支: %BRANCH%
) else (
    echo [错误] Worktree 创建失败
)
exit /b

:list
echo 活跃的 Git Worktrees:
echo.
for /f "tokens=1,2,3" %%a in ('git worktree list') do (
    set "PATH=%%a"
    set "BRANCH=%%b"
    set "COMMIT=%%c"

    echo   !PATH!
    if not "!BRANCH!"=="" echo     分支: !BRANCH!
    if not "!COMMIT!"=="" echo     提交: !COMMIT:~0,8!
    echo.
)
exit /b

:remove
if "%~1"=="" (
    echo [错误] 请提供 worktree 路径
    echo 使用 'list' 命令查看所有 worktree
    exit /b 1
)

set "WORKTREE_PATH=%~1"

echo [警告] 即将删除 worktree: %WORKTREE_PATH%
set /p CONFIRM="确认删除? (y/N): "

if /i "%CONFIRM%"=="y" (
    git worktree remove "%WORKTREE_PATH%"
    echo [√] Worktree 已删除
) else (
    echo 取消操作
)
exit /b

:clean
echo [检查] 已完成任务的 worktree...
echo.
echo 使用 'git worktree list' 查看所有 worktree
echo 然后使用 'remove' 命令删除不需要的 worktree
exit /b

:prune
echo [清理] 无效的 worktree...
git worktree prune
echo [√] 清理完成
exit /b

:help
echo Git Worktree Manager - Claude Code 项目管理
echo.
echo 用法: worktree-manager.bat [command] [args]
echo.
echo 命令:
echo     create ^<branch-name^>    创建新的 worktree 和分支
echo     add ^<branch^>            为现有分支创建 worktree
echo     list                    列出所有 worktree
echo     remove ^<worktree-path^>  删除指定的 worktree
echo     clean                   显示已完成任务的 worktree
echo     prune                   清理无效的 worktree
echo     help                    显示此帮助信息
echo.
echo 示例:
echo     worktree-manager.bat create feature/new-ui
echo     worktree-manager.bat add main
echo     worktree-manager.bat list
echo     worktree-manager.bat remove ..\\.zcf\\openmanus\\feature-new-ui
echo.
echo 配置:
echo     Worktree 基础目录: %WORKTREE_BASE%
echo.
exit /b
