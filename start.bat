@echo off
title LangChain RAG Start
cd /d "%~dp0"

if not exist "frontend\node_modules" (
    echo [INFO] Installing frontend dependencies...
    cd frontend
    call npm install
    cd ..
)

echo [1/2] Starting backend on port 8000...
start "backend-8000" cmd /k "cd /d %~dp0backend && .venv\Scripts\python.exe run.py"

echo [2/2] Starting frontend on port 5173...
start "frontend-5173" cmd /k "cd /d %~dp0frontend && npm run dev"

echo.
echo ==========================================
echo   Open browser at: http://localhost:5173
echo   Admin account:   admin / 123456
echo   Close this window will NOT stop services.
echo   Use stop.bat to stop all services.
echo ==========================================
timeout /t 5 >nul