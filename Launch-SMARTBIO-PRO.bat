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

node -e "const [major,minor]=process.versions.node.split('.').map(Number); if(major<20||(major===20&&minor<19)){console.error('Node.js 20.19+ is required. Current:',process.version);process.exit(1)}"
if errorlevel 1 (
  pause
  exit /b 1
)

where pnpm >nul 2>nul
if errorlevel 1 (
  echo Installing the repository-pinned pnpm version...
  call npm install --global pnpm@12.27.0
  if errorlevel 1 (
    pause
    exit /b 1
  )
)

for /f "delims=" %%v in ('pnpm --version') do set "PNPM_VERSION=%%v"
if not "%PNPM_VERSION%"=="12.27.0" (
  echo This repository requires pnpm 12.27.0. Found: %PNPM_VERSION%
  echo Install it with: npm install --global pnpm@12.27.0
  pause
  exit /b 1
)

if not exist "pnpm-lock.yaml" (
  echo pnpm-lock.yaml is missing. Restore the repository lockfile before launching.
  pause
  exit /b 1
)

echo Installing the frozen workspace dependency tree...
call pnpm install --frozen-lockfile
if errorlevel 1 (
  pause
  exit /b 1
)

if not exist "web-build\index.html" (
  echo Building SMARTBIO PRO web bundle...
  set EXPO_NO_TELEMETRY=1
  call pnpm run build:web
  if errorlevel 1 (
    pause
    exit /b 1
  )
)

if not exist "apps\api\dist\server.js" (
  echo Building SMARTBIO API...
  call pnpm run build:api
  if errorlevel 1 (
    pause
    exit /b 1
  )
)

if exist "apps\api\dist\server.js" (
  echo Starting SMARTBIO API on http://localhost:4000 ...
  start "SMARTBIO API" /min cmd /c "pnpm --filter @smartbio/api run start"
)

echo Opening SMARTBIO PRO in your browser at http://localhost:8081 ...
start "" "http://localhost:8081"
node scripts\serve-web.mjs
