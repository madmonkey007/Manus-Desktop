@echo off
echo ====================================
echo OpenManus 快速启动
echo ====================================
echo.

cd /d D:\manus\openmanus

echo 启动 OpenManus...
echo.
echo 使用说明：
echo   - 直接在终端输入你的指令
echo   - 按 Ctrl+C 停止服务
echo.
echo 访问 Web UI: http://localhost:8001/ui
echo ====================================
echo.

python main.py

pause
