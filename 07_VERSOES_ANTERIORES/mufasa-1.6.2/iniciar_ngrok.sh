#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
if [ ! -f ngrok.env ]; then
  echo "[ERRO] Falta o arquivo ngrok.env com o token e o dominio. Veja docs/11_ACESSO_PELA_INTERNET.md"; exit 1
fi
set -a; . ./ngrok.env; set +a
: "${NGROK_AUTHTOKEN:?NGROK_AUTHTOKEN vazio no ngrok.env}"
: "${NGROK_DOMINIO:?NGROK_DOMINIO vazio no ngrok.env}"
if ! curl -sf -o /dev/null http://127.0.0.1:8501/_stcore/health; then
  echo "O MUFASA ainda nao esta ligado. Ligando agora..."
  ./iniciar_mufasa.sh
fi
if docker compose --env-file .env --env-file ngrok.env --profile ngrok up -d ngrok; then
  for _ in $(seq 20); do
    if curl -sf -o /dev/null -H "ngrok-skip-browser-warning: 1" "https://${NGROK_DOMINIO}/_stcore/health"; then
      echo "[ok] MUFASA na internet: https://${NGROK_DOMINIO}"
      echo "Atencao: fora do modo producao, o acesso admin / admin funciona para quem tiver o endereco."
      echo "Para fechar: ./parar_ngrok.sh"
      exit 0
    fi
    sleep 3
  done
  echo "[ERRO] O tunel nao respondeu em 1 minuto. Veja: docker compose logs ngrok"; exit 1
fi
command -v ngrok >/dev/null || { echo "[ERRO] Instale o ngrok: https://ngrok.com/download"; exit 1; }
ngrok config add-authtoken "${NGROK_AUTHTOKEN}" >/dev/null
echo "[ok] Endereco publico: https://${NGROK_DOMINIO} (Ctrl+C fecha o acesso)"
exec ngrok http 8501 --url "https://${NGROK_DOMINIO}"
