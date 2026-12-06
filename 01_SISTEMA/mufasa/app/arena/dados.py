XP_POR_PONTO = 50
PONTOS_DUELO = 40
RODADAS_MAXIMAS = 20
DIAS_ENTRE_CHEFES = 10
DIAS_ENTRE_CHEFES_CICLO = 5
TENTATIVAS_CHEFE_DIA = 1
FORCA_POR_CICLO = 0.25

ATRIBUTOS = ("vida", "mana", "ataque", "defesa", "agilidade", "foco")
POR_PONTO = {"vida": 8, "mana": 4, "ataque": 2, "defesa": 2, "agilidade": 2, "foco": 2}
NOME_ATRIBUTO = {"vida": "Vida", "mana": "Mana", "ataque": "Ataque", "defesa": "Defesa",
                 "agilidade": "Agilidade", "foco": "Foco"}

TIPOS = {
    "corte": ("Corte", "⚔"),
    "impacto": ("Impacto", "◆"),
    "perfuracao": ("Perfuração", "➶"),
    "sol": ("Sol", "☀"),
    "agua": ("Água", "≈"),
    "vento": ("Vento", "✦"),
}
FISICOS = ("corte", "impacto", "perfuracao")
ELEMENTOS = ("sol", "agua", "vento")

TEMPO = {"perfeito": (1.2, 0.65), "bom": (1.0, 0.85), "falhou": (0.85, 1.0)}

CLASSES = {
    "guardiao": {
        "nome": "Guardião da Juba",
        "texto": "Aguenta o que vier e bate firme. Protege mais do que persegue.",
        "base": {"vida": 130, "mana": 50, "ataque": 13, "defesa": 14, "agilidade": 8, "foco": 8},
        "habilidades": ["golpe_juba", "rugido", "muralha", "investida", "juramento", "presa_solar"],
        "maxima": "furia_guardiao",
    },
    "feiticeiro": {
        "nome": "Feiticeiro do Crepúsculo",
        "texto": "Domina sol, água e vento. Frágil, mas decide lutas de longe.",
        "base": {"vida": 90, "mana": 75, "ataque": 7, "defesa": 8, "agilidade": 11, "foco": 16},
        "habilidades": ["chama_crepuscular", "lanca_agua", "vendaval", "veu_lunar", "eclipse", "drenar"],
        "maxima": "chuva_estrelas",
    },
    "cacador": {
        "nome": "Caçador Veloz",
        "texto": "Golpes rápidos, críticos e sangramento. Vence antes de ser alcançado.",
        "base": {"vida": 108, "mana": 50, "ataque": 15, "defesa": 9, "agilidade": 16, "foco": 10},
        "habilidades": ["pulo_certeiro", "garras_rapidas", "flecha_vento", "sangrar", "esquiva", "rastrear"],
        "maxima": "cacada",
    },
    "curandeiro": {
        "nome": "Curandeiro da Savana",
        "texto": "Cura, escudos e desgaste. Ganha as lutas longas.",
        "base": {"vida": 110, "mana": 65, "ataque": 9, "defesa": 11, "agilidade": 10, "foco": 13},
        "habilidades": ["cura_oasis", "raiz", "espinhos", "agua_viva", "bencao", "sol_meio_dia"],
        "maxima": "chuva_oasis",
    },
}

HABILIDADES = {
    "golpe_juba": {"nome": "Golpe de Juba", "custo": 8, "tipo": "impacto", "escala": "ataque", "poder": 1.4,
                   "texto": "Pancada pesada de impacto."},
    "rugido": {"nome": "Rugido", "custo": 10, "atordoar": 0.35, "enfraquecer": 2,
               "texto": "Pode atordoar e reduz o ataque do inimigo em 20% por 2 rodadas."},
    "muralha": {"nome": "Muralha de Juba", "custo": 12, "escudo": ("defesa", 1.8, 10),
                "texto": "Escudo que absorve dano."},
    "investida": {"nome": "Investida", "custo": 14, "tipo": "impacto", "escala": "ataque", "poder": 1.9, "recarga": 2,
                  "texto": "Golpe muito forte. Recarga de 2 rodadas."},
    "juramento": {"nome": "Juramento", "custo": 15, "cura_pct": 0.25, "texto": "Recupera 25% da vida."},
    "presa_solar": {"nome": "Presa Solar", "custo": 10, "tipo": "sol", "escala": "ataque", "poder": 1.65,
                    "texto": "Mordida de sol, boa contra quem resiste a golpes físicos."},
    "furia_guardiao": {"nome": "Fúria do Guardião", "maxima": True, "tipo": "impacto", "escala": "ataque",
                       "poder": 2.6, "escudo": ("defesa", 2.0, 15), "texto": "Golpe devastador e escudo."},
    "chama_crepuscular": {"nome": "Chama Crepuscular", "custo": 12, "tipo": "sol", "escala": "foco", "poder": 1.15,
                          "queimar": 3, "texto": "Fogo que queima por 3 rodadas."},
    "lanca_agua": {"nome": "Lança d'Água", "custo": 10, "tipo": "agua", "escala": "foco", "poder": 1.75,
                   "texto": "Jato de água concentrado."},
    "vendaval": {"nome": "Vendaval", "custo": 14, "tipo": "vento", "escala": "foco", "poder": 0.5, "golpes": 3,
                 "texto": "Três golpes de vento. Quebra selos e escudos."},
    "veu_lunar": {"nome": "Véu Lunar", "custo": 12, "escudo": ("foco", 1.7, 10), "texto": "Escudo de luz."},
    "eclipse": {"nome": "Eclipse", "custo": 20, "tipo": "agua", "escala": "foco", "poder": 2.5, "recarga": 3,
                "texto": "O golpe mais forte do feiticeiro. Recarga de 3 rodadas."},
    "drenar": {"nome": "Drenar", "custo": 12, "tipo": "vento", "escala": "foco", "poder": 1.2, "roubo": 0.5,
               "texto": "Dano de vento que recupera metade do dano causado."},
    "chuva_estrelas": {"nome": "Chuva de Estrelas", "maxima": True, "tipo": "sol", "escala": "foco", "poder": 0.95,
                       "golpes": 4, "texto": "Quatro golpes de sol."},
    "pulo_certeiro": {"nome": "Pulo Certeiro", "custo": 12, "tipo": "perfuracao", "escala": "ataque", "poder": 1.4,
                      "critico": True, "recarga": 2, "texto": "Crítico garantido. Recarga de 2 rodadas."},
    "garras_rapidas": {"nome": "Garras Rápidas", "custo": 8, "tipo": "corte", "escala": "ataque", "poder": 0.7,
                       "golpes": 2, "texto": "Dois cortes rápidos."},
    "flecha_vento": {"nome": "Flecha de Vento", "custo": 8, "tipo": "vento", "escala": "ataque", "poder": 1.35,
                     "texto": "Disparo de vento."},
    "sangrar": {"nome": "Sangrar", "custo": 10, "tipo": "corte", "escala": "ataque", "poder": 0.85, "sangrar": 3,
                "texto": "Corte que sangra por 3 rodadas."},
    "esquiva": {"nome": "Passo de Sombra", "custo": 8, "esquiva": 2, "preparar": True,
                "texto": "+50% de esquiva por 2 rodadas e o próximo golpe é crítico."},
    "rastrear": {"nome": "Rastrear", "custo": 8, "marca": 3, "tipo": "perfuracao", "escala": "ataque", "poder": 0.8,
                 "texto": "Golpe leve que marca o alvo: ele recebe 25% a mais de dano por 3 rodadas."},
    "cacada": {"nome": "Caçada", "maxima": True, "tipo": "perfuracao", "escala": "ataque", "poder": 0.85,
               "golpes": 4, "texto": "Quatro golpes certeiros."},
    "cura_oasis": {"nome": "Cura do Oásis", "custo": 14, "cura": ("foco", 2.1), "texto": "Recupera muita vida."},
    "raiz": {"nome": "Raiz que Prende", "custo": 10, "tipo": "impacto", "escala": "foco", "poder": 1.2,
             "atordoar": 0.3, "texto": "Dano de impacto que pode atordoar."},
    "espinhos": {"nome": "Espinhos", "custo": 12, "escudo": ("foco", 1.6, 10), "refletir": 3,
                 "texto": "Escudo que devolve 30% do dano físico por 3 rodadas."},
    "agua_viva": {"nome": "Água Viva", "custo": 12, "tipo": "agua", "escala": "foco", "poder": 1.5, "roubo": 0.3,
                  "texto": "Dano de água que cura 30% do dano causado."},
    "bencao": {"nome": "Bênção", "custo": 10, "purificar": True, "regenerar": 3, "cura_pct": 0.12,
               "texto": "Recupera 12% da vida, remove queimadura, sangramento e enfraquecimento e regenera por 3 rodadas."},
    "sol_meio_dia": {"nome": "Sol do Meio-Dia", "custo": 12, "tipo": "sol", "escala": "foco", "poder": 1.1,
                     "queimar": 3, "texto": "Sol que queima por 3 rodadas."},
    "chuva_oasis": {"nome": "Chuva do Oásis", "maxima": True, "tipo": "agua", "escala": "foco", "poder": 1.5,
                    "cura_pct": 0.35, "texto": "Recupera 35% da vida e causa dano de água."},
}

ESPACOS = {"arma": "Arma", "armadura": "Armadura", "colar": "Colar", "brincos": "Brincos", "anel": "Anel"}

ITENS = {
    "arco_junco": {"espaco": "arma", "nome": "Arco de Junco", "tipo": "perfuracao", "mod": {"ataque": 4, "vida": -10},
                   "efeito": "perfura", "texto": "Ignora 30% da defesa do alvo. Bom contra armaduras pesadas."},
    "lamina_obsidiana": {"espaco": "arma", "nome": "Lâmina de Obsidiana", "tipo": "corte",
                         "mod": {"ataque": 5, "defesa": -4}, "efeito": "sangra_critico",
                         "texto": "Crítico causa sangramento por 2 rodadas."},
    "cajado_baoba": {"espaco": "arma", "nome": "Cajado de Baobá", "tipo": "impacto", "mod": {"foco": 4, "ataque": -2},
                     "efeito": "mana_barata", "texto": "Habilidades custam 20% menos mana."},
    "lanca_horizonte": {"espaco": "arma", "nome": "Lança do Horizonte", "tipo": "perfuracao",
                        "mod": {"ataque": 3, "vida": -5}, "efeito": "primeiro",
                        "texto": "Sempre age primeiro na 1ª rodada, com 30% a mais de dano."},
    "martelo_pedra_sol": {"espaco": "arma", "nome": "Martelo de Pedra-Sol", "tipo": "impacto",
                          "mod": {"ataque": 5, "agilidade": -3}, "efeito": "atordoa",
                          "texto": "O ataque básico tem 20% de chance de atordoar."},
    "garras_gemeas": {"espaco": "arma", "nome": "Garras Gêmeas", "tipo": "corte", "mod": {"ataque": 2, "defesa": -1},
                      "efeito": "duplo", "texto": "O ataque básico dá dois golpes de 60%. Quebra selos e escudos."},
    "couraca_rinoceronte": {"espaco": "armadura", "nome": "Couraça de Rinoceronte",
                            "mod": {"defesa": 10, "agilidade": -4}, "efeito": "ultimo",
                            "texto": "Muita defesa, mas age sempre por último."},
    "manto_areia": {"espaco": "armadura", "nome": "Manto de Areia", "mod": {"agilidade": 3, "defesa": -2},
                    "efeito": "esquiva", "texto": "+12% de esquiva."},
    "cota_escamas": {"espaco": "armadura", "nome": "Cota de Escamas", "mod": {"defesa": 3, "mana": -10},
                     "efeito": "reflete", "texto": "Devolve 15% do dano físico recebido."},
    "tunica_eclipse": {"espaco": "armadura", "nome": "Túnica do Eclipse", "mod": {"mana": 15, "defesa": -2},
                       "efeito": "anti_magia", "texto": "Recebe 25% menos dano de sol, água e vento e 10% mais de golpes."},
    "peitoral_bronze": {"espaco": "armadura", "nome": "Peitoral de Bronze", "mod": {"defesa": 2, "vida": 10},
                        "efeito": None, "texto": "Equilibrado, sem efeito especial."},
    "colar_presas": {"espaco": "colar", "nome": "Colar de Presas", "mod": {"foco": -2},
                     "efeito": "desespero", "texto": "+25% de dano com a vida abaixo de 50%."},
    "amuleto_oasis": {"espaco": "colar", "nome": "Amuleto do Oásis", "mod": {"ataque": -4},
                      "efeito": "regenera", "texto": "Recupera 3% da vida por rodada."},
    "pingente_lunar": {"espaco": "colar", "nome": "Pingente Lunar", "mod": {"vida": -6},
                       "efeito": "mana_extra", "texto": "Recupera 8 de mana por rodada."},
    "colar_juramento": {"espaco": "colar", "nome": "Colar do Juramento", "mod": {},
                        "efeito": "imune", "texto": "Imune a atordoamento."},
    "brinco_ambar": {"espaco": "brincos", "nome": "Brinco de Âmbar", "mod": {}, "efeito": "resiste_sol",
                     "texto": "Recebe 30% menos dano de sol."},
    "brinco_safira": {"espaco": "brincos", "nome": "Brinco de Safira", "mod": {}, "efeito": "resiste_agua",
                      "texto": "Recebe 30% menos dano de água."},
    "brinco_pena": {"espaco": "brincos", "nome": "Brinco de Pena", "mod": {}, "efeito": "resiste_vento",
                    "texto": "Recebe 30% menos dano de vento."},
    "brinco_eco": {"espaco": "brincos", "nome": "Brinco do Eco", "mod": {"mana": -10}, "efeito": "eco",
                   "texto": "20% de chance de repetir a habilidade com metade da força."},
    "anel_sangue": {"espaco": "anel", "nome": "Anel do Sangue", "mod": {"defesa": -2}, "efeito": "roubo",
                    "texto": "Recupera 12% do dano causado."},
    "anel_prudencia": {"espaco": "anel", "nome": "Anel da Prudência", "mod": {"ataque": -1}, "efeito": "primeiro_golpe",
                       "texto": "O primeiro golpe recebido na luta causa metade do dano."},
    "anel_impeto": {"espaco": "anel", "nome": "Anel do Ímpeto", "mod": {"agilidade": 3, "vida": -8},
                    "efeito": "impeto", "texto": "Ganha ímpeto 25% mais rápido."},
    "anel_brasa": {"espaco": "anel", "nome": "Anel da Brasa", "mod": {"defesa": -1}, "efeito": "brasa",
                   "texto": "Queimaduras e sangramentos duram 1 rodada a mais e ferem 20% mais."},
    "anel_equilibrio": {"espaco": "anel", "nome": "Anel do Equilíbrio", "mod": {"ataque": 1, "defesa": 1},
                        "efeito": None, "texto": "Equilibrado, sem efeito especial."},
}

INICIAIS = {"arco_junco", "lamina_obsidiana", "cajado_baoba", "couraca_rinoceronte", "manto_areia",
            "peitoral_bronze", "colar_presas", "amuleto_oasis", "brinco_ambar", "brinco_safira",
            "anel_sangue", "anel_equilibrio"}
LIBERA_POR_ETAPA = {
    (1, 2): "lanca_horizonte", (1, 4): "colar_juramento", (1, 5): "cota_escamas",
    (2, 2): "brinco_pena", (2, 4): "anel_prudencia", (2, 5): "martelo_pedra_sol",
    (3, 2): "pingente_lunar", (3, 4): "tunica_eclipse", (3, 5): "garras_gemeas",
    (4, 2): "anel_brasa", (4, 4): "anel_impeto", (4, 5): "brinco_eco",
}

MONTAGEM_INICIAL = {
    "classe": "cacador",
    "atributos": {a: 0 for a in ATRIBUTOS},
    "equipamento": {"arma": "arco_junco", "armadura": "peitoral_bronze", "colar": "amuleto_oasis",
                    "brincos": "brinco_ambar", "anel": "anel_equilibrio"},
    "habilidades": ["pulo_certeiro", "garras_rapidas", "sangrar"],
}

TRACOS = {
    "foge": "Foge com pouca vida e volta curado. Queimadura ou sangramento impedem a fuga.",
    "carga": "Prepara um golpe forte com selos. Quebre os selos para cancelar.",
    "esquiva": "Difícil de acertar. Golpes de vento sempre acertam.",
    "veneno": "Envenena: o dano continua nas rodadas seguintes.",
    "carapaca": "Carapaça que reduz golpes físicos. Sol e água atravessam.",
    "cura": "Recupera vida a cada 3 rodadas.",
    "furia": "Fica mais forte quando perde vida.",
    "reflete": "Devolve parte do dano de quem bate de perto.",
    "drena": "Rouba vida com os golpes.",
    "rajada": "Ataca várias vezes por rodada.",
}

REGIOES = [
    {"numero": 1, "nome": "Ruínas do Algoritmo", "chefe": "otoniel", "pontos": [0, 3, 6, 9, 12],
     "materias": ["Lógica de Programação", "Algoritmos e Programação I", "Algoritmos e Programação II",
                  "Estruturas de Dados", "Programação Orientada a Objetos", "Análise de Algoritmos",
                  "Python para Ciência de Dados", "Engenharia de Software"],
     "area": "Programação", "preparo": 12, "paleta": ("#2b2620", "#5b4f3e", "#a8956f"),
     "inimigos": [
         {"id": "chacal_errante", "nome": "Chacal Errante", "forma": "canideo", "tipo": "corte",
          "fraqueza": "sol", "resiste": None, "traco": "rajada", "mult": 0.85},
         {"id": "javali_poeira", "nome": "Javali da Poeira", "forma": "javali", "tipo": "impacto",
          "fraqueza": "perfuracao", "resiste": "impacto", "traco": "carga", "mult": 0.95},
         {"id": "hiena_batedora", "nome": "Hiena Batedora", "forma": "canideo", "tipo": "corte",
          "fraqueza": "agua", "resiste": None, "traco": "foge", "mult": 1.0},
         {"id": "abutre_vigia", "nome": "Abutre Vigia", "forma": "ave", "tipo": "perfuracao",
          "fraqueza": "vento", "resiste": "corte", "traco": "esquiva", "mult": 1.0},
     ]},
    {"numero": 2, "nome": "Observatório Partido", "chefe": "rogerio", "pontos": [14, 17, 20, 23, 26],
     "materias": ["Cálculo I", "Cálculo II", "Álgebra Linear", "Matemática Discreta", "Probabilidade e Estatística",
                  "Estatística Aplicada", "Otimização"],
     "area": "Matemática", "preparo": 24, "paleta": ("#1d2230", "#3e4660", "#8b93b0"),
     "inimigos": [
         {"id": "coruja_eclipse", "nome": "Coruja do Eclipse", "forma": "ave", "tipo": "vento",
          "fraqueza": "sol", "resiste": "vento", "traco": "esquiva", "mult": 0.9},
         {"id": "escorpiao_bronze", "nome": "Escorpião de Bronze", "forma": "escorpiao", "tipo": "perfuracao",
          "fraqueza": "agua", "resiste": "corte", "traco": "veneno", "mult": 0.95},
         {"id": "babuino_sentinela", "nome": "Babuíno Sentinela", "forma": "primata", "tipo": "impacto",
          "fraqueza": "corte", "resiste": None, "traco": "carga", "mult": 1.0},
         {"id": "hiena_matriarca", "nome": "Hiena Matriarca", "forma": "canideo", "tipo": "corte",
          "fraqueza": "vento", "resiste": "impacto", "traco": "furia", "mult": 1.05},
     ]},
    {"numero": 3, "nome": "Floresta de Cristal", "chefe": "luan", "pontos": [28, 31, 34, 37, 40],
     "materias": ["Fundamentos de Inteligência Artificial", "Aprendizado de Máquina I", "Aprendizado de Máquina II",
                  "Redes Neurais", "Aprendizado Profundo", "Aprendizado por Reforço",
                  "Processamento de Linguagem Natural", "Visão Computacional", "IA Generativa",
                  "Sistemas Multiagentes", "Robótica Inteligente", "Tópicos Avançados em IA"],
     "area": "Inteligência Artificial", "preparo": 36, "paleta": ("#14262a", "#2f5257", "#86b3b0"),
     "inimigos": [
         {"id": "serpente_vidro", "nome": "Serpente de Vidro", "forma": "serpente", "tipo": "agua",
          "fraqueza": "impacto", "resiste": "perfuracao", "traco": "veneno", "mult": 0.9},
         {"id": "mariposa_prisma", "nome": "Mariposa Prismática", "forma": "inseto", "tipo": "sol",
          "fraqueza": "vento", "resiste": "sol", "traco": "drena", "mult": 0.95},
         {"id": "leopardo_sombras", "nome": "Leopardo das Sombras", "forma": "felino", "tipo": "corte",
          "fraqueza": "sol", "resiste": "corte", "traco": "esquiva", "mult": 1.0},
         {"id": "louva_espelhado", "nome": "Louva-a-deus Espelhado", "forma": "inseto", "tipo": "corte",
          "fraqueza": "impacto", "resiste": None, "traco": "reflete", "mult": 1.05},
     ]},
    {"numero": 4, "nome": "Cisterna do Baobá", "chefe": "josinaldo", "pontos": [42, 45, 48, 51, 54],
     "materias": ["Banco de Dados", "Banco de Dados Não Relacional", "Big Data", "Engenharia de Dados",
                  "Mineração de Dados", "Visualização de Dados", "Arquitetura de Computadores",
                  "Sistemas Operacionais", "Redes de Computadores", "Computação em Nuvem", "MLOps",
                  "Segurança e Privacidade de Dados"],
     "area": "Dados e infraestrutura", "preparo": 48, "paleta": ("#1b2420", "#36483d", "#8fa392"),
     "inimigos": [
         {"id": "crocodilo_cisterna", "nome": "Crocodilo da Cisterna", "forma": "crocodilo", "tipo": "perfuracao",
          "fraqueza": "sol", "resiste": "impacto", "traco": "carapaca", "mult": 0.95},
         {"id": "enguia_raiz", "nome": "Enguia de Raiz", "forma": "serpente", "tipo": "agua",
          "fraqueza": "vento", "resiste": "agua", "traco": "drena", "mult": 0.95},
         {"id": "rinoceronte_guerra", "nome": "Rinoceronte de Guerra", "forma": "bovino", "tipo": "impacto",
          "fraqueza": "agua", "resiste": "corte", "traco": "carga", "mult": 1.0},
         {"id": "bufalo_anciao", "nome": "Búfalo Ancião", "forma": "bovino", "tipo": "impacto",
          "fraqueza": "perfuracao", "resiste": None, "traco": "cura", "mult": 1.05},
     ]},
    {"numero": 5, "nome": "Escadaria do Juramento", "chefe": "eder", "pontos": [56, 59, 62, 65, 68],
     "materias": ["Trabalho de Conclusão de Curso I", "Trabalho de Conclusão de Curso II", "Estágio Supervisionado",
                  "Metodologia Científica", "Gestão de Projetos de IA", "Interação Humano-IA",
                  "Comunicação e Ética em Tecnologia", "Ética e Regulação em IA", "Empreendedorismo em Tecnologia"],
     "area": "Projeto e profissão", "preparo": 60, "paleta": ("#24191a", "#4d3433", "#b39486"),
     "inimigos": [
         {"id": "leao_exilado", "nome": "Leão Exilado", "forma": "felino", "tipo": "corte",
          "fraqueza": "agua", "resiste": "corte", "traco": "furia", "mult": 0.95},
         {"id": "elefante_ancestral", "nome": "Elefante Ancestral", "forma": "elefante", "tipo": "impacto",
          "fraqueza": "perfuracao", "resiste": "impacto", "traco": "carga", "mult": 1.0},
         {"id": "pantera_eclipse", "nome": "Pantera do Eclipse", "forma": "felino", "tipo": "vento",
          "fraqueza": "sol", "resiste": "vento", "traco": "rajada", "mult": 1.0},
         {"id": "sombra_juba", "nome": "Sombra da Juba", "forma": "felino", "tipo": "sol",
          "fraqueza": "agua", "resiste": "sol", "traco": "reflete", "mult": 1.05},
     ]},
]

CHEFES = {
    "otoniel": {"nome": "Otoniel", "titulo": "o Arquiteto da Lógica", "tipo": "corte", "fraqueza": "vento",
                "resiste": None, "mecanica": "padroes", "vida": 4.2, "ataque": 0.75, "rodadas": 30, "regiao": 1,
                "aviso": "Lê padrões: repetir a mesma ação na rodada seguinte faz o golpe voltar contra você."},
    "rogerio": {"nome": "Rogério", "titulo": "o Calculista do Eclipse", "tipo": "sol", "fraqueza": "agua",
                "resiste": "sol", "mecanica": "equacao", "vida": 2.7, "ataque": 1.05, "regiao": 2,
                "aviso": "Monta a Equação e, a cada 3 rodadas, cobra a conta com um golpe enorme. Quebre os selos ou defenda no tempo certo."},
    "luan": {"nome": "Luan", "titulo": "o Oráculo que Aprende", "tipo": "agua", "fraqueza": None,
             "resiste": None, "mecanica": "aprende", "vida": 2.8, "ataque": 1.1, "regiao": 3,
             "aviso": "Aprende com você: passa a resistir ao tipo de dano que você mais usa e troca de elemento a cada 2 rodadas."},
    "josinaldo": {"nome": "Josinaldo", "titulo": "o Guardião das Raízes", "tipo": "impacto", "fraqueza": "sol",
                  "resiste": "impacto", "mecanica": "integridade", "vida": 2.8, "ataque": 1.1, "regiao": 4,
                  "aviso": "Protegido pela Integridade: cada golpe tira uma camada, não importa a força. Muitos golpes por rodada vencem a muralha."},
    "eder": {"nome": "Eder", "titulo": "o Senhor do Último Portão", "tipo": "vento", "fraqueza": None,
             "resiste": None, "mecanica": "banca", "vida": 3.4, "ataque": 1.15, "regiao": 5,
             "aviso": "A Banca tem três fases: Qualificação, Defesa e Arguição. Cada uma cobra o que os outros Mestres ensinaram."},
}

CONQUISTA_CHEFE = {
    "otoniel": ("ARENA_OTONIEL", "Lógica afiada", "Venceu Otoniel, o Arquiteto da Lógica, na Arena da Savana."),
    "rogerio": ("ARENA_ROGERIO", "Conta fechada", "Venceu Rogério, o Calculista do Eclipse, na Arena da Savana."),
    "luan": ("ARENA_LUAN", "Mente que aprende", "Venceu Luan, o Oráculo que Aprende, na Arena da Savana."),
    "josinaldo": ("ARENA_JOSINALDO", "Raízes firmes", "Venceu Josinaldo, o Guardião das Raízes, na Arena da Savana."),
    "eder": ("ARENA_EDER", "Portão aberto", "Venceu Eder, o Senhor do Último Portão. A Chama renasceu."),
}

AJUSTE = {
    "1.1": 1.249,
    "1.2": 1.319,
    "1.3": 1.146,
    "1.4": 0.974,
    "1.5": 0.723,
    "2.1": 0.881,
    "2.2": 0.771,
    "2.3": 0.809,
    "2.4": 0.759,
    "2.5": 0.588,
    "3.1": 0.665,
    "3.2": 0.765,
    "3.3": 0.645,
    "3.4": 0.625,
    "3.5": 0.568,
    "4.1": 0.586,
    "4.2": 0.655,
    "4.3": 0.61,
    "4.4": 0.643,
    "4.5": 0.372,
    "5.1": 0.531,
    "5.2": 0.561,
    "5.3": 0.492,
    "5.4": 0.561,
    "5.5": 0.473,
}

TITULO_CICLO = {2: "Portador da Chama", 3: "Chama Renascida", 4: "Chama Eterna"}


def regiao(numero: int) -> dict:
    return REGIOES[numero - 1]


def area_de(nome_materia: str) -> int | None:
    for r in REGIOES:
        if nome_materia in r["materias"]:
            return r["numero"]
    return None

PONTOS_DEMO = 80
VIDA_CHEFE_DEMO = 4.0
KIT_DEMO = {
    1: {"classe": "cacador", "habilidades": ["flecha_vento", "pulo_certeiro", "garras_rapidas"],
        "equipamento": {"arma": "garras_gemeas", "armadura": "cota_escamas", "colar": "colar_presas",
                        "brincos": "brinco_eco", "anel": "anel_sangue"},
        "atributos": {"vida": 28, "mana": 6, "ataque": 26, "defesa": 14, "agilidade": 6, "foco": 0}},
    2: {"classe": "feiticeiro", "habilidades": ["lanca_agua", "vendaval", "eclipse"],
        "equipamento": {"arma": "cajado_baoba", "armadura": "tunica_eclipse", "colar": "pingente_lunar",
                        "brincos": "brinco_ambar", "anel": "anel_prudencia"},
        "atributos": {"vida": 30, "mana": 8, "ataque": 0, "defesa": 14, "agilidade": 0, "foco": 28}},
    3: {"classe": "feiticeiro", "habilidades": ["chama_crepuscular", "lanca_agua", "vendaval"],
        "equipamento": {"arma": "cajado_baoba", "armadura": "tunica_eclipse", "colar": "amuleto_oasis",
                        "brincos": "brinco_safira", "anel": "anel_sangue"},
        "atributos": {"vida": 30, "mana": 8, "ataque": 0, "defesa": 14, "agilidade": 0, "foco": 28}},
    4: {"classe": "cacador", "habilidades": ["garras_rapidas", "sangrar", "rastrear"],
        "equipamento": {"arma": "garras_gemeas", "armadura": "couraca_rinoceronte", "colar": "colar_presas",
                        "brincos": "brinco_eco", "anel": "anel_sangue"},
        "atributos": {"vida": 28, "mana": 6, "ataque": 30, "defesa": 16, "agilidade": 0, "foco": 0}},
    5: {"classe": "guardiao", "habilidades": ["golpe_juba", "investida", "juramento"],
        "equipamento": {"arma": "garras_gemeas", "armadura": "peitoral_bronze", "colar": "amuleto_oasis",
                        "brincos": "brinco_pena", "anel": "anel_sangue"},
        "atributos": {"vida": 30, "mana": 6, "ataque": 28, "defesa": 16, "agilidade": 0, "foco": 0}},
}
