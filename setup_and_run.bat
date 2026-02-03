@echo off
echo ====================================
echo OpenManus 项目配置和启动脚本
echo ====================================
echo.

cd /d D:\manus\openmanus

echo [1/3] 检查 Python 环境...
python --version
if errorlevel 1 (
    echo 错误: 未找到 Python。请确保 Python 3.12+ 已安装并添加到 PATH。
    pause
    exit /b 1
)
echo.

echo [2/3] 安装项目依赖...
echo 这可能需要几分钟时间，请耐心等待...
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
if errorlevel 1 (
    echo 警告: 部分依赖安装失败，但将继续尝试启动...
)
echo.

echo [3/3] 启动 OpenManus...
echo.
echo 项目将启动，你可以通过以下方式使用：
echo   1. 命令行交互模式（当前）
echo   2. Web UI: http://localhost:8001/ui
echo.
echo 按 Ctrl+C 可以停止服务
echo ====================================
echo.

python main.py

pause
