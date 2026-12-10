import json
from datetime import date, datetime, timedelta

from sqlalchemy import text
from sqlalchemy.engine import Connection

from app import relogio
from app.jornada import regras as r
from app.jornada import turmas as tm

ATIVIDADES = text("""
    SELECT a.id_atividade, a.titulo, a.prazo_em, a.entregue_em, m.nome AS disciplina
      FROM atividades_aluno a
      JOIN turmas t ON t.id_turma = a.id_turma
      JOIN materias m ON m.id_materia = t.id_materia
     WHERE a.id_aluno = :id_aluno
     ORDER BY a.prazo_em, a.id_atividade
""")
FREQUENCIAS = text("""
    SELECT mt.id_turma, m.nome AS disciplina, mt.frequencia_pct
      FROM matriculas mt
      JOIN turmas t ON t.id_turma = mt.id_turma
      JOIN materias m ON m.id_materia = t.id_materia
     WHERE mt.id_aluno = :id_aluno AND mt.frequencia_pct IS NOT NULL
     ORDER BY m.nome
""")
AGENDAMENTOS = text("SELECT id_agendamento, inicio, situacao FROM agendamentos WHERE id_aluno = :id_aluno")
ALERTAS = text("""
    SELECT primeira_acao_em, encerrado_em, causa FROM alertas
     WHERE id_aluno = :id_aluno AND primeira_acao_em IS NOT NULL
""")
VINCULO = text("SELECT situacao_vinculo FROM alunos WHERE id_aluno = :id_aluno")
EVENTOS = text("""
    SELECT chave, tipo, xp, descricao, ocorrido_em FROM jornada_eventos
     WHERE id_aluno = :id_aluno ORDER BY ocorrido_em DESC, id_evento DESC
""")
INSERIR_EVENTO = text("""
    INSERT INTO jornada_eventos (id_aluno, chave, tipo, xp, descricao, ocorrido_em, versao_regras)
    VALUES (:id_aluno, :chave, :tipo, :xp, :descricao, :data, :versao)
    ON CONFLICT (id_aluno, chave) DO NOTHING
""")
CONQUISTAS = text("SELECT codigo, obtida_em FROM jornada_conquistas WHERE id_aluno = :id_aluno")
INSERIR_CONQUISTA = text("""
    INSERT INTO jornada_conquistas (id_aluno, codigo, obtida_em) VALUES (:id_aluno, :codigo, :agora)
    ON CONFLICT DO NOTHING RETURNING codigo
""")
MISSOES = text("""
    SELECT id_missao, semana, ordem, codigo, titulo, alvo, xp, concluida_em FROM jornada_missoes
     WHERE id_aluno = :id_aluno ORDER BY semana DESC, ordem
""")
INSERIR_MISSAO = text("""
    INSERT INTO jornada_missoes (id_aluno, semana, ordem, codigo, titulo, alvo, xp)
    VALUES (:id_aluno, :semana, :ordem, :codigo, :titulo, CAST(:alvo AS jsonb), :xp)
    ON CONFLICT (id_aluno, semana, ordem) DO NOTHING
""")
CONCLUIR_MISSAO = text("UPDATE jornada_missoes SET concluida_em = :data WHERE id_missao = :id AND concluida_em IS NULL")
ESTADO = text("SELECT * FROM jornada_aluno WHERE id_aluno = :id_aluno")
CRIAR_ESTADO = text("""
    INSERT INTO jornada_aluno (id_aluno, visual) VALUES (:id_aluno, CAST(:visual AS jsonb))
    ON CONFLICT (id_aluno) DO NOTHING
""")
ATUALIZAR_ESTADO = text("""
    UPDATE jornada_aluno SET xp_total = :xp, nivel = :nivel, ofensiva = :ofensiva,
           melhor_ofensiva = GREATEST(melhor_ofensiva, :melhor), atualizado_em = :agora
     WHERE id_aluno = :id_aluno
""")
MARCAR_VISTO = text("UPDATE jornada_aluno SET visto_em = :agora, nivel_visto = :nivel WHERE id_aluno = :id_aluno")
SALVAR_VISUAL = text("UPDATE jornada_aluno SET visual = CAST(:visual AS jsonb) WHERE id_aluno = :id_aluno")
SALVAR_OCULTA = text("UPDATE jornada_aluno SET oculta = :oculta WHERE id_aluno = :id_aluno")


def _agora() -> datetime:
    return relogio.agora()


def _dados(conexao: Connection, id_aluno: str) -> dict:
    p = {"id_aluno": id_aluno}
    return {
        "atividades": [dict(x) for x in conexao.execute(ATIVIDADES, p).mappings()],
        "frequencias": [dict(x) for x in conexao.execute(FREQUENCIAS, p).mappings()],
        "agendamentos": [dict(x) for x in conexao.execute(AGENDAMENTOS, p).mappings()],
        "alertas": [dict(x) for x in conexao.execute(ALERTAS, p).mappings()],
    }


def _inserir(conexao: Connection, id_aluno: str, eventos: list, existentes: list[dict]) -> None:
    chaves = {e["chave"] for e in existentes}
    novos = [e for e in eventos if e.chave not in chaves]
    if not novos:
        return
    por_dia: dict = {}
    for e in existentes:
        if e["tipo"] in r.SEM_TETO:
            continue
        por_dia[e["ocorrido_em"]] = por_dia.get(e["ocorrido_em"], 0) + e["xp"]
    for e in r.aplicar_teto(novos, por_dia):
        conexao.execute(INSERIR_EVENTO, {"id_aluno": id_aluno, "chave": e.chave, "tipo": e.tipo, "xp": e.xp,
                                         "descricao": e.descricao[:200], "data": e.data,
                                         "versao": r.VERSAO_REGRAS})


def _eventos(conexao: Connection, id_aluno: str) -> list[dict]:
    return [dict(x) for x in conexao.execute(EVENTOS, {"id_aluno": id_aluno}).mappings()]


def ativo(conexao: Connection, id_aluno: str) -> bool:
    situacao = conexao.execute(VINCULO, {"id_aluno": id_aluno}).scalar()
    return situacao in (None, "ATIVO")


def sincronizar(conexao: Connection, id_aluno: str, hoje: date, frequencia_minima: float,
                minimo_grupo: int = 5) -> dict:
    agora = _agora()
    conexao.execute(CRIAR_ESTADO, {"id_aluno": id_aluno, "visual": json.dumps(r.VISUAL_PADRAO)})
    antes = dict(conexao.execute(ESTADO, {"id_aluno": id_aluno}).mappings().first())
    d = _dados(conexao, id_aluno)
    existentes = _eventos(conexao, id_aluno)
    primeira = not existentes
    novos = r.eventos_de_entregas(d["atividades"], hoje) + r.eventos_de_atendimentos(d["agendamentos"], hoje)
    presenca = r.evento_presenca(d["frequencias"], frequencia_minima, hoje)
    if presenca is not None:
        novos.append(presenca)
    _inserir(conexao, id_aluno, novos, existentes)

    semana = r.segunda(hoje)
    missoes = [dict(x) for x in conexao.execute(MISSOES, {"id_aluno": id_aluno}).mappings()]
    if not any(m["semana"] == semana for m in missoes):
        for ordem, m in enumerate(r.gerar_missoes(d["atividades"], d["frequencias"], frequencia_minima, hoje), 1):
            conexao.execute(INSERIR_MISSAO, {"id_aluno": id_aluno, "semana": semana, "ordem": ordem,
                                             "codigo": m["codigo"], "titulo": m["titulo"][:200],
                                             "alvo": json.dumps(m["alvo"]), "xp": m["xp"]})
        missoes = [dict(x) for x in conexao.execute(MISSOES, {"id_aluno": id_aluno}).mappings()]

    ofensiva = r.calcular_ofensiva(d["atividades"], r.semanas_protegidas(d["alertas"], hoje), hoje)
    existentes = _eventos(conexao, id_aluno)
    chaves = {e["chave"] for e in existentes}
    feitas = []
    for m in missoes:
        if m["concluida_em"] is not None or m["semana"] < semana - timedelta(days=21):
            continue
        quando = r.missao_concluida(m, d["atividades"], d["frequencias"], ofensiva.semanas, chaves, hoje)
        if quando is not None:
            conexao.execute(CONCLUIR_MISSAO, {"id": m["id_missao"], "data": quando})
            m["concluida_em"] = quando
            feitas.append(r.Evento(f"missao:{m['id_missao']}", "MISSAO", m["xp"],
                                   f"Missão cumprida: {m['titulo']}", quando))
    _inserir(conexao, id_aluno, feitas, existentes)

    existentes = _eventos(conexao, id_aluno)
    melhor = max(ofensiva.melhor, antes["melhor_ofensiva"])
    obtidas = r.conquistas_obtidas(ofensiva.semanas, existentes, d["agendamentos"], melhor,
                                   tm.alcateia(conexao, id_aluno, hoje, minimo_grupo))
    novas = []
    for codigo in sorted(obtidas):
        if conexao.execute(INSERIR_CONQUISTA, {"id_aluno": id_aluno, "codigo": codigo, "agora": agora}).scalar():
            novas.append(codigo)
    if novas:
        _inserir(conexao, id_aluno, [r.Evento(f"conquista:{c}", "CONQUISTA", r.XP["CONQUISTA"],
                                              f"Conquista: {r.CONQUISTAS[c][0]}", hoje) for c in novas],
                 existentes)
        existentes = _eventos(conexao, id_aluno)

    xp = sum(e["xp"] for e in existentes)
    nivel = r.nivel_de(xp)
    conexao.execute(ATUALIZAR_ESTADO, {"id_aluno": id_aluno, "xp": xp, "nivel": nivel["numero"],
                                       "ofensiva": ofensiva.atual, "melhor": melhor, "agora": agora})
    return {"dados": d, "eventos": existentes, "missoes": missoes, "ofensiva": ofensiva, "xp": xp,
            "nivel": nivel, "melhor_ofensiva": melhor, "novas_conquistas": novas, "primeira": primeira,
            "subiu_de": antes["nivel"] if nivel["numero"] > antes["nivel"] else None}


def registrar_semana_aberta(conexao: Connection, id_aluno: str, hoje: date) -> bool:
    existentes = _eventos(conexao, id_aluno)
    evento = r.evento_semana_aberta(hoje)
    if any(e["chave"] == evento.chave for e in existentes):
        return False
    _inserir(conexao, id_aluno, [evento], existentes)
    return True


def minha_semana(atividades: list[dict], hoje: date) -> dict:
    inicio = r.segunda(hoje)
    fim = inicio + timedelta(days=6)
    itens = []
    for a in atividades:
        if a["entregue_em"] is None and a["prazo_em"] <= fim or inicio <= a["prazo_em"] <= fim:
            if a["entregue_em"] is not None:
                situacao = "ENTREGUE"
            elif a["prazo_em"] < hoje:
                situacao = "ATRASADA"
            elif a["prazo_em"] == hoje:
                situacao = "HOJE"
            else:
                situacao = "A_VENCER"
            xp = r.XP["ENTREGA_ATRASADA"] if situacao == "ATRASADA" else r.XP["ENTREGA_NO_PRAZO"]
            itens.append({"titulo": a["titulo"], "disciplina": a["disciplina"], "prazo": a["prazo_em"].isoformat(),
                          "dia": r.data_curta(a["prazo_em"]), "situacao": situacao,
                          "xp": 0 if situacao == "ENTREGUE" else xp})
    ordem = {"ATRASADA": 0, "HOJE": 1, "A_VENCER": 2, "ENTREGUE": 3}
    itens.sort(key=lambda x: (ordem[x["situacao"]], x["prazo"]))
    return {"inicio": inicio.isoformat(), "fim": fim.isoformat(), "itens": itens}


def montar_resposta(conexao: Connection, id_aluno: str, sinc: dict, hoje: date) -> dict:
    estado = dict(conexao.execute(ESTADO, {"id_aluno": id_aluno}).mappings().first())
    conquistas = {x["codigo"]: x["obtida_em"] for x in conexao.execute(CONQUISTAS, {"id_aluno": id_aluno}).mappings()}
    nivel = sinc["nivel"]
    melhor = sinc["melhor_ofensiva"]
    visual = r.visual_valido(estado["visual"], nivel["numero"], set(conquistas), melhor)
    visto = estado["visto_em"]
    novidades = [{"tipo": "conquista", "codigo": c, "nome": r.CONQUISTAS[c][0], "texto": r.CONQUISTAS[c][1]}
                 for c, quando in sorted(conquistas.items(), key=lambda x: x[1])
                 if visto is None or quando > visto]
    if nivel["numero"] > estado["nivel_visto"]:
        novidades.insert(0, {"tipo": "nivel", "codigo": str(nivel["numero"]), "nome": nivel["nome"],
                             "texto": nivel["descricao"]})
    if visto is None:
        novidades = [n for n in novidades if n["tipo"] == "nivel"][:1] if nivel["numero"] > 1 else []
    nome_temporada, ini, fim = r.temporada(hoje)
    semana = r.segunda(hoje)
    eventos = sinc["eventos"]
    ofensiva = sinc["ofensiva"]

    def situacao_missao(m):
        if m["concluida_em"] is not None:
            return "CONCLUIDA"
        return "EM_ANDAMENTO" if m["semana"] == semana else "NAO_CONCLUIDA"

    return {
        "xp": sinc["xp"],
        "nivel": nivel,
        "niveis": [{"numero": n, "nome": nome, "xp": xp, "descricao": desc} for n, nome, xp, desc in r.NIVEIS],
        "titulo": r.titulo_exibido(visual, nivel),
        "temporada": {"nome": nome_temporada,
                      "xp": sum(e["xp"] for e in eventos if ini <= e["ocorrido_em"] <= fim)},
        "ofensiva": {"atual": ofensiva.atual, "melhor": melhor, "patas_restantes": ofensiva.patas_restantes,
                     "patas_por_mes": r.PATAS_POR_MES,
                     "semanas": [{"inicio": s.inicio.isoformat(), "situacao": s.situacao, "prazos": s.prazos,
                                  "no_prazo": s.no_prazo} for s in ofensiva.semanas[-12:]]},
        "missoes": [{"titulo": m["titulo"], "xp": m["xp"], "situacao": situacao_missao(m),
                     "concluida_em": m["concluida_em"].isoformat() if m["concluida_em"] else None}
                    for m in sinc["missoes"] if m["semana"] == semana],
        "semana_aberta": f"semana_aberta:{semana.isoformat()}" in {e["chave"] for e in eventos},
        "conquistas": [{"codigo": c, "nome": n, "texto": t, "emblema": em,
                        "obtida_em": conquistas[c].isoformat() if c in conquistas else None}
                       for c, (n, t, em) in r.CONQUISTAS.items()],
        "progresso": r.progresso_mensal(sinc["dados"]["atividades"], hoje),
        "historico": [{"descricao": e["descricao"], "xp": e["xp"], "data": e["ocorrido_em"].isoformat()}
                      for e in eventos[:15]],
        "visual": visual,
        "catalogo": r.catalogo_visual(nivel["numero"], set(conquistas), melhor),
        "categorias": r.CATEGORIAS_VISUAL,
        "tabela_xp": [{"acao": a, "xp": x} for a, x in r.TABELA_XP],
        "teto_diario": r.TETO_DIARIO,
        "oculta": estado["oculta"],
        "apelido": estado.get("apelido"),
        "no_ranking": estado.get("no_ranking", False),
        "novidades": novidades,
    }


def marcar_visto(conexao: Connection, id_aluno: str, nivel: int) -> None:
    conexao.execute(MARCAR_VISTO, {"id_aluno": id_aluno, "agora": _agora(), "nivel": nivel})


def salvar_visual(conexao: Connection, id_aluno: str, pedido: dict, hoje: date, frequencia_minima: float,
                  minimo_grupo: int = 5) -> dict:
    sinc = sincronizar(conexao, id_aluno, hoje, frequencia_minima, minimo_grupo)
    conquistas = {x["codigo"] for x in conexao.execute(CONQUISTAS, {"id_aluno": id_aluno}).mappings()}
    recusados = []
    for cat, escolhido in pedido.items():
        item = next((x for x in r.COSMETICOS.get(cat, []) if x[0] == escolhido), None)
        if item is None or not r.liberado(item[2], sinc["nivel"]["numero"], conquistas, sinc["melhor_ofensiva"]):
            recusados.append(cat)
    if recusados:
        return {"recusados": recusados}
    estado = conexao.execute(ESTADO, {"id_aluno": id_aluno}).mappings().first()
    visual = {**r.VISUAL_PADRAO, **(estado["visual"] or {}), **pedido}
    conexao.execute(SALVAR_VISUAL, {"id_aluno": id_aluno, "visual": json.dumps(visual)})
    return {"visual": visual}


def salvar_oculta(conexao: Connection, id_aluno: str, oculta: bool) -> None:
    conexao.execute(CRIAR_ESTADO, {"id_aluno": id_aluno, "visual": json.dumps(r.VISUAL_PADRAO)})
    conexao.execute(SALVAR_OCULTA, {"id_aluno": id_aluno, "oculta": oculta})


def dados_da_jornada(conexao: Connection, id_aluno: str) -> dict:
    p = {"id_aluno": id_aluno}
    estado = conexao.execute(ESTADO, p).mappings().first()
    if estado is None:
        return {}
    return {
        "xp_total": estado["xp_total"], "nivel": estado["nivel"], "ofensiva": estado["ofensiva"],
        "melhor_ofensiva": estado["melhor_ofensiva"], "visual": estado["visual"], "oculta": estado["oculta"],
        "apelido": estado.get("apelido"), "no_ranking": estado.get("no_ranking"),
        "conquistas": [{"codigo": x["codigo"], "obtida_em": x["obtida_em"].isoformat()}
                       for x in conexao.execute(CONQUISTAS, p).mappings()],
        "eventos": [{"descricao": e["descricao"], "xp": e["xp"], "data": e["ocorrido_em"].isoformat()}
                    for e in _eventos(conexao, id_aluno)],
        "missoes": [{"semana": m["semana"].isoformat(), "titulo": m["titulo"], "xp": m["xp"],
                     "concluida_em": m["concluida_em"].isoformat() if m["concluida_em"] else None}
                    for m in conexao.execute(MISSOES, p).mappings()],
    }
