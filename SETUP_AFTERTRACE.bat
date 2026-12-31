@echo off
setlocal
cd /d "%~dp0"
where python >nul 2>&1 || goto fail
where npm >nul 2>&1 || goto fail
if not exist .venv\Scripts\python.exe python -m venv .venv
if errorlevel 1 goto fail
.venv\Scripts\python.exe -m pip install -r requirements.txt || goto fail
if not exist .env .venv\Scripts\python.exe -c "from pathlib import Path; import secrets; Path('.env').write_text(Path('.env.example').read_text().replace('JWT_SECRET=','JWT_SECRET='+secrets.token_hex(32)))"
.venv\Scripts\python.exe -m scripts.migrate_local || goto fail
cd frontend
call npm install || goto fail
call npm run build || goto fail
echo Setup complete. Run START_AFTERTRACE.bat.
pause
exit /b 0
:fail
echo Setup failed. Review the error above. Python and Node.js are required.
pause
exit /b 1
