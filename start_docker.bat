@echo off
echo Starting OpenManus with Docker...

:: Check if docker is running
docker info >nul 2>&1
if %errorlevel% neq 0 (
    echo Error: Docker is not running. Please start Docker Desktop first.
    pause
    exit /b
)

:: Build and start
docker-compose up --build -d

echo.
echo OpenManus is running!
echo Access the UI at: http://localhost:8001
echo.
echo Logs:
docker-compose logs -f
