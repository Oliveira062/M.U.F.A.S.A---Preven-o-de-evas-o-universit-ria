# Política de Cookies e Consentimento do MUFASA

Versão 1.1 · 05/12/2026 (1.0 de 27/10/2026) · Referência: Guia Orientativo sobre Cookies e Proteção de Dados Pessoais da ANPD (2022) e LGPD, arts. 7º, 8º e 9º.

---

## 1. O que o MUFASA guarda no seu navegador

| Nome | Tipo | Para que serve | Duração | Precisa de consentimento? |
|---|---|---|---|---|
| `mufasa_sessao` | Cookie primário, SameSite=Strict, Secure em HTTPS | Manter você conectado quando a página é recarregada (F5) | Igual à validade do token (até 30 minutos sem uso); apagado ao clicar em Sair | Não: estritamente necessário |
| `mufasa_tema` | Cookie primário, SameSite=Strict | Lembrar se você escolheu o modo claro ou o escuro | 12 meses | Não: preferência pedida por você |
| `mufasa_tour_v1_<perfil>` | `localStorage` | Lembrar que o tour de primeiro acesso já foi visto | Até limpar o navegador | Não: estritamente necessário |
| `mufasa_aviso_armazenamento` | `localStorage` | Lembrar que você já viu este aviso | 12 meses | Não: estritamente necessário |

**O MUFASA não usa** cookies de publicidade, de rastreamento, de redes sociais nem de análise de terceiros. A API não grava cookie nenhum: o login trafega no cabeçalho `Authorization` de cada requisição. Quem grava `mufasa_sessao` é o painel, só para não pedir o login de novo a cada F5.

**Por que o cookie de sessão não é HttpOnly.** O Streamlit não deixa o painel definir cabeçalhos de resposta, e o cookie HttpOnly só pode ser gravado por um cabeçalho `Set-Cookie`. Para compensar: o cookie é SameSite=Strict (não vai em requisição vinda de outro site), Secure quando o acesso é por HTTPS, vale só enquanto o token vale, troca a cada renovação, o servidor revoga o token ao sair e a API confere o usuário no banco em toda requisição. O painel não carrega script de terceiros. Para guardar a sessão num cookie HttpOnly seria preciso um proxy que grave o cookie, o que fica como melhoria futura.

## 2. Por que não há botão "aceitar todos"

O consentimento só é exigido para armazenamento que não é necessário ao funcionamento. Como o MUFASA usa apenas o estritamente necessário, o aviso é informativo, com um botão "Entendi" e o link para esta política. Pedir "aceite" de algo que não pode ser recusado daria a impressão falsa de escolha.

## 3. Se um dia o painel incluir algo opcional

Qualquer ferramenta de análise ou recurso de terceiros só pode entrar se:

1. for listada nesta política, com nome, finalidade, duração e fornecedor;
2. ficar **desligada por padrão**, carregando só depois do consentimento;
3. o aviso mostrar "Aceitar" e "Recusar" com o mesmo destaque, sem caixa pré-marcada;
4. a escolha puder ser mudada a qualquer momento em "Preferências de privacidade", tão fácil quanto foi dar;
5. o consentimento for registrado com data e versão desta política.

O componente `docs/aviso-armazenamento.html` já segue essas regras: basta acrescentar a categoria na lista `CATEGORIAS_OPCIONAIS`.

## 4. Orientações para o painel (F1)

- O token fica em memória (estado do Streamlit) e, para sobreviver ao F5, no cookie `mufasa_sessao` descrito acima. A API não lê cookie: ela só aceita o token no cabeçalho `Authorization`, então o cookie não serve para um ataque CSRF contra a API.
- Não carregar fontes, ícones ou scripts de CDN de terceiros em produção: cada CDN recebe o IP de quem acessa. Servir tudo do próprio domínio.
- Não incluir pixel de rede social nem ferramenta de mapa de calor.

## 5. Consentimento para dados de saúde

Esse é outro consentimento, não tem relação com cookies. É o consentimento específico e destacado para usar dados de saúde no cálculo (LGPD, art. 11, I). O texto e o fluxo estão em [CONSENTIMENTO_DADOS_SAUDE.md](CONSENTIMENTO_DADOS_SAUDE.md), e a API grava cada concessão e revogação em `POST /api/v1/privacidade/consentimentos`.
