@echo off
cd /d "%~dp0"
where docker >nul 2>nul
if %ERRORLEVEL% NEQ 0 (
  echo Error: Docker no instalado. Descarga: https://docs.docker.com/get-docker/
  pause
  exit /b 1
)
where docker-compose >nul 2>nul
if %ERRORLEVEL% NEQ 0 (
  docker compose version >nul 2>nul
  if %ERRORLEVEL% NEQ 0 (
    echo Error: docker-compose no instalado. Descarga: https://docs.docker.com/compose/install/
    pause
    exit /b 1
  )
)
docker compose up -d --build
echo Proyecto corriendo en Docker
docker compose ps
pause
