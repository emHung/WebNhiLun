@echo off
setlocal DisableDelayedExpansion
chcp 65001 >nul
set "PYTHONUTF8=1"
cd /d "%~dp0"
title NhiLun - Web / FastAPI / Supabase / Tailscale
echo One-console dashboard. Tailscale browser sign-in opens when needed.
echo Use --local-only to keep API private. Ctrl+C stops all services.
if not exist "backend\.venv\Scripts\python.exe" (
  where python >nul 2>&1
  if errorlevel 1 (
    echo Chua cai Python 3.11+. Vui long cai Python roi chay lai.
    pause
    exit /b 1
  )
  echo Dang tao moi truong ao backend\.venv va cai dat thu vien Python...
  python -m venv "backend\.venv"
  if errorlevel 1 (
    echo Khong tao duoc backend\.venv.
    pause
    exit /b 1
  )
  "backend\.venv\Scripts\python.exe" -m pip install --upgrade pip
  "backend\.venv\Scripts\python.exe" -m pip install -r "backend\requirements.txt"
  if errorlevel 1 (
    echo Cai dat thu vien backend that bai.
    pause
    exit /b 1
  )
)
if not exist "frontend\node_modules\next" (
  where npm >nul 2>&1
  if errorlevel 1 (
    echo Chua cai Node.js / npm. Vui long cai Node.js roi chay lai.
    pause
    exit /b 1
  )
  echo Dang cai dat thu vien frontend...
  pushd "frontend"
  if exist "package-lock.json" (
    call npm ci
  ) else (
    call npm install
  )
  set "NPM_ERR=%ERRORLEVEL%"
  popd
  if not "%NPM_ERR%"=="0" (
    echo Cai dat thu vien frontend that bai.
    pause
    exit /b 1
  )
)
"backend\.venv\Scripts\python.exe" "scripts\start_local.py" %*
set "RESULT=%ERRORLEVEL%"
if not "%RESULT%"=="0" pause
exit /b %RESULT%
