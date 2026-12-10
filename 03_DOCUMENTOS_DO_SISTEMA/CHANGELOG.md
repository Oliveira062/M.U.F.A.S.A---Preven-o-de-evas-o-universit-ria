# Registro de mudanças

Versão no formato MAIOR.MENOR.CORREÇÃO (ver `docs/05_EVOLUCAO_E_DIAGNOSTICO.md`, seção 5.5). A versão em uso aparece em `/saude` e em Administração → Serviços.

## 1.8.0 — 09/12/2026

**Semestre 2026/2 em operação de campo**
- O semestre de demonstração foi refeito do primeiro dia de aula, 17/08, até 09/12/2026, passo a passo e sempre pela API real, com o relógio do sistema acompanhando cada momento do dia.
- Núcleo de apoio com 10 pessoas, como a equipe de demonstração, atendendo de 8 a 13 alertas por dia, marcando retornos e realizando 426 atendimentos presenciais.
- Atendimentos com efeito no aluno: o encaminhamento financeiro encerra o imprevisto, a orientação acadêmica e a monitoria melhoram as notas seguintes, e quem é atendido logo no começo da queda tem mais chance de mudar de rumo.
- Segunda chamada e recuperação de nota na semana seguinte a cada prova.
- 160 alunos usando o portal: ativam o segundo fator, consultam situação, disciplinas e Jornada, abrem "Minha semana" e pedem atendimento.
- A rotina da Jornada do Leão roda todos os dias do semestre para todos os alunos ativos.
- Situação em 09/12/2026, entre os 982 alunos ativos: 40% Baixo, 58% Moderado, 1,4% Alto e nenhum em Crítico. 18 evasões no semestre. Nenhum alerta sem responsável e nenhum vencido sem primeira ação.
- Auditoria, histórico do assistente e Jornada passaram a usar o relógio do sistema; fora da simulação nada muda.
- Novo `python -m scripts.simulador rodar --ate AAAA-MM-DD`, que roda o semestre passo a passo até a data, sem relógio acelerado.
- `semestre_demonstracao gravar` não usa mais horários agendados (atendimentos marcados e próxima data livre) para decidir o fim da linha do tempo.
- Na simulação pelo Docker, a API aceita mais logins por minuto da mesma rede (`LIMITE_LOGIN_IP_MINUTO`), porque todos os alunos simulados saem do mesmo endereço.
- 314 testes automáticos.
- Imagens Docker e scripts de início passam a usar a tag `mufasa:1.8.0`.

## 1.7.0 — 06/12/2026

**Semestre de demonstração no banco principal**
- O banco principal deixa de mostrar só a carga do B1, em que quase todos os alunos apareciam em Crítico ou Alto. Ele passa a abrir com o semestre 2026/2 rodado pelo simulador até 06/12/2026: notas e frequências que mudam ao longo das semanas, scores recalculados, alertas abertos, atribuídos, atendidos e encerrados, evasões e conversas com o assistente.
- Situação em 06/12/2026, entre os 905 alunos ativos: 32% Baixo, 48% Moderado, 20% Alto e 3 em Crítico. 95 alunos evadiram ao longo do semestre. No histórico de 2026/1, 84% das disciplinas foram aprovadas.
- O semestre fica em `banco/semestre_demonstracao.zip` e é carregado em segundos pelo `INICIAR_MUFASA`, tanto na primeira montagem quanto num banco que já existia (uma única vez, marcado na tabela `semestre_demonstracao`).
- Não vão no arquivo: senhas, contas, dados socioeconômicos cifrados e registros de apoio. As contas da simulação viram as contas de demonstração (`coordenacao.demo`, `nae.demo`, `nae2.demo`, `nae3.demo`, `gestao.demo` e o professor correspondente), por login, então funciona com as chaves e senhas de cada instalação.
- Para montar só com os dados do B1: `python -m scripts.montar_banco --so-b1`. Para gravar um semestre novo depois de rodar o simulador: `python -m scripts.semestre_demonstracao gravar --ate AAAA-MM-DD`.
- Imagens Docker e scripts de início passam a usar a tag `mufasa:1.7.0`.

## 1.6.3 — 06/12/2026

**Conta de demonstração total**
- O acesso `admin` / `admin` deixou de existir. No lugar entra a conta `demo.total`, senha `Savana@2026`, que abre qualquer perfil com a conta de demonstração dele.
- A conta não pede troca de senha nem aceite do termo em nenhum perfil, inclusive no perfil Aluno, que antes travava na troca da senha provisória da aluna emprestada. Ela também não troca a senha das contas que abre.
- Novo seletor "Ver o sistema como" no menu lateral: troca de perfil sem sair do sistema (`POST /api/v1/auth/perfil`, só para essa conta).
- No perfil Aluno, a Arena da Savana abre em demonstração: leão no nível máximo, todos os mapas e regiões liberados, qualquer ciclo e cada caminho quantas vezes quiser. Nenhuma luta conta para a Jornada ou para a Arena de um aluno.
- Tudo isso continua recusado com `AMBIENTE=producao`. Migração `019_demonstracao_total.sql`.
- Imagens Docker e scripts de início passam a usar a tag `mufasa:1.6.3`.

## 1.6.2 — 06/12/2026

**Acesso pela internet com o ngrok**
- O painel pode ser aberto de qualquer lugar em `https://squid-grandson-unclog.ngrok-free.dev`, sem servidor e sem abrir porta no roteador.
- Novos `INICIAR_NGROK.bat` e `PARAR_NGROK.bat` (e `iniciar_ngrok.sh` / `parar_ngrok.sh`). O túnel roda como serviço `ngrok` do Docker, no perfil `ngrok`; sem Docker, o script usa o ngrok instalado no Windows.
- Token e domínio ficam em `ngrok.env`, fora do Git, do Docker e do GitHub. Modelo vazio em `ngrok.env.example`.
- `PARAR_MUFASA.bat` também fecha o túnel. Ver `docs/11_ACESSO_PELA_INTERNET.md`.
- Imagens Docker e scripts de início passam a usar a tag `mufasa:1.6.2`.

## 1.6.1 — 06/12/2026

**Arena da Savana: luta 3D contra Otoniel**
- A primeira região passa a ter cena 3D desenhada ao vivo: Otoniel e o leão do aluno são modelos 3D animados sobre arenas de ruínas, com luz de foco, sombra e o tratamento de cor souls.
- Golpes no estilo avançar, bater e voltar, magias com projétil, pausa de impacto, faíscas, recuo e câmera lenta no golpe final. Mais variações de ataque e de espera para os dois lados.
- Interface da luta refeita: barras finas no canto superior esquerdo, barra do Mestre embaixo, menu menor ao lado do leão, avisos de tempo menores no alto e textos de dano longe dos personagens. O menu de acessibilidade ficou menor e o rodapé das telas da Arena ficou compacto.
- Novo botão "Gráficos" (Automático, Alta, Média e Leve). No Automático a qualidade se ajusta sozinha para manter a luta fluida. Sem WebGL, a luta usa quadros pré-renderizados.
- Música própria na luta contra Otoniel, e a luta foi calibrada para durar a música inteira (até 30 rodadas). Na demonstração o Mestre tem 4 vezes mais vida.
- Retrato de Otoniel na história trocado por uma imagem do modelo 3D, e as histórias da região mostram a arena ao fundo.
- Corrigido o teste de pendências do chat, que falhava depois das 21h por comparar a data em UTC com a data de Brasília.
- Imagens Docker e scripts de início passam a usar a tag `mufasa:1.6.1`. Ver `docs/10_ARENA_DA_SAVANA.md`, seção 4.

## 1.6.0 — 05/12/2026

**Arena da Savana (Jornada do Leão, fase 3)**
- Novo RPG de turnos, offline, no menu do aluno. O XP da Jornada vira pontos de atributo (1 a cada 50 XP); quatro classes, 24 itens em cinco espaços (arma, armadura, colar, brincos e anel) e três habilidades escolhidas por luta.
- Luta em cena 2D vista de cima, no traço de gravura: o aluno escolhe a ação no menu ao lado do leão e a criatura age sozinha, com a intenção avisada no alto. Anel de tempo no ataque e na defesa (perfeito, bom ou errou), selos que interrompem golpes fortes e barra de ímpeto para a Máxima da classe. Opção "tempo automático" para quem usa leitor de tela ou prefere jogar com calma.
- Trilha de cinco regiões com quatro criaturas cada e um Mestre no fim: Otoniel (Programação), Rogério (Matemática), Luan (IA), Josinaldo (Dados e infraestrutura) e Eder (Projeto e profissão, final em três fases). Cada Mestre tem mecânica própria e arena especial. Para enfrentar um Mestre é preciso vencer a trilha, esperar 10 dias desde o anterior e ter entregas no prazo nas matérias da área.
- Lore da Savana de Aurum com o guia Jeff, histórias com "Pular história", Crônicas para reler e Bestiário.
- Ciclos depois de Eder: o aluno mantém tudo e as criaturas ficam 25% mais fortes por ciclo.
- Círculo de Duelo contra ecos, cópias da montagem de quem aceitou ser desafiado (só maiores de 18 anos, sem nome real), todos com os mesmos atributos.
- Vencer um Mestre dá conquista da Jornada, título e moldura. Nada da Arena mexe em nota, frequência ou nível de risco.
- Tela "Arena (demonstração)" na Administração técnica: leão no nível máximo com o melhor kit, qualquer região, Mestre ou ciclo, lutas ilimitadas. Desligada em produção.
- Migração 018 (`arena_perfil`, `arena_vitorias`, `arena_lutas`). Teste de equilíbrio com 6.000 duelos e dificuldade calibrada por região. Ver `docs/10_ARENA_DA_SAVANA.md`.

## 1.5.0 — 05/12/2026

**Jornada do Leão, fase 2: turmas e ranking**
- Nova aba "Turmas e ranking" na Jornada do aluno. Turma contra turma pelo percentual de prazos do mês cumpridos no prazo, com o top 10 do curso e a posição das turmas do aluno. Só turmas com 5 alunos ou mais aparecem, e só contam prazos já vencidos ou entregues. No começo do mês aparece o resultado fechado do mês anterior.
- Meta coletiva "Alcateia": turma com 85% ou mais de entregas no prazo no mês dá a conquista "Alcateia" e o título "da Alcateia" a todos os alunos dela.
- Ranking da temporada opcional, com apelido (3 a 20 caracteres, sem nome, matrícula ou palavrão, sem repetir o de outro aluno). Mostra o top 10 e as 2 posições perto do aluno e só aparece com 5 participantes ou mais. Menores de 18 anos ficam fora e sair do ranking apaga o apelido.
- Nova tela "Jornada nas turmas" para docente (as suas turmas), coordenação (o curso) e direção (todas): percentual no prazo do mês e do anterior, variação e quantos alunos estão na Jornada. A equipe não vê XP, nível, apelido nem ranking de ninguém.
- Migração 017 (apelido e participação no ranking, índice de prazos por turma). Política de privacidade, glossário e `docs/09_JORNADA_DO_LEAO.md` atualizados.
- Imagens Docker e scripts de início passam a usar a tag `mufasa:1.5.0` (estavam em 1.3.0).

## 1.4.0 — 05/12/2026

**Jornada do Leão (gamificação para o aluno)**
- Nova tela "Jornada do Leão" no portal do aluno e cartão no Início. O aluno ganha XP por hábito, nunca por nota: entregar no prazo (20), bônus por entregar com 2 dias ou mais de antecedência (10), entregar atrasada mas entregar (5), semana com frequência em dia (30), abrir "Minha semana" (5), comparecer a atendimento com o apoio (25), missão cumprida (40 ou 20) e conquista (50). Teto de 150 XP por dia para entregas e hábitos.
- Níveis com tema do leão: Filhote (0), Jovem Leão (300), Caçador (800), Guardião (1.500) e Rei da Savana (2.500), com barra de progresso e temporada por semestre.
- Ofensiva semanal com perdão: cada semana com tudo entregue no prazo soma 1; 2 patas de descanso por mês salvam a sequência; semana em que o núcleo registrou um imprevisto (saúde, família, trabalho, transporte ou financeiro) fica protegida, sem mostrar o motivo ao aluno.
- Missões da semana, geradas toda segunda a partir do que cada aluno precisa: a próxima entrega, a atividade atrasada, a disciplina com frequência perto do mínimo e planejar a semana.
- Nove conquistas, entre elas "Pediu ajuda" (marcou atendimento com o apoio) e "Voltou com tudo" (duas semanas perfeitas depois de uma semana difícil).
- Recompensas cosméticas: o leão do aluno muda de cor da juba, acessório (capelo, óculos, flor, faixa, fone, coroa), moldura (bronze, prata, ouro, chamas, real), fundo e título. Cada item é liberado por nível, ofensiva ou conquista; os bloqueados aparecem em cinza com o que falta. Os visuais não dão vantagem.
- Comemoração com o leão e confete ao subir de nível ou ganhar conquista, respeitando "reduzir movimento" e a pausa de animações.
- Avisos no sino: 1 dia antes de cada prazo, resumo de segunda-feira, nível novo e conquista nova. A primeira rodada não manda aviso das conquistas antigas.
- Privacidade: só o aluno vê a própria Jornada (equipe recebe 403), ela não altera o score de risco, pode ser escondida do Início e entra no "Baixar meus dados". Aluno com vínculo encerrado não recebe Jornada.
- Serviço de cálculo atualiza a Jornada de todos os alunos uma vez por dia (1.000 alunos em cerca de 10 segundos); fora do modo simulação.
- Migração 016 (`jornada_aluno`, `jornada_eventos`, `jornada_conquistas`, `jornada_missoes`, `jornada_lembretes`, `jornada_execucoes`) e tipo de notificação `JORNADA`. Ver `docs/09_JORNADA_DO_LEAO.md`.

## 1.3.0 — 05/12/2026

**Segurança e LGPD**
- Segundo fator no login do aluno (RF15, RN12): aplicativo autenticador (Google Authenticator, Microsoft Authenticator, Aegis, FreeOTP) com código de 6 dígitos e 8 códigos de recuperação de uso único. O cadastro faz parte do primeiro acesso, com QR code. O banco do B1 não tem data de nascimento, por isso o segundo fator é o aplicativo. A administração pode zerar o segundo fator de um aluno que perdeu o celular. Contas de demonstração e o acesso `admin` não são obrigadas fora de produção (`SEGUNDO_FATOR_ALUNO=false` desliga para testes).
- Tabela socioeconômica cifrada no banco (RN18): os valores ficam em `socioeconomico_cifrado` com pgcrypto (AES-256). A view `socioeconomico` mantém as mesmas colunas para quem já lia a tabela e respeita as mesmas permissões. A chave vem da `APOIO_CHAVE` do `.env`.
- Proxy HTTPS opcional com Caddy (`docker compose --profile https up -d`), certificado automático (Let's Encrypt com domínio, ou certificado interno em `localhost`) e cabeçalhos de segurança. API e chat aceitam os cabeçalhos do proxy (`--proxy-headers`).
- Login continua depois do F5: cookie de sessão `mufasa_sessao` com SameSite=Strict, Secure em HTTPS e validade igual à do token, renovado a cada uso e apagado ao sair. O Streamlit não permite cookie HttpOnly; ver `docs/POLITICA_DE_COOKIES.md`.

**Matrícula e equipe**
- Situação da matrícula: ativa, evadida, trancada, transferida ou concluída. Fora de "ativa" o aluno sai da fila de recálculo, os alertas abertos são encerrados com o desfecho correspondente e nenhum alerta novo é criado. Encerrar um alerta com desfecho "evadiu", "trancou" ou "transferiu" já atualiza a matrícula; a coordenação também muda pela ficha.
- 8 profissionais de demonstração a mais no núcleo de apoio (10 no total) e conta de demonstração para os 24 professores. A fila mostra o responsável de cada alerta e a coordenação filtra por responsável. A ficha mostra o professor de cada disciplina e a nova tela "Turmas e professores" lista cada matéria com o professor e quantos alunos estão em risco.

**Ficha do aluno**
- Ficha em PDF (RF21) com rodapé de confidencialidade em todas as páginas (quem gerou, quando, aviso LGPD) e cortes por perfil. Cada exportação fica na trilha de auditoria.
- Linha do tempo da intervenção: score, alerta criado, responsável, ações e encerramento no mesmo gráfico, com a frase "desde a primeira ação o score caiu de X para Y".

**Painel**
- "O que mudou desde ontem" no topo do painel da coordenação: quem subiu de faixa, quem saiu do Crítico, alertas que venceram e alertas novos.
- Modo escuro com uma chave na barra superior e no menu da conta, nos tons do Figma. Fica salvo no navegador.
- Celular: menu lateral fecha sozinho, botão de menu, cartões empilhados, tabelas viram cartões, botões com 44 px para o toque e campos que não dão zoom.
- Tabelas com cabeçalho fixo ao rolar, linhas zebradas e a linha inteira clicável para abrir a ficha.
- Avisos rápidos (toasts) para "Ação registrada", "Alerta atribuído", "Alerta encerrado" e outras confirmações.
- Tour de primeiro acesso com o leão "falando": sino, fila, assistente e ajuda. Dá para ver de novo em Ajuda ou em Minha conta.
- Tela Ajuda com glossário e perguntas frequentes por perfil (também em `docs/GLOSSARIO_E_FAQ.md`).
- "Ver como tabela" embaixo de todos os gráficos.
- Cache de 45 s nas consultas do painel, limpo a cada alteração.

**Assistente**
- 👍/👎 em cada resposta. O encarregado de dados vê o resumo por tipo de pergunta, e as respostas mal avaliadas entram na auditoria do chatbot.
- Conversas anteriores: reabrir uma conversa dentro do prazo de retenção (180 dias) ou começar uma nova.
- Gráfico de barras na resposta do cruzamento.
- Botões de atalho no fim da resposta: "Abrir ficha", "Ver fila filtrada", "Ver meu desempenho".

## 1.2.0 — 16/11/2026 (versão da apresentação final)

**Assistente**
- Cruzamento de dados pedido na hora, em linguagem natural: "cruze a distância de casa, a renda média e o tempo de trabalho e me traga quantos estão em risco alto". Até 4 dimensões (distância, deslocamento, renda familiar, renda por pessoa, horas de trabalho, horas de estudo, frequência, média, pendências e semestre), filtros como "mais de 20 km" ou "renda abaixo de 2 salários mínimos" e o nível pedido como alvo. A resposta traz o percentual por faixa, as combinações e a média do grupo em risco comparada com a dos demais.
- O cruzamento só devolve números agregados e esconde todo grupo com menos de 5 alunos. Dado socioeconômico fica com coordenação, direção e núcleo de apoio; o docente cruza só dados acadêmicos e é avisado.
- "Quais turmas têm mais alunos em risco?" virou ranking de turmas (só turmas com 5 alunos ou mais). "Alunos de maior risco" mostra o total real e ordena pelo score.
- A direção passou a ter o assistente, com respostas só agregadas.

**Notificações**
- Avisos do mesmo tipo se juntam em um só enquanto não forem lidos (janela de 12 horas): "3 alertas passaram do prazo: 2 Crítico, 1 Alto". O sino mostra a contagem do grupo e "Ver lista" abre a fila já filtrada.
- Resumo do dia às 7h para coordenação e núcleo, uma vez por dia.

**Painel**
- Acesso de demonstração `admin` / senha `admin`: no login, escolha qualquer perfil e entre com ele (usa a conta de demonstração daquele perfil). Só funciona fora de produção (`AMBIENTE=producao` recusa).
- Rodapé discreto em todas as telas com versão, links para privacidade, termos, cookies, segurança, dados de saúde, acessibilidade e equipe (cada um abre em nova aba) e o aviso da LGPD. No login, o rodapé mostra cada integrante com o seu papel no software.
- Logo do leão animado: a cabeça acompanha o mouse, os olhos seguem o cursor (efeito Xeyes), pisca de vez em quando, respira quando o mouse para e pula no clique. Respeita "reduzir movimento" do sistema e a pausa de animações do botão de acessibilidade.
- Esqueleto de carregamento no painel em vez da tela em branco; plurais corrigidos ("1 aluno").
- Coordenação distribui de uma vez os alertas sem responsável pela menor carga, respeitando o teto por pessoa.

**Estabilidade**
- Um aluno com dado ruim não trava mais a fila de recálculo: até 3 tentativas com espera crescente e depois vai para `fila_recalculo_erros`.
- Toda mudança em matrícula (nota ou frequência) entra na fila de recálculo, mesmo quando ainda não há nota final (antes o score ficava parado até sair a nota). Encontrado pelo simulador.
- Login: limite de 60 tentativas por minuto por rede (uma sala inteira no mesmo Wi-Fi consegue entrar) e 10 por conta.
- Tempos-limite no banco (API 10 s, cálculo 120 s, conexão 5 s) e checagem de saúde do serviço de cálculo no Docker.
- Backup diário automático do banco com teste de restauração (serviço `backup` no Docker, pasta `backups/`).

**Simulador** (ver `docs/07_SIMULACAO.md`)
- `INICIAR_SIMULACAO.bat` roda um semestre letivo acelerado (1 dia por minuto, ajustável) num banco separado, `mufasa_simulacao`. O banco principal não é alterado.
- 1.000 alunos com comportamento próprio (engajado, oscilante, em queda, em recuperação e evasão silenciosa), imprevistos financeiros, de saúde, família, trabalho e transporte, presença, atividades com prazo, VA1, VA2 e VA3 e notas finais.
- A equipe simulada trabalha pela API de verdade: a coordenação distribui e repassa alertas vencidos, o núcleo registra ações e encerra alertas, e coordenação, núcleo, direção e alunos fazem perguntas ao assistente.
- Tela "Simulação" (administração, coordenação e direção) com data simulada, velocidade, gráficos dia a dia, eventos e relatório final: quem evadiu, quantos o modelo apontou antes e com quantos dias de antecedência, tempo até a primeira ação, sobrecarga do núcleo, desempenho e problemas encontrados.

## 1.1.0 — 28/10/2026

**Painel e cores**
- Todas as telas seguem o padrão visual do Figma: fonte Inter, logo, menu lateral com ícones e contador de alertas, barra superior com caminho, notificações e conta, cabeçalhos de página, cartões com ícone, painéis brancos, tabelas com cabeçalho creme, pílulas de prazo e situação, linha do tempo e atalhos. Crítico e Alto mantêm o vermelho e o marrom escolhidos pelo grupo.
- Revisão de espaçamento para telas largas e notebooks: login com o fundo creme acompanhando a coluna e o formulário centralizado, ícones nos campos mesmo com preenchimento automático, fonte com hinting para o Windows, espaço padrão entre cabeçalho e conteúdo e largura máxima de 1480 px.
- Login em duas colunas; fila de alertas, ficha do aluno (escala de score e fatores com pontos), turmas do docente e início do aluno refeitos no layout do Figma. Comparações em `figma-comparacao/`, ao lado da entrega.
- Crítico passa a `#9A4A1E` e Alto a `#523E1D` nos selos e em todos os gráficos, a pedido do João. Os selos mantêm ícone e texto.
- Assistente mais livre e pessoal: a IA escreve com o próprio estilo, conversa sobre estudos e rotina e entende continuações ("e em Cálculo II?"). Recebe a pergunta só anonimizada; assuntos de saúde não saem do servidor. Respostas citam o primeiro nome, a melhor e a pior disciplina, a média comparada ao semestre anterior e os fatores do risco.
- Buscas combinadas para a equipe: "alunos com frequência perto de 60% e média abaixo de 5", "mais de 3 atividades pendentes no 2º semestre". Distância de casa só para o núcleo de apoio.
- Atividades com prazo: migração 002 com a tabela `atividades_aluno` e atividades simuladas coerentes com as pendências do B1. O aluno pergunta o que vence na semana e o que está atrasado. No Docker, `docker compose up -d --build` aplica a migração sozinho.
- Assistente: as perguntas ficam à direita e as respostas à esquerda, sempre dentro da caixa da conversa. A abertura da Mufa vira a primeira mensagem.
- Respostas do assistente reorganizadas e mais acolhedoras: frase de abertura, um item por linha (por exemplo, a disciplina com a nota final e, embaixo, VA1, VA2 e VA3), parágrafos separados e um próximo passo no fim. O aviso metodológico aparece como nota menor. O texto continua sendo escapado antes de virar HTML. A IA, quando ligada, recebe a regra de manter parágrafos curtos e a lista em bloco próprio.
- Varredura automática dos 8 perfis a 1366 e 1900 px: nomes longos do menu lateral passam a quebrar linha, o nome do usuário no topo deixa de ser cortado e a faixa "suprimido" mostra o texto inteiro.
- Tabelas com grupos suprimidos passam a ser texto, o que tira o aviso de conversão do Streamlit. Troca de `use_container_width` (descontinuado) por `width="stretch"`.

- Botão flutuante de acessibilidade em todas as telas, inclusive o login. Opções:
  - tamanho do texto;
  - alto contraste, modo escuro e tons de cinza;
  - fonte mais legível e mais espaço no texto;
  - destaque de links e botões;
  - guia de leitura, cursor grande e pausa das animações;
  - leitura em voz alta, com a voz do navegador.

  O tradutor de Libras (VLibras) vem desligado e só carrega depois de um aviso e da confirmação da pessoa (LGPD). As escolhas ficam salvas no navegador. Ver `docs/AUDITORIA_ACESSIBILIDADE.md`.

- Dados com visual novo em todas as telas: tabelas próprias no lugar das planilhas do Streamlit. Notas no formato brasileiro (6,0 e 7,8), nota e frequência abaixo do mínimo em vermelho, frequência com barra, situação e resultado em selos com ícone, faixa de resumo acima das disciplinas do aluno. Fatores do risco em cartões com ícone. Vale para portal do aluno, ficha, turma do docente, financeiro, gestão, administração e encarregado.
- Assistente: cabeçalho da Mufa, conversa com rolagem própria que acompanha a última mensagem, caixa de escrever maior com exemplo de pergunta, dica do Enter e botão de enviar visível, sugestões em destaque.
- `INICIAR_MUFASA.bat` sempre atualiza a imagem com o código da pasta antes de ligar. Antes, `docker compose up -d` reaproveitava a imagem antiga e as telas novas (inclusive o botão de acessibilidade) não apareciam.
- Chave da Groq no arquivo `groq.env`, ao lado do `.env` e ignorado pelo Git e pelo Docker. `python -m scripts.configurar --chaves` copia só as linhas GROQ_* para o `.env`, e o `INICIAR_MUFASA.bat` faz isso a cada início.

**Encontrar erros**
- Atalhos `INICIAR_MUFASA.bat` e `PARAR_MUFASA.bat` (e `iniciar_mufasa.sh` / `parar_mufasa.sh`) para ligar e desligar o sistema com duplo clique. O de ligar abre o Docker Desktop se precisar, cria o `.env` na primeira vez, espera o painel e abre o navegador.
- Registros em `logs/<serviço>.log` com rotação (5 MB × 5) e código de requisição em toda linha.
- Código para o suporte em todo erro mostrado na tela.
- `scripts/diagnostico.py`: confere o sistema inteiro e busca um erro pelo código (`--requisicao`).
- Respostas de erro 500 passam a levar o código e os cabeçalhos de segurança.

**Evoluir**
- Migrações versionadas (`sql/migracoes/`, `scripts/migrar.py`, com `--nova` e `--listar`).
- Número de versão do sistema em `app/__init__.py`, exibido em `/saude` e no sinal de vida.

**Rodar localmente**
- `scripts/configurar.py` gera o `.env`.
- `scripts/montar_banco.py` monta o banco sem `psql`, com as contas iniciais (`banco/contas_iniciais.sql`).
- `scripts/iniciar.py` sobe e reinicia cada parte.
- Docker: `Dockerfile` e `docker-compose.yml` com reinício automático e verificação de saúde.
- `requirements.lock` com as versões exatas testadas.
- Removido `scripts/montar_banco.sh`, substituído por `montar_banco.py`.

**Testes**
- Os testes passam a rodar num PostgreSQL de teste (`mufasa_teste`).
- Novos `teste_fluxos.py` e `teste_painel.py`: 201 testes no total.

**Documentação**
- Documentos 01 a 05 e a revisão das métricas contra o SRS v1.1.
- Documento 06: passo a passo do uso local com Docker.

## 1.0.0 — 28/10/2026

- Integração de B1, B2, B3, F2 e F1.
- Score reescrito pelo Anexo A do SRS v1.1, com parâmetros versionados.
- Painel Streamlit com hub por perfil.
- Logins para os 1.000 alunos e uma conta de demonstração por perfil.
- Serviços separados (API, chat, cálculo, painel) com isolamento de falhas.
