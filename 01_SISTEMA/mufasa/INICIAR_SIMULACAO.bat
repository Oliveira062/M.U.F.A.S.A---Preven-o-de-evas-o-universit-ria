@echo off
chcp 65001 >nul
setlocal
title MUFASA - simulacao
cd /d "%~dp0"

echo.
echo === MUFASA: ligando o modo simulacao ===
echo Um semestre letivo acelerado roda em um banco separado (mufasa_simulacao).
echo O banco principal nao e alterado. Para voltar ao normal: PARAR_SIMULACAO.bat
echo.

where docker >nul 2>&1
if errorlevel 1 (
  echo [ERRO] O Docker nao foi encontrado. Instale o Docker Desktop: veja docs\06_USO_LOCAL_DOCKER.md
  goto :fim_erro
)
docker info >nul 2>&1
if not errorlevel 1 goto :docker_ok
echo Abrindo o Docker Desktop...
if exist "%ProgramFiles%\Docker\Docker\Docker Desktop.exe" start "" "%ProgramFiles%\Docker\Docker\Docker Desktop.exe"
set /a tentativas=0
:espera_docker
timeout /t 5 /nobreak >nul
docker info >nul 2>&1
if not errorlevel 1 goto :docker_ok
set /a tentativas+=1
if %tentativas% geq 36 (
  echo [ERRO] O Docker Desktop nao respondeu em 3 minutos. Abra o Docker Desktop e rode este arquivo de novo.
  goto :fim_erro
)
goto :espera_docker
:docker_ok
echo [ok] Docker no ar.

docker build -q -t mufasa:1.5.0 . >nul
if errorlevel 1 (
  docker build -t mufasa:1.5.0 .
  goto :fim_erro
)
if not exist ".env" docker run --rm -u root -v "%cd%:/app" mufasa:1.5.0 python -m scripts.configurar --docker
if errorlevel 1 goto :fim_erro
if exist "groq.env" docker run --rm -u root -v "%cd%:/app" mufasa:1.5.0 python -m scripts.configurar --chaves

echo Preparando a simulacao (na primeira vez copia o banco e cria os alunos simulados)...
docker compose -f docker-compose.yml -f docker-compose.simulacao.yml up -d
if errorlevel 1 (
  echo [ERRO] Nao foi possivel subir a simulacao. Veja: docker compose -f docker-compose.yml -f docker-compose.simulacao.yml logs preparar_simulacao simulador
  goto :fim_erro
)

echo Esperando o painel ficar pronto...
set /a tentativas=0
:espera_painel
curl -s -f -o nul http://127.0.0.1:8501/_stcore/health >nul 2>&1
if not errorlevel 1 goto :painel_ok
set /a tentativas+=1
if %tentativas% geq 120 (
  echo [ERRO] O painel nao respondeu. Veja: docker compose ps -a
  goto :fim_erro
)
timeout /t 5 /nobreak >nul
goto :espera_painel
:painel_ok

echo.
echo [ok] Simulacao no ar: http://127.0.0.1:8501
echo      Entre como administracao, coordenacao ou direcao e abra o menu Simulacao.
echo      Velocidade padrao: 1 dia letivo por minuto (o semestre inteiro leva cerca de 2 horas).
echo      Contas da equipe simulada: credenciais\simulacao.csv
echo      Relatorio final: credenciais\relatorios\
echo      Acompanhar: docker compose -f docker-compose.yml -f docker-compose.simulacao.yml logs -f simulador
start "" http://127.0.0.1:8501/simulacao
timeout /t 15
exit /b 0

:fim_erro
echo.
pause
exit /b 1
