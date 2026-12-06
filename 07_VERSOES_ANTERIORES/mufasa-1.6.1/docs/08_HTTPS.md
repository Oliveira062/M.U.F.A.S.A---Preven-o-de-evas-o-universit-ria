# 08 — HTTPS com proxy (Caddy)

Versão 1.3.0. Coloca o MUFASA atrás de um proxy HTTPS com certificado e cabeçalhos de segurança. O proxy é opcional: sem ele, tudo continua em `http://127.0.0.1:8501`, só no próprio computador.

## Como ligar

1. No `.env`, defina o domínio e o e-mail do Let's Encrypt (para uso público) e coloque o domínio na lista de hosts da API:

   ```
   MUFASA_DOMINIO=mufasa.exemplo.edu.br
   MUFASA_TLS=ti@exemplo.edu.br
   HOSTS_PERMITIDOS=["localhost","127.0.0.1","mufasa.exemplo.edu.br","api","chat"]
   FORCAR_HTTPS=true
   ```

   Sem domínio, deixe as duas primeiras linhas de fora: o Caddy usa `localhost` com um certificado interno (o navegador avisa que não conhece a autoridade; para demonstração basta aceitar).

2. Suba com o perfil `https`:

   ```bash
   docker compose --profile https up -d
   ```

3. Abra `https://mufasa.exemplo.edu.br` (ou `https://localhost`). O endereço `http://` redireciona para `https://`.

## O que o proxy faz

| Caminho | Vai para |
|---|---|
| `/api/v1/chat...` | serviço `chat` (porta 8001) |
| `/api/...` | serviço `api` (porta 8000) |
| todo o resto | painel Streamlit (porta 8501, inclusive o WebSocket) |

- Certificado automático e renovado pelo próprio Caddy (`deploy/Caddyfile`), guardado no volume `caddy_dados`.
- Cabeçalhos: `Strict-Transport-Security` (1 ano), `X-Content-Type-Options`, `Referrer-Policy: no-referrer`, `X-Frame-Options: SAMEORIGIN`, `Permissions-Policy` e sem o cabeçalho `Server`.
- Compressão zstd/gzip.
- API e chat rodam com `--proxy-headers --forwarded-allow-ips "*"`, então a trilha de auditoria e o limite de tentativas de login usam o IP real de quem acessa (vindo do `X-Forwarded-For`), e não o IP do proxy. As portas 8000 e 8001 continuam presas a `127.0.0.1`, de modo que só o proxy e o próprio servidor chegam nelas.

## Cookie de sessão

Com HTTPS, o cookie `mufasa_sessao` (login mantido no F5) é gravado com `Secure`, além de `SameSite=Strict`. Ver `docs/POLITICA_DE_COOKIES.md`, inclusive por que ele não é HttpOnly.

## Limite deste ambiente

O `deploy/Caddyfile` e o serviço `https` do `docker-compose.yml` foram escritos e revisados, mas não puderam ser executados no ambiente de construção (sem Docker e sem acesso para baixar o Caddy). Teste num computador com Docker antes da apresentação: `docker compose --profile https up -d` e depois `docker compose logs https`.
