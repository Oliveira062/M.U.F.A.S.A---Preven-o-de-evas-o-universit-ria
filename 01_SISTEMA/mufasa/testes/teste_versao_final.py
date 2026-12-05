import pytest

from app.chatbot import cruzamento as cz
from app.chatbot import intencoes as it
from testes.conftest import SENHA, URLS, sql
from testes.conftest import entrar as _entrar

PERGUNTA_JOAO = ("eu quero que cruze os dados da distância em que os alunos moram da faculdade, juntamente com a "
                 "renda média e o tempo de trabalho e me traga uma média de quantos estão em risco alto")


def test_pedido_do_joao_vira_cruzamento_de_tres_dimensoes():
    assert cz.parece_cruzamento(PERGUNTA_JOAO)
    pedido = cz.interpretar(PERGUNTA_JOAO)
    assert [d.chave for d in pedido.dimensoes] == ["distancia", "renda", "trabalho"]
    assert pedido.alvo == ["Alto"]
    assert pedido.filtros == []


def test_cruzamento_entende_limites_numericos():
    pedido = cz.interpretar("quantos alunos que trabalham mais de 6 horas e moram a mais de 20 km estão em risco crítico")
    filtros = {(d.chave, op, v) for d, op, v in pedido.filtros}
    assert ("trabalho", ">", 6.0) in filtros
    assert ("distancia", ">", 20.0) in filtros
    assert pedido.alvo == ["Crítico"]


def test_renda_em_salarios_minimos_vira_reais():
    pedido = cz.interpretar("percentual em risco de quem tem renda abaixo de 2 salários mínimos")
    (d, op, v), = pedido.filtros
    assert d.chave == "renda" and op == "<" and v == pytest.approx(2 * cz.SALARIO_MINIMO)


def test_lista_de_alunos_continua_sendo_busca():
    assert not cz.parece_cruzamento("quais alunos moram a mais de 20 km com frequência abaixo de 70%")
    assert it.classificar("quais alunos moram a mais de 20 km com frequência abaixo de 70%", "NUCLEO_APOIO",
                          None).intencao == it.BUSCA_ALUNOS


def test_classificacao_das_novas_perguntas_da_equipe():
    assert it.classificar(PERGUNTA_JOAO, "COORDENACAO", None).intencao == it.CRUZAMENTO
    assert it.classificar("quais turmas têm mais alunos em risco?", "COORDENACAO", None).intencao == it.RANKING_TURMAS
    assert it.classificar("cruze renda e frequência com o risco", "DIRECAO", None).intencao == it.CRUZAMENTO


def _linha(nivel, distancia, renda):
    return {"nivel_risco": nivel, "distancia_km": distancia, "renda_familiar_mensal": renda}


def test_analise_oculta_grupo_pequeno_e_calcula_percentual():
    linhas = [_linha("Alto", 2, 1000) for _ in range(6)] + [_linha("Baixo", 2, 1000) for _ in range(4)]
    linhas += [_linha("Alto", 40, 1000) for _ in range(3)]
    pedido = cz.Pedido([cz.POR_CHAVE["distancia"]], ["Alto"])
    analise = cz.analisar(linhas, pedido)
    assert analise.total == 13 and analise.no_alvo == 9
    grupos = {g["faixa"]: g for g in analise.por_dimensao[0]["grupos"]}
    assert grupos["até 5 km"]["percentual"] == 60.0
    assert grupos["mais de 20 km"]["alunos"] is None
    texto, dados = cz.redigir(analise, pedido, "de seu curso")
    assert "oculto" in texto and "60,0%" in texto
    assert all(d["alunos"] is None or d["alunos"] >= cz.GRUPO_MINIMO for d in dados)


def test_combinacoes_so_com_grupos_de_cinco_ou_mais():
    linhas = [_linha("Alto", 2, 1000) for _ in range(5)] + [_linha("Baixo", 30, 9000) for _ in range(5)]
    linhas += [_linha("Alto", 30, 1000)]
    pedido = cz.Pedido([cz.POR_CHAVE["distancia"], cz.POR_CHAVE["renda"]], ["Alto"])
    analise = cz.analisar(linhas, pedido)
    assert [c["alunos"] for c in analise.combinacoes] == [5, 5]
    assert analise.combinacoes[0]["percentual"] == 100.0


class _Servicos:
    def __init__(self, api, chat):
        self.api, self.chat, self.engine = api, chat, api.engine

    def post(self, caminho, **kw):
        return (self.api if caminho.startswith("/api/v1/auth") else self.chat).post(caminho, **kw)


@pytest.fixture(scope="module")
def servicos(cliente, cliente_chat):
    return _Servicos(cliente, cliente_chat)


def _perguntar(servicos, login, texto):
    return servicos.post("/api/v1/chat/consultas", json={"texto": texto},
                         headers=_entrar(servicos, login)).json()


def test_coordenacao_cruza_dados_sem_receber_lista_de_alunos(servicos):
    corpo = _perguntar(servicos, "coord.ia", PERGUNTA_JOAO)
    assert corpo["intencao"] == it.CRUZAMENTO and not corpo["recusa"]
    assert corpo["registros_considerados"] > 0
    assert all("matricula" not in d and "nome" not in d for d in corpo["dados"])
    assert "Cruzei distância de casa, renda familiar e horas de trabalho" in corpo["resposta"]


def test_docente_nao_cruza_dado_socioeconomico(servicos):
    corpo = _perguntar(servicos, "prof.um", "cruze renda e frequência com o risco")
    assert corpo["intencao"] == it.CRUZAMENTO
    assert corpo["filtros_aplicados"]["dimensoes"] == ["frequência"]
    assert "socioeconômicos" in corpo["resposta"]


def test_direcao_cruza_dados_agregados(servicos):
    corpo = _perguntar(servicos, "direcao", "cruze frequência e média com o risco crítico")
    assert corpo["intencao"] == it.CRUZAMENTO and not corpo["recusa"]


def test_ranking_de_turmas(servicos):
    corpo = _perguntar(servicos, "coord.ia", "quais turmas têm mais alunos em risco?")
    assert corpo["intencao"] == it.RANKING_TURMAS
    assert all(d["alunos"] >= 5 for d in corpo["dados"])


def test_maior_risco_mostra_total_real_e_ordena_por_score(servicos):
    corpo = _perguntar(servicos, "coord.ia", "alunos de maior risco")
    scores = [d["score"] for d in corpo["dados"] if d["score"] is not None]
    assert scores == sorted(scores, reverse=True)
    assert corpo["registros_considerados"] >= len(corpo["dados"])


def test_notificacoes_do_mesmo_tipo_sao_agrupadas(cliente):
    usuario = sql(cliente, "SELECT id_usuario FROM usuarios WHERE login = 'coord2.ia'")[0]["id_usuario"]
    sql(cliente, "DELETE FROM notificacoes WHERE id_usuario = :u", {"u": usuario})
    for nivel in ("Crítico", "Alto", "Crítico"):
        sql(cliente, "SELECT notificar_agrupado(:u, now(), 'PRAZO_VENCIDO', 'Prazo vencido', :t, NULL)",
            {"u": usuario, "t": f"Um alerta {nivel} passou do prazo sem atendimento registrado."})
    sql(cliente, "SELECT notificar_agrupado(:u, now(), 'ALERTA_NOVO', 'Novos alertas', :t, NULL)",
        {"u": usuario, "t": "30 alunos entraram na fila de alertas: 10 Crítico, 20 Alto."})
    linhas = sql(cliente, "SELECT tipo, quantidade, itens, texto FROM notificacoes WHERE id_usuario = :u "
                          "ORDER BY tipo", {"u": usuario})
    assert len(linhas) == 2
    novo, prazo = linhas
    assert novo["quantidade"] == 30
    assert prazo["quantidade"] == 3 and prazo["itens"] == {"Crítico": 2, "Alto": 1}
    assert prazo["texto"].startswith("3 alertas passaram do prazo")
    lista = cliente.get("/api/v1/conta/notificacoes", headers=_entrar(cliente, "coord2.ia")).json()
    assert {n["quantidade"] for n in lista} == {3, 30}


def test_notificacao_lida_nao_recebe_novos_avisos(cliente):
    usuario = sql(cliente, "SELECT id_usuario FROM usuarios WHERE login = 'coord2.ia'")[0]["id_usuario"]
    sql(cliente, "DELETE FROM notificacoes WHERE id_usuario = :u", {"u": usuario})
    texto = "Um alerta Alto passou do prazo sem atendimento registrado."
    sql(cliente, "SELECT notificar_agrupado(:u, now(), 'PRAZO_VENCIDO', 'Prazo vencido', :t, NULL)", {"u": usuario, "t": texto})
    sql(cliente, "UPDATE notificacoes SET lida_em = now() WHERE id_usuario = :u", {"u": usuario})
    sql(cliente, "SELECT notificar_agrupado(:u, now(), 'PRAZO_VENCIDO', 'Prazo vencido', :t, NULL)", {"u": usuario, "t": texto})
    assert len(sql(cliente, "SELECT 1 FROM notificacoes WHERE id_usuario = :u", {"u": usuario})) == 2


def test_aluno_com_erro_nao_trava_a_fila(cliente, monkeypatch):
    from sqlalchemy import create_engine

    from app.servico_calculo import recalculo
    from app.servico_calculo.__main__ import carregar_parametros

    original = recalculo.montar_dados

    def montar(conexao, id_aluno, p, hoje):
        if id_aluno == "ALU0002":
            raise RuntimeError("dado corrompido")
        return original(conexao, id_aluno, p, hoje)

    monkeypatch.setattr(recalculo, "montar_dados", montar)
    sql(cliente, "DELETE FROM fila_recalculo_erros")
    engine = create_engine(URLS["CALCULO_DATABASE_URL"], hide_parameters=True)
    p = carregar_parametros(engine)
    for tentativa in range(1, 4):
        sql(cliente, "INSERT INTO fila_recalculo (id_aluno, motivo) VALUES ('ALU0001', 'teste') "
                     "ON CONFLICT (id_aluno) DO NOTHING")
        sql(cliente, "INSERT INTO fila_recalculo (id_aluno, motivo) VALUES ('ALU0002', 'teste') "
                     "ON CONFLICT (id_aluno) DO NOTHING")
        sql(cliente, "UPDATE fila_recalculo SET disponivel_em = now() - interval '1 second'")
        with engine.begin() as c:
            recalculo.processar_lote(c, p)
        fila = {l["id_aluno"]: l for l in sql(cliente, "SELECT id_aluno, tentativas FROM fila_recalculo")}
        assert "ALU0001" not in fila
        if tentativa < 3:
            assert fila["ALU0002"]["tentativas"] == tentativa
    engine.dispose()
    erros = sql(cliente, "SELECT id_aluno, tentativas, erro FROM fila_recalculo_erros")
    assert [(e["id_aluno"], e["tentativas"]) for e in erros] == [("ALU0002", 3)]
    assert "dado corrompido" in erros[0]["erro"]


def _alerta_sem_responsavel(cliente, aluno: str, nivel: str = "ALTO") -> int:
    score = sql(cliente, "SELECT id_score FROM scores_risco WHERE id_aluno = :a ORDER BY id_score DESC LIMIT 1",
                {"a": aluno})[0]["id_score"]
    sql(cliente, "UPDATE alertas SET situacao = 'ENCERRADO', encerrado_em = now(), causa = 'NAO_IDENTIFICADA', "
                 "desfecho = 'PERMANECEU', houve_contato = FALSE, acoes_executadas = 'encerrado pelo teste' "
                 "WHERE id_aluno = :a AND situacao <> 'ENCERRADO'", {"a": aluno})
    return sql(cliente, "INSERT INTO alertas (id_aluno, id_score_origem, nivel, prazo_em) VALUES "
                        "(:a, :s, :n, now() + interval '2 days') RETURNING id_alerta",
               {"a": aluno, "s": score, "n": nivel})[0]["id_alerta"]


def test_coordenacao_distribui_alertas_sem_responsavel(cliente):
    id_alerta = _alerta_sem_responsavel(cliente, "ALU0002")
    r = cliente.post("/api/v1/alertas/distribuicao", json={"limite": 50}, headers=_entrar(cliente, "coord.ia"))
    assert r.status_code == 200, r.text
    corpo = r.json()
    assert corpo["atribuidos"] >= 1 and corpo["teto"] > 0
    responsavel = sql(cliente, "SELECT id_responsavel FROM alertas WHERE id_alerta = :i", {"i": id_alerta})[0]
    assert responsavel["id_responsavel"] is not None
    eventos = sql(cliente, "SELECT tipo FROM alerta_eventos WHERE id_alerta = :i", {"i": id_alerta})
    assert any(e["tipo"] == "ATRIBUIDO" for e in eventos)
    assert cliente.post("/api/v1/alertas/distribuicao", json={}, headers=_entrar(cliente, "nucleo.ia")).status_code == 403


def test_resumo_diario_sai_uma_vez_por_dia(cliente):
    _alerta_sem_responsavel(cliente, "ALU0002", "CRITICO")
    sql(cliente, "DELETE FROM notificacoes WHERE tipo = 'RESUMO_DIARIO'")
    momento = "2026-11-17 10:00-03"
    primeiro = sql(cliente, "SELECT enviar_resumo_diario(CAST(:m AS TIMESTAMPTZ))", {"m": momento})[0]
    segundo = sql(cliente, "SELECT enviar_resumo_diario(CAST(:m AS TIMESTAMPTZ))", {"m": momento})[0]
    assert list(primeiro.values())[0] >= 1 and list(segundo.values())[0] == 0
    cedo = sql(cliente, "SELECT enviar_resumo_diario(CAST('2026-11-18 05:00-03' AS TIMESTAMPTZ))")[0]
    assert list(cedo.values())[0] == 0
    texto = sql(cliente, "SELECT texto FROM notificacoes WHERE tipo = 'RESUMO_DIARIO' ORDER BY id_notificacao LIMIT 1")
    assert "alertas" in texto[0]["texto"]


def test_encaminhamento_financeiro_e_registrado(cliente):
    id_alerta = _alerta_sem_responsavel(cliente, "ALU0002")
    r = cliente.post(f"/api/v1/alertas/{id_alerta}/acoes", headers=_entrar(cliente, "coord.ia"),
                     json={"tipo_acao": "ENCAMINHAMENTO_FINANCEIRO", "descricao": "Encaminhado ao financeiro."})
    assert r.status_code == 201, r.text


def test_acesso_mestre_entra_em_qualquer_perfil(cliente, monkeypatch):
    from app.config import obter_configuracao
    sql(cliente, "INSERT INTO usuarios (login, senha_hash, perfil, demonstracao, deve_trocar_senha, termo_versao) "
                 "VALUES ('mestre.teste', :h, 'ADMIN', TRUE, FALSE, '1.0') ON CONFLICT (login) DO NOTHING",
        {"h": sql(cliente, "SELECT senha_hash FROM usuarios WHERE login = 'admin'")[0]["senha_hash"]})
    monkeypatch.setattr("app.api.rotas.LOGIN_MESTRE", "mestre.teste")
    for perfil, esperado in (("COORDENACAO", "COORDENACAO"), ("DOCENTE", "DOCENTE"), ("ALUNO", "ALUNO")):
        r = cliente.post("/api/v1/auth/token", json={"login": "mestre.teste", "senha": SENHA, "perfil": perfil})
        assert r.status_code == 200, r.text
        assert r.json()["perfil"] == esperado
    errado = cliente.post("/api/v1/auth/token", json={"login": "mestre.teste", "senha": "outra", "perfil": "ALUNO"})
    assert errado.status_code == 401
    monkeypatch.setattr(obter_configuracao(), "ambiente", "producao")
    r = cliente.post("/api/v1/auth/token", json={"login": "mestre.teste", "senha": SENHA, "perfil": "ALUNO"})
    assert r.status_code == 401
