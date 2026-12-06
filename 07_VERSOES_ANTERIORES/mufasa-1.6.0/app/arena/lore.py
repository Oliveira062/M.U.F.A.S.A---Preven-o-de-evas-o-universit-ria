INTRODUCAO = [
    ("Jeff", "Chegou mais um. Senta aqui perto da Pedra-Marco, que o vento da noite não perdoa."),
    ("Jeff", "Essa é a Savana de Aurum. No topo do Grande Baobá arde a Chama do Saber. Enquanto ela queima, a savana lembra quem é."),
    ("Jeff", "Faz algumas estações que uma névoa cinzenta começou a subir das raízes. Chamam de Esquecimento. O que ela toca perde o rumo: bicho manso vira fera, trilha conhecida vira labirinto."),
    ("Jeff", "Cinco Mestres guardam pedaços da Chama, cada um no seu canto da savana. Não são inimigos. São provas. Mas a Névoa endureceu todos eles."),
    ("Jeff", "Eu tentei o caminho há muito tempo. Cheguei até o Último Portão e voltei sem um olho e sem a Chama. Desde então, ajudo quem vem depois a não repetir os meus erros."),
    ("Jeff", "Uma coisa você precisa saber: aqui, a força não vem de bater mais. Vem da constância. Cada tarefa que você entrega no prazo lá fora vira fôlego aqui dentro."),
]

REGIOES = {
    1: {
        "chegada": [
            ("Jeff", "As Ruínas do Algoritmo. Antes eram a escola dos construtores: cada pedra numerada, cada coluna no lugar certo."),
            ("Jeff", "Hoje os chacais fazem ninho entre os escombros. Otoniel ainda mora no salão central, refazendo as mesmas contas que a Névoa apaga."),
        ],
        "antes": [
            ("Otoniel", "Você entrou nas minhas ruínas pisando sempre no mesmo lugar. Eu vi."),
            ("Otoniel", "Quem repete o mesmo passo sem pensar está só executando, não resolvendo. Mostre que sabe mudar de caminho."),
        ],
        "depois": [
            ("Otoniel", "Você variou quando precisava. É isso que separa quem decora de quem entende."),
            ("Otoniel", "Leve o primeiro fragmento. A Névoa recua um pouco das ruínas esta noite."),
        ],
    },
    2: {
        "chegada": [
            ("Jeff", "O Observatório Partido. A cúpula rachou no dia em que o eclipse durou três dias."),
            ("Jeff", "Rogério ficou lá dentro calculando quando o sol voltaria. Ele acertou. Mas nunca mais parou de calcular."),
        ],
        "antes": [
            ("Rogério", "Toda luta é uma equação. Eu já sei o resultado desta."),
            ("Rogério", "A cada três movimentos eu fecho a conta. Se você não souber a hora de se proteger, a conta cai sobre você."),
        ],
        "depois": [
            ("Rogério", "Você enxergou o padrão antes de mim. Faz tempo que ninguém me surpreende."),
            ("Rogério", "Pegue o segundo fragmento. E olhe para o céu de vez em quando: as respostas costumam estar lá."),
        ],
    },
    3: {
        "chegada": [
            ("Jeff", "A Floresta de Cristal. As árvores aqui guardam tudo o que veem, e devolvem a luz de um jeito diferente."),
            ("Jeff", "Luan aprende com cada golpe que recebe. Se você insistir sempre na mesma arma, ele vai estar pronto para ela."),
        ],
        "antes": [
            ("Luan", "Interessante. Você tem um estilo. Todos têm."),
            ("Luan", "Me mostre o seu estilo e eu aprendo a me defender dele. Me mostre vários e talvez eu ainda esteja aprendendo quando você vencer."),
        ],
        "depois": [
            ("Luan", "Você mudou mais rápido do que eu consegui aprender. Isso é raro."),
            ("Luan", "O terceiro fragmento é seu. Continue mudando: quem para de aprender é o primeiro que a Névoa alcança."),
        ],
    },
    4: {
        "chegada": [
            ("Jeff", "A Cisterna do Baobá. Aqui embaixo correm as raízes que levam água para a savana inteira."),
            ("Jeff", "Josinaldo protege essas raízes há mais tempo do que eu tenho de vida. A Integridade dele não cede para força bruta. Cede para insistência."),
        ],
        "antes": [
            ("Josinaldo", "Tudo o que sustenta a savana passa por aqui. Não deixo nada atravessar sem verificar."),
            ("Josinaldo", "Bater forte uma vez não adianta. Cada camada só cai com um golpe, e eu refaço o que você quebrar."),
        ],
        "depois": [
            ("Josinaldo", "Golpe a golpe, camada a camada. Foi assim que estas raízes cresceram também."),
            ("Josinaldo", "Leve o quarto fragmento. Lá em cima, Eder espera. Ele vai cobrar tudo o que você aprendeu."),
        ],
    },
    5: {
        "chegada": [
            ("Jeff", "A Escadaria do Juramento. Mil degraus até o Salão, e cada um tem o nome de quem desistiu antes do topo."),
            ("Jeff", "Foi lá em cima que eu perdi. Eder não odeia ninguém. Ele só não deixa passar quem não está pronto para terminar o que começou."),
        ],
        "antes": [
            ("Eder", "Quatro fragmentos. Você chegou mais longe do que a maioria."),
            ("Eder", "Mas chegar não é terminar. A Banca vai pedir lógica, tempo e firmeza, nessa ordem. Se faltar uma, você desce a escadaria."),
            ("Eder", "Mostre que merece reacender a Chama."),
        ],
        "depois": [
            ("Eder", "Qualificação, Defesa, Arguição. Você passou por todas."),
            ("Eder", "A Chama é sua para reacender. Só não se esqueça: a Névoa sempre volta. É por isso que o caminho existe."),
        ],
    },
}

FINAL = [
    ("Jeff", "Olha só para o Baobá. Faz anos que eu não via a Chama tão alta."),
    ("Jeff", "Você fez o que eu não consegui. Mas a Névoa vai voltar mais densa, ela sempre volta. Quando isso acontecer, a savana vai precisar de você de novo."),
]

NOVO_CICLO = [
    ("Jeff", "A Névoa voltou. Mais grossa, mais fria. As feras estão mais fortes e os Mestres, mais duros."),
    ("Jeff", "Você leva tudo o que conquistou: itens, atributos e o que aprendeu. Agora é provar que consegue de novo."),
]

BESTIARIO = {
    "chacal_errante": "Andava em bando pelas ruínas atrás de restos dos construtores. A Névoa espalhou o bando, e cada um agora ataca sozinho, rápido e sem pausa.",
    "javali_poeira": "Cava túneis sob as colunas caídas. Antes de investir, firma as patas e levanta poeira: é a hora de quebrar a carga dele.",
    "hiena_batedora": "Batedora de uma matilha que nunca mais voltou. Quando apanha, foge para o mato e volta curada, a não ser que esteja ferida demais para correr.",
    "abutre_vigia": "Pousa no alto das colunas e mergulha quando você se distrai. Difícil de acertar no chão, mas o vento o derruba.",
    "coruja_eclipse": "Ficou acordada durante o eclipse de três dias e nunca mais dormiu. Desvia de quase tudo, menos do vento.",
    "escorpiao_bronze": "Seu casco tem a cor dos instrumentos do observatório. O veneno continua queimando depois da picada.",
    "babuino_sentinela": "Guardava a porta da cúpula a mando de Rogério. Bate os punhos no chão antes do golpe mais forte.",
    "hiena_matriarca": "Mãe da matilha que a Hiena Batedora perdeu. Quanto mais ferida, mais perigosa fica.",
    "serpente_vidro": "Transparente como os cristais onde se esconde. A mordida deixa um veneno frio que demora a passar.",
    "mariposa_prisma": "Bebe a luz das árvores de cristal e, quando encosta em você, bebe a sua vida também.",
    "leopardo_sombras": "Caça entre os reflexos. Quase impossível de prender, a não ser com o vento, que não tem reflexo.",
    "louva_espelhado": "Imita a postura de quem o ataca. Bater de perto custa caro: parte do golpe volta.",
    "crocodilo_cisterna": "Dorme na água parada da cisterna há décadas. A carapaça segura golpes físicos; sol e água atravessam.",
    "enguia_raiz": "Vive enrolada nas raízes e se alimenta da seiva. Os golpes dela roubam vida.",
    "rinoceronte_guerra": "Josinaldo o treinou para derrubar invasores. Antes de investir, abaixa a cabeça: hora de quebrar os selos.",
    "bufalo_anciao": "O mais velho da cisterna. Para de lutar de tempos em tempos para recuperar o fôlego. Termine antes que ele se recupere.",
    "leao_exilado": "Tentou o Portão e foi recusado. Ficou na escadaria, cada vez mais furioso a cada derrota.",
    "elefante_ancestral": "Guarda os degraus do meio. A memória dele é longa, e a pancada também.",
    "pantera_eclipse": "Ataca em rajadas, três golpes de uma vez. Um bom bloqueio no tempo certo faz toda a diferença.",
    "sombra_juba": "Ninguém sabe se é um leão ou o que restou de um. Devolve parte do que recebe.",
}

CHEFES = {
    "otoniel": "O Arquiteto da Lógica. Desenhou as Ruínas pedra por pedra quando ainda eram escola. A Névoa o prendeu num ciclo de contas sem fim, e agora ele pune qualquer padrão repetido.",
    "rogerio": "O Calculista do Eclipse. Previu o fim do eclipse de três dias e nunca mais deixou de calcular. A cada três rodadas fecha a Equação e cobra o resultado.",
    "luan": "O Oráculo que Aprende. Mora entre os cristais que guardam tudo o que veem. Resiste ao tipo de dano que você mais usa e troca de elemento como quem troca de ideia.",
    "josinaldo": "O Guardião das Raízes. Cuida das veias do Baobá desde antes de Jeff nascer. A Integridade dele só cai com muitos golpes, e volta se você der tempo.",
    "eder": "O Senhor do Último Portão. Não odeia ninguém: só não deixa passar quem não está pronto para terminar o que começou. A Banca dele tem três fases.",
}

DICAS_JEFF = [
    "Antes de equipar, olhe o que o próximo inimigo resiste. O item certo vale mais que dois pontos de atributo.",
    "Selos são o que o inimigo mostra antes de um golpe forte. Quebre todos com o tipo certo de dano e ele perde a vez.",
    "Clique no tempo certo quando o anel fechar: golpe mais forte e dano menor ao bloquear. Se preferir, ligue o tempo automático.",
    "Pontos de atributo se redistribuem de graça. Mude a montagem conforme o inimigo, não por costume.",
    "Seu leão fica mais forte com o XP da Jornada. Entregar no prazo lá fora rende mais do que repetir luta aqui.",
    "Travou num inimigo? Não force. Organize a semana, entregue o que vence, e volte com mais pontos.",
    "Observar não é perder tempo: revela a fraqueza do inimigo e deixa o próximo golpe crítico.",
    "Ímpeto enche a cada golpe acertado. Guarde a habilidade máxima para a hora em que ela decide a luta.",
]

DICA_TRACO = {
    "foge": "Essa foge quando apanha e volta curada. Deixe-a queimando ou sangrando antes de ela fugir.",
    "carga": "Esse prepara golpes fortes. Fique de olho nos selos e leve armas de tipos variados.",
    "esquiva": "Difícil de acertar. Golpes de vento sempre pegam.",
    "veneno": "O veneno continua depois do golpe. Bênção ou cura salvam a luta longa.",
    "carapaca": "A carapaça segura golpes físicos. Sol e água atravessam.",
    "cura": "Ele para para se curar de vez em quando. Dano alto e rápido resolve.",
    "furia": "Fica mais forte quando perde vida. Guarde escudo ou defesa para o fim.",
    "reflete": "Bater de perto devolve dano. Magias e flechas são mais seguras.",
    "drena": "Rouba vida com os golpes. Escudo e defesa no tempo certo seguram ele.",
    "rajada": "Ataca várias vezes por rodada. Defender no tempo certo corta muito do dano.",
}

DICA_CHEFE = {
    "otoniel": "Otoniel pune repetição. Alterne ações e evite usar a mesma coisa duas rodadas seguidas. Defender não conta.",
    "rogerio": "Rogério cobra a conta a cada três rodadas. Leve dano variado para quebrar os selos, ou guarde escudo e bloqueio para a Resolução.",
    "luan": "Luan resiste ao que você mais usa. Monte uma build com tipos de dano diferentes e vá trocando.",
    "josinaldo": "Contra Josinaldo, quantidade de golpes vale mais que força. Garras Gêmeas, Vendaval e Caçada derrubam a Integridade.",
    "eder": "Eder junta tudo: não repita ações no começo, prepare-se para a conta no meio e leve muitos golpes para o fim.",
}


NOMES_REGIOES = {1: "As Ruínas do Algoritmo", 2: "O Observatório Partido", 3: "A Floresta de Cristal",
                 4: "A Cisterna do Baobá", 5: "A Escadaria do Juramento"}
TITULOS_CHEFES = {1: "Otoniel, o Arquiteto da Lógica", 2: "Rogério, o Calculista do Eclipse",
                  3: "Luan, o Oráculo que Aprende", 4: "Josinaldo, o Guardião das Raízes",
                  5: "Eder, o Senhor do Último Portão"}


def falas_da_regiao(numero: int, momento: str) -> list[dict]:
    return [{"quem": q, "texto": t} for q, t in REGIOES[numero][momento]]


def cronicas(vistas: set, vitorias_regioes: set, ciclo_max: int) -> list[dict]:
    lista = [{"chave": "introducao", "titulo": "A Savana de Aurum",
              "falas": [{"quem": q, "texto": t} for q, t in INTRODUCAO]}]
    for n in range(1, 6):
        lista.append({"chave": f"regiao{n}", "titulo": NOMES_REGIOES[n], "falas": falas_da_regiao(n, "chegada")})
        if n in vitorias_regioes:
            lista.append({"chave": f"chefe{n}", "titulo": TITULOS_CHEFES[n],
                          "falas": falas_da_regiao(n, "antes") + falas_da_regiao(n, "depois")})
    if 5 in vitorias_regioes:
        lista.append({"chave": "final", "titulo": "A Chama renasce", "falas": [{"quem": q, "texto": t} for q, t in FINAL]})
    if ciclo_max > 1:
        lista.append({"chave": "ciclo", "titulo": "A Névoa volta", "falas": [{"quem": q, "texto": t} for q, t in NOVO_CICLO]})
    return lista
