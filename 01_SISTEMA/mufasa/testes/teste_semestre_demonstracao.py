import json
import zipfile
from pathlib import Path

from scripts import semestre_demonstracao as sd

RAIZ = Path(__file__).resolve().parent.parent


def test_contas_da_simulacao_viram_contas_de_demonstracao():
    assert sd.login_local("sim.coordenacao", None) == "coordenacao.demo"
    assert sd.login_local("sim.direcao", None) == "gestao.demo"
    assert sd.login_local("sim.nae1", None) == "nae.demo"
    assert sd.login_local("sim.nae3", None) == "nae3.demo"
    assert sd.login_local("sim.docente", "PROF007") == "prof007"
    assert sd.login_local("aluno123", None) == "aluno123"


def test_arquivo_do_semestre_sem_segredos_nem_contas():
    with zipfile.ZipFile(sd.ARQUIVO) as z:
        nomes = set(z.namelist())
        manifesto = json.loads(z.read("manifesto.json"))
        usuarios = json.loads(z.read("usuarios.json"))
    assert manifesto["versao"] == sd.VERSAO
    assert manifesto["dados_ate"]
    assert {f"{t}.tsv" for t in manifesto["tabelas"]} | {"manifesto.json", "usuarios.json"} == nomes
    assert not set(manifesto["tabelas"]) & sd.FORA
    assert not any(t.startswith("simulacao_") for t in manifesto["tabelas"])
    assert {"scores_risco", "alertas", "matriculas", "indicadores_academicos"} <= set(manifesto["tabelas"])
    assert all(set(u) == {"id_usuario", "login", "id_professor"} for u in usuarios)


def test_sem_arquivo_o_banco_fica_com_o_b1(tmp_path, capsys):
    assert sd.aplicar("postgresql+psycopg://ninguem@127.0.0.1:1/x", tmp_path / "nao_existe.zip", True) == 0
    assert "fica com os dados do B1" in capsys.readouterr().out


def test_montagem_carrega_o_semestre_e_aceita_so_b1():
    fonte = (RAIZ / "scripts" / "montar_banco.py").read_text(encoding="utf-8")
    assert '"--so-b1"' in fonte
    assert fonte.count("aplicar(url_admin, ARQUIVO, se_preciso=") == 2
