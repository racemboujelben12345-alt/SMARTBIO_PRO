@echo off
setlocal
cd /d "%~dp0"

echo ==================================================
echo   SMARTBIO PRO - Local Launcher
echo ==================================================

where node >nul 2>nul
if errorlevel 1 (
  echo Node.js 20.19+ is required to run SMARTBIO PRO locally.
  pause
  exit /b 1
)

if not exist "node_modules" (
  echo Installing dependencies for first run...
  call npm install
  if errorlevel 1 (
    pause
    exit /b 1
  )
)

if not exist "web-build\index.html" (
  echo Building SMARTBIO PRO web bundle...
  set EXPO_NO_TELEMETRY=1
  call npm run build:web
  if errorlevel 1 (
    pause
    exit /b 1
  )
)

if not exist "apps\api\dist\server.js" (
  echo Building SMARTBIO API...
  call npm run build:api
)

if exist "apps\api\dist\server.js" (
  echo Starting SMARTBIO API on http://localhost:4000 ...
  start "SMARTBIO API" /min cmd /c "npm run start --workspace @smartbio/api"
)

echo Opening SMARTBIO PRO in your browser at http://localhost:8081 ...
start "" "http://localhost:8081"
node scripts\serve-web.mjs
