@echo off
chcp 65001 >nul
setlocal
title MUFASA - acesso pela internet (ngrok)
cd /d "%~dp0"

echo.
echo === MUFASA: abrindo o acesso pela internet ===
echo.

if not exist "ngrok.env" (
  echo [ERRO] Falta o arquivo ngrok.env com o token e o dominio. Veja docs\11_ACESSO_PELA_INTERNET.md
  goto :fim_erro
)
for /f "usebackq eol=# tokens=1,* delims==" %%a in ("ngrok.env") do set "%%a=%%b"
if "%NGROK_AUTHTOKEN%"=="" (
  echo [ERRO] NGROK_AUTHTOKEN esta vazio no ngrok.env.
  goto :fim_erro
)
if "%NGROK_DOMINIO%"=="" (
  echo [ERRO] NGROK_DOMINIO esta vazio no ngrok.env.
  goto :fim_erro
)

curl -s -f -o nul http://127.0.0.1:8501/_stcore/health >nul 2>&1
if not errorlevel 1 goto :painel_ok
echo O MUFASA ainda nao esta ligado. Ligando agora...
call INICIAR_MUFASA.bat
curl -s -f -o nul http://127.0.0.1:8501/_stcore/health >nul 2>&1
if errorlevel 1 (
  echo [ERRO] O painel nao respondeu. Ligue o MUFASA com INICIAR_MUFASA.bat e rode este arquivo de novo.
  goto :fim_erro
)
:painel_ok
echo [ok] Painel no ar em http://127.0.0.1:8501

echo Abrindo o tunel do ngrok...
docker compose --env-file .env --env-file ngrok.env --profile ngrok up -d ngrok
if errorlevel 1 goto :sem_docker

set /a tentativas=0
:espera_tunel
timeout /t 3 /nobreak >nul
curl -s -f -o nul -H "ngrok-skip-browser-warning: 1" https://%NGROK_DOMINIO%/_stcore/health >nul 2>&1
if not errorlevel 1 goto :tunel_ok
set /a tentativas+=1
if %tentativas% geq 20 (
  echo [ERRO] O tunel nao respondeu em 1 minuto. Veja: docker compose logs ngrok
  goto :fim_erro
)
goto :espera_tunel

:sem_docker
where ngrok >nul 2>&1
if errorlevel 1 (
  echo [ERRO] Nao deu para abrir o tunel pelo Docker e o ngrok nao esta instalado.
  echo        Instale pela Microsoft Store ou com: winget install ngrok.ngrok
  goto :fim_erro
)
ngrok config add-authtoken %NGROK_AUTHTOKEN% >nul
echo.
echo [ok] Endereco publico: https://%NGROK_DOMINIO%
echo      Deixe esta janela aberta. Fechar a janela desliga o acesso pela internet.
echo.
start "" https://%NGROK_DOMINIO%
ngrok http 8501 --url https://%NGROK_DOMINIO%
exit /b 0

:tunel_ok
echo.
echo [ok] MUFASA na internet:
echo      https://%NGROK_DOMINIO%
echo.
echo Na primeira visita o ngrok mostra um aviso. Clique em "Visit Site" para seguir.
echo Atencao: fora do modo producao, o acesso admin / admin funciona para quem tiver o endereco.
echo Para fechar o acesso pela internet, de duplo clique em PARAR_NGROK.bat.
start "" https://%NGROK_DOMINIO%
timeout /t 15
exit /b 0

:fim_erro
echo.
pause
exit /b 1
