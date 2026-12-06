import re
from dataclasses import dataclass, field
from itertools import product

from app.calculo.parametros import CATALOGO
from app.chatbot.texto import sem_acentos

SALARIO_MINIMO = CATALOGO["SALARIO_MINIMO"][0]
GRUPO_MINIMO = 5
NIVEIS = ("Crítico", "Alto", "Moderado", "Baixo")


def _brl(valor: float) -> str:
    return "R$ " + f"{valor:,.0f}".replace(",", ".")


def _faixas_sm(fatores):
    return [(f * SALARIO_MINIMO, rotulo) for f, rotulo in fatores]


@dataclass(frozen=True)
class Dimensao:
    chave: str
    nome: str
    coluna: str
    padrao: str
    limites: tuple
    rotulos: tuple
    unidade: str
    socio: bool

    def faixa(self, valor) -> int | None:
        if valor is None:
            return None
        v = float(valor)
        for i, limite in enumerate(self.limites):
            if v <= limite:
                return i
        return len(self.limites)

    def formatar(self, valor: float) -> str:
        if self.unidade == "R$":
            return _brl(valor)
        texto = f"{valor:.1f}".replace(".", ",")
        return f"{texto}{self.unidade}"


_SM = [1.5, 2, 3]
DIMENSOES = (
    Dimensao("distancia", "distância de casa", "distancia_km",
             r"distancia|moram?|morando|reside\w*|longe|perto da (?:universidade|faculdade)|\bkm\b|quilometro",
             (5, 10, 20), ("até 5 km", "de 5 a 10 km", "de 10 a 20 km", "mais de 20 km"), " km", True),
    Dimensao("deslocamento", "tempo de deslocamento", "tempo_deslocamento_min",
             r"tempo de (?:deslocamento|viagem|trajeto)|desloca\w*|trajeto|transporte",
             (30, 60, 90), ("até 30 min", "de 30 a 60 min", "de 60 a 90 min", "mais de 90 min"), " min", True),
    Dimensao("renda_pc", "renda por pessoa", "renda_per_capita", r"per capita|renda por pessoa",
             tuple(f * SALARIO_MINIMO for f in (0.5, 1, 2)),
             ("até meio salário mínimo", "de meio a 1 salário mínimo", "de 1 a 2 salários mínimos",
              "mais de 2 salários mínimos"), "R$", True),
    Dimensao("renda", "renda familiar", "renda_familiar_mensal",
             r"renda|salario|financeir|ganha\w*|dinheiro|poder aquisitivo",
             tuple(f * SALARIO_MINIMO for f in _SM),
             ("até 1,5 salário mínimo", "de 1,5 a 2 salários mínimos", "de 2 a 3 salários mínimos",
              "mais de 3 salários mínimos"), "R$", True),
    Dimensao("trabalho", "horas de trabalho", "horas_trabalho_dia",
             r"trabalh\w*|jornada|emprego|expediente", (0, 6),
             ("não trabalha", "até 6 h por dia", "mais de 6 h por dia"), " h/dia", True),
    Dimensao("estudo", "horas de estudo", "horas_estudo_semana", r"horas? de estudo|estuda\w*",
             (5, 10, 15), ("até 5 h por semana", "de 5 a 10 h", "de 10 a 15 h", "mais de 15 h"), " h/semana", True),
    Dimensao("frequencia", "frequência", "frequencia_pct", r"frequencia|presenca",
             (59.99, 74.99, 89.99), ("abaixo de 60%", "de 60 a 75%", "de 75 a 90%", "90% ou mais"), "%", False),
    Dimensao("media", "média", "media_atual", r"\bmedias?\b|\bnotas?\b|desempenho|rendimento",
             (3.99, 5.99, 7.99), ("abaixo de 4", "de 4 a 6", "de 6 a 8", "8 ou mais"), "", False),
    Dimensao("pendencias", "atividades pendentes", "atividades_pendentes", r"pendent\w*|pendencia|atividades?|tarefas?",
             (0, 2, 5), ("nenhuma", "1 ou 2", "de 3 a 5", "mais de 5"), "", False),
    Dimensao("semestre", "semestre", "semestre_atual", r"semestre|periodo",
             (2, 4, 6), ("1º e 2º", "3º e 4º", "5º e 6º", "7º em diante"), "º", False),
)
POR_CHAVE = {d.chave: d for d in DIMENSOES}

_CRUZAR = re.compile(r"\b(?:cruz\w*|correlac\w*|relacion\w*|relacao entre|combin\w*|versus|\bvs\b|"
                     r"por faixa|em funcao|de acordo com|influenc\w*|impact\w*|compar\w*|juntamente|"
                     r"perfil (?:dos|de quem)|cenario)")
_AGREGADO = re.compile(r"\b(?:quantos|quantas|media de|percentual|porcentagem|proporc\w*|taxa|parcela|"
                       r"fatia|quanto (?:por cento|%)|em media)")
_LISTA = re.compile(r"\b(?:quais alunos|quais estudantes|liste|listar|lista de|nomes|quem sao)")
_COMPARADOR = (
    (">", r"acima de|mais de|maior(?:es)? que|superior(?:es)? a|passa(?:m)? de"),
    ("<", r"abaixo de|menos de|menor(?:es)? que|inferior(?:es)? a"),
    ("<=", r"ate|no maximo"),
    (">=", r"pelo menos|no minimo|a partir de"),
)
_NUMERO = r"(\d+(?:[.,]\d+)?)\s*(mil|salarios? minimos?|salarios?|sm\b|reais|horas?|h\b|km|min\w*|%)?"


@dataclass
class Pedido:
    dimensoes: list[Dimensao]
    alvo: list[str]
    filtros: list[tuple] = field(default_factory=list)


def _texto(t: str) -> str:
    return re.sub(r"\s+", " ", sem_acentos(t).lower())


def _posicoes(t: str) -> list[tuple[int, Dimensao]]:
    vistos, achados = set(), []
    for d in DIMENSOES:
        m = re.search(d.padrao, t)
        if not m:
            continue
        if d.chave == "renda" and "renda_pc" in vistos:
            continue
        if d.chave == "media" and re.search(r"media de quantos|em media|uma media|na media", t) and \
                not re.search(r"\bmedia (?:atual|das notas|geral|abaixo|acima|menor|maior)|\bnotas?\b", t):
            continue
        if d.chave == "pendencias" and re.search(r"tempo de trabalho|horas de trabalho", t) and \
                not re.search(r"pendent|pendencia|atividades? pendentes", t):
            continue
        vistos.add(d.chave)
        achados.append((m.start(), d))
    return sorted(achados, key=lambda x: x[0])


def _alvo(t: str) -> list[str]:
    ditos = []
    for nome, padrao in (("Crítico", r"critic"), ("Alto", r"risco alto|alto risco|em alto|\balto\b|\baltos\b"),
                         ("Moderado", r"moderad"), ("Baixo", r"risco baixo|baixo risco|\bbaixo\b")):
        if re.search(padrao, t):
            ditos.append(nome)
    return ditos or ["Crítico", "Alto"]


def _valor_numero(numero: str, unidade: str | None, d: Dimensao) -> float:
    v = float(numero.replace(",", "."))
    u = unidade or ""
    if u == "mil":
        v *= 1000
    if d.unidade == "R$" and (u.startswith("salario") or u.startswith("sm")):
        v *= SALARIO_MINIMO
    return v


def _filtros(t: str, achados: list[tuple[int, Dimensao]]) -> list[tuple]:
    filtros = []
    for i, (inicio, d) in enumerate(achados):
        fim = achados[i + 1][0] if i + 1 < len(achados) else len(t)
        trecho = t[inicio:fim]
        for operador, padrao in _COMPARADOR:
            m = re.search(r"(?:" + padrao + r")\s+(?:de\s+)?" + _NUMERO, trecho)
            if m:
                filtros.append((d, operador, _valor_numero(m.group(1), m.group(2), d)))
                break
    return filtros


def parece_cruzamento(texto: str) -> bool:
    t = _texto(texto)
    achados = _posicoes(t)
    socio = any(d.socio for _, d in achados)
    if _LISTA.search(t) and not _CRUZAR.search(t):
        return False
    if _CRUZAR.search(t) and achados:
        return True
    if len(achados) >= 2 and _AGREGADO.search(t):
        return True
    return socio and bool(_AGREGADO.search(t))


def interpretar(texto: str) -> Pedido:
    t = _texto(texto)
    achados = _posicoes(t)
    return Pedido([d for _, d in achados][:4], _alvo(t), _filtros(t, achados))


def _passa(linha: dict, filtro: tuple) -> bool:
    d, operador, valor = filtro
    v = linha.get(d.coluna)
    if v is None:
        return False
    v = float(v)
    return {">": v > valor, "<": v < valor, "<=": v <= valor, ">=": v >= valor}[operador]


def descrever_filtro(filtro: tuple) -> str:
    d, operador, valor = filtro
    rotulo = {">": "acima de", "<": "abaixo de", "<=": "até", ">=": "a partir de"}[operador]
    return f"{d.nome} {rotulo} {d.formatar(valor)}"


def _pct(parte: int, total: int) -> str:
    return f"{100 * parte / total:.1f}".replace(".", ",") + "%" if total else "0%"


@dataclass
class Analise:
    total: int
    no_alvo: int
    por_dimensao: list[dict]
    combinacoes: list[dict]
    medias: list[dict]
    suprimidos: int
    filtros: list[str]


def analisar(linhas: list[dict], pedido: Pedido) -> Analise:
    base = [l for l in linhas if l.get("nivel_risco") and all(_passa(l, f) for f in pedido.filtros)]
    alvo = set(pedido.alvo)
    total = len(base)
    no_alvo = sum(1 for l in base if l["nivel_risco"] in alvo)
    suprimidos = 0
    por_dimensao = []
    for d in pedido.dimensoes:
        grupos = []
        for i, rotulo in enumerate(d.rotulos):
            membros = [l for l in base if d.faixa(l.get(d.coluna)) == i]
            n = len(membros)
            if n == 0:
                continue
            k = sum(1 for l in membros if l["nivel_risco"] in alvo)
            if n < GRUPO_MINIMO:
                suprimidos += 1
                grupos.append({"faixa": rotulo, "alunos": None, "no_alvo": None, "percentual": None})
            else:
                grupos.append({"faixa": rotulo, "alunos": n, "no_alvo": k, "percentual": round(100 * k / n, 1)})
        por_dimensao.append({"dimensao": d.nome, "chave": d.chave, "grupos": grupos})
    combinacoes = []
    if len(pedido.dimensoes) >= 2:
        for indices in product(*[range(len(d.rotulos)) for d in pedido.dimensoes]):
            membros = [l for l in base if all(d.faixa(l.get(d.coluna)) == i
                                              for d, i in zip(pedido.dimensoes, indices))]
            n = len(membros)
            if n < GRUPO_MINIMO:
                suprimidos += 1 if n else 0
                continue
            k = sum(1 for l in membros if l["nivel_risco"] in alvo)
            combinacoes.append({"perfil": [f"{d.nome} {d.rotulos[i]}" for d, i in zip(pedido.dimensoes, indices)],
                                "alunos": n, "no_alvo": k, "percentual": round(100 * k / n, 1)})
        combinacoes.sort(key=lambda c: (-c["percentual"], -c["alunos"]))
    medias = []
    filtradas = {f[0].chave for f in pedido.filtros}
    for d in pedido.dimensoes:
        if d.chave in filtradas:
            continue
        dentro = [float(l[d.coluna]) for l in base if l["nivel_risco"] in alvo and l.get(d.coluna) is not None]
        fora = [float(l[d.coluna]) for l in base if l["nivel_risco"] not in alvo and l.get(d.coluna) is not None]
        if len(dentro) >= GRUPO_MINIMO and len(fora) >= GRUPO_MINIMO:
            medias.append({"dimensao": d.nome, "no_alvo": sum(dentro) / len(dentro), "demais": sum(fora) / len(fora),
                           "formatar": d.formatar})
    return Analise(total, no_alvo, por_dimensao, combinacoes, medias, suprimidos,
                   [descrever_filtro(f) for f in pedido.filtros])


def nome_alvo(alvo: list[str]) -> str:
    if set(alvo) == {"Crítico", "Alto"}:
        return "risco Alto ou Crítico"
    if len(alvo) == 1:
        return f"risco {alvo[0]}"
    return "risco " + ", ".join(alvo[:-1]) + " ou " + alvo[-1]


def redigir(analise: Analise, pedido: Pedido, escopo: str) -> tuple[str, list[dict]]:
    alvo_txt = nome_alvo(pedido.alvo)
    dims = [d.nome for d in pedido.dimensoes]
    cruzados = (", ".join(dims[:-1]) + " e " + dims[-1]) if len(dims) > 1 else dims[0]
    recorte = f", entre quem tem {', '.join(analise.filtros)}" if analise.filtros else ""
    if not analise.total:
        return (f"Cruzei {cruzados} {escopo}{recorte}, mas nenhum aluno com avaliação de risco ficou no recorte. "
                "Tente um critério mais amplo."), []
    pct = _pct(analise.no_alvo, analise.total)
    por_cem = round(100 * analise.no_alvo / analise.total)
    partes = [f"Cruzei {cruzados} de {analise.total} alunos {escopo}{recorte}, pela última avaliação de cada um.",
              f"• Em {alvo_txt}: {analise.no_alvo} alunos ({pct})\n  em média, {por_cem} de cada 100"]
    filtradas = {f[0].nome for f in pedido.filtros}
    for bloco in analise.por_dimensao:
        if bloco["dimensao"] in filtradas and len(bloco["grupos"]) <= 1:
            continue
        linhas = []
        for g in bloco["grupos"]:
            if g["alunos"] is None:
                linhas.append(f"  {g['faixa']}: grupo com menos de {GRUPO_MINIMO} alunos, oculto")
            else:
                linhas.append(f"  {g['faixa']}: {_pct(g['no_alvo'], g['alunos'])} ({g['no_alvo']} de {g['alunos']})")
        if linhas:
            partes.append(f"• Por {bloco['dimensao']}:\n" + "\n".join(linhas))
    if analise.combinacoes:
        topo = analise.combinacoes[:3]
        linhas = [f"  {' · '.join(c['perfil'])}: {_pct(c['no_alvo'], c['alunos'])} ({c['no_alvo']} de {c['alunos']})"
                  for c in topo]
        partes.append("• Combinações com maior proporção:\n" + "\n".join(linhas))
        menor = analise.combinacoes[-1]
        if menor not in topo:
            partes.append(f"• Combinação com menor proporção:\n  {' · '.join(menor['perfil'])}: "
                          f"{_pct(menor['no_alvo'], menor['alunos'])} ({menor['no_alvo']} de {menor['alunos']})")
    if analise.medias:
        linhas = [f"  {m['dimensao']}: {m['formatar'](m['no_alvo'])} contra {m['formatar'](m['demais'])} dos demais"
                  for m in analise.medias]
        partes.append(f"• Médias de quem está em {alvo_txt}:\n" + "\n".join(linhas))
    fim = ("Grupos com menos de 5 alunos ficam ocultos para ninguém ser identificado. "
           "É um retrato dos dados atuais, não uma relação de causa.")
    texto = "\n\n".join(partes[:1]) + "\n\n" + "\n".join(partes[1:]) + "\n\n" + fim
    dados = [{"dimensao": b["dimensao"], "faixa": g["faixa"], "alunos": g["alunos"], "no_alvo": g["no_alvo"],
              "percentual": g["percentual"]} for b in analise.por_dimensao for g in b["grupos"]]
    dados += [{"combinacao": " · ".join(c["perfil"]), "alunos": c["alunos"], "no_alvo": c["no_alvo"],
               "percentual": c["percentual"]} for c in analise.combinacoes[:10]]
    return texto, dados
