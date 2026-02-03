@echo off
echo ====================================
echo 安装 OpenManus 依赖
echo ====================================
echo.

cd /d D:\manus\openmanus

echo 检查 Python 环境...
python --version
if errorlevel 1 (
    echo 错误: 未找到 Python。
    echo 请从 https://www.python.org/downloads/ 下载并安装 Python 3.12+
    pause
    exit /b 1
)
echo.

echo 升级 pip...
python -m pip install --upgrade pip
echo.

echo 安装项目依赖（这可能需要几分钟）...
python -m pip install -r requirements.txt
echo.

echo ====================================
echo 依赖安装完成！
echo.
echo 可选：安装浏览器自动化工具（推荐）
echo 如需安装，请运行：
echo   python -m playwright install chromium
echo ====================================
pause
