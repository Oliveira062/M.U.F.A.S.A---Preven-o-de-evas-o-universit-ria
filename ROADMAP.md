# Roadmap do MUFASA

## Concluído

### 1.0.0 (28/10/2026)
- Integração das partes B1 (banco), B2 (cálculo), B3 (API e segurança), F1 (painel) e F2 (chatbot).
- Score reescrito pelo Anexo A do SRS v1.1, com parâmetros versionados.
- Painel Streamlit com hub por perfil e uma conta de demonstração para cada um dos 8 perfis.
- Logins para os 1.000 alunos.
- Serviços separados (API, chat, cálculo, painel) com isolamento de falhas.

### 1.1.0 (28/10/2026)
- Todas as telas no padrão visual do Figma. Crítico `#9A4A1E` e Alto `#523E1D`.
- Assistente Mufa mais livre, com dados anonimizados antes de chegar à IA e assuntos de saúde mantidos no servidor.
- Buscas combinadas para a equipe e atividades com prazo para o aluno.
- Botão de acessibilidade em todas as telas, com VLibras só após consentimento.
- Atalhos para ligar e desligar, registros com código de requisição e script de diagnóstico.
- Documentação LGPD (privacidade, termos, cookies, consentimento de dados de saúde) e auditorias de segurança, acessibilidade e chatbot.
- 217 testes automatizados.

## Próximos passos

### Segurança
- [ ] Revogar a chave antiga da Groq que circulou na parte F2 e usar só a chave nova.
- [x] Segundo fator no login do aluno (aplicativo autenticador), na 1.3.0.
- [ ] Reescrever os títulos de seção da `AUDITORIA_SEGURANCA.md`, que ainda seguem um modelo genérico.

### Dados e métricas
- [ ] Alinhar `indicadores.media_atual` com as notas das matrículas do B1.
- [ ] Unificar as faixas de risco (B1 usa 20/35/56, B2 usa 25/50/75), conforme o SRS v1.1.
- [ ] Revisar a proporção de 90% de matrículas reprovadas no B1.
- [ ] Padronizar a escala de notas (0 a 10 ou 0 a 100).

### API e arquitetura
- [ ] Decidir o nome da rota de risco: `/risco` (Guia) ou `/score` (SRS, em uso).
- [ ] Executar o lote 1 da auditoria de arquitetura (SRE).
- [ ] Incluir `testserver` na configuração padrão de testes, para que rodem sem ajuste no `.env`.
- [x] Integração contínua no GitHub rodando os testes a cada envio (`.github/workflows/testes.yml`).

## Futuro
- [ ] Lançar a frequência por aula e dar mais peso a entregas perdidas em sequência, para pegar a evasão rápida mais cedo.
- [ ] Revisar as faixas de XP da Jornada ou fazer a temporada anual: na operação de um semestre, quase todos chegaram a Guardião.
- [ ] Publicar o sistema em um servidor. HTTPS (proxy Caddy) e backups já estão prontos no Docker.
- [ ] Rodar o protocolo de teste com NVDA e TalkBack (`docs/AUDITORIA_ACESSIBILIDADE.md`).
- [ ] Trocar as notas simuladas pelas notas reais da instituição.
- [ ] Aplicativo para celular conectado à API.

## Feito na 1.8.0 (09/12/2026)

- Semestre 2026/2 refeito como operação de campo até 09/12/2026: 10 pessoas no núcleo, atendimentos que resolvem o problema do aluno, segunda chamada, 160 alunos no portal com segundo fator, Jornada diária e auditoria no relógio do sistema. Resultado: 40% Baixo, 58% Moderado, 1,4% Alto e nenhum Crítico entre os ativos; 18 evasões.
- `python -m scripts.simulador rodar --ate AAAA-MM-DD` para rodar o semestre passo a passo até uma data.

## Feito na 1.7.0 (06/12/2026)

- Banco principal com o semestre 2026/2 rodado pelo simulador até 06/12/2026 (`banco/semestre_demonstracao.zip`): 32% Baixo, 48% Moderado, 20% Alto e 3 em Crítico entre os ativos, 95 evasões, alertas em todas as situações. Dados do B1 puros com `--so-b1`.

## Feito na 1.6.3 (06/12/2026)

- Conta de demonstração total `demo.total` no lugar do `admin` / `admin`: qualquer perfil sem troca de senha nem termo, seletor "Ver o sistema como" e Arena do perfil Aluno com o leão no nível máximo e todos os caminhos liberados.

## Feito na 1.6.2 (06/12/2026)

- Acesso pela internet: painel publicado num domínio fixo do ngrok com `INICIAR_NGROK.bat`, túnel como serviço do Docker e token fora do repositório.

## Feito na 1.6.1 (06/12/2026)

- Luta 3D ao vivo contra Otoniel na primeira região (three.js), com golpes de avançar e voltar, magias, luz e sombra, música própria, interface da luta refeita e botão Gráficos com qualidade automática.

## Feito na 1.6.0 (05/12/2026)

- Arena da Savana: RPG de turnos offline ligado à Jornada, com luta 2D vista de cima, anel de tempo, selos e ímpeto, 4 classes, 24 itens, trilha de 5 regiões com 5 Mestres, lore com o guia Jeff, ciclos (NG+), duelos contra ecos e demonstração para a administração.

## Feito na 1.5.0 (05/12/2026)

- Jornada do Leão, fase 2: turma contra turma, meta coletiva Alcateia, ranking da temporada opcional com apelido (sem menores de 18) e tela "Jornada nas turmas" para docente, coordenação e direção.

## Feito na 1.4.0 (05/12/2026)

- Jornada do Leão: XP por hábito (nunca por nota), níveis de Filhote a Rei da Savana, ofensiva com patas de descanso e semanas protegidas, missões da semana, 9 conquistas, leão personalizável e avisos no sino.

## Próximos passos da Jornada

- [ ] Aviso da Jornada por e-mail.
- [ ] Certificado por nível, app Android e entregas reais do Open LMS.
- [ ] Arena: modelos 3D das criaturas da trilha e dos outros quatro Mestres, no mesmo padrão da luta contra Otoniel.
- [ ] Arena: teste com NVDA e TalkBack e conferência do tempo do anel no servidor, se a Arena passar a dar algo além de visual.

## Feito na 1.3.0 (05/12/2026)

- Segundo fator do aluno, tabela socioeconômica cifrada, ficha em PDF com rodapé de confidencialidade, proxy HTTPS e login mantido no F5.
- Situação da matrícula, mais profissionais no núcleo, professor por disciplina e tela Turmas e professores.
- Linha do tempo da intervenção e "o que mudou desde ontem".
- Modo escuro, celular, tabelas com cabeçalho fixo, avisos rápidos, tour, Ajuda e "Ver como tabela".
- Assistente com 👍/👎, conversas anteriores, gráfico no cruzamento e atalhos.

## Feito na 1.2.0 (16/11/2026)

- Cruzamento de dados pelo assistente, só agregado e com grupos menores que 5 escondidos.
- Notificações agrupadas e resumo diário.
- Rodapé com versão, LGPD, links e equipe; leão animado no logo.
- Fila de recálculo com tentativas, limites de login por rede, tempos-limite, backup automático e distribuição de alertas.
- Simulador de semestre com tela Simulação e relatório.
- CI com os testes a cada push e pull request.

## Próximos passos apontados pelo simulador

- Não abrir tarefa de correção de dados para todos os alunos no começo do semestre.
- ~~Marcar a matrícula como encerrada depois do desfecho Evadiu~~: feito na 1.3.0 (situação da matrícula).
- Dimensionar o núcleo de apoio (ou o teto de alertas por pessoa): a 1.3.0 passou de 3 para 10 pessoas, mas com teto de 30 cabem 300 dos cerca de 1.000 alertas abertos.
