@echo off
cd /d D:\manus\openmanus
echo Starting OpenManus Backend...
.venv\Scripts\python -m uvicorn app.proxy:app --host 0.0.0.0 --port 8000 --reload
pause
