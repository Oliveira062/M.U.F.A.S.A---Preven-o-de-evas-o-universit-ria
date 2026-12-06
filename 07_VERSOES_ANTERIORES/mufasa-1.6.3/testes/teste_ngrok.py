from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent


def test_tunel_ngrok_so_no_perfil_e_apontando_para_o_painel():
    compose = (RAIZ / "docker-compose.yml").read_text(encoding="utf-8")
    bloco = compose.split("\n  ngrok:\n", 1)[1].split("\n\n", 1)[0]
    assert 'profiles: ["ngrok"]' in bloco
    assert '"painel:8501"' in bloco
    assert "NGROK_AUTHTOKEN: ${NGROK_AUTHTOKEN:-}" in bloco
    assert "ports:" not in bloco


def test_token_do_ngrok_fica_fora_do_git_e_da_imagem():
    for nome in (".gitignore", ".dockerignore"):
        linhas = (RAIZ / nome).read_text(encoding="utf-8").split()
        assert "*.env" in linhas
    exemplo = (RAIZ / "ngrok.env.example").read_text(encoding="utf-8").splitlines()
    assert exemplo == ["NGROK_AUTHTOKEN=", "NGROK_DOMINIO="]
