@echo off
setlocal
cd /d "%~dp0"
docker info >nul 2>&1
if errorlevel 1 (
  echo Start Docker Desktop with Linux containers, then open this file again.
  pause
  exit /b 1
)
docker compose --profile app up --build --wait
if errorlevel 1 (
  echo Check Docker Compose and ports 8000 and 55432.
  pause
  exit /b 1
)
start "" "http://localhost:8000/about"
