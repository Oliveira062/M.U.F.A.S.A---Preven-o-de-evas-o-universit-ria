# 07 — Simulação de um semestre letivo

O simulador mostra o MUFASA funcionando como na vida real: um semestre inteiro, com alunos, professores lançando notas e frequência, o núcleo de apoio atendendo alertas e todos usando o assistente. Tudo acontece num relógio acelerado e num banco separado.

## O que fica separado

- Banco próprio, `mufasa_simulacao`, copiado do banco principal na primeira vez. O banco `mufasa` não é alterado.
- Os serviços (API, chat, cálculo e painel) passam a usar o banco da simulação enquanto ela estiver ligada. `PARAR_SIMULACAO.bat` volta tudo para o banco principal.
- Todo dado é fictício. O painel mostra a faixa "Modo simulação" em todas as telas.

## Ligar e desligar

| Ação | Windows | macOS / Linux |
|---|---|---|
| Ligar (ou continuar de onde parou) | `INICIAR_SIMULACAO.bat` | `./iniciar_simulacao.sh` |
| Voltar ao banco principal | `PARAR_SIMULACAO.bat` | `./parar_simulacao.sh` |
| Recomeçar do zero | `docker compose -f docker-compose.yml -f docker-compose.simulacao.yml run --rm preparar_simulacao python -m scripts.simulador preparar --refazer` | o mesmo |

Velocidade padrão: 1 dia letivo por minuto (o semestre de 18 semanas leva cerca de 2 horas). Para mudar antes de ligar, defina `SIMULACAO_VELOCIDADE` (segundos simulados por segundo real; 1440 = 1 dia por minuto, 8640 = 1 dia a cada 10 segundos). Com o sistema ligado, a administração muda a velocidade e pausa na tela Simulação.

Sem Docker, com o sistema instalado direto:

```bash
python -m scripts.simulador preparar            # cria mufasa_simulacao, personas e contas
MUFASA_BANCO=mufasa_simulacao MUFASA_SIMULACAO=1  # use estas duas variáveis ao subir API, chat, cálculo e painel
python -m scripts.simulador rodar --velocidade 1440
python -m scripts.simulador pausar | retomar | estado | velocidade 8640 | relatorio
```

## Como o semestre é simulado

- **Calendário:** 2026/2, de 17/08 a 18/12. Cada dia tem três momentos: 8h aulas e entregas, 14h trabalho da equipe, 22h fechamento do dia com as métricas. Sábado e domingo não têm aula nem atendimento.
- **Histórico:** o semestre anterior (2026/1) é criado com notas e frequência coerentes com o perfil de cada aluno, para que a taxa de reprovação e a média anterior existam.
- **Alunos:** cada um recebe um comportamento. A chance de cada comportamento depende da renda por pessoa, do trabalho e do tempo de deslocamento do B1.

| Comportamento | O que faz |
|---|---|
| Engajado | Frequenta, entrega e tira notas boas o semestre todo |
| Oscilante | Alterna semanas boas e ruins |
| Em queda | Começa bem e cai entre a 3ª e a 9ª semana |
| Em recuperação | Começa fraco e melhora com atendimento ou depois da 9ª semana |
| Evasão silenciosa | Cai entre a 4ª e a 10ª semana e para de vir, se ninguém agir antes |

- **Imprevistos:** problemas financeiros, de saúde, família, trabalho ou transporte aparecem ao acaso (mais prováveis para quem tem mais risco social) e derrubam o engajamento por 1 a 3 semanas.
- **Aulas e notas:** cada turma tem 2 dias de aula por semana; a frequência é lançada toda sexta a partir da 4ª semana. Atividades a cada 2 semanas com prazo de 7 dias (entrega atrasada perde nota; sem entrega, zero). VA1, VA2 e VA3 nas semanas 6, 12 e 17; notas finais no último dia. Durante o semestre, a nota da disciplina é a parcial (60% provas, 40% atividades).
- **Equipe (pela API real, com login e auditoria):** a coordenação distribui os alertas sem responsável e repassa os vencidos de quem não atendeu; cada pessoa do núcleo (sim.nae1 a sim.nae10) atende de 8 a 13 alertas por dia, registra conversa, orientação, monitoria ou encaminhamento financeiro, marca retorno e encerra com o desfecho. Ação com contato aumenta o engajamento do aluno por três semanas; o encaminhamento financeiro encerra o imprevisto; orientação, monitoria e atendimento presencial melhoram as notas seguintes.
- **Segunda chamada:** na sexta seguinte a cada VA, quem faltou à prova faz a segunda chamada, e quem já está sendo acompanhado pode recuperar uma nota abaixo de 6.
- **Alunos no portal:** 160 alunos entram com senha e segundo fator, consultam situação, disciplinas, acompanhamento e Jornada, abrem "Minha semana" e pedem atendimento quando estão com dificuldade. A rotina da Jornada roda para todos às 22h.
- **Assistente:** todos os dias coordenação, núcleo, direção e alguns alunos fazem perguntas, inclusive o cruzamento de dados.

As contas da equipe simulada e de 40 alunos usados no assistente ficam em `credenciais/simulacao.csv` (fora do Git). As contas de demonstração continuam valendo no banco da simulação.

## Tela Simulação

Administração, coordenação e direção veem no menu "Simulação": data simulada, dia do semestre, velocidade, alunos por nível dia a dia, fila de alertas (ativos, sem responsável, vencidos), frequência e média parcial, evasões e atendimentos, desempenho da API e da fila de recálculo, eventos do dia e o relatório. A administração pausa, retoma e muda a velocidade.

## Relatório

No fim do semestre o simulador grava `credenciais/relatorios/simulacao_AAAAMMDD_HHMM.md`. A qualquer momento, "Gerar relatório agora" na tela mostra a versão parcial. O relatório traz:

- evolução da distribuição por nível;
- quantos alunos evadiram, quantos tiveram alerta Alto ou Crítico antes e com quantos dias de antecedência;
- evasão entre quem foi atendido e quem não foi;
- tempo até a primeira ação, alertas vencidos e sem responsável, carga do núcleo e desfechos;
- agrupamento das notificações;
- tempo de resposta da API, fila de recálculo e crescimento do banco com projeção de 1 ano;
- perguntas que o assistente não entendeu;
- lista de problemas encontrados.

A simulação usa comportamentos inventados. Ela serve para testar o sistema e a operação da equipe, não para validar o modelo de risco.

## Semestre de demonstração no banco principal

O banco principal já abre com um semestre simulado, sem a faixa "Modo simulação". Desde a versão 1.8.0 é o semestre 2026/2 rodado do primeiro dia de aula até 09/12/2026 como operação de campo: 10 pessoas no núcleo de apoio, atendimentos que resolvem o problema do aluno, segunda chamada e recuperação de nota, 160 alunos usando o portal com segundo fator e a Jornada do Leão rodando todo dia. Em 09/12/2026, entre os 982 alunos ativos, 40% estão em Baixo, 58% em Moderado, 1,4% em Alto e nenhum em Crítico; 18 alunos evadiram no semestre. A versão 1.7.0 trazia o mesmo semestre até 06/12 com só 3 pessoas no núcleo, e por isso terminava com 20% em Alto, 95 evasões e 342 alertas sem responsável.

- O semestre fica em `banco/semestre_demonstracao.zip` e entra na montagem do banco (`INICIAR_MUFASA` ou `python -m scripts.montar_banco`). Num banco que já existia, ele é carregado uma única vez, na próxima vez em que o sistema for iniciado; a tabela `semestre_demonstracao` registra quando.
- Vão no arquivo: períodos, turmas, matrículas, notas e frequências, atividades, indicadores, scores, alertas e seus eventos, notificações, auditoria e conversas do assistente. Não vão: senhas, contas, dados socioeconômicos cifrados e registros de apoio, que continuam os da instalação.
- As contas da equipe simulada viram as contas de demonstração: `sim.coordenacao` → `coordenacao.demo`, `sim.nae1` a `sim.nae10` → `nae.demo` e `nae2.demo` a `nae10.demo`, `sim.direcao` → `gestao.demo`, `sim.docente` → a conta do professor correspondente.
- Ao iniciar, o serviço de cálculo recalcula os alunos ativos com a data do dia, então os níveis acompanham o calendário real.
- Só os dados do B1, sem o semestre: `python -m scripts.montar_banco --so-b1` (apaga e monta de novo).
- Rodar o semestre passo a passo até uma data, sem relógio acelerado, com os serviços ligados no banco da simulação: `python -m scripts.simulador rodar --ate AAAA-MM-DD`. Cada momento do dia acerta o relógio do sistema antes de agir, então alertas, ações, auditoria e avisos ficam com a hora do semestre.
- Gravar um semestre novo, depois de rodar o simulador: `python -m scripts.semestre_demonstracao gravar --ate AAAA-MM-DD`. O comando compara `mufasa_simulacao` com `mufasa`, grava só as tabelas que mudaram, descarta cálculos feitos depois do fim do período e ajusta os horários para o semestre terminar na data informada.
