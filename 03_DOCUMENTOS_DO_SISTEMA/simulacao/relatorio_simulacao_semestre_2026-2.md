# Relatório da simulação do MUFASA

Situação: **concluída**. Período simulado de 17/08/2026 a 18/12/2026 (124 dias fechados, semestre letivo de 17/08/2026 a 18/12/2026). Dados fictícios, gerados em banco separado (mufasa_simulacao); o banco principal não é tocado.

## Evolução do risco

| Momento | Distribuição por nível | Score médio | Frequência média | Média parcial |
|---|---|---|---|---|
| Início (17/08/2026) | Indeterminado 1000 | — | —% | — |
| Meio (18/10/2026) | Crítico 5 · Alto 322 · Moderado 388 · Baixo 285 | 33,7 | 90,2% | 6,66 |
| Fim (18/12/2026) | Crítico 85 · Alto 216 · Moderado 416 · Baixo 283 | 40,8 | 86,0% | 6,23 |

## O modelo encontrou quem ia sair?

- Alunos que evadiram na simulação: **106** de 1000 (10,6%).
- Com alerta Alto ou Crítico **antes** de sair: **84** (79,2%); antecedência mediana de **47.5 dias**.
- Alerta só depois de sair: 22. Nunca chegaram a Alto ou Crítico: 0.
- Alunos com alerta Alto/Crítico que receberam ação do núcleo: 125, dos quais 24 evadiram (19,2%). Sem ação: 185, dos quais 82 evadiram (44,3%).

Personas usadas (comportamento de cada aluno no semestre):

| Persona no início | Alunos | Evadiram | Mudaram de rumo com o atendimento |
|---|---|---|---|
| engajado | 394 | 0 | 0 |
| oscilante | 258 | 0 | 0 |
| em queda | 134 | 0 | 11 |
| evasao silenciosa | 126 | 106 | 20 |
| recuperacao | 88 | 0 | 0 |

## Atendimento

- Alertas encerrados: **1489**; abertos no fim: 491; em atendimento: 79.
- Tempo médio até a primeira ação: **338,2 horas**; primeira ação fora do prazo: 271 de 568.
- Pico de alertas sem responsável: 429; pico de vencidos sem ação: 471.
- Maior carga individual no núcleo: 30 alertas abertos.
- Desfechos registrados: evadiu 326, permaneceu 99, em acompanhamento 64.

## Notificações

- 3637 avisos chegaram em 480 notificações (agrupamento: 86,8% a menos na tela).

## Desempenho e crescimento

- Chamadas da equipe simulada à API: 2693; p95 diário entre 11 e 92 ms.
- Maior atraso da fila de recálculo: 0 s; scores gravados: 55799.
- Banco: de 20,8 MB para 153,2 MB (1,08 MB por dia; projeção de 546 MB em um ano).
- Assistente: 398 perguntas simuladas, 0 não entendidas (0,0%).

## Problemas encontrados

- Até 429 alertas ficaram sem responsável (pico em 18/12/2026): o teto de alertas por pessoa do núcleo foi atingido. Avaliar mais pessoas no núcleo ou um teto maior.
- Até 471 alertas passaram do prazo sem primeira ação (pico em 17/12/2026).
- Tempo médio até a primeira ação de 338,2 horas, acima do prazo de Crítico (48 h).
- Maior carga individual no núcleo: 30 alertas abertos ao mesmo tempo.
- A equipe simulada bateu 35 vez(es) no limite de 120 requisições por minuto da API (operações em lote da coordenação precisam esperar).
- Até 1000 tarefas de correção de dados abertas ao mesmo tempo (pico em 17/08/2026): no começo do semestre ainda não há nota nem frequência lançada e o aluno fica Indeterminado. Avaliar não abrir tarefa de dados nas primeiras semanas do período.
- Depois do desfecho Evadiu, 35 aluno(s) continuaram gerando alerta novo (194 alertas abertos depois da saída). Falta um jeito de marcar a matrícula como encerrada para o cálculo parar de alertar sobre quem já saiu.

## Últimos eventos

- 18/12 · Simulação concluída: relatório final disponível na tela Simulação.
- 18/12 · 300 alerta(s) ficaram sem responsável: todos no núcleo estão no teto de 30 alertas abertos.
- 18/12 · Notas finais lançadas: 3646 aprovações e 2354 reprovações nas disciplinas do semestre.
- 18/12 · 6 aluno(s) com imprevisto novo: 2 familiar, 1 saude, 1 transporte, 1 financeira, 1 academica.
- 17/12 · 300 alerta(s) ficaram sem responsável: todos no núcleo estão no teto de 30 alertas abertos.
- 17/12 · 5 aluno(s) com imprevisto novo: 2 academica, 2 financeira, 1 familiar.
- 16/12 · 300 alerta(s) ficaram sem responsável: todos no núcleo estão no teto de 30 alertas abertos.
- 16/12 · 3 aluno(s) com imprevisto novo: 2 financeira, 1 saude.
- 15/12 · 300 alerta(s) ficaram sem responsável: todos no núcleo estão no teto de 30 alertas abertos.
- 15/12 · 4 aluno(s) com imprevisto novo: 1 financeira, 1 saude, 1 transporte, 1 academica.
- 14/12 · 300 alerta(s) ficaram sem responsável: todos no núcleo estão no teto de 30 alertas abertos.
- 14/12 · 4 aluno(s) com imprevisto novo: 2 financeira, 1 academica, 1 familiar.
- 11/12 · 300 alerta(s) ficaram sem responsável: todos no núcleo estão no teto de 30 alertas abertos.
- 11/12 · VA3 lançada em todas as turmas (795 ausências na prova).
- 11/12 · 2 aluno(s) com imprevisto novo: 1 familiar, 1 saude.

Score calculado por modelo determinístico de pesos heurísticos, versão 1.1. A simulação usa comportamentos fictícios e serve para testar o sistema, não para validar o modelo.
