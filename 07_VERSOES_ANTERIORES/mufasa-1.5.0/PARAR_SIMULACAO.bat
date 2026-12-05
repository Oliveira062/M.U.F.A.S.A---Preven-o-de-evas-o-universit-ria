@echo off
chcp 65001 >nul
setlocal
title MUFASA - parar simulacao
cd /d "%~dp0"

echo.
echo === MUFASA: saindo do modo simulacao ===
docker info >nul 2>&1
if errorlevel 1 (
  echo O Docker Desktop nao esta aberto, entao nada esta rodando.
  timeout /t 10
  exit /b 0
)
docker compose -f docker-compose.yml -f docker-compose.simulacao.yml stop simulador
docker compose -f docker-compose.yml -f docker-compose.simulacao.yml rm -f simulador preparar_simulacao >nul 2>&1
docker compose up -d --remove-orphans
echo.
echo [ok] O MUFASA voltou ao banco principal. A simulacao ficou pausada e guardada:
echo      INICIAR_SIMULACAO.bat continua de onde parou.
echo      Para recomecar do zero: docker compose -f docker-compose.yml -f docker-compose.simulacao.yml run --rm preparar_simulacao python -m scripts.simulador preparar --refazer
timeout /t 15
exit /b 0
