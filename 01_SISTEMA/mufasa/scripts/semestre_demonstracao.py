import argparse
import io
import json
import os
import sys
import zipfile
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

import psycopg
from psycopg import sql
from sqlalchemy.engine import make_url

from scripts._ambiente import carregar_env

RAIZ = Path(__file__).resolve().parents[1]
ARQUIVO = RAIZ / "banco" / "semestre_demonstracao.zip"
VERSAO = 1
FORA = {"socioeconomico_cifrado", "apoio_aluno", "usuarios", "esquema_migracoes", "semestre_demonstracao",
        "tokens_revogados", "logs_tecnicos", "servicos_status"}
AGENDADAS = {"inicio", "proxima_data"}
CONTAS_SIMULADAS = {"sim.coordenacao": "coordenacao.demo", "sim.direcao": "gestao.demo"}


def falar(texto: str) -> None:
    print(f"[semestre] {texto}", flush=True)


def conectar(url_sqlalchemy: str, banco: str | None = None) -> psycopg.Connection:
    u = make_url(url_sqlalchemy)
    if banco:
        u = u.set(database=banco)
    return psycopg.connect(host=u.host or "localhost", port=u.port or 5432, user=u.username,
                           password=u.password, dbname=u.database)


def tabelas(c) -> list[str]:
    return [l[0] for l in c.execute(
        "SELECT tablename FROM pg_tables WHERE schemaname = 'public' ORDER BY tablename").fetchall()]


def assinatura(c, tabela: str) -> str:
    return c.execute(sql.SQL("SELECT md5(coalesce(string_agg(t::text, '|' ORDER BY t::text), '')) FROM {} t")
                     .format(sql.Identifier(tabela))).fetchone()[0]


def colunas_gravaveis(c, tabela: str) -> list[str]:
    return [l[0] for l in c.execute(
        "SELECT attname FROM pg_attribute WHERE attrelid = %s::regclass AND attnum > 0 AND NOT attisdropped "
        "AND attgenerated = '' ORDER BY attnum", (f'public."{tabela}"',)).fetchall()]


def colunas_de_usuario(c, tabela: str) -> set[str]:
    fk = {l[0] for l in c.execute(
        "SELECT a.attname FROM pg_constraint k JOIN pg_attribute a ON a.attrelid = k.conrelid "
        "AND a.attnum = ANY(k.conkey) WHERE k.contype = 'f' AND k.confrelid = 'public.usuarios'::regclass "
        "AND k.conrelid = %s::regclass", (f'public."{tabela}"',)).fetchall()}
    return fk | {"id_usuario"}


def login_local(login: str, id_professor: str | None) -> str:
    if login in CONTAS_SIMULADAS:
        return CONTAS_SIMULADAS[login]
    if login.startswith("sim.nae"):
        n = login.removeprefix("sim.nae")
        return "nae.demo" if n == "1" else f"nae{n}.demo"
    if login == "sim.docente" and id_professor:
        return id_professor.lower()
    return login


def colunas_de_tempo(c, tipo: str, escolhidas: list[str]) -> list[tuple[str, str]]:
    return [(t, col) for t, col in c.execute(
        "SELECT table_name, column_name FROM information_schema.columns WHERE table_schema = 'public' "
        "AND data_type = %s ORDER BY 1, 2", (tipo,)).fetchall() if t in escolhidas]


def podar(c, ate: date) -> None:
    limite = c.execute("SELECT (fim + 1)::timestamp AT TIME ZONE 'America/Sao_Paulo' FROM periodos_letivos "
                       "WHERE inicio <= %s ORDER BY inicio DESC LIMIT 1", (ate,)).fetchone()
    if not limite or limite[0] is None:
        return
    c.execute("SET session_replication_role = replica")
    n = c.execute(
        "DELETE FROM scores_risco s WHERE s.calculado_em >= %(l)s "
        "AND NOT EXISTS (SELECT 1 FROM alertas a WHERE a.id_score_origem = s.id_score) "
        "AND s.id_score <> (SELECT u.id_score FROM scores_risco u WHERE u.id_aluno = s.id_aluno "
        "ORDER BY u.calculado_em DESC, u.id_score DESC LIMIT 1)", {"l": limite[0]}).rowcount
    if n:
        falar(f"{n} cálculos feitos com o período já encerrado foram descartados")


def comprimir(c, ate: date, escolhidas: list[str]) -> None:
    c.execute("SET TIME ZONE 'America/Sao_Paulo'")
    limite = c.execute("SELECT (%s::date + time '12:00') AT TIME ZONE 'America/Sao_Paulo'", (ate,)).fetchone()[0]
    inicio = None
    if c.execute("SELECT to_regclass('public.simulacao_relogio') IS NOT NULL").fetchone()[0]:
        inicio = c.execute("SELECT min(inicio_simulado) FROM simulacao_relogio").fetchone()[0]
    inicio = min(inicio or limite, limite - timedelta(days=7))
    colunas = colunas_de_tempo(c, "timestamp with time zone", escolhidas)
    fim = max((c.execute(sql.SQL("SELECT max({}) FROM {}").format(sql.Identifier(col), sql.Identifier(t))
                         ).fetchone()[0] for t, col in colunas if not col.startswith("prazo") and col not in AGENDADAS),
              key=lambda v: v or limite, default=None)
    if fim is None or fim <= limite:
        return
    fator = (limite - inicio) / (fim - inicio)
    c.execute("SET session_replication_role = replica")
    for t, col in colunas:
        c.execute(sql.SQL("UPDATE {t} SET {c} = %s + ({c} - %s) * %s WHERE {c} > %s").format(
            t=sql.Identifier(t), c=sql.Identifier(col)), (inicio, inicio, fator, inicio))
    for t, col in colunas_de_tempo(c, "date", escolhidas):
        if col == "entregue_em":
            c.execute(sql.SQL("UPDATE {t} SET {c} = %s WHERE {c} > %s").format(
                t=sql.Identifier(t), c=sql.Identifier(col)), (ate, ate))
    falar(f"linha do tempo de {inicio:%d/%m %H:%M} a {fim:%d/%m %H:%M} ajustada para terminar em {limite:%d/%m %H:%M}")


def gravar(origem: str, referencia: str, saida: Path, ate: date) -> int:
    carregar_env()
    url = os.environ["DATABASE_URL_ADMIN"]
    with conectar(url, origem) as co, conectar(url, referencia) as cr:
        existentes = set(tabelas(cr))
        escolhidas = []
        for t in tabelas(co):
            if t in FORA or t.startswith("simulacao_"):
                continue
            if t in existentes and assinatura(co, t) == assinatura(cr, t):
                continue
            escolhidas.append(t)
        podar(co, ate)
        comprimir(co, ate, escolhidas)
        momento = co.execute("SELECT max(calculado_em) FROM scores_risco").fetchone()[0]
        usuarios = [dict(zip(("id_usuario", "login", "id_professor"), l)) for l in co.execute(
            "SELECT id_usuario, login, id_professor FROM usuarios ORDER BY id_usuario").fetchall()]
        saida.parent.mkdir(parents=True, exist_ok=True)
        with zipfile.ZipFile(saida, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as z:
            manifesto = {"versao": VERSAO, "gerado_em": datetime.now(timezone.utc).isoformat(),
                         "dados_ate": momento.isoformat() if momento else None, "tabelas": {}}
            for t in escolhidas:
                colunas = colunas_gravaveis(co, t)
                buffer = io.BytesIO()
                with co.cursor().copy(sql.SQL("COPY {} ({}) TO STDOUT").format(
                        sql.Identifier(t), sql.SQL(", ").join(map(sql.Identifier, colunas)))) as cp:
                    for bloco in cp:
                        buffer.write(bloco)
                z.writestr(f"{t}.tsv", buffer.getvalue())
                manifesto["tabelas"][t] = colunas
                falar(f"{t}: {buffer.getvalue().count(b'\n')} linhas")
            z.writestr("usuarios.json", json.dumps(usuarios, ensure_ascii=False))
            z.writestr("manifesto.json", json.dumps(manifesto, ensure_ascii=False, indent=1))
        co.rollback()
    falar(f"gravado em {saida} ({saida.stat().st_size // 1024} KB, {len(escolhidas)} tabelas)")
    return 0


def ja_aplicado(c) -> bool:
    existe = c.execute("SELECT to_regclass('public.semestre_demonstracao') IS NOT NULL").fetchone()[0]
    return bool(existe and c.execute("SELECT EXISTS (SELECT 1 FROM semestre_demonstracao)").fetchone()[0])


def aplicar(url: str, arquivo: Path, se_preciso: bool) -> int:
    if not arquivo.exists():
        falar(f"{arquivo.name} não encontrado: o banco fica com os dados do B1")
        return 0
    with conectar(url) as c:
        if se_preciso and ja_aplicado(c):
            falar("semestre de demonstração já carregado")
            return 0
        with zipfile.ZipFile(arquivo) as z:
            manifesto = json.loads(z.read("manifesto.json"))
            usuarios = json.loads(z.read("usuarios.json"))
            locais = dict(c.execute("SELECT login, id_usuario FROM usuarios").fetchall())
            mapa = {}
            for u in usuarios:
                destino = locais.get(login_local(u["login"], u["id_professor"]))
                if destino is not None:
                    mapa[u["id_usuario"]] = destino
            existentes = set(tabelas(c))
            c.execute("SET session_replication_role = replica")
            c.execute("CREATE TEMP TABLE mapa_usuarios (velho integer PRIMARY KEY, novo integer) ON COMMIT DROP")
            with c.cursor().copy("COPY mapa_usuarios (velho, novo) FROM STDIN") as cp:
                for velho, novo in mapa.items():
                    cp.write_row((velho, novo))
            for t, colunas in manifesto["tabelas"].items():
                if t not in existentes:
                    continue
                locais_t = set(colunas_gravaveis(c, t))
                usar = [col for col in colunas if col in locais_t]
                temp = f"tmp_{t}"
                c.execute(sql.SQL("CREATE TEMP TABLE {} (LIKE {}) ON COMMIT DROP").format(
                    sql.Identifier(temp), sql.Identifier(t)))
                with c.cursor().copy(sql.SQL("COPY {} ({}) FROM STDIN").format(
                        sql.Identifier(temp), sql.SQL(", ").join(map(sql.Identifier, colunas)))) as cp:
                    cp.write(z.read(f"{t}.tsv"))
                de_usuario = colunas_de_usuario(c, t)
                for col in usar:
                    if col in de_usuario:
                        c.execute(sql.SQL("UPDATE {t} SET {col} = m.novo FROM mapa_usuarios m WHERE {t}.{col} = m.velho")
                                  .format(t=sql.Identifier(temp), col=sql.Identifier(col)))
                        c.execute(sql.SQL("UPDATE {t} SET {col} = NULL WHERE {col} IS NOT NULL AND {col} NOT IN "
                                          "(SELECT id_usuario FROM usuarios)")
                                  .format(t=sql.Identifier(temp), col=sql.Identifier(col)))
                lista = sql.SQL(", ").join(map(sql.Identifier, usar))
                c.execute(sql.SQL("DELETE FROM {}").format(sql.Identifier(t)))
                c.execute(sql.SQL("INSERT INTO {} ({}) OVERRIDING SYSTEM VALUE SELECT {} FROM {}").format(
                    sql.Identifier(t), lista, lista, sql.Identifier(temp)))
                falar(f"{t}: carregada")
            for t, colunas in manifesto["tabelas"].items():
                if t not in existentes:
                    continue
                for col in colunas:
                    seq = c.execute("SELECT pg_get_serial_sequence(%s, %s)", (f'public."{t}"', col)).fetchone()[0]
                    if seq:
                        c.execute(sql.SQL("SELECT setval(%s, coalesce((SELECT max({}) FROM {}), 0) + 1, false)").format(
                            sql.Identifier(col), sql.Identifier(t)), (seq,))
            sim_ativos = [mapa[u["id_usuario"]] for u in usuarios if u["login"].startswith("sim.")
                          and u["id_usuario"] in mapa]
            if sim_ativos:
                c.execute("UPDATE usuarios SET ativo = TRUE WHERE id_usuario = ANY(%s)", (sim_ativos,))
            if "fila_recalculo" in existentes:
                c.execute("INSERT INTO fila_recalculo (id_aluno, motivo) SELECT id_aluno, 'indicadores_academicos' "
                          "FROM alunos WHERE situacao_vinculo = 'ATIVO' ON CONFLICT (id_aluno) DO NOTHING")
            c.execute("SET session_replication_role = origin")
            c.execute("CREATE TABLE IF NOT EXISTS semestre_demonstracao (versao integer PRIMARY KEY, "
                      "dados_ate timestamptz, aplicado_em timestamptz NOT NULL DEFAULT now())")
            c.execute("INSERT INTO semestre_demonstracao (versao, dados_ate) VALUES (%s, %s) "
                      "ON CONFLICT (versao) DO UPDATE SET aplicado_em = now()",
                      (manifesto["versao"], manifesto["dados_ate"]))
            dono = c.execute("SELECT pg_get_userbyid(datdba) FROM pg_database WHERE datname = current_database()"
                             ).fetchone()[0]
            if c.execute("SELECT 1 FROM pg_roles WHERE rolname = 'mufasa_dono'").fetchone():
                dono = "mufasa_dono"
            c.execute(sql.SQL("ALTER TABLE semestre_demonstracao OWNER TO {}").format(sql.Identifier(dono)))
        c.commit()
    falar(f"semestre de demonstração carregado (dados até {manifesto['dados_ate']})")
    return 0


def main() -> int:
    carregar_env()
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="acao", required=True)
    g = sub.add_parser("gravar")
    g.add_argument("--origem", default="mufasa_simulacao")
    g.add_argument("--referencia", default="mufasa")
    g.add_argument("--saida", default=str(ARQUIVO))
    g.add_argument("--ate", type=date.fromisoformat, default=date.today())
    a = sub.add_parser("aplicar")
    a.add_argument("--arquivo", default=str(ARQUIVO))
    a.add_argument("--se-preciso", action="store_true")
    args = ap.parse_args()
    if args.acao == "gravar":
        return gravar(args.origem, args.referencia, Path(args.saida), args.ate)
    return aplicar(os.environ["DATABASE_URL_ADMIN"], Path(args.arquivo), args.se_preciso)


if __name__ == "__main__":
    sys.exit(main())
