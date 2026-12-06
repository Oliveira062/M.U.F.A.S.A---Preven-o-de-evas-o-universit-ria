@echo off
chcp 65001 >nul
title MUFASA - fechar acesso pela internet
cd /d "%~dp0"

echo.
echo === MUFASA: fechando o acesso pela internet ===
docker compose --profile ngrok stop ngrok >nul 2>&1
taskkill /im ngrok.exe /f >nul 2>&1
echo [ok] Acesso pela internet fechado. O MUFASA continua ligado em http://127.0.0.1:8501
timeout /t 10
exit /b 0
