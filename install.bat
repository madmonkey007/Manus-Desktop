@echo off
echo ======================================
echo 安装 Python 依赖
echo ======================================
echo.

REM 使用完整路径调用 Python 和 pip
"C:\Users\EDY\AppData\Local\Programs\Python\Python311\python.exe" -m pip install -r requirements.txt

echo.
echo ======================================
echo 安装完成！
echo ======================================
echo.
echo 验证安装：
"C:\Users\EDY\AppData\Local\Programs\Python\Python311\python.exe" --version
"C:\Users\EDY\AppData\Local\Programs\Python\Python311\python.exe" -c "import watchdog; print('✅ watchdog 安装成功')"
echo.
pause
