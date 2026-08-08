@echo off
title LangChain RAG Stop
echo Stopping services...

taskkill /FI "WINDOWTITLE eq backend-8000*" /T /F >nul 2>&1
taskkill /FI "WINDOWTITLE eq frontend-5173*" /T /F >nul 2>&1

echo Releasing ports 8000/5173...
for /f "tokens=5" %%a in ('netstat -ano ^| findstr ":8000" ^| findstr "LISTENING"') do taskkill /PID %%a /F >nul 2>&1
for /f "tokens=5" %%a in ('netstat -ano ^| findstr ":5173" ^| findstr "LISTENING"') do taskkill /PID %%a /F >nul 2>&1

echo.
echo All services stopped.
pause