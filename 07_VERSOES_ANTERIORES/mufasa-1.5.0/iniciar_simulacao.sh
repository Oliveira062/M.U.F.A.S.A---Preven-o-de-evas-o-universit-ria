#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
command -v docker >/dev/null || { echo "[ERRO] Docker nao encontrado. Veja docs/06_USO_LOCAL_DOCKER.md"; exit 1; }
docker info >/dev/null 2>&1 || { echo "[ERRO] Abra o Docker e rode de novo."; exit 1; }
docker build -q -t mufasa:1.5.0 . >/dev/null
[ -f .env ] || docker run --rm -u root -v "$PWD:/app" mufasa:1.5.0 python -m scripts.configurar --docker
[ -f groq.env ] && docker run --rm -u root -v "$PWD:/app" mufasa:1.5.0 python -m scripts.configurar --chaves
docker compose -f docker-compose.yml -f docker-compose.simulacao.yml up -d
for _ in $(seq 120); do
  if curl -sf -o /dev/null http://127.0.0.1:8501/_stcore/health; then
    echo "[ok] Simulacao no ar: http://127.0.0.1:8501/simulacao (contas em credenciais/simulacao.csv)"
    exit 0
  fi
  sleep 5
done
echo "[ERRO] O painel nao respondeu. Veja: docker compose ps -a"
exit 1
