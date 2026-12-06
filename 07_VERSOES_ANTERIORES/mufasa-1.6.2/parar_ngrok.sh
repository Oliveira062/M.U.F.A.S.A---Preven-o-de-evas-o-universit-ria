#!/usr/bin/env bash
set -uo pipefail
cd "$(dirname "$0")"
docker compose --profile ngrok stop ngrok >/dev/null 2>&1
pkill -x ngrok >/dev/null 2>&1
echo "[ok] Acesso pela internet fechado. O MUFASA continua ligado em http://127.0.0.1:8501"
