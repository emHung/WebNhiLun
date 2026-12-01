@echo off
setlocal
cd /d "%~dp0"
if not exist "backend\.venv\Scripts\python.exe" (
  echo ERROR: Missing backend virtual environment. See docs\05-local-setup.md.
  exit /b 1
)
"backend\.venv\Scripts\python.exe" "scripts\teacher_tunnel.py" %*
exit /b %errorlevel%
