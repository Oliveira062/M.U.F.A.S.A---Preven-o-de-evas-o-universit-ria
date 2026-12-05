import re
from datetime import date, timedelta

from sqlalchemy import text
from sqlalchemy.engine import Connection

META_ALCATEIA = 85

CURSO_DO_ALUNO = text("SELECT id_curso FROM alunos WHERE id_aluno = :id_aluno")
TURMAS_DO_ALUNO = text("""
    SELECT id_turma FROM matriculas WHERE id_aluno = :id_aluno
    UNION
    SELECT id_turma FROM atividades_aluno WHERE id_aluno = :id_aluno
""")
POR_TURMA = text("""
    SELECT a.id_turma, m.nome AS disciplina, t.turma AS letra, m.id_curso, t.id_professor,
           count(DISTINCT a.id_aluno) AS alunos, count(*) AS prazos,
           count(*) FILTER (WHERE a.entregue_em IS NOT NULL AND a.entregue_em <= a.prazo_em) AS no_prazo
      FROM atividades_aluno a
      JOIN turmas t ON t.id_turma = a.id_turma
      JOIN materias m ON m.id_materia = t.id_materia
     WHERE a.prazo_em BETWEEN :inicio AND :fim
       AND (a.prazo_em < :hoje OR a.entregue_em IS NOT NULL)
       AND (CAST(:curso AS VARCHAR) IS NULL OR m.id_curso = :curso)
       AND (CAST(:professor AS VARCHAR) IS NULL OR t.id_professor = :professor)
     GROUP BY a.id_turma, m.nome, t.turma, m.id_curso, t.id_professor
""")
PARTICIPANTES_POR_TURMA = text("""
    SELECT a.id_turma, count(DISTINCT j.id_aluno) AS participantes
      FROM atividades_aluno a
      JOIN jornada_aluno j ON j.id_aluno = a.id_aluno AND j.xp_total > 0 AND NOT j.oculta
     WHERE a.prazo_em BETWEEN :inicio AND :fim
     GROUP BY a.id_turma
""")
IDADE = text("SELECT idade FROM alunos WHERE id_aluno = :id_aluno")
RANKING = text("""
    SELECT j.id_aluno, j.apelido, j.nivel, j.visual,
           COALESCE((SELECT sum(e.xp) FROM jornada_eventos e
                      WHERE e.id_aluno = j.id_aluno AND e.ocorrido_em BETWEEN :inicio AND :fim), 0) AS xp
      FROM jornada_aluno j
      JOIN alunos al ON al.id_aluno = j.id_aluno
     WHERE j.no_ranking AND j.apelido IS NOT NULL AND al.id_curso = :curso AND al.situacao_vinculo = 'ATIVO'
       AND COALESCE(al.idade, 0) >= 18
""")
SALVAR_RANKING = text("UPDATE jornada_aluno SET no_ranking = :participar, apelido = :apelido WHERE id_aluno = :id_aluno")
APELIDO_EM_USO = text("""
    SELECT 1 FROM jornada_aluno WHERE lower(apelido) = lower(:apelido) AND id_aluno <> :id_aluno
""")

PADRAO_APELIDO = re.compile(r"^[A-Za-zÀ-ÿ0-9][A-Za-zÀ-ÿ0-9 _-]{2,19}$")
PROIBIDOS = ("matricula", "alu0", "admin", "coordena", "professor", "nae", "mufasa", "porra", "merda", "caralho",
             "puta", "bosta", "idiota", "burro", "otario", "fdp", "viado", "cu ")


def mes(dia: date) -> tuple[date, date]:
    inicio = dia.replace(day=1)
    proximo = (inicio + timedelta(days=32)).replace(day=1)
    return inicio, proximo - timedelta(days=1)


def mes_anterior(dia: date) -> tuple[date, date]:
    return mes(dia.replace(day=1) - timedelta(days=1))


def _pct(linha) -> int | None:
    return round(100 * linha["no_prazo"] / linha["prazos"]) if linha["prazos"] else None


def por_turma(conexao: Connection, inicio: date, fim: date, hoje: date, curso=None, professor=None) -> list[dict]:
    linhas = conexao.execute(POR_TURMA, {"inicio": inicio, "fim": fim, "hoje": hoje, "curso": curso,
                                         "professor": professor})
    return [{**dict(l), "pct": _pct(l)} for l in linhas.mappings()]


def ranking_turmas(conexao: Connection, id_aluno: str, hoje: date, minimo: int) -> dict:
    curso = conexao.execute(CURSO_DO_ALUNO, {"id_aluno": id_aluno}).scalar()
    minhas = set(conexao.execute(TURMAS_DO_ALUNO, {"id_aluno": id_aluno}).scalars())
    anterior = False
    for inicio, fim in (mes(hoje)[0], hoje), mes_anterior(hoje):
        linhas = por_turma(conexao, inicio, fim, hoje, curso=curso)
        visiveis = sorted((l for l in linhas if l["alunos"] >= minimo and l["pct"] is not None),
                          key=lambda l: (-l["pct"], l["disciplina"], l["letra"] or ""))
        if visiveis:
            break
        anterior = True
    for i, l in enumerate(visiveis, 1):
        l["posicao"] = i

    def item(l):
        return {"turma": f"{l['disciplina']} · turma {l['letra']}" if l["letra"] else l["disciplina"],
                "pct": l["pct"], "alunos": l["alunos"], "posicao": l["posicao"], "minha": l["id_turma"] in minhas,
                "meta": l["pct"] >= META_ALCATEIA}

    return {
        "mes": f"{inicio.month:02d}/{inicio.year}", "mes_anterior": anterior and bool(visiveis), "meta": META_ALCATEIA,
        "total": len(visiveis), "minimo": minimo,
        "ranking": [item(l) for l in visiveis[:10]],
        "minhas": [item(l) for l in visiveis if l["id_turma"] in minhas],
        "suprimidas": sum(1 for l in linhas if l["alunos"] < minimo and l["id_turma"] in minhas),
    }


def alcateia(conexao: Connection, id_aluno: str, hoje: date, minimo: int) -> bool:
    curso = conexao.execute(CURSO_DO_ALUNO, {"id_aluno": id_aluno}).scalar()
    minhas = set(conexao.execute(TURMAS_DO_ALUNO, {"id_aluno": id_aluno}).scalars())
    if not minhas:
        return False
    inicio, fim = mes_anterior(hoje)
    return any(l["id_turma"] in minhas and l["alunos"] >= minimo and (l["pct"] or 0) >= META_ALCATEIA
               for l in por_turma(conexao, inicio, fim, hoje, curso=curso))


def menor(conexao: Connection, id_aluno: str) -> bool:
    idade = conexao.execute(IDADE, {"id_aluno": id_aluno}).scalar()
    return idade is not None and idade < 18


def apelido_invalido(conexao: Connection, id_aluno: str, apelido: str) -> str | None:
    if not PADRAO_APELIDO.match(apelido):
        return "Use de 3 a 20 letras, números, espaço, hífen ou sublinhado."
    baixo = apelido.lower() + " "
    if re.search(r"\d{5,}", apelido) or any(p in baixo for p in PROIBIDOS):
        return "Escolha outro apelido: ele não pode identificar você nem ofender ninguém."
    if conexao.execute(APELIDO_EM_USO, {"apelido": apelido, "id_aluno": id_aluno}).first():
        return "Esse apelido já está em uso."
    return None


def ranking_individual(conexao: Connection, id_aluno: str, hoje: date, temporada: tuple, minimo: int) -> dict:
    curso = conexao.execute(CURSO_DO_ALUNO, {"id_aluno": id_aluno}).scalar()
    linhas = [dict(l) for l in conexao.execute(RANKING, {"curso": curso, "inicio": temporada[1],
                                                         "fim": temporada[2]}).mappings()]
    linhas.sort(key=lambda l: (-l["xp"], -l["nivel"], l["apelido"].lower()))
    for i, l in enumerate(linhas, 1):
        l["posicao"] = i

    def item(l):
        return {"posicao": l["posicao"], "apelido": l["apelido"], "nivel": l["nivel"], "xp": int(l["xp"]),
                "visual": l["visual"], "eu": l["id_aluno"] == id_aluno}

    if len(linhas) < minimo:
        return {"participantes": len(linhas), "visivel": False, "top": [], "vizinhos": [], "eu": None}
    meu = next((l for l in linhas if l["id_aluno"] == id_aluno), None)
    vizinhos = []
    if meu is not None and meu["posicao"] > 10:
        i = meu["posicao"] - 1
        vizinhos = [item(l) for l in linhas[max(0, i - 2):i + 3]]
    return {"participantes": len(linhas), "visivel": True, "top": [item(l) for l in linhas[:10]],
            "vizinhos": vizinhos, "eu": item(meu) if meu else None}


def visao_da_equipe(conexao: Connection, hoje: date, minimo: int, curso=None, professor=None) -> dict:
    ini, _ = mes(hoje)
    ini_ant, fim_ant = mes_anterior(hoje)
    atual = {l["id_turma"]: l for l in por_turma(conexao, ini, hoje, hoje, curso, professor)}
    anterior = {l["id_turma"]: l for l in por_turma(conexao, ini_ant, fim_ant, hoje, curso, professor)}
    participantes = {l["id_turma"]: l["participantes"] for l in
                     conexao.execute(PARTICIPANTES_POR_TURMA, {"inicio": ini_ant, "fim": hoje}).mappings()}
    linhas, suprimidas = [], 0
    for id_turma in sorted(set(atual) | set(anterior)):
        a, b = atual.get(id_turma), anterior.get(id_turma)
        base = a or b
        alunos = max((a or {}).get("alunos", 0), (b or {}).get("alunos", 0))
        if alunos < minimo:
            suprimidas += 1
            continue
        pa, pb = (a or {}).get("pct"), (b or {}).get("pct")
        linhas.append({"turma": f"{base['disciplina']} · turma {base['letra']}" if base["letra"] else base["disciplina"],
                       "alunos": alunos, "pct_mes": pa, "pct_anterior": pb,
                       "variacao": None if pa is None or pb is None else pa - pb,
                       "na_jornada": min(participantes.get(id_turma, 0), alunos), "meta": (pa or 0) >= META_ALCATEIA})
    linhas.sort(key=lambda l: (-(l["pct_mes"] if l["pct_mes"] is not None else -1), l["turma"]))
    validos = [l["pct_mes"] for l in linhas if l["pct_mes"] is not None]
    return {"mes": f"{ini.month:02d}/{ini.year}", "meta": META_ALCATEIA, "minimo": minimo, "turmas": linhas,
            "suprimidas": suprimidas, "media": round(sum(validos) / len(validos)) if validos else None,
            "na_meta": sum(1 for l in linhas if l["meta"])}
