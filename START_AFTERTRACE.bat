@echo off
setlocal
cd /d "%~dp0"
if not exist .env goto fail
if not exist .venv\Scripts\python.exe goto fail
if not exist frontend\node_modules goto fail
start "AFTERTRACE Backend" /D "%CD%" cmd /k .venv\Scripts\python.exe -m uvicorn app.main:app --host 127.0.0.1 --port 8012
start "AFTERTRACE Frontend" /D "%CD%\frontend" cmd /k npm run dev -- --host 127.0.0.1 --port 5173 --strictPort
echo Open http://127.0.0.1:5173 after both servers start.
exit /b 0
:fail
echo Run SETUP_AFTERTRACE.bat first.
pause
exit /b 1
