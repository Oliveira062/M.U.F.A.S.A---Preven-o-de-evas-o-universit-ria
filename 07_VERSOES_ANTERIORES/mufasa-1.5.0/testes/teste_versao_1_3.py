from sqlalchemy import create_engine

from testes.conftest import SENHA, URLS, sql
from testes.conftest import entrar as _entrar


def _abrir_alerta(cliente, aluno: str) -> int:
    score = sql(cliente, "SELECT id_score FROM scores_risco WHERE id_aluno = :a ORDER BY id_score DESC LIMIT 1",
                {"a": aluno})[0]["id_score"]
    sql(cliente, "UPDATE alertas SET situacao = 'ENCERRADO', encerrado_em = now(), causa = 'NAO_IDENTIFICADA', "
                 "desfecho = 'PERMANECEU', houve_contato = FALSE, acoes_executadas = 'encerrado pelo teste' "
                 "WHERE id_aluno = :a AND situacao <> 'ENCERRADO'", {"a": aluno})
    return sql(cliente, "INSERT INTO alertas (id_aluno, id_score_origem, nivel, prazo_em) VALUES "
                        "(:a, :s, 'ALTO', now() + interval '2 days') RETURNING id_alerta",
               {"a": aluno, "s": score})[0]["id_alerta"]


def test_vinculo_encerrado_para_alertas_e_recalculo(cliente):
    from app.servico_calculo import recalculo
    from app.servico_calculo.__main__ import carregar_parametros

    id_alerta = _abrir_alerta(cliente, "ALU0002")
    coord = _entrar(cliente, "coord.ia")
    r = cliente.patch("/api/v1/alunos/ALU0002/vinculo", json={"situacao": "EVADIDO"}, headers=coord)
    assert r.status_code == 200, r.text
    alerta = sql(cliente, "SELECT situacao, desfecho FROM alertas WHERE id_alerta = :i", {"i": id_alerta})[0]
    assert alerta == {"situacao": "ENCERRADO", "desfecho": "EVADIU"}
    assert not sql(cliente, "SELECT 1 FROM vw_score_atual WHERE id_aluno = 'ALU0002'")
    perfil = cliente.get("/api/v1/alunos/ALU0002", headers=coord).json()
    assert perfil["situacao_vinculo"] == "EVADIDO"

    sql(cliente, "INSERT INTO fila_recalculo (id_aluno, motivo) VALUES ('ALU0002', 'teste') "
                 "ON CONFLICT (id_aluno) DO NOTHING")
    antes = sql(cliente, "SELECT count(*) AS n FROM scores_risco WHERE id_aluno = 'ALU0002'")[0]["n"]
    engine = create_engine(URLS["CALCULO_DATABASE_URL"], hide_parameters=True)
    p = carregar_parametros(engine)
    sql(cliente, "UPDATE fila_recalculo SET disponivel_em = now() - interval '1 second'")
    with engine.begin() as c:
        recalculo.processar_lote(c, p)
    assert sql(cliente, "SELECT count(*) AS n FROM scores_risco WHERE id_aluno = 'ALU0002'")[0]["n"] == antes
    assert not sql(cliente, "SELECT 1 FROM fila_recalculo WHERE id_aluno = 'ALU0002'")

    r = cliente.patch("/api/v1/alunos/ALU0002/vinculo", json={"situacao": "ATIVO"}, headers=coord)
    assert r.status_code == 200
    assert sql(cliente, "SELECT motivo FROM fila_recalculo WHERE id_aluno = 'ALU0002'")[0]["motivo"] == "vinculo_reativado"
    with engine.begin() as c:
        sql(cliente, "UPDATE fila_recalculo SET disponivel_em = now() - interval '1 second'")
        recalculo.processar_lote(c, p)
    engine.dispose()
    assert sql(cliente, "SELECT 1 FROM vw_score_atual WHERE id_aluno = 'ALU0002'")


def test_encerrar_com_evasao_marca_o_vinculo(cliente):
    id_alerta = _abrir_alerta(cliente, "ALU0002")
    coord = _entrar(cliente, "coord.ia")
    cliente.post(f"/api/v1/alertas/{id_alerta}/acoes", headers=coord,
                 json={"tipo_acao": "CONTATO_SEM_RETORNO", "descricao": "Tentativa de contato sem retorno."})
    r = cliente.post(f"/api/v1/alertas/{id_alerta}/encerramento", headers=coord,
                     json={"causa": "NAO_IDENTIFICADA", "desfecho": "EVADIU", "houve_contato": False,
                           "acoes_executadas": "Tentativas de contato sem retorno."})
    assert r.status_code == 200, r.text
    assert r.json()["situacao_vinculo"] == "EVADIDO"
    assert sql(cliente, "SELECT situacao_vinculo FROM alunos WHERE id_aluno = 'ALU0002'")[0]["situacao_vinculo"] == "EVADIDO"
    cliente.patch("/api/v1/alunos/ALU0002/vinculo", json={"situacao": "ATIVO"}, headers=coord)


def test_so_coordenacao_altera_vinculo(cliente):
    r = cliente.patch("/api/v1/alunos/ALU0002/vinculo", json={"situacao": "EVADIDO"},
                      headers=_entrar(cliente, "nucleo.ia"))
    assert r.status_code == 403


def test_codigo_totp_confere_com_o_rfc_6238():
    from app.api import segundo_fator as sf
    segredo = "GEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQ"
    assert sf.codigo_do_passo(segredo, 59 // 30) == "287082"
    assert sf.codigo_do_passo(segredo, 1111111109 // 30) == "081804"
    passo = sf.conferir_codigo(segredo, "081804", 1111111109, None)
    assert passo == 1111111109 // 30
    assert sf.conferir_codigo(segredo, "081804", 1111111109, passo) is None
    codigos = sf.novos_codigos_recuperacao()
    hashes = [sf.hash_recuperacao(c) for c in codigos]
    restantes = sf.usar_recuperacao(codigos[0].lower(), hashes)
    assert restantes is not None and len(restantes) == len(hashes) - 1
    assert sf.usar_recuperacao(codigos[0], restantes) is None


def test_segundo_fator_do_aluno_do_cadastro_ao_login(cliente, monkeypatch):
    from app.api import segundo_fator as sf
    from app.api.util import agora_real
    from app.config import obter_configuracao
    monkeypatch.setattr(obter_configuracao(), "segundo_fator_aluno", True)
    login = {"login": "ALU0004", "senha": SENHA, "perfil": "ALUNO"}

    r = cliente.post("/api/v1/auth/token", json=login)
    assert r.status_code == 200 and r.json()["segundo_fator_pendente"] is True
    cab = {"Authorization": f"Bearer {r.json()['access_token']}"}
    bloqueado = cliente.get("/api/v1/aluno/situacao", headers=cab)
    assert bloqueado.status_code == 403 and bloqueado.headers["X-Pendencia"] == "segundo_fator"

    inicio = cliente.post("/api/v1/conta/segundo-fator/iniciar", headers=cab)
    assert inicio.status_code == 200, inicio.text
    assert inicio.json()["uri"].startswith("otpauth://totp/MUFASA:")
    segredo = inicio.json()["segredo"].replace(" ", "")
    guardado = sql(cliente, "SELECT totp_segredo FROM usuarios WHERE login = 'ALU0004'")[0]["totp_segredo"]
    assert segredo not in guardado
    assert cliente.post("/api/v1/conta/segundo-fator/confirmar", json={"codigo": "000000"}, headers=cab).status_code == 422
    passo = sf.passo_atual(agora_real().timestamp())
    r = cliente.post("/api/v1/conta/segundo-fator/confirmar", json={"codigo": sf.codigo_do_passo(segredo, passo)},
                     headers=cab)
    assert r.status_code == 200, r.text
    recuperacao = r.json()["codigos_recuperacao"]
    assert len(recuperacao) == 8
    assert cliente.get("/api/v1/aluno/situacao", headers=cab).status_code == 200

    sem_codigo = cliente.post("/api/v1/auth/token", json=login)
    assert sem_codigo.status_code == 401 and sem_codigo.headers["X-Segundo-Fator"] == "requerido"
    repetido = cliente.post("/api/v1/auth/token", json={**login, "codigo": sf.codigo_do_passo(segredo, passo)})
    assert repetido.status_code == 401
    seguinte = cliente.post("/api/v1/auth/token", json={**login, "codigo": sf.codigo_do_passo(segredo, passo + 1)})
    assert seguinte.status_code == 200, seguinte.text
    assert seguinte.json()["segundo_fator_pendente"] is False
    assert cliente.post("/api/v1/auth/token", json={**login, "codigo": recuperacao[0]}).status_code == 200
    assert cliente.post("/api/v1/auth/token", json={**login, "codigo": recuperacao[0]}).status_code == 401

    id_usuario = sql(cliente, "SELECT id_usuario FROM usuarios WHERE login = 'ALU0004'")[0]["id_usuario"]
    r = cliente.patch(f"/api/v1/admin/usuarios/{id_usuario}", json={"redefinir_segundo_fator": True, "desbloquear": True},
                      headers=_entrar(cliente, "admin"))
    assert r.status_code == 200 and r.json()["segundo_fator_redefinido"]
    assert sql(cliente, "SELECT totp_ativo FROM usuarios WHERE login = 'ALU0004'")[0]["totp_ativo"] is False


def test_conta_de_demonstracao_nao_e_obrigada_ao_segundo_fator(cliente, monkeypatch):
    from app.config import obter_configuracao
    monkeypatch.setattr(obter_configuracao(), "segundo_fator_aluno", True)
    sql(cliente, "UPDATE usuarios SET demonstracao = TRUE WHERE login = 'ALU0004'")
    try:
        r = cliente.post("/api/v1/auth/token", json={"login": "ALU0004", "senha": SENHA, "perfil": "ALUNO"})
        assert r.status_code == 200 and r.json()["segundo_fator_pendente"] is False
    finally:
        sql(cliente, "UPDATE usuarios SET demonstracao = FALSE WHERE login = 'ALU0004'")


def test_acesso_mestre_como_aluno_nao_pede_segundo_fator(cliente, monkeypatch):
    from app.config import obter_configuracao
    monkeypatch.setattr(obter_configuracao(), "segundo_fator_aluno", True)
    sql(cliente, "INSERT INTO usuarios (login, senha_hash, perfil, demonstracao, deve_trocar_senha, termo_versao) "
                 "VALUES ('mestre.teste', :h, 'ADMIN', TRUE, FALSE, '1.0') ON CONFLICT (login) DO NOTHING",
        {"h": sql(cliente, "SELECT senha_hash FROM usuarios WHERE login = 'admin'")[0]["senha_hash"]})
    monkeypatch.setattr("app.api.rotas.LOGIN_MESTRE", "mestre.teste")
    r = cliente.post("/api/v1/auth/token", json={"login": "mestre.teste", "senha": SENHA, "perfil": "ALUNO"})
    assert r.status_code == 200 and r.json()["segundo_fator_pendente"] is False
    cab = {"Authorization": f"Bearer {r.json()['access_token']}"}
    assert cliente.get("/api/v1/conta/eu", headers=cab).json()["segundo_fator_pendente"] is False
    renovado = cliente.post("/api/v1/auth/renovar", headers=cab)
    assert renovado.status_code == 200 and renovado.json()["segundo_fator_pendente"] is False


def test_socioeconomico_fica_cifrado_no_banco(cliente):
    bruto = sql(cliente, "SELECT dados FROM socioeconomico_cifrado WHERE id_aluno = 'ALU0001'")[0]["dados"]
    assert b"3000" not in bytes(bruto) and b"renda" not in bytes(bruto)
    linha = sql(cliente, "SELECT renda_familiar_mensal, tempo_deslocamento_min, distancia_km FROM socioeconomico "
                         "WHERE id_aluno = 'ALU0001'")[0]
    assert linha["renda_familiar_mensal"] == 3000 and linha["tempo_deslocamento_min"] == 65
    from sqlalchemy import text
    engine = create_engine(URLS["DATABASE_URL_ADMIN"], hide_parameters=True)
    with engine.connect() as c:
        c.execute(text("SELECT set_config('mufasa.chave_socio', '', false)"))
        sem_chave = c.execute(text("SELECT renda_familiar_mensal FROM socioeconomico WHERE id_aluno = 'ALU0001'")).first()
    engine.dispose()
    assert sem_chave[0] is None
    sql(cliente, "UPDATE socioeconomico SET tempo_deslocamento_min = 70 WHERE id_aluno = 'ALU0001'")
    assert sql(cliente, "SELECT motivo FROM fila_recalculo WHERE id_aluno = 'ALU0001'")[0]["motivo"] == "socioeconomico_cifrado"
    sql(cliente, "UPDATE socioeconomico SET tempo_deslocamento_min = 65 WHERE id_aluno = 'ALU0001'")
    import pytest
    from sqlalchemy.exc import DBAPIError
    with pytest.raises(DBAPIError):
        sql(cliente, "UPDATE socioeconomico SET horas_trabalho_dia = 30 WHERE id_aluno = 'ALU0001'")


def test_ficha_em_pdf_com_rodape_confidencial(cliente):
    r = cliente.get("/api/v1/alunos/ALU0001/ficha.pdf", headers=_entrar(cliente, "coord.ia"))
    assert r.status_code == 200 and r.headers["content-type"] == "application/pdf"
    assert r.content.startswith(b"%PDF")
    assert sql(cliente, "SELECT 1 FROM auditoria_acessos WHERE operacao = 'EXPORTAR_FICHA_PDF' AND id_aluno_alvo = 'ALU0001'")
    assert cliente.get("/api/v1/alunos/ALU0003/ficha.pdf", headers=_entrar(cliente, "coord.ia")).status_code == 403
    assert cliente.get("/api/v1/alunos/ALU0001/ficha.pdf", headers=_entrar(cliente, "direcao")).status_code == 403


def test_mudancas_desde_ontem_e_turmas(cliente):
    coord = _entrar(cliente, "coord.ia")
    score = sql(cliente, "SELECT id_score, nivel FROM vw_score_atual WHERE id_aluno = 'ALU0001'")[0]
    antigo = "BAIXO" if score["nivel"] != "BAIXO" else "CRITICO"
    sql(cliente, "INSERT INTO scores_risco (id_aluno, score, nivel, completude, fatores_principais, versao_modelo, versao_parametros, "
                 "calculado_em) SELECT id_aluno, score, :n, completude, fatores_principais, versao_modelo, versao_parametros, "
                 "now() - interval '2 days' FROM scores_risco WHERE id_score = :i",
        {"n": antigo, "i": score["id_score"]})
    r = cliente.get("/api/v1/paineis/mudancas", headers=coord)
    assert r.status_code == 200, r.text
    corpo = r.json()
    mudou = corpo["subiram"] + corpo["sairam_do_critico"] + corpo["desceram"]
    assert any(m["matricula"] == "ALU0001" for m in mudou)
    turmas = cliente.get("/api/v1/paineis/turmas", headers=coord).json()["itens"]
    assert turmas and all("professor" in t for t in turmas)
    assert any(t["professor"] for t in turmas)
    assert cliente.get("/api/v1/paineis/mudancas", headers=_entrar(cliente, "direcao")).status_code == 403
