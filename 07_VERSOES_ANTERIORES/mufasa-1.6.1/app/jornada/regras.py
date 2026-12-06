from dataclasses import dataclass, field
from datetime import date, timedelta

VERSAO_REGRAS = 1
TETO_DIARIO = 150
PATAS_POR_MES = 2

XP = {
    "ENTREGA_NO_PRAZO": 20,
    "ENTREGA_ANTECIPADA": 10,
    "ENTREGA_ATRASADA": 5,
    "SEMANA_PRESENCA": 30,
    "SEMANA_ABERTA": 5,
    "ATENDIMENTO": 25,
    "MISSAO": 40,
    "MISSAO_PLANEJAR": 20,
    "CONQUISTA": 50,
}

TABELA_XP = [
    ("Entregar uma atividade no prazo", XP["ENTREGA_NO_PRAZO"]),
    ("Entregar com 2 dias ou mais de antecedência", XP["ENTREGA_ANTECIPADA"]),
    ("Entregar atrasada, mas entregar", XP["ENTREGA_ATRASADA"]),
    ("Fechar a semana com frequência em dia em todas as disciplinas", XP["SEMANA_PRESENCA"]),
    ("Abrir “Minha semana” e ver o que vence", XP["SEMANA_ABERTA"]),
    ("Comparecer a um atendimento com o apoio", XP["ATENDIMENTO"]),
    ("Completar uma missão da semana", XP["MISSAO"]),
    ("Ganhar uma conquista", XP["CONQUISTA"]),
]

NIVEIS = [
    (1, "Filhote", 0, "Todo rei começou assim: curioso e cheio de energia."),
    (2, "Jovem Leão", 300, "Já conhece o caminho e não deixa as entregas para depois."),
    (3, "Caçador", 800, "Planeja a semana e chega antes do prazo."),
    (4, "Guardião", 1500, "Constante, organizado e exemplo para a alcateia."),
    (5, "Rei da Savana", 2500, "O topo da jornada. Disciplina de quem cuida do próprio futuro."),
]

SEM_TETO = {"CONQUISTA", "MISSAO"}

PROTEGE_OFENSIVA = {"FINANCEIRA", "TRABALHO", "SAUDE", "FAMILIAR", "TRANSPORTE"}

CONQUISTAS = {
    "PRIMEIRO_PASSO": ("Primeiro passo", "Ganhou o primeiro XP da jornada.", "pegada"),
    "SEMANA_PERFEITA": ("Semana perfeita", "Entregou tudo da semana no prazo.", "estrela"),
    "MES_PERFEITO": ("Mês perfeito", "Quatro semanas seguidas com tudo no prazo.", "coroa"),
    "MADRUGADOR": ("Madrugador", "Entregou 5 atividades com 2 dias ou mais de antecedência.", "sol"),
    "VOLTOU_COM_TUDO": ("Voltou com tudo", "Depois de uma semana difícil, fechou duas semanas perfeitas seguidas.", "raio"),
    "PEDIU_AJUDA": ("Pediu ajuda", "Marcou um atendimento com o apoio. Pedir ajuda é coisa de quem é forte.", "coracao"),
    "PRESENCA_DE_FERRO": ("Presença de ferro", "Quatro semanas com a frequência em dia.", "escudo"),
    "RUGIDO_CONSTANTE": ("Rugido constante", "Chegou a 8 semanas de ofensiva.", "chama"),
    "PLANEJADOR": ("Planejador", "Abriu “Minha semana” em 4 semanas diferentes.", "mapa"),
    "ALCATEIA": ("Alcateia", "Uma turma sua passou de 85% de entregas no prazo em um mês. Conquista de todos.", "alcateia"),
    "ARENA_OTONIEL": ("Lógica afiada", "Venceu Otoniel, o Arquiteto da Lógica, na Arena da Savana.", "escudo"),
    "ARENA_ROGERIO": ("Conta fechada", "Venceu Rogério, o Calculista do Eclipse, na Arena da Savana.", "escudo"),
    "ARENA_LUAN": ("Mente que aprende", "Venceu Luan, o Oráculo que Aprende, na Arena da Savana.", "escudo"),
    "ARENA_JOSINALDO": ("Raízes firmes", "Venceu Josinaldo, o Guardião das Raízes, na Arena da Savana.", "escudo"),
    "ARENA_EDER": ("Portão aberto", "Venceu Eder, o Senhor do Último Portão. A Chama renasceu.", "chama"),
    "ARENA_CICLO2": ("Portador da Chama", "Concluiu o segundo ciclo da Arena da Savana.", "coroa"),
    "ARENA_CICLO3": ("Chama renascida", "Concluiu o terceiro ciclo da Arena da Savana.", "coroa"),
}

CATEGORIAS_VISUAL = {
    "juba": "Cor da juba",
    "acessorio": "Acessório",
    "moldura": "Moldura",
    "fundo": "Fundo",
    "titulo": "Título",
}

COSMETICOS = {
    "juba": [
        ("dourada", "Dourada", None),
        ("caramelo", "Caramelo", None),
        ("canela", "Canela", ("nivel", 2)),
        ("noite", "Noite", ("nivel", 3)),
        ("fogo", "Fogo", ("ofensiva", 4)),
        ("aurora", "Aurora", ("conquista", "MES_PERFEITO")),
        ("neve", "Neve real", ("nivel", 5)),
    ],
    "acessorio": [
        ("nenhum", "Nenhum", None),
        ("capelo", "Capelo de formatura", None),
        ("oculos", "Óculos de estudo", ("nivel", 2)),
        ("flor", "Flor do cuidado", ("conquista", "PEDIU_AJUDA")),
        ("faixa", "Faixa de herói", ("conquista", "VOLTOU_COM_TUDO")),
        ("fone", "Fone de foco", ("conquista", "PRESENCA_DE_FERRO")),
        ("coroa", "Coroa", ("nivel", 5)),
    ],
    "moldura": [
        ("simples", "Simples", None),
        ("bronze", "Bronze", ("nivel", 2)),
        ("prata", "Prata", ("nivel", 3)),
        ("ouro", "Ouro", ("nivel", 4)),
        ("chamas", "Chamas", ("conquista", "RUGIDO_CONSTANTE")),
        ("real", "Real", ("nivel", 5)),
        ("obsidiana", "Obsidiana do Portão", ("conquista", "ARENA_EDER")),
    ],
    "fundo": [
        ("creme", "Creme", None),
        ("savana", "Savana ao pôr do sol", ("nivel", 2)),
        ("manha", "Manhã clara", ("conquista", "MADRUGADOR")),
        ("noite", "Noite estrelada", ("nivel", 4)),
        ("aurora", "Céu de aurora", ("conquista", "MES_PERFEITO")),
    ],
    "titulo": [
        ("nivel", "Nome do nível", None),
        ("curioso", "Curioso", None),
        ("pontual", "Pontual", ("conquista", "SEMANA_PERFEITA")),
        ("madrugador", "Madrugador", ("conquista", "MADRUGADOR")),
        ("coracao_valente", "Coração valente", ("conquista", "PEDIU_AJUDA")),
        ("incansavel", "Incansável", ("conquista", "RUGIDO_CONSTANTE")),
        ("estrategista", "Estrategista", ("conquista", "PLANEJADOR")),
        ("alcateia", "Alcateia unida", ("conquista", "ALCATEIA")),
        ("lenda", "Lenda da savana", ("nivel", 5)),
        ("aprendiz_logica", "Aprendiz da Lógica", ("conquista", "ARENA_OTONIEL")),
        ("calculista", "Calculista", ("conquista", "ARENA_ROGERIO")),
        ("oraculo", "Mente de cristal", ("conquista", "ARENA_LUAN")),
        ("guardiao_raizes", "Guardião das raízes", ("conquista", "ARENA_JOSINALDO")),
        ("portador_chama", "Portador da Chama", ("conquista", "ARENA_EDER")),
        ("chama_renascida", "Chama renascida", ("conquista", "ARENA_CICLO2")),
        ("chama_eterna", "Chama eterna", ("conquista", "ARENA_CICLO3")),
    ],
}

VISUAL_PADRAO = {"juba": "dourada", "acessorio": "capelo", "moldura": "simples", "fundo": "creme", "titulo": "nivel"}

DIAS = ["segunda", "terça", "quarta", "quinta", "sexta", "sábado", "domingo"]


@dataclass
class Evento:
    chave: str
    tipo: str
    xp: int
    descricao: str
    data: date


@dataclass
class Semana:
    inicio: date
    situacao: str
    prazos: int = 0
    no_prazo: int = 0


@dataclass
class Ofensiva:
    atual: int = 0
    melhor: int = 0
    patas_restantes: int = PATAS_POR_MES
    semanas: list = field(default_factory=list)


def segunda(dia: date) -> date:
    return dia - timedelta(days=dia.weekday())


def data_curta(dia: date) -> str:
    return f"{DIAS[dia.weekday()]}, {dia.day:02d}/{dia.month:02d}"


def nivel_de(xp: int) -> dict:
    atual = NIVEIS[0]
    for n in NIVEIS:
        if xp >= n[2]:
            atual = n
    proximo = next((n for n in NIVEIS if n[0] == atual[0] + 1), None)
    faixa = (proximo[2] - atual[2]) if proximo else 0
    andado = xp - atual[2]
    return {
        "numero": atual[0], "nome": atual[1], "descricao": atual[3], "xp_inicio": atual[2],
        "proximo": proximo[1] if proximo else None, "xp_proximo": proximo[2] if proximo else None,
        "falta": (proximo[2] - xp) if proximo else 0,
        "progresso": 1.0 if not proximo else round(min(1.0, andado / faixa), 4),
    }


def temporada(dia: date) -> tuple[str, date, date]:
    if dia.month <= 6:
        return f"{dia.year}/1", date(dia.year, 1, 1), date(dia.year, 6, 30)
    return f"{dia.year}/2", date(dia.year, 7, 1), date(dia.year, 12, 31)


def no_prazo(atividade: dict) -> bool:
    return atividade["entregue_em"] is not None and atividade["entregue_em"] <= atividade["prazo_em"]


def antecipada(atividade: dict) -> bool:
    return no_prazo(atividade) and (atividade["prazo_em"] - atividade["entregue_em"]).days >= 2


def eventos_de_entregas(atividades: list[dict], hoje: date) -> list[Evento]:
    eventos = []
    for a in atividades:
        entregue = a["entregue_em"]
        if entregue is None or entregue > hoje:
            continue
        nome = f"“{a['titulo']}”" + (f" de {a['disciplina']}" if a.get("disciplina") else "")
        if entregue <= a["prazo_em"]:
            eventos.append(Evento(f"entrega:{a['id_atividade']}", "ENTREGA_NO_PRAZO", XP["ENTREGA_NO_PRAZO"],
                                  f"Entregou {nome} no prazo", entregue))
            if antecipada(a):
                eventos.append(Evento(f"antecipada:{a['id_atividade']}", "ENTREGA_ANTECIPADA",
                                      XP["ENTREGA_ANTECIPADA"], f"Bônus por entregar {nome} com antecedência",
                                      entregue))
        else:
            eventos.append(Evento(f"entrega:{a['id_atividade']}", "ENTREGA_ATRASADA", XP["ENTREGA_ATRASADA"],
                                  f"Entregou {nome} (atrasada, mas entregou)", entregue))
    return eventos


def evento_presenca(frequencias: list[dict], minima: float, hoje: date) -> Evento | None:
    valores = [f["frequencia_pct"] for f in frequencias if f.get("frequencia_pct") is not None]
    if not valores or min(valores) < minima:
        return None
    semana_passada = segunda(hoje) - timedelta(days=7)
    return Evento(f"presenca:{semana_passada.isoformat()}", "SEMANA_PRESENCA", XP["SEMANA_PRESENCA"],
                  "Semana com a frequência em dia em todas as disciplinas", semana_passada + timedelta(days=6))


def eventos_de_atendimentos(agendamentos: list[dict], hoje: date) -> list[Evento]:
    eventos = []
    for a in agendamentos:
        dia = a["inicio"].date() if hasattr(a["inicio"], "date") else a["inicio"]
        if a["situacao"] == "REALIZADO" and dia <= hoje:
            eventos.append(Evento(f"atendimento:{a['id_agendamento']}", "ATENDIMENTO", XP["ATENDIMENTO"],
                                  "Compareceu a um atendimento com o apoio", dia))
    return eventos


def evento_semana_aberta(hoje: date) -> Evento:
    inicio = segunda(hoje)
    return Evento(f"semana_aberta:{inicio.isoformat()}", "SEMANA_ABERTA", XP["SEMANA_ABERTA"],
                  "Abriu “Minha semana” e conferiu o que vence", hoje)


def aplicar_teto(eventos: list[Evento], ja_por_dia: dict) -> list[Evento]:
    somas = dict(ja_por_dia)
    saida = []
    for e in sorted(eventos, key=lambda x: (x.data, x.chave)):
        if e.tipo in SEM_TETO:
            saida.append(e)
            continue
        livre = max(0, TETO_DIARIO - somas.get(e.data, 0))
        xp = min(e.xp, livre)
        somas[e.data] = somas.get(e.data, 0) + xp
        saida.append(Evento(e.chave, e.tipo, xp, e.descricao if xp == e.xp else e.descricao + " (teto diário)",
                            e.data))
    return saida


def semanas_protegidas(alertas: list[dict], hoje: date) -> set:
    protegidas = set()
    for a in alertas:
        inicio = a.get("primeira_acao_em")
        if inicio is None:
            continue
        encerrado = a.get("encerrado_em")
        if encerrado is not None and a.get("causa") not in PROTEGE_OFENSIVA:
            continue
        fim = encerrado.date() if encerrado is not None else hoje
        dia = segunda(inicio.date())
        while dia <= fim:
            protegidas.add(dia)
            dia += timedelta(days=7)
    return protegidas


def calcular_ofensiva(atividades: list[dict], protegidas: set, hoje: date) -> Ofensiva:
    por_semana: dict[date, list[dict]] = {}
    for a in atividades:
        por_semana.setdefault(segunda(a["prazo_em"]), []).append(a)
    atual_inicio = segunda(hoje)
    resultado = Ofensiva()
    if not por_semana:
        return resultado
    dia = min(por_semana)
    patas: dict[tuple, int] = {}
    while dia < atual_inicio:
        lista = por_semana.get(dia, [])
        feitas = sum(1 for a in lista if no_prazo(a))
        if not lista:
            situacao = "SEM_PRAZO"
        elif feitas == len(lista):
            situacao = "COMPLETA"
            resultado.atual += 1
        elif dia in protegidas:
            situacao = "PROTEGIDA"
        elif patas.get((dia.year, dia.month), 0) < PATAS_POR_MES and resultado.atual > 0:
            patas[(dia.year, dia.month)] = patas.get((dia.year, dia.month), 0) + 1
            situacao = "PATA"
        else:
            situacao = "PERDIDA"
            resultado.atual = 0
        resultado.melhor = max(resultado.melhor, resultado.atual)
        resultado.semanas.append(Semana(dia, situacao, len(lista), feitas))
        dia += timedelta(days=7)
    lista = por_semana.get(atual_inicio, [])
    resultado.semanas.append(Semana(atual_inicio, "EM_ANDAMENTO", len(lista), sum(1 for a in lista if no_prazo(a))))
    resultado.patas_restantes = PATAS_POR_MES - patas.get((hoje.year, hoje.month), 0)
    return resultado


def conquistas_obtidas(semanas: list[Semana], eventos: list[dict], agendamentos: list[dict],
                       melhor_ofensiva: int, alcateia: bool = False) -> set:
    tipos = [e["tipo"] for e in eventos]
    obtidas = set()
    if any(e["xp"] > 0 for e in eventos if e["tipo"] != "CONQUISTA"):
        obtidas.add("PRIMEIRO_PASSO")
    julgadas = [s.situacao for s in semanas if s.situacao not in ("SEM_PRAZO", "EM_ANDAMENTO")]
    if "COMPLETA" in julgadas:
        obtidas.add("SEMANA_PERFEITA")
    seguidas, depois_de_perder, voltou = 0, False, False
    for s in julgadas:
        if s == "COMPLETA":
            seguidas += 1
            if depois_de_perder and seguidas >= 2:
                voltou = True
        else:
            if s == "PERDIDA":
                depois_de_perder = True
            seguidas = 0
        if seguidas >= 4:
            obtidas.add("MES_PERFEITO")
    if voltou:
        obtidas.add("VOLTOU_COM_TUDO")
    if tipos.count("ENTREGA_ANTECIPADA") >= 5:
        obtidas.add("MADRUGADOR")
    if any(a["situacao"] != "CANCELADO" for a in agendamentos):
        obtidas.add("PEDIU_AJUDA")
    if tipos.count("SEMANA_PRESENCA") >= 4:
        obtidas.add("PRESENCA_DE_FERRO")
    if tipos.count("SEMANA_ABERTA") >= 4:
        obtidas.add("PLANEJADOR")
    if melhor_ofensiva >= 8:
        obtidas.add("RUGIDO_CONSTANTE")
    if alcateia:
        obtidas.add("ALCATEIA")
    return obtidas


def gerar_missoes(atividades: list[dict], frequencias: list[dict], minima: float, hoje: date) -> list[dict]:
    inicio = segunda(hoje)
    fim = inicio + timedelta(days=6)
    pendentes = [a for a in atividades if a["entregue_em"] is None]
    da_semana = sorted((a for a in pendentes if hoje <= a["prazo_em"] <= fim), key=lambda a: (a["prazo_em"], a["id_atividade"]))
    atrasadas = sorted((a for a in pendentes if a["prazo_em"] < hoje), key=lambda a: (a["prazo_em"], a["id_atividade"]))

    def entrega(a):
        return {"codigo": "ENTREGA", "xp": XP["MISSAO"], "alvo": {"id_atividade": a["id_atividade"]},
                "titulo": f"Entregue “{a['titulo']}” de {a['disciplina']} até {data_curta(a['prazo_em'])}"}

    def recuperar(a):
        return {"codigo": "RECUPERAR", "xp": XP["MISSAO"], "alvo": {"id_atividade": a["id_atividade"]},
                "titulo": f"Coloque em dia “{a['titulo']}” de {a['disciplina']}, que ficou para trás"}

    antecipar = {"codigo": "ANTECIPAR", "xp": XP["MISSAO"], "alvo": {},
                 "titulo": "Entregue uma atividade com 2 dias ou mais de antecedência"}
    completa = {"codigo": "SEMANA_COMPLETA", "xp": XP["MISSAO"], "alvo": {},
                "titulo": "Feche a semana com tudo entregue no prazo"}
    missoes = []
    if da_semana:
        missoes.append(entrega(da_semana[0]))
    elif atrasadas:
        missoes.append(recuperar(atrasadas[0]))
    else:
        missoes.append(antecipar)
    perto = sorted((f for f in frequencias if f.get("frequencia_pct") is not None
                    and f["frequencia_pct"] < minima + 10), key=lambda f: f["frequencia_pct"])
    if perto:
        f = perto[0]
        missoes.append({"codigo": "FREQUENCIA", "xp": XP["MISSAO"],
                        "alvo": {"id_turma": f["id_turma"], "inicial": float(f["frequencia_pct"])},
                        "titulo": f"Não falte em {f['disciplina']} esta semana "
                                  f"(sua frequência está em {float(f['frequencia_pct']):.0f}%)"})
    elif len(da_semana) > 1:
        missoes.append(entrega(da_semana[1]))
    elif atrasadas and missoes[0]["codigo"] != "RECUPERAR":
        missoes.append(recuperar(atrasadas[0]))
    elif missoes[0]["codigo"] != "ANTECIPAR":
        missoes.append(antecipar)
    else:
        missoes.append(completa)
    missoes.append({"codigo": "PLANEJAR", "xp": XP["MISSAO_PLANEJAR"], "alvo": {},
                    "titulo": "Abra “Minha semana” e veja o que vence nos próximos dias"})
    return missoes


def missao_concluida(missao: dict, atividades: list[dict], frequencias: list[dict], semanas: list[Semana],
                     chaves: set, hoje: date) -> date | None:
    inicio = missao["semana"]
    fim = inicio + timedelta(days=6)
    alvo = missao.get("alvo") or {}
    codigo = missao["codigo"]
    por_id = {a["id_atividade"]: a for a in atividades}
    if codigo in ("ENTREGA", "RECUPERAR"):
        a = por_id.get(alvo.get("id_atividade"))
        if a is None or a["entregue_em"] is None or a["entregue_em"] > hoje:
            return None
        if codigo == "ENTREGA":
            return a["entregue_em"] if no_prazo(a) else None
        return a["entregue_em"] if a["entregue_em"] >= inicio else None
    if codigo == "ANTECIPAR":
        datas = [a["entregue_em"] for a in atividades if antecipada(a) and inicio <= a["entregue_em"] <= min(fim, hoje)]
        return min(datas) if datas else None
    if codigo == "PLANEJAR":
        return min(hoje, fim) if f"semana_aberta:{inicio.isoformat()}" in chaves else None
    if hoje <= fim:
        return None
    if codigo == "FREQUENCIA":
        f = next((x for x in frequencias if x["id_turma"] == alvo.get("id_turma")), None)
        if f is None or f.get("frequencia_pct") is None:
            return None
        return fim if float(f["frequencia_pct"]) >= float(alvo.get("inicial", 0)) else None
    if codigo == "SEMANA_COMPLETA":
        s = next((x for x in semanas if x.inicio == inicio), None)
        return fim if s is not None and s.situacao == "COMPLETA" else None
    return None


def liberado(requisito, nivel: int, conquistas: set, melhor_ofensiva: int) -> bool:
    if requisito is None:
        return True
    tipo, valor = requisito
    if tipo == "nivel":
        return nivel >= valor
    if tipo == "ofensiva":
        return melhor_ofensiva >= valor
    return valor in conquistas


def texto_requisito(requisito) -> str:
    if requisito is None:
        return "Liberado desde o início"
    tipo, valor = requisito
    if tipo == "nivel":
        return f"Chegue ao nível {NIVEIS[valor - 1][1]}"
    if tipo == "ofensiva":
        return f"Faça uma ofensiva de {valor} semanas"
    return f"Ganhe a conquista “{CONQUISTAS[valor][0]}”"


def catalogo_visual(nivel: int, conquistas: set, melhor_ofensiva: int) -> dict:
    return {cat: [{"id": i, "nome": n, "liberado": liberado(r, nivel, conquistas, melhor_ofensiva),
                   "requisito": texto_requisito(r)} for i, n, r in itens]
            for cat, itens in COSMETICOS.items()}


def visual_valido(visual: dict, nivel: int, conquistas: set, melhor_ofensiva: int) -> dict:
    saida = dict(VISUAL_PADRAO)
    for cat, escolhido in (visual or {}).items():
        item = next((x for x in COSMETICOS.get(cat, []) if x[0] == escolhido), None)
        if item is not None and liberado(item[2], nivel, conquistas, melhor_ofensiva):
            saida[cat] = escolhido
    return saida


def titulo_exibido(visual: dict, nivel: dict) -> str:
    escolhido = visual.get("titulo", "nivel")
    if escolhido == "nivel":
        return nivel["nome"]
    return next((n for i, n, _ in COSMETICOS["titulo"] if i == escolhido), nivel["nome"])


def progresso_mensal(atividades: list[dict], hoje: date) -> dict:
    def taxa(ano, mes):
        lista = [a for a in atividades if a["prazo_em"].year == ano and a["prazo_em"].month == mes
                 and a["prazo_em"] <= hoje]
        if not lista:
            return None, 0
        return round(100 * sum(1 for a in lista if no_prazo(a)) / len(lista)), len(lista)
    anterior = (hoje.replace(day=1) - timedelta(days=1))
    atual, total = taxa(hoje.year, hoje.month)
    passado, total_passado = taxa(anterior.year, anterior.month)
    return {"mes_atual": atual, "prazos_mes_atual": total, "mes_anterior": passado,
            "prazos_mes_anterior": total_passado,
            "diferenca": None if atual is None or passado is None else atual - passado}
