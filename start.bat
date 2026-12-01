@echo off
setlocal DisableDelayedExpansion
chcp 65001 >nul
set "PYTHONUTF8=1"
cd /d "%~dp0"
title NhiLun - Web / FastAPI / Supabase / Tailscale
echo One-console dashboard. Tailscale browser sign-in opens when needed.
echo Use --local-only to keep API private. Ctrl+C stops all services.
if not exist "backend\.venv\Scripts\python.exe" (
  echo Missing backend virtual environment. Install backend dependencies first.
  pause
  exit /b 1
)
"backend\.venv\Scripts\python.exe" "scripts\start_local.py" %*
set "RESULT=%ERRORLEVEL%"
if not "%RESULT%"=="0" pause
exit /b %RESULT%
