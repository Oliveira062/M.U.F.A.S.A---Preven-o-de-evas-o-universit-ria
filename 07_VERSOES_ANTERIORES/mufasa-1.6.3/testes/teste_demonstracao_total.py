from app.config import obter_configuracao
from testes.conftest import entrar, sql

LOGIN = "demo.total"
SENHA_DEMO = "Savana@2026"


def _entrar_total(cliente, perfil):
    r = cliente.post("/api/v1/auth/token", json={"login": LOGIN, "senha": SENHA_DEMO, "perfil": perfil})
    assert r.status_code == 200, r.text
    return r.json(), {"Authorization": f"Bearer {r.json()['access_token']}"}


def test_admin_admin_nao_existe_mais(cliente):
    assert not sql(cliente, "SELECT 1 FROM usuarios WHERE login = 'admin' AND demonstracao")
    linha = sql(cliente, "SELECT perfil, demonstracao FROM usuarios WHERE login = :l", {"l": LOGIN})[0]
    assert linha["perfil"] == "ADMIN" and linha["demonstracao"]
    r = cliente.post("/api/v1/auth/token", json={"login": "admin", "senha": "admin", "perfil": "COORDENACAO"})
    assert r.status_code == 401


def test_entra_em_todos_os_perfis_sem_pendencias(cliente):
    for perfil in ("ADMIN", "COORDENACAO", "NUCLEO_APOIO", "DOCENTE", "FINANCEIRO", "DIRECAO",
                   "ENCARREGADO_DADOS", "ALUNO"):
        corpo, cab = _entrar_total(cliente, perfil)
        assert corpo["perfil"] == perfil
        assert not corpo["deve_trocar_senha"] and not corpo["termo_pendente"]
        conta = cliente.get("/api/v1/conta/eu", headers=cab).json()
        assert conta["demonstracao_total"] is True and conta["perfil"] == perfil


def test_aluno_emprestado_nao_pede_troca_de_senha(cliente):
    _, cab = _entrar_total(cliente, "ALUNO")
    login = cliente.get("/api/v1/conta/eu", headers=cab).json()["login"]
    sql(cliente, "UPDATE usuarios SET deve_trocar_senha = TRUE, termo_versao = '0' WHERE login = :l", {"l": login})
    try:
        conta = cliente.get("/api/v1/conta/eu", headers=cab).json()
        assert not conta["deve_trocar_senha"] and not conta["termo_pendente"]
        assert cliente.get("/api/v1/aluno/jornada", headers=cab).status_code != 403
        r = cliente.post("/api/v1/conta/senha", headers=cab,
                         json={"senha_atual": SENHA_DEMO, "senha_nova": "OutraSenha2026"})
        assert r.status_code == 403
    finally:
        sql(cliente, "UPDATE usuarios SET deve_trocar_senha = FALSE, termo_versao = '1.0' WHERE login = :l",
            {"l": login})


def test_troca_de_perfil_sem_sair(cliente):
    _, cab = _entrar_total(cliente, "COORDENACAO")
    r = cliente.post("/api/v1/auth/perfil", headers=cab, json={"perfil": "DOCENTE"})
    assert r.status_code == 200 and r.json()["perfil"] == "DOCENTE"
    novo = {"Authorization": f"Bearer {r.json()['access_token']}"}
    assert cliente.get("/api/v1/conta/eu", headers=novo).json()["demonstracao_total"] is True
    assert cliente.get("/api/v1/conta/eu", headers=cab).status_code == 401
    volta = cliente.post("/api/v1/auth/perfil", headers=novo, json={"perfil": "ADMIN"})
    assert volta.status_code == 200 and volta.json()["perfil"] == "ADMIN"


def test_conta_comum_nao_troca_de_perfil(cliente):
    r = cliente.post("/api/v1/auth/perfil", headers=entrar(cliente, "coord.ia"), json={"perfil": "ADMIN"})
    assert r.status_code == 403


def test_arena_do_aluno_em_demonstracao_total(cliente):
    _, cab = _entrar_total(cliente, "ALUNO")
    estado = cliente.get("/api/v1/arena/demonstracao?ciclo=3&kit=4", headers=cab).json()
    assert estado["demonstracao"] and all(r["aberta"] for r in estado["regioes"])
    assert all(e["situacao"] == "disponivel" for r in estado["regioes"] for e in r["etapas"])
    cliente.post("/api/v1/arena/demonstracao/lutas/desistir", headers=cab)
    for _ in range(2):
        r = cliente.post("/api/v1/arena/demonstracao/lutas", json={"regiao": 4, "etapa": 5, "ciclo": 3},
                         headers=cab)
        assert r.status_code == 200, r.text
        assert cliente.post("/api/v1/arena/demonstracao/lutas/desistir", headers=cab).status_code == 200
    assert sql(cliente, "SELECT count(*) AS n FROM arena_lutas WHERE demonstracao AND id_aluno IS NOT NULL")[0]["n"] == 0


def test_aluno_comum_nao_abre_a_demonstracao(cliente):
    assert cliente.get("/api/v1/arena/demonstracao", headers=entrar(cliente, "ALU0001")).status_code == 403


def test_recusada_em_producao(cliente, monkeypatch):
    monkeypatch.setattr(obter_configuracao(), "ambiente", "producao")
    r = cliente.post("/api/v1/auth/token", json={"login": LOGIN, "senha": SENHA_DEMO, "perfil": "ALUNO"})
    assert r.status_code == 401
