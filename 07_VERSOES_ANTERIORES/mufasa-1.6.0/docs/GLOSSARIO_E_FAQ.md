# Glossário e perguntas frequentes

O mesmo conteúdo aparece no painel, na tela **Ajuda** (menu lateral, todos os perfis). Lá também há o botão "Ver o tour de novo".

## Glossário

- **Score de risco:** Número de 0 a 100 que resume os sinais de risco de evasão de um aluno. Quanto maior, mais sinais. Vem de um modelo de pesos fixos e explicáveis (SRS, Anexo A), não de uma previsão estatística sobre a pessoa.
- **Faixas de risco:** Baixo (até 25), Moderado (até 50), Alto (até 75) e Crítico (acima de 75), com os cortes vigentes. As faixas sempre aparecem com cor, ícone e nome.
- **Fator:** Cada sinal que entra no score: notas, frequência, reprovações, trabalho, deslocamento, renda e outros. A ficha mostra quanto cada fator pesou.
- **Sobreposição:** Regra de segurança que sobe o nível mesmo com score menor, por exemplo 15 dias sem presença.
- **Completude:** Quanto dos dados do aluno estava disponível no cálculo. Abaixo de 70%, o score é parcial.
- **Tendência:** Se o score melhorou, ficou estável ou piorou em relação aos cálculos anteriores.
- **Alerta:** Aviso criado automaticamente quando o aluno entra em Alto ou Crítico. Tem prazo, responsável e histórico de ações.
- **Prazo do alerta:** Crítico: 48 horas para a primeira ação. Alto: 5 dias úteis. Sem ação no prazo, o alerta fica vencido e a coordenação é avisada.
- **Fila:** Lista dos alertas abertos, do mais urgente para o menos urgente.
- **NAE:** Núcleo de apoio ao estudante. Recebe os alertas atribuídos e cuida do contato com o aluno.
- **Situação da matrícula:** Ativa, trancada, evadida, transferida ou concluída. Fora de Ativa, o score para de ser recalculado e os alertas abertos são encerrados.
- **Decisão humana:** O sistema recomenda; quem decide e registra cada ação é a equipe. Nenhuma decisão sobre o aluno é tomada só pelo score.
- **Segundo fator:** Código de 6 dígitos de um aplicativo autenticador, pedido no login do aluno além da senha.

## O que fazer, por perfil

### Coordenação

1. Abra a fila de alertas pelo menu ou pelo sino e comece pelos críticos e pelos vencidos.
2. Confira se o alerta tem responsável. Se não tiver, use "Distribuir" ou atribua a alguém do NAE.
3. Abra a ficha do aluno: veja os fatores que mais pesaram e a linha do tempo das ações.
4. Registre cada contato como ação. Ao encerrar, informe a causa e o desfecho.
5. Se o aluno saiu do curso, marque a situação da matrícula na ficha: os alertas param.

**Perguntas frequentes**

- **O que é "O que mudou desde ontem"?** Mostra quem subiu de faixa, quem saiu de Crítico e quais alertas venceram nas últimas 24 horas.
- **Por que há alertas sem responsável?** Cada pessoa do NAE tem um teto de alertas abertos (parâmetro TETO_ALERTAS_RESPONSAVEL). Quando todos chegam ao teto, o alerta espera na fila.
- **Jornada nas turmas:** no menu, veja o percentual de entregas no prazo de cada turma neste mês e no anterior. Não mostra XP nem nome de aluno; turmas com menos de 5 alunos ficam de fora.

### Núcleo de apoio (NAE)

1. Em "Meus alertas", comece pelos críticos e pelos que estão perto do prazo.
2. Leia na ficha os fatores e o contexto socioeconômico antes do contato.
3. Registre cada tentativa de contato como ação, mesmo sem retorno.
4. Ao encerrar, informe causa, desfecho e o que foi feito.

**Perguntas frequentes**

- **Posso devolver um alerta?** Peça à coordenação para reatribuir. O histórico de ações continua no alerta.

### Docente

1. Em "Minhas turmas", veja quem está em risco em cada turma.
2. Se discordar da classificação de um aluno, marque a divergência com uma justificativa.
3. Você pode registrar uma ação pedagógica no alerta do aluno.
- **Jornada nas turmas:** no menu, veja o percentual de entregas no prazo de cada turma neste mês e no anterior. Não mostra XP nem nome de aluno; turmas com menos de 5 alunos ficam de fora.

### Setor financeiro

1. Você vê só os alunos com fator financeiro no alerta aberto.
2. Registre no alerta o encaminhamento ou a orientação financeira feita.

### Gestão (direção)

1. O painel institucional mostra só números agregados; grupos com menos de 5 alunos ficam ocultos.
2. Use "Turmas e professores" para ver onde o risco está concentrado.
- **Jornada nas turmas:** no menu, veja o percentual de entregas no prazo de cada turma neste mês e no anterior. Não mostra XP nem nome de aluno; turmas com menos de 5 alunos ficam de fora.

### Aluno

1. O nível de risco é um sinal de apoio, não uma nota nem uma punição.
2. Em "Meus indicadores", veja o que mais pesou e as dicas para melhorar.
3. Em "Apoio", peça atendimento ao núcleo de apoio quando precisar.
4. Discorda da sua classificação? Use "Contestar" no seu painel.

**Perguntas frequentes**

- **Meu nível está Alto. E agora?** É um convite para conversar. Veja os fatores em "Meus indicadores" e, se quiser, peça apoio. Ninguém é punido pelo nível.
- **Perdi o celular do autenticador.** Use um dos códigos de recuperação guardados na ativação. Sem eles, peça à administração para redefinir o segundo fator.

- **Jornada do Leão:** no menu, ganhe XP entregando no prazo, mantendo a frequência e cumprindo as missões da semana. Suba de nível e libere visuais para o seu leão. Nota não dá XP e só você vê a sua Jornada. Na aba "Turmas e ranking" você vê como a sua turma está nas entregas no prazo e, se tiver 18 anos ou mais, pode entrar no ranking com um apelido.
- **Arena da Savana:** no menu, um jogo de turnos em que o XP da Jornada vira pontos de atributo do seu leão. Monte classe, itens e habilidades, vença a trilha e enfrente os Mestres. Se preferir, ligue "tempo automático" em Ajustes. Vencer dá conquista e visual, nunca nota.

### Administração técnica

1. Acompanhe as cargas de dados e os registros técnicos.
2. Redefina senha ou segundo fator de quem perdeu o acesso em "Usuários".
3. Em "Arena (demonstração)", mostre a Arena da Savana com o leão no nível máximo: escolha ciclo, região e Mestre e lute quantas vezes quiser. A tela não aparece em produção.

### Encarregado de dados

1. Acompanhe a trilha de auditoria e os pedidos dos titulares dentro do prazo de 15 dias.
2. Veja as avaliações das respostas do assistente para revisar respostas ruins.

## Perguntas frequentes para todos

- **Por que o score mudou?** Ele é recalculado sempre que entram notas, frequência ou atividades novas. A ficha mostra a data do cálculo e o histórico.
- **O score decide alguma coisa sozinho?** Não. Ele só organiza a fila. Toda decisão é de uma pessoa da equipe, registrada com nome e data.
- **Quem vê os dados de renda e saúde?** Só o núcleo de apoio vê os valores. A coordenação vê uma faixa qualitativa; docentes não veem esses dados.
- **Recarreguei a página. Preciso entrar de novo?** Não, desde que a sessão de 30 minutos não tenha expirado. Ao sair, a sessão é encerrada no servidor.
