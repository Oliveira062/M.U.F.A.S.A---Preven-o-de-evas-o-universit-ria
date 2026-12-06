# Acesso pela internet com o ngrok (versão 1.6.2)

## 1 Para que serve

O MUFASA roda no computador de quem o liga e, por padrão, só abre em `http://127.0.0.1:8501`. Para mostrar o sistema a quem está em outro lugar (professores, banca, colegas no celular) sem contratar servidor, a versão 1.6.2 usa o ngrok: um túnel seguro que publica o painel num endereço HTTPS fixo (1).

Endereço do grupo: **https://squid-grandson-unclog.ngrok-free.dev**

## 2 Como funciona

- O ngrok abre uma conexão de saída do computador até a rede do ngrok, que entrega o certificado HTTPS e repassa cada visita para o painel na porta 8501. Nenhuma porta do roteador precisa ser aberta.
- Só o painel vai para a internet. API, assistente, cálculo e banco continuam fechados no computador, e o painel conversa com eles por dentro.
- O túnel roda como mais um serviço do Docker (`ngrok`, perfil `ngrok` no `docker-compose.yml`), com a imagem oficial `ngrok/ngrok`. Se o Docker falhar, o script usa o ngrok instalado no Windows.
- O token e o domínio ficam no arquivo `ngrok.env`, ao lado do `.env`. Ele é ignorado pelo Git e pelo Docker e nunca vai para o GitHub nem para os zips públicos. O modelo vazio fica em `ngrok.env.example`.

## 3 Passo a passo

1. Ligue o MUFASA com `INICIAR_MUFASA.bat` (ou deixe o próximo passo ligar).
2. Dê duplo clique em `INICIAR_NGROK.bat`. Ele confere o `ngrok.env`, liga o MUFASA se for preciso, abre o túnel, espera o endereço responder e abre o navegador.
3. Na primeira visita de cada navegador, o plano gratuito do ngrok mostra uma página de aviso. Clique em "Visit Site".
4. Para fechar o acesso pela internet, dê duplo clique em `PARAR_NGROK.bat`. O MUFASA continua ligado no computador. `PARAR_MUFASA.bat` desliga tudo, inclusive o túnel.

No Linux ou no macOS: `./iniciar_ngrok.sh` e `./parar_ngrok.sh`.

Sem Docker, com o ngrok instalado pela Microsoft Store ou por `winget install ngrok.ngrok`:

```
ngrok config add-authtoken <token do ngrok.env>
ngrok http 8501 --url https://squid-grandson-unclog.ngrok-free.dev
```

## 4 Cuidados

- **Demonstração aberta.** Com `AMBIENTE=desenvolvimento`, a conta `demo.total` (senha `Savana@2026`) e as contas `*.demo` funcionam para qualquer pessoa que tiver o endereço. Os dados são fictícios, então isso serve para apresentar. Com dados reais, use `AMBIENTE=producao`, que desliga as contas de demonstração, e o proxy HTTPS próprio da instituição (`docs/08_HTTPS.md`).
- **Token.** Quem tiver o token consegue abrir túneis na conta do grupo. Não envie o `ngrok.env` por mensagem nem coloque no GitHub. Se vazar, gere outro no painel do ngrok e troque no arquivo.
- **Computador ligado.** O endereço só funciona enquanto o computador estiver ligado, com o MUFASA e o túnel no ar.
- **Plano gratuito.** Um domínio fixo, uma conexão por vez e limite mensal de tráfego. Para uma apresentação sobra.
- O cookie de sessão passa a ser `Secure` sozinho, porque o endereço é HTTPS.

## 5 Problemas comuns

| Sintoma | O que fazer |
|---|---|
| `ERR_NGROK_105` ou "authtoken" inválido nos logs | Copie de novo o token do painel do ngrok para o `ngrok.env` |
| `ERR_NGROK_334` (endereço já em uso) | O túnel já está aberto em outro computador ou janela. Feche lá ou rode `PARAR_NGROK.bat` |
| O endereço abre, mas fica carregando | Confira se `http://127.0.0.1:8501` abre no computador |
| Ver o que aconteceu | `docker compose logs ngrok` |

## Referências

1. ngrok. ngrok documentation: getting started [Internet]. San Francisco: ngrok; 2026 [citado 6 dez 2026]. Disponível em: https://ngrok.com/docs/getting-started/
2. ngrok. ngrok agent: Docker [Internet]. San Francisco: ngrok; 2026 [citado 6 dez 2026]. Disponível em: https://ngrok.com/docs/using-ngrok-with/docker/
