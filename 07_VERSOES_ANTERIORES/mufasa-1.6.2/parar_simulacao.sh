#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
docker compose -f docker-compose.yml -f docker-compose.simulacao.yml stop simulador
docker compose -f docker-compose.yml -f docker-compose.simulacao.yml rm -f simulador preparar_simulacao >/dev/null 2>&1 || true
docker compose up -d --remove-orphans
echo "[ok] O MUFASA voltou ao banco principal. A simulacao ficou pausada e guardada."
