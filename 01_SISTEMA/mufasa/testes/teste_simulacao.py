import json
from datetime import date, datetime, timedelta, timezone

import pytest

from app import relogio, simulacao
from testes.conftest import entrar, sql

FUSO = timezone(timedelta(hours=-3))


def test_relogio_converte_tempo_acelerado_e_pausa():
    inicio = datetime(2026, 11, 16, 12, tzinfo=timezone.utc)
    linha = {"inicio_real": inicio, "inicio_simulado": datetime(2026, 8, 17, 10, tzinfo=timezone.utc),
             "velocidade": 1440, "pausado_em": None}
    assert relogio.converter(inicio + timedelta(minutes=1), linha) == datetime(2026, 8, 18, 10, tzinfo=timezone.utc)
    linha["pausado_em"] = inicio + timedelta(minutes=2)
    assert relogio.converter(inicio + timedelta(hours=5), linha) == datetime(2026, 8, 19, 10, tzinfo=timezone.utc)
    assert relogio.converter(inicio, None) == inicio


def test_relogio_desligado_usa_hora_real(monkeypatch):
    monkeypatch.delenv("MUFASA_SIMULACAO", raising=False)
    relogio.esquecer()
    antes = datetime.now(timezone.utc)
    assert antes <= relogio.agora() <= datetime.now(timezone.utc)


def test_passos_do_simulador_seguem_o_dia_letivo():
    from scripts import simulador as s
    passo = s.momento(date(2026, 8, 17), 8)
    assert s.proximo(passo) == s.momento(date(2026, 8, 17), 14)
    assert s.proximo(s.momento(date(2026, 8, 17), 22)) == s.momento(date(2026, 8, 18), 8)
    assert s.semana_de(date(2026, 9, 25)) == 6
    assert s.fim_letivo().isoweekday() == 5


def test_nota_parcial_combina_atividades_e_provas():
    from scripts import simulador as s
    calc = s.Simulacao.nota_parcial
    m = {"va1": None, "va2": None, "va3": None, "soma_atividades": 16.0, "qtd_atividades": 2}
    assert calc(None, m) == 8.0
    m["va1"] = 6.0
    assert calc(None, m) == pytest.approx(0.6 * 6 + 0.4 * 8)
    assert calc(None, {"va1": None, "va2": None, "va3": None, "soma_atividades": 0, "qtd_atividades": 0}) is None


def _aluno_simulado(**extra):
    base = {"persona": "em_queda", "engajamento": 0.4, "habilidade": 6.0, "queda_em": date(2026, 10, 1),
            "choque_ate": date(2026, 10, 30), "choque_causa": "FINANCEIRA", "evadiu_em": None, "intervencoes": 0,
            "primeira_intervencao": None, "apoio_ate": None}
    base.update(extra)
    return base


def test_atendimento_do_nucleo_resolve_imprevisto_e_reforca_o_aluno():
    import random
    from types import SimpleNamespace
    from scripts import simulador as s
    dia = date(2026, 10, 10)
    sim = SimpleNamespace(alunos={"A1": _aluno_simulado(), "A2": _aluno_simulado(choque_causa="FAMILIAR")})
    s.Simulacao.intervir(sim, "A1", dia, random.Random(1), "ENCAMINHAMENTO_FINANCEIRO")
    a = sim.alunos["A1"]
    assert a["choque_ate"] == dia
    assert a["engajamento"] > 0.4 and a["intervencoes"] == 1 and a["apoio_ate"] == dia + timedelta(days=21)
    s.Simulacao.intervir(sim, "A2", dia, random.Random(1), "ORIENTACAO_ACADEMICA")
    b = sim.alunos["A2"]
    assert b["choque_ate"] == date(2026, 10, 20)
    assert b["habilidade"] > 6.0


def test_segunda_chamada_refaz_prova_de_quem_faltou():
    import random
    from types import SimpleNamespace
    from scripts import simulador as s

    class Conexao:
        def __init__(self):
            self.eventos = []

        def execute(self, consulta, valores=None):
            self.eventos.append(valores)

    alunos = {"A1": _aluno_simulado(engajamento=0.9, choque_ate=None, persona="engajado"),
              "A2": _aluno_simulado(engajamento=0.0, choque_ate=None, evadiu_em=date(2026, 9, 1))}
    matriculas = {"M1": {"id_aluno": "A1", "va1": 0.0}, "M2": {"id_aluno": "A2", "va1": 0.0}}
    sim = SimpleNamespace(alunos=alunos, matriculas=matriculas)
    sim.efetivo = lambda a, dia: s.Simulacao.efetivo(sim, a, dia)
    c = Conexao()
    mudaram = s.Simulacao.segunda_chamada(sim, c, date(2026, 10, 2), random.Random(3), "va1")
    assert mudaram == {"M1"} and matriculas["M1"]["va1"] > 0 and matriculas["M2"]["va1"] == 0.0
    assert c.eventos and c.eventos[0]["tipo"] == "SEGUNDA_CHAMADA"


def test_risco_social_pesa_renda_trabalho_e_distancia():
    from scripts import simulador as s
    assert s.risco_social({}) == 0
    alto = s.risco_social({"renda_per_capita": 300, "trabalha": "Tempo integral", "tempo_deslocamento_min": 120})
    assert alto == pytest.approx(0.8)


def test_api_responde_simulacao_desligada(cliente, monkeypatch):
    monkeypatch.delenv("MUFASA_SIMULACAO", raising=False)
    corpo = cliente.get("/api/v1/simulacao", headers=entrar(cliente, "admin")).json()
    assert corpo["ativa"] is False and "INICIAR_SIMULACAO" in corpo["mensagem"]
    assert cliente.get("/api/v1/simulacao", headers=entrar(cliente, "ALU0001")).status_code == 403
    r = cliente.post("/api/v1/simulacao/relogio", json={"acao": "pausar"}, headers=entrar(cliente, "admin"))
    assert r.status_code == 404


def test_painel_da_simulacao_controle_e_relatorio(cliente, monkeypatch):
    monkeypatch.setenv("MUFASA_SIMULACAO", "1")
    sql(cliente, "DELETE FROM simulacao_metricas; DELETE FROM simulacao_eventos; DELETE FROM simulacao_estado; "
                 "DELETE FROM simulacao_relogio")
    sql(cliente, "INSERT INTO simulacao_relogio (id, inicio_real, inicio_simulado, velocidade) "
                 "VALUES (1, now(), '2026-08-17 08:00-03', 1440)")
    sql(cliente, "INSERT INTO simulacao_estado (id, semente, inicio_letivo, fim_letivo, proximo_passo, situacao) "
                 "VALUES (1, 7, '2026-08-17', '2026-12-18', '2026-08-17 14:00-03', 'RODANDO')")
    try:
        with cliente.engine.begin() as c:
            dados = simulacao.coletar(c, date(2026, 8, 17), datetime(2026, 8, 17, 22, tzinfo=FUSO),
                                      {"api": {"chamadas": 3, "falhas": 0, "p95_ms": 40.0}})
            c.exec_driver_sql("INSERT INTO simulacao_metricas (dia, dados) VALUES ('2026-08-17', %s)",
                              (json.dumps(dados),))
        assert set(dados["niveis"]) == set(simulacao.NIVEIS) and dados["banco_mb"] > 0
        admin = entrar(cliente, "admin")
        corpo = cliente.get("/api/v1/simulacao", headers=admin).json()
        assert corpo["ativa"] and corpo["pode_controlar"] and len(corpo["metricas"]) == 1
        assert cliente.get("/api/v1/simulacao", headers=entrar(cliente, "coord.ia")).json()["pode_controlar"] is False
        r = cliente.post("/api/v1/simulacao/relogio", json={"acao": "pausar"}, headers=admin)
        assert r.status_code == 200 and r.json()["pausado"] is True
        r = cliente.post("/api/v1/simulacao/relogio", json={"acao": "velocidade", "velocidade": 8640}, headers=admin)
        assert r.json()["velocidade"] == 8640 and r.json()["pausado"] is True
        r = cliente.post("/api/v1/simulacao/relogio", json={"acao": "retomar"}, headers=admin)
        assert r.json()["pausado"] is False
        assert cliente.post("/api/v1/simulacao/relogio", json={"acao": "pausar"},
                            headers=entrar(cliente, "coord.ia")).status_code == 403
        texto = cliente.get("/api/v1/simulacao/relatorio", headers=admin).json()["markdown"]
        assert texto.startswith("# Relatório da simulação") and "Problemas encontrados" in texto
    finally:
        sql(cliente, "DELETE FROM simulacao_metricas; DELETE FROM simulacao_estado; DELETE FROM simulacao_relogio")
        relogio.esquecer()


def test_matricula_alterada_sempre_enfileira_recalculo(cliente):
    sql(cliente, "DELETE FROM fila_recalculo")
    sql(cliente, "UPDATE matriculas SET frequencia_pct = 70 WHERE id_matricula = 'MAT4'")
    fila = sql(cliente, "SELECT id_aluno, motivo FROM fila_recalculo")
    assert [(f["id_aluno"], f["motivo"]) for f in fila] == [("ALU0002", "matriculas")]
    sql(cliente, "UPDATE matriculas SET frequencia_pct = 95 WHERE id_matricula = 'MAT4'")
