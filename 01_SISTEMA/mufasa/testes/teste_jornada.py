from datetime import date, datetime, timedelta, timezone

import pytest

from app import relogio
from app.jornada import regras as r
from testes.conftest import URLS, entrar, sql

HOJE = date(2026, 12, 9)


def _ativ(i, prazo, entregue=None, titulo="Lista", disciplina="Cálculo I"):
    return {"id_atividade": i, "titulo": titulo, "disciplina": disciplina, "prazo_em": prazo, "entregue_em": entregue}


def test_niveis_e_progresso():
    assert r.nivel_de(0)["nome"] == "Filhote"
    n = r.nivel_de(550)
    assert n["nome"] == "Jovem Leão" and n["proximo"] == "Caçador" and n["falta"] == 250
    assert n["progresso"] == 0.5
    topo = r.nivel_de(9999)
    assert topo["nome"] == "Rei da Savana" and topo["proximo"] is None and topo["progresso"] == 1.0


def test_xp_por_entrega_premia_habito_e_nao_nota():
    atividades = [_ativ(1, date(2026, 12, 4), date(2026, 12, 1)), _ativ(2, date(2026, 12, 4), date(2026, 12, 4)),
                  _ativ(3, date(2026, 12, 4), date(2026, 12, 6)), _ativ(4, date(2026, 12, 12))]
    eventos = {e.chave: e for e in r.eventos_de_entregas(atividades, HOJE)}
    assert eventos["entrega:1"].xp == 20 and eventos["antecipada:1"].xp == 10
    assert eventos["entrega:2"].xp == 20 and "antecipada:2" not in eventos
    assert eventos["entrega:3"].tipo == "ENTREGA_ATRASADA" and eventos["entrega:3"].xp == 5
    assert "entrega:4" not in eventos


def test_teto_diario_limita_xp_do_mesmo_dia():
    dia = date(2026, 12, 1)
    eventos = [r.Evento(f"e{i}", "ENTREGA_NO_PRAZO", 20, "x", dia) for i in range(10)]
    saida = r.aplicar_teto(eventos, {dia: 100})
    assert sum(e.xp for e in saida) == r.TETO_DIARIO - 100
    assert saida[-1].xp == 0 and saida[-1].descricao.endswith("(teto diário)")
    conquista = r.aplicar_teto([r.Evento("c", "CONQUISTA", 50, "x", dia)], {dia: r.TETO_DIARIO})
    assert conquista[0].xp == 50


def test_ofensiva_com_patas_e_semana_protegida():
    semanas = [date(2026, 9, 28) + timedelta(days=7 * i) for i in range(8)]
    atividades = []
    for i, s in enumerate(semanas):
        prazo = s + timedelta(days=2)
        entregue = None if i in (2, 3, 4, 6) else prazo
        atividades.append(_ativ(i, prazo, entregue))
    protegidas = {semanas[6]}
    of = r.calcular_ofensiva(atividades, protegidas, date(2026, 12, 2))
    situacoes = [s.situacao for s in of.semanas]
    assert situacoes[:8] == ["COMPLETA", "COMPLETA", "PATA", "PATA", "PERDIDA", "COMPLETA", "PROTEGIDA",
                             "COMPLETA"]
    assert of.atual == 2 and of.melhor == 2


def test_pata_nao_e_gasta_sem_ofensiva():
    atividades = [_ativ(1, date(2026, 11, 3))]
    of = r.calcular_ofensiva(atividades, set(), date(2026, 11, 20))
    assert of.semanas[0].situacao == "PERDIDA" and of.patas_restantes == r.PATAS_POR_MES


def test_imprevisto_do_nucleo_protege_e_motivo_academico_nao():
    acao = datetime(2026, 11, 4, 12, tzinfo=timezone.utc)
    fim = datetime(2026, 11, 12, 12, tzinfo=timezone.utc)
    saude = r.semanas_protegidas([{"primeira_acao_em": acao, "encerrado_em": fim, "causa": "SAUDE"}], HOJE)
    academica = r.semanas_protegidas([{"primeira_acao_em": acao, "encerrado_em": fim, "causa": "ACADEMICA"}], HOJE)
    assert saude == {date(2026, 11, 2), date(2026, 11, 9)}
    assert academica == set()


def test_conquistas_incluem_pedir_ajuda_e_voltar_com_tudo():
    semanas = [r.Semana(date(2026, 10, 5), "PERDIDA"), r.Semana(date(2026, 10, 12), "COMPLETA"),
               r.Semana(date(2026, 10, 19), "COMPLETA")]
    eventos = [{"tipo": "ENTREGA_NO_PRAZO", "xp": 20}]
    obtidas = r.conquistas_obtidas(semanas, eventos, [{"situacao": "MARCADO"}], 2)
    assert {"PRIMEIRO_PASSO", "SEMANA_PERFEITA", "VOLTOU_COM_TUDO", "PEDIU_AJUDA"} <= obtidas
    assert "MES_PERFEITO" not in obtidas
    assert "PEDIU_AJUDA" not in r.conquistas_obtidas(semanas, eventos, [{"situacao": "CANCELADO"}], 2)


def test_missoes_vem_do_que_o_aluno_precisa():
    atividades = [_ativ(1, date(2026, 12, 10), titulo="Trabalho", disciplina="Física"),
                  _ativ(2, date(2026, 12, 1), titulo="Lista 3", disciplina="Cálculo I")]
    freq = [{"id_turma": "T1", "disciplina": "Estatística", "frequencia_pct": 78.0},
            {"id_turma": "T2", "disciplina": "Física", "frequencia_pct": 95.0}]
    missoes = r.gerar_missoes(atividades, freq, 75.0, HOJE)
    assert [m["codigo"] for m in missoes] == ["ENTREGA", "FREQUENCIA", "PLANEJAR"]
    assert "Trabalho" in missoes[0]["titulo"] and "quinta, 10/12" in missoes[0]["titulo"]
    assert "Estatística" in missoes[1]["titulo"] and "78%" in missoes[1]["titulo"]
    sem_nada = r.gerar_missoes([], [], 75.0, HOJE)
    assert [m["codigo"] for m in sem_nada] == ["ANTECIPAR", "SEMANA_COMPLETA", "PLANEJAR"]


def test_conclusao_das_missoes():
    semana = r.segunda(HOJE)
    atividades = [_ativ(1, date(2026, 12, 10), date(2026, 12, 8))]
    entrega = {"semana": semana, "codigo": "ENTREGA", "alvo": {"id_atividade": 1}}
    assert r.missao_concluida(entrega, atividades, [], [], set(), HOJE) == date(2026, 12, 8)
    antecipar = {"semana": semana, "codigo": "ANTECIPAR", "alvo": {}}
    assert r.missao_concluida(antecipar, atividades, [], [], set(), HOJE) == date(2026, 12, 8)
    freq = {"semana": semana, "codigo": "FREQUENCIA", "alvo": {"id_turma": "T1", "inicial": 80.0}}
    atual = [{"id_turma": "T1", "frequencia_pct": 80.0}]
    assert r.missao_concluida(freq, [], atual, [], set(), HOJE) is None
    assert r.missao_concluida(freq, [], atual, [], set(), semana + timedelta(days=7)) == semana + timedelta(days=6)
    planejar = {"semana": semana, "codigo": "PLANEJAR", "alvo": {}}
    assert r.missao_concluida(planejar, [], [], [], {f"semana_aberta:{semana.isoformat()}"}, HOJE) == HOJE


def test_cosmeticos_so_liberam_com_requisito():
    cat = r.catalogo_visual(1, set(), 0)
    juba = {i["id"]: i for i in cat["juba"]}
    assert juba["dourada"]["liberado"] and not juba["neve"]["liberado"]
    assert juba["neve"]["requisito"] == "Chegue ao nível Rei da Savana"
    assert r.visual_valido({"juba": "neve", "acessorio": "flor"}, 1, {"PEDIU_AJUDA"}, 0)["acessorio"] == "flor"
    assert r.visual_valido({"juba": "neve"}, 1, set(), 0)["juba"] == "dourada"
    assert r.visual_valido({"juba": "fogo"}, 1, set(), 4)["juba"] == "fogo"


def test_progresso_compara_com_o_mes_anterior():
    atividades = [_ativ(1, date(2026, 11, 3), date(2026, 11, 3)), _ativ(2, date(2026, 11, 10)),
                  _ativ(3, date(2026, 12, 2), date(2026, 12, 1)), _ativ(4, date(2026, 12, 4), date(2026, 12, 4))]
    p = r.progresso_mensal(atividades, HOJE)
    assert p["mes_atual"] == 100 and p["mes_anterior"] == 50 and p["diferenca"] == 50


@pytest.fixture
def aluno_com_atividades(cliente, monkeypatch):
    hoje = HOJE
    monkeypatch.setattr(relogio, "hoje", lambda: hoje)
    sql(cliente, "DELETE FROM jornada_eventos WHERE id_aluno = 'ALU0004'")
    sql(cliente, "DELETE FROM jornada_missoes WHERE id_aluno = 'ALU0004'")
    sql(cliente, "DELETE FROM jornada_conquistas WHERE id_aluno = 'ALU0004'")
    sql(cliente, "DELETE FROM jornada_aluno WHERE id_aluno = 'ALU0004'")
    sql(cliente, "DELETE FROM atividades_aluno WHERE id_aluno = 'ALU0004'")
    inicio = r.segunda(hoje)
    linhas = []
    for semana in range(6, 0, -1):
        prazo = inicio - timedelta(days=7 * semana) + timedelta(days=2)
        linhas.append((f"Lista {7 - semana}", prazo, prazo - timedelta(days=3)))
    linhas.append(("Trabalho final", inicio + timedelta(days=4), None))
    linhas.append(("Relatório", hoje - timedelta(days=1), None))
    for titulo, prazo, entregue in linhas:
        sql(cliente, "INSERT INTO atividades_aluno (id_aluno, id_turma, titulo, tipo, prazo_em, entregue_em) "
                     "VALUES ('ALU0004', 'IA101-A', :t, 'lista', :p, :e)", {"t": titulo, "p": prazo, "e": entregue})
    return hoje


def test_aluno_ve_a_propria_jornada(cliente, aluno_com_atividades):
    cab = entrar(cliente, "ALU0004")
    r1 = cliente.get("/api/v1/aluno/jornada", headers=cab)
    assert r1.status_code == 200, r1.text
    j = r1.json()
    assert j["xp"] >= 6 * 30
    assert j["nivel"]["nome"] in ("Filhote", "Jovem Leão")
    assert j["ofensiva"]["melhor"] >= 5
    assert len(j["missoes"]) == 3 and j["missoes"][-1]["situacao"] == "EM_ANDAMENTO"
    assert any(c["codigo"] == "MADRUGADOR" and c["obtida_em"] for c in j["conquistas"])
    assert j["visual"]["juba"] == "dourada"
    assert "nota" not in str(j["tabela_xp"]).lower()
    r2 = cliente.get("/api/v1/aluno/jornada", headers=cab).json()
    assert r2["xp"] == j["xp"]


def test_abrir_semana_da_xp_uma_vez_e_conclui_missao(cliente, aluno_com_atividades):
    cab = entrar(cliente, "ALU0004")
    cliente.get("/api/v1/aluno/jornada", headers=cab)
    s1 = cliente.post("/api/v1/aluno/jornada/semana", headers=cab)
    assert s1.status_code == 200, s1.text
    assert s1.json()["ganhou_xp"] is True
    situacoes = {i["titulo"]: i["situacao"] for i in s1.json()["itens"]}
    assert situacoes["Relatório"] == "ATRASADA" and situacoes["Trabalho final"] in ("A_VENCER", "HOJE")
    assert cliente.post("/api/v1/aluno/jornada/semana", headers=cab).json()["ganhou_xp"] is False
    j = cliente.get("/api/v1/aluno/jornada", headers=cab).json()
    assert j["semana_aberta"] is True
    assert j["missoes"][-1]["situacao"] == "CONCLUIDA"


def test_visual_bloqueado_e_recusado(cliente, aluno_com_atividades):
    cab = entrar(cliente, "ALU0004")
    cliente.get("/api/v1/aluno/jornada", headers=cab)
    assert cliente.put("/api/v1/aluno/jornada/visual", json={"juba": "neve"}, headers=cab).status_code == 422
    ok = cliente.put("/api/v1/aluno/jornada/visual", json={"juba": "caramelo", "titulo": "madrugador"}, headers=cab)
    assert ok.status_code == 200, ok.text
    assert cliente.get("/api/v1/aluno/jornada", headers=cab).json()["visual"]["juba"] == "caramelo"
    assert cliente.put("/api/v1/aluno/jornada/visual", json={"juba": "<script>"}, headers=cab).status_code == 422


def test_equipe_nao_ve_jornada_do_aluno(cliente):
    for login in ("coord.ia", "nucleo.ia", "prof.um", "direcao"):
        assert cliente.get("/api/v1/aluno/jornada", headers=entrar(cliente, login)).status_code == 403


def test_jornada_entra_na_portabilidade(cliente, aluno_com_atividades):
    cab = entrar(cliente, "ALU0004")
    cliente.get("/api/v1/aluno/jornada", headers=cab)
    dados = cliente.get("/api/v1/privacidade/meus-dados", headers=cab).json()["jornada_do_leao"]
    assert dados["xp_total"] > 0 and dados["eventos"] and dados["conquistas"]


def test_ocultar_jornada(cliente, aluno_com_atividades):
    cab = entrar(cliente, "ALU0004")
    assert cliente.put("/api/v1/aluno/jornada/preferencias", json={"oculta": True}, headers=cab).json()["oculta"]
    assert cliente.get("/api/v1/aluno/jornada", headers=cab).json()["oculta"] is True
    cliente.put("/api/v1/aluno/jornada/preferencias", json={"oculta": False}, headers=cab)


def test_rodada_diaria_avisa_prazo_e_roda_uma_vez_por_dia(cliente, aluno_com_atividades):
    from sqlalchemy import create_engine

    from app.jornada import diaria
    hoje = aluno_com_atividades
    sql(cliente, "INSERT INTO atividades_aluno (id_aluno, id_turma, titulo, tipo, prazo_em) "
                 "VALUES ('ALU0004', 'IA101-A', 'Questionário surpresa', 'questionario', :p)",
        {"p": hoje + timedelta(days=1)})
    sql(cliente, "DELETE FROM jornada_execucoes WHERE dia = :d", {"d": hoje})
    sql(cliente, "DELETE FROM jornada_lembretes WHERE id_aluno = 'ALU0004'")
    engine = create_engine(URLS["CALCULO_DATABASE_URL"])
    try:
        resultado = diaria.rodar(engine, hoje, 75.0)
        assert resultado is not None and resultado["alunos"] >= 1
        assert diaria.rodar(engine, hoje, 75.0) is None
    finally:
        engine.dispose()
    avisos = sql(cliente, "SELECT n.titulo, n.texto FROM notificacoes n JOIN usuarios u ON u.id_usuario = n.id_usuario "
                          "WHERE u.login = 'ALU0004' AND n.tipo = 'JORNADA'")
    assert any("Questionário surpresa" in (a["texto"] or "") or a["titulo"] == "Falta 1 dia para uma entrega"
               for a in avisos)


@pytest.fixture
def turma_cheia(cliente, aluno_com_atividades):
    alunos = [f"ALU00{i}" for i in range(10, 16)] + ["ALU0004"]
    sql(cliente, "DELETE FROM atividades_aluno WHERE id_turma = 'IA501-A'")
    sql(cliente, "DELETE FROM jornada_conquistas WHERE codigo = 'ALCATEIA'")
    for aluno in alunos:
        for prazo in (date(2026, 11, 10), date(2026, 11, 20), date(2026, 12, 2), date(2026, 12, 7)):
            sql(cliente, "INSERT INTO atividades_aluno (id_aluno, id_turma, titulo, tipo, prazo_em, entregue_em) "
                         "VALUES (:a, 'IA501-A', 'Projeto', 'trabalho', :p, :p)", {"a": aluno, "p": prazo})
    return alunos


def test_ranking_de_turmas_e_alcateia(cliente, turma_cheia):
    cab = entrar(cliente, "ALU0004")
    t = cliente.get("/api/v1/aluno/jornada/turmas", headers=cab)
    assert t.status_code == 200, t.text
    corpo = t.json()
    minha = next(x for x in corpo["minhas"] if x["turma"].startswith("Tópicos"))
    assert minha["pct"] == 100 and minha["meta"] and minha["alunos"] >= 5
    assert all(x["alunos"] >= corpo["minimo"] for x in corpo["ranking"])
    assert "ALU0010" not in t.text
    j = cliente.get("/api/v1/aluno/jornada", headers=cab).json()
    assert any(c["codigo"] == "ALCATEIA" and c["obtida_em"] for c in j["conquistas"])


def test_ranking_individual_opcional_com_apelido(cliente, turma_cheia):
    for i, aluno in enumerate(turma_cheia[:6]):
        sql(cliente, "INSERT INTO jornada_aluno (id_aluno, xp_total, nivel, no_ranking, apelido) "
                     "VALUES (:a, 100, 1, TRUE, :ap) ON CONFLICT (id_aluno) DO UPDATE SET no_ranking = TRUE, "
                     "apelido = EXCLUDED.apelido", {"a": aluno, "ap": f"Leao Teste {i}"})
        sql(cliente, "INSERT INTO jornada_eventos (id_aluno, chave, tipo, xp, descricao, ocorrido_em) "
                     "VALUES (:a, 'teste:rk', 'ENTREGA_NO_PRAZO', :xp, 'x', '2026-12-01') ON CONFLICT DO NOTHING",
            {"a": aluno, "xp": 10 * (i + 1)})
    cab = entrar(cliente, "ALU0004")
    cliente.get("/api/v1/aluno/jornada", headers=cab)
    assert cliente.put("/api/v1/aluno/jornada/ranking", json={"participar": True, "apelido": "1234567"},
                       headers=cab).status_code == 422
    assert cliente.put("/api/v1/aluno/jornada/ranking", json={"participar": True, "apelido": "Leao Teste 0"},
                       headers=cab).status_code == 422
    assert cliente.put("/api/v1/aluno/jornada/ranking", json={"participar": True},
                       headers=cab).status_code == 422
    ok = cliente.put("/api/v1/aluno/jornada/ranking", json={"participar": True, "apelido": "Juba Veloz"}, headers=cab)
    assert ok.status_code == 200, ok.text
    rk = cliente.get("/api/v1/aluno/jornada/ranking", headers=cab).json()
    assert rk["visivel"] and rk["participa"] and rk["participantes"] >= 7
    assert rk["eu"]["apelido"] == "Juba Veloz" and rk["eu"]["eu"] is True
    assert [x["posicao"] for x in rk["top"]] == sorted(x["posicao"] for x in rk["top"])
    assert "ALU00" not in str(rk["top"])
    sair = cliente.put("/api/v1/aluno/jornada/ranking", json={"participar": False}, headers=cab)
    assert sair.json()["participa"] is False
    assert cliente.get("/api/v1/aluno/jornada/ranking", headers=cab).json()["eu"] is None
    sql(cliente, "DELETE FROM jornada_eventos WHERE chave = 'teste:rk'")
    sql(cliente, "UPDATE jornada_aluno SET no_ranking = FALSE, apelido = NULL")


def test_menor_de_idade_fica_fora_do_ranking_individual(cliente):
    cab = entrar(cliente, "ALU0002")
    r1 = cliente.put("/api/v1/aluno/jornada/ranking", json={"participar": True, "apelido": "Leaozinho"}, headers=cab)
    assert r1.status_code == 403
    rk = cliente.get("/api/v1/aluno/jornada/ranking", headers=cab).json()
    assert rk["menor"] is True and rk["pode_participar"] is False


def test_equipe_ve_so_o_agregado_das_turmas(cliente, turma_cheia):
    coord = cliente.get("/api/v1/jornada/turmas", headers=entrar(cliente, "coord.ia"))
    assert coord.status_code == 200, coord.text
    corpo = coord.json()
    topicos = next(t for t in corpo["turmas"] if t["turma"].startswith("Tópicos"))
    assert topicos["pct_mes"] == 100 and topicos["alunos"] >= 5
    assert "ALU00" not in coord.text and "xp" not in coord.text.lower()
    prof = cliente.get("/api/v1/jornada/turmas", headers=entrar(cliente, "prof.um")).json()
    assert all(not t["turma"].startswith("Tópicos") for t in prof["turmas"])
    assert cliente.get("/api/v1/jornada/turmas", headers=entrar(cliente, "ALU0004")).status_code == 403
    assert cliente.get("/api/v1/jornada/turmas", headers=entrar(cliente, "nucleo.ia")).status_code == 403


def test_prazo_ainda_aberto_nao_derruba_a_turma(cliente, turma_cheia):
    for aluno in turma_cheia:
        sql(cliente, "INSERT INTO atividades_aluno (id_aluno, id_turma, titulo, tipo, prazo_em) "
                     "VALUES (:a, 'IA501-A', 'Relatório', 'trabalho', :p)", {"a": aluno, "p": HOJE})
    corpo = cliente.get("/api/v1/jornada/turmas", headers=entrar(cliente, "coord.ia")).json()
    topicos = next(t for t in corpo["turmas"] if t["turma"].startswith("Tópicos"))
    assert topicos["pct_mes"] == 100
    sql(cliente, "DELETE FROM atividades_aluno WHERE id_turma = 'IA501-A' AND titulo = 'Relatório'")
