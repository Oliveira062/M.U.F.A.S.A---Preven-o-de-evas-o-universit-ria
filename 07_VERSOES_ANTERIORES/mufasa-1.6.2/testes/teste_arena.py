import collections
import random
from datetime import date

import pytest

from app import relogio
from app.arena import campanha as cp
from app.arena import dados as d
from app.arena import motor as m
from testes.conftest import entrar, sql

HOJE = date(2026, 12, 9)


def _build(rng, pontos):
    classe = rng.choice(list(d.CLASSES))
    eq = {esp: rng.choice([k for k, v in d.ITENS.items() if v["espaco"] == esp]) for esp in d.ESPACOS}
    pesos = [rng.random() for _ in d.ATRIBUTOS]
    soma = sum(pesos)
    return {"classe": classe, "habilidades": rng.sample(d.CLASSES[classe]["habilidades"], 3), "equipamento": eq,
            "atributos": {a: int(pontos * p / soma) for a, p in zip(d.ATRIBUTOS, pesos)}}


def _taxa(regiao, etapa, n=120, delta=0, ciclo=1):
    rng = random.Random(regiao * 100 + etapa)
    pontos = max(0, d.regiao(regiao)["pontos"][etapa - 1] + delta)
    vitorias = 0
    for s in range(n):
        j = m.combatente_jogador(_build(rng, pontos), pontos, "J")
        luta = m.nova_luta(j, m.combatente_inimigo(regiao, etapa, ciclo), "chefe" if etapa == 5 else "trilha", s)
        vitorias += m.simular(luta)["fim"] == "vitoria"
    return vitorias / n


def test_equilibrio_de_itens_classes_e_habilidades():
    rng = random.Random(1)
    placar = collections.defaultdict(lambda: [0, 0])
    for s in range(6000):
        a, b = _build(rng, d.PONTOS_DUELO), _build(rng, d.PONTOS_DUELO)
        j = m.combatente_jogador(a, d.PONTOS_DUELO, "A", total_fixo=d.PONTOS_DUELO)
        venceu = m.simular(m.nova_luta(j, m.combatente_eco(b, "B"), "duelo", s))["fim"] == "vitoria"
        for build, ganhou in ((a, venceu), (b, not venceu)):
            for chave in [build["classe"], *build["equipamento"].values(), *build["habilidades"]]:
                placar[chave][0] += ganhou
                placar[chave][1] += 1
    fora = {k: round(v / n, 3) for k, (v, n) in placar.items() if not 0.43 <= v / n <= 0.57}
    assert not fora, fora
    assert len(placar) == len(d.CLASSES) + len(d.ITENS) + 24


def test_trilha_mais_facil_que_o_chefe_e_pontos_fazem_diferenca():
    for regiao in (1, 3, 5):
        trilha = _taxa(regiao, 1)
        chefe = _taxa(regiao, 5)
        assert trilha > 0.7 and chefe < 0.6 and trilha > chefe
    assert _taxa(2, 5, delta=8) > _taxa(2, 5, delta=-8)


def test_ciclo_seguinte_e_mais_dificil():
    assert _taxa(1, 4, ciclo=2) < _taxa(1, 4)
    assert m.combatente_inimigo(3, 5, 3)["vida"] > m.combatente_inimigo(3, 5, 1)["vida"] * 1.4


def test_tempo_certo_ajuda_mas_nao_decide_sozinho():
    rng = random.Random(5)
    pontos = d.regiao(2)["pontos"][4]
    resultados = {}
    for tempo in ("falhou", "perfeito"):
        v = 0
        for s in range(120):
            j = m.combatente_jogador(_build(rng, pontos), pontos, "J")
            v += m.simular(m.nova_luta(j, m.combatente_inimigo(2, 5), "chefe", s), tempo)["fim"] == "vitoria"
        resultados[tempo] = v / 120
    assert resultados["perfeito"] > resultados["falhou"]


def _luta(regiao, etapa, montagem=None, pontos=20, semente=3):
    montagem = montagem or d.MONTAGEM_INICIAL
    return m.nova_luta(m.combatente_jogador(montagem, pontos, "J"), m.combatente_inimigo(regiao, etapa), "trilha",
                       semente)


def test_quebrar_todos_os_selos_cancela_o_golpe():
    luta = _luta(1, 2)
    luta["inimigo"]["carga"] = {"nome": "Golpe Esmagador", "poder": 2.6, "selos": ["perfuracao"], "tipo": "impacto"}
    luta["inimigo"]["intencao"] = {"acao": "solta_carga"}
    luta["inimigo"]["traco"] = None
    luta["inimigo"]["agilidade"] = 0
    novo, eventos = m.jogar(luta, "atacar", "bom", "bom")
    assert any(e["e"] == "quebra" for e in eventos)
    assert not any(e["e"] == "dano" and e.get("forte") for e in eventos)


def test_otoniel_pune_quem_repete_a_mesma_acao():
    luta = m.nova_luta(m.combatente_jogador(d.MONTAGEM_INICIAL, 12, "J"), m.combatente_inimigo(1, 5), "chefe", 7)
    luta, _ = m.jogar(luta, "atacar")
    _, eventos = m.jogar(luta, "atacar")
    assert any(e["e"] == "padrao" for e in eventos)


def test_integridade_de_josinaldo_cai_com_muitos_golpes():
    mont = dict(d.MONTAGEM_INICIAL, equipamento=dict(d.MONTAGEM_INICIAL["equipamento"], arma="garras_gemeas"))
    luta = m.nova_luta(m.combatente_jogador(mont, 54, "J"), m.combatente_inimigo(4, 5), "chefe", 9)
    assert luta["inimigo"]["camadas"] == 4
    luta, _ = m.jogar(luta, "atacar")
    assert luta["inimigo"]["camadas"] <= 2


def test_duelo_iguala_os_pontos():
    a = dict(d.MONTAGEM_INICIAL, atributos={"vida": 300})
    b = dict(d.MONTAGEM_INICIAL, atributos={"vida": 2})
    assert m.combatente_jogador(a, 0, "A", total_fixo=40)["vida_max"] == \
        m.combatente_jogador(b, 0, "B", total_fixo=40)["vida_max"]


def test_montagem_valida_pontos_itens_e_habilidades():
    lib = cp.itens_liberados(set())
    assert m.validar_montagem(d.MONTAGEM_INICIAL, 0, lib) == []
    assert "pontos_demais" in m.validar_montagem(dict(d.MONTAGEM_INICIAL, atributos={"vida": 5}), 4, lib)
    bloq = dict(d.MONTAGEM_INICIAL, equipamento=dict(d.MONTAGEM_INICIAL["equipamento"], arma="garras_gemeas"))
    assert "item_bloqueado:arma" in m.validar_montagem(bloq, 0, lib)
    assert "habilidades_invalidas" in m.validar_montagem(dict(d.MONTAGEM_INICIAL, habilidades=["eclipse"] * 3), 0, lib)
    assert "garras_gemeas" in cp.itens_liberados({(1, 3, 5)})


def test_chefe_espera_trilha_dias_e_entregas():
    inicio = date(2026, 12, 1)
    vit = {(1, 1, e): inicio for e in range(1, 5)}
    mapa = cp.mapa(1, vit, date(2026, 12, 5), inicio, {1: 20}, 0, False)
    chefe = mapa[0]["etapas"][4]
    assert chefe["situacao"] == "preparando" and chefe["requisitos"]["faltam_dias"] == 6
    mapa = cp.mapa(1, vit, date(2026, 12, 11), inicio, {1: 20}, 0, False)
    assert mapa[0]["etapas"][4]["situacao"] == "disponivel"
    mapa = cp.mapa(1, vit, date(2026, 12, 11), inicio, {1: 2}, 0, False)
    assert not cp.pode_lutar(mapa, 1, 5)[0]
    assert mapa[1]["etapas"][0]["situacao"] == "bloqueada"
    assert cp.preparo([{"materia": "Cálculo I"}, {"materia": "Banco de Dados"}])[2] == 3


@pytest.fixture
def aluno_arena(cliente, monkeypatch):
    monkeypatch.setattr(relogio, "hoje", lambda: HOJE)
    sql(cliente, "DELETE FROM arena_lutas")
    sql(cliente, "DELETE FROM arena_vitorias")
    sql(cliente, "DELETE FROM arena_perfil")
    sql(cliente, "DELETE FROM jornada_aluno WHERE id_aluno = 'ALU0004'")
    sql(cliente, "INSERT INTO jornada_aluno (id_aluno, xp_total) VALUES ('ALU0004', 1000)")
    return entrar(cliente, "ALU0004")


def test_aluno_abre_a_arena_e_luta_na_trilha(cliente, aluno_arena):
    r = cliente.get("/api/v1/aluno/arena", headers=aluno_arena)
    assert r.status_code == 200, r.text
    corpo = r.json()
    assert corpo["pontos"] == 20 and corpo["regioes"][0]["etapas"][0]["situacao"] == "disponivel"
    assert corpo["regioes"][0]["etapas"][4]["situacao"] == "bloqueada"
    assert cliente.post("/api/v1/aluno/arena/lutas", json={"tipo": "campanha", "regiao": 1, "etapa": 5},
                        headers=aluno_arena).status_code == 409
    montagem = dict(d.MONTAGEM_INICIAL, atributos={"vida": 10, "ataque": 10})
    assert cliente.put("/api/v1/aluno/arena/montagem", json=montagem, headers=aluno_arena).status_code == 200
    ruim = dict(montagem, equipamento=dict(montagem["equipamento"], arma="garras_gemeas"))
    assert cliente.put("/api/v1/aluno/arena/montagem", json=ruim, headers=aluno_arena).status_code == 422
    inicio = cliente.post("/api/v1/aluno/arena/lutas", json={"tipo": "campanha", "regiao": 1, "etapa": 1},
                          headers=aluno_arena)
    assert inicio.status_code == 200, inicio.text
    assert cliente.post("/api/v1/aluno/arena/lutas", json={"tipo": "campanha", "regiao": 1, "etapa": 1},
                        headers=aluno_arena).status_code == 409
    luta = inicio.json()["luta"]
    for _ in range(30):
        acao = next(a["id"] for a in luta["acoes"] if a["pode"] and a["id"] != "observar")
        r = cliente.post("/api/v1/aluno/arena/lutas/acao", json={"acao": acao, "tempo_ataque": "perfeito",
                                                                "tempo_defesa": "perfeito"}, headers=aluno_arena)
        assert r.status_code == 200, r.text
        luta = r.json()["luta"]
        if luta["fim"]:
            break
    assert luta["fim"] in ("vitoria", "derrota")
    if luta["fim"] == "vitoria":
        corpo = cliente.get("/api/v1/aluno/arena", headers=aluno_arena).json()
        assert corpo["regioes"][0]["etapas"][0]["situacao"] == "vencida"
    assert "ataque" not in luta["inimigo"] or luta["inimigo"].get("ataque") is None


def test_desistir_e_duelo_contra_eco(cliente, aluno_arena):
    cliente.post("/api/v1/aluno/arena/lutas", json={"tipo": "campanha", "regiao": 1, "etapa": 1}, headers=aluno_arena)
    assert cliente.post("/api/v1/aluno/arena/lutas/desistir", headers=aluno_arena).status_code == 200
    ecos = cliente.get("/api/v1/aluno/arena/ecos", headers=aluno_arena).json()["ecos"]
    assert len(ecos) == 4 and all("ALU" not in e["nome"] for e in ecos)
    r = cliente.post("/api/v1/aluno/arena/lutas", json={"tipo": "duelo", "eco": ecos[0]["ref"]}, headers=aluno_arena)
    assert r.status_code == 200, r.text
    assert r.json()["luta"]["tipo"] == "duelo"
    cliente.post("/api/v1/aluno/arena/lutas/desistir", headers=aluno_arena)


def test_menor_nao_expoe_o_eco_e_equipe_nao_entra(cliente, monkeypatch):
    monkeypatch.setattr(relogio, "hoje", lambda: HOJE)
    menor = entrar(cliente, "ALU0002")
    r = cliente.put("/api/v1/aluno/arena/preferencias", json={"eco_publico": True, "tempo_automatico": False},
                    headers=menor)
    assert r.status_code == 403
    for login in ("coord.ia", "prof.um", "nucleo.ia"):
        assert cliente.get("/api/v1/aluno/arena", headers=entrar(cliente, login)).status_code == 403
    assert cliente.get("/api/v1/arena/demonstracao", headers=menor).status_code == 403


def test_demonstracao_do_admin(cliente, monkeypatch):
    monkeypatch.setattr(relogio, "hoje", lambda: HOJE)
    cab = entrar(cliente, "admin")
    corpo = cliente.get("/api/v1/arena/demonstracao?ciclo=2&kit=5", headers=cab).json()
    assert corpo["demonstracao"] and corpo["pontos"] == d.PONTOS_DEMO
    assert all(e["situacao"] == "disponivel" for r in corpo["regioes"] for e in r["etapas"])
    cliente.post("/api/v1/arena/demonstracao/lutas/desistir", headers=cab)
    r = cliente.post("/api/v1/arena/demonstracao/lutas", json={"regiao": 5, "etapa": 5, "ciclo": 2}, headers=cab)
    assert r.status_code == 200, r.text
    acao = cliente.post("/api/v1/arena/demonstracao/lutas/acao", json={"acao": "atacar"}, headers=cab)
    assert acao.status_code == 200
    assert cliente.post("/api/v1/arena/demonstracao/lutas/desistir", headers=cab).status_code == 200
    assert sql(cliente, "SELECT count(*) AS n FROM arena_lutas WHERE demonstracao AND id_aluno IS NOT NULL")[0]["n"] == 0


def test_arena_entra_no_baixar_meus_dados(cliente, aluno_arena):
    cliente.get("/api/v1/aluno/arena", headers=aluno_arena)
    r = cliente.get("/api/v1/privacidade/meus-dados", headers=aluno_arena)
    assert r.status_code == 200
    assert "arena_da_savana" in r.json()


def test_eventos_dizem_quem_fez_o_que():
    j = m.combatente_jogador(d.MONTAGEM_INICIAL, 10, "J")
    estado = m.nova_luta(j, m.combatente_inimigo(1, 1), "trilha", 5)
    _, eventos = m.jogar(estado, "atacar", "bom", "bom")
    acoes = [e for e in eventos if e["e"] == "acao"]
    assert {e["lado"] for e in acoes} == {"jogador", "inimigo"}
    assert all(e["nome"] for e in acoes)


def test_cenas_e_retratos_desenham_todas_as_regioes_e_criaturas():
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "painel"))
    import arena_visual as av
    for reg in d.REGIOES:
        for etapa, ini in enumerate(reg["inimigos"], start=1):
            svg = av.cena(reg["numero"], etapa - 1, False, {"forma": ini["forma"], "id": ini["id"]})
            assert svg.startswith("<svg") and 'id="mf-inimigo"' in svg and 'id="mf-jogador"' in svg
            assert "<svg" in av.retrato(ini["forma"], ini["id"], 40)
        chefe = av.cena(reg["numero"], 0, True, {"forma": "chefe", "id": reg["chefe"]})
        assert 'id="mf-inimigo"' in chefe
    assert "<svg" in av.cena(0, 2, False, {"forma": "leao", "eco": True, "visual": {"juba": "noite"}})
    assert "<svg" in av.retrato("jeff", None, 60)


def test_componente_da_luta_nao_busca_nada_fora():
    from pathlib import Path
    pagina = (Path(__file__).resolve().parents[1] / "painel" / "componentes" / "arena" / "index.html").read_text("utf-8")
    assert "streamlit:componentReady" in pagina and "Pular história" in pagina
    assert "src=\"http" not in pagina and "href=\"http" not in pagina and "@import" not in pagina
    assert "prefers-reduced-motion" in pagina
