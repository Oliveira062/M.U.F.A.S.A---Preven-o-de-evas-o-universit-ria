import argparse
import csv
import json
import os
import random
import secrets
import signal
import string
import sys
import time
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
BANCO_SIMULACAO = os.environ.get("MUFASA_BANCO") or "mufasa_simulacao"

import bcrypt
import httpx
from sqlalchemy import create_engine, text
from sqlalchemy.engine import make_url

from scripts._ambiente import carregar_env

FUSO = timezone(timedelta(hours=-3))
INICIO_LETIVO = date(2026, 8, 17)
SEMANAS = 18
SEMANAS_VA = {6: "va1", 12: "va2", 17: "va3"}
SEMANA_PRIMEIRA_FREQUENCIA = 4
SEMANAS_ATIVIDADE = (2, 4, 6, 8, 10, 12, 14, 16)
HORAS_PASSO = (8, 14, 22)
VELOCIDADE_PADRAO = 1440.0
SALARIO_MINIMO = 1621.0
DIAS_TURMA = ((1, 3), (2, 4), (3, 5), (1, 4), (2, 5))
DEMONSTRACAO = {f"ALU{n:04d}" for n in range(1, 11)}
ALUNOS_CHAT = 40
ALUNOS_PAINEL = 160
NAE_SIMULADOS = 10
VELOCIDADE_PASSO = 30.0
ESPERA_RELOGIO_S = 5.5

PERSONAS = {
    "engajado": {"engajamento": 0.92, "habilidade": 7.6, "frequencia": 93},
    "oscilante": {"engajamento": 0.76, "habilidade": 7.0, "frequencia": 86},
    "em_queda": {"engajamento": 0.86, "habilidade": 7.0, "frequencia": 88},
    "recuperacao": {"engajamento": 0.56, "habilidade": 6.0, "frequencia": 78},
    "evasao_silenciosa": {"engajamento": 0.76, "habilidade": 6.4, "frequencia": 83},
}
TIPOS_ATIVIDADE = (("Lista de exercícios", "lista"), ("Trabalho prático", "trabalho"), ("Questionário", "questionario"),
                   ("Relatório", "relatorio"), ("Seminário", "seminario"))
PERGUNTAS_EQUIPE = (
    "eu quero que cruze os dados da distância em que os alunos moram da faculdade, juntamente com a renda média e o "
    "tempo de trabalho e me traga uma média de quantos estão em risco alto",
    "quais turmas têm mais alunos em risco?",
    "alunos de maior risco",
    "cruze frequência e média com o risco crítico",
    "quantos alunos estão em risco alto?",
    "percentual em risco de quem tem renda abaixo de 2 salários mínimos",
    "quais alunos moram a mais de 20 km com frequência abaixo de 70%",
    "como está o risco do curso?",
)
PERGUNTAS_DIRECAO = (
    "cruze renda e frequência com o risco",
    "quais turmas têm mais alunos em risco?",
    "como está o risco da instituição?",
)
PERGUNTAS_ALUNO = (
    "qual a minha frequência?",
    "o que vence esta semana?",
    "como estão minhas notas?",
    "qual meu nível de risco?",
    "quero falar com alguém do apoio",
    "me dá dicas de estudo",
)

NOMES_CAUSA = {"FINANCEIRA": "financeiro", "SAUDE": "saúde", "FAMILIAR": "família", "ACADEMICA": "acadêmico",
               "TRABALHO": "trabalho", "TRANSPORTE": "transporte"}

PARAR = {"pedido": False}


def falar(texto: str) -> None:
    print(f"[simulador {datetime.now():%H:%M:%S}] {texto}", flush=True)


def limitar(v: float, minimo: float = 0.0, maximo: float = 1.0) -> float:
    return max(minimo, min(maximo, v))


def fim_letivo() -> date:
    return INICIO_LETIVO + timedelta(days=7 * (SEMANAS - 1) + 4)


def semana_de(dia: date) -> int:
    return (dia - INICIO_LETIVO).days // 7 + 1


def momento(dia: date, hora: int) -> datetime:
    return datetime(dia.year, dia.month, dia.day, hora, tzinfo=FUSO)


def proximo(passo: datetime) -> datetime:
    local = passo.astimezone(FUSO)
    for hora in HORAS_PASSO:
        if hora > local.hour:
            return momento(local.date(), hora)
    return momento(local.date() + timedelta(days=1), HORAS_PASSO[0])


def urls() -> tuple[str, str, str]:
    os.environ["MUFASA_BANCO"] = BANCO_SIMULACAO
    os.environ.setdefault("MUFASA_SIMULACAO", "1")
    carregar_env()
    admin = os.environ.get("DATABASE_URL_ADMIN")
    if not admin:
        raise SystemExit("Defina DATABASE_URL_ADMIN no .env (conexão do dono do banco).")
    origem = os.environ.get("MUFASA_BANCO_ORIGEM", "mufasa")
    url = make_url(admin)
    return (url.set(database=BANCO_SIMULACAO).render_as_string(hide_password=False),
            url.set(database="postgres").render_as_string(hide_password=False), origem)


def arquivo_credenciais() -> Path:
    return Path(os.environ.get("MUFASA_CREDENCIAIS_SIMULACAO") or RAIZ / "credenciais" / "simulacao.csv")


def arquivo_segredos() -> Path:
    return arquivo_credenciais().with_name("simulacao_segundo_fator.json")


def senha_nova() -> str:
    letras = string.ascii_letters + string.digits
    return "Sim-" + "".join(secrets.choice(letras) for _ in range(14))


def gerar_hash(senha: str) -> str:
    return bcrypt.hashpw(senha.encode("utf-8"), bcrypt.gensalt(12)).decode("ascii")


def evento(c, dia: date, tipo: str, descricao: str) -> None:
    c.execute(text("INSERT INTO simulacao_eventos (dia, tipo, descricao) VALUES (:dia, :tipo, :descricao)"),
              {"dia": dia, "tipo": tipo, "descricao": descricao[:400]})


def banco_existe(url_postgres: str) -> bool:
    engine = create_engine(url_postgres, isolation_level="AUTOCOMMIT", hide_parameters=True)
    with engine.connect() as c:
        existe = c.execute(text("SELECT 1 FROM pg_database WHERE datname = :n"), {"n": BANCO_SIMULACAO}).first()
    engine.dispose()
    return existe is not None


def copiar_banco(url_postgres: str, origem: str) -> None:
    engine = create_engine(url_postgres, isolation_level="AUTOCOMMIT", hide_parameters=True)
    with engine.connect() as c:
        c.exec_driver_sql(f'DROP DATABASE IF EXISTS "{BANCO_SIMULACAO}" WITH (FORCE)')
        for tentativa in range(1, 8):
            c.execute(text("SELECT pg_terminate_backend(pid) FROM pg_stat_activity "
                           "WHERE datname = :origem AND pid <> pg_backend_pid()"), {"origem": origem})
            try:
                c.exec_driver_sql(f'CREATE DATABASE "{BANCO_SIMULACAO}" TEMPLATE "{origem}"')
                break
            except Exception as erro:
                if tentativa == 7:
                    raise
                falar(f"banco de origem em uso, tentando de novo ({erro.__class__.__name__})")
                time.sleep(1.5)
    engine.dispose()


def aplicar_migracoes(url: str) -> None:
    from scripts.migrar import migrar
    if migrar(url) != 0:
        raise SystemExit("As migrações não puderam ser aplicadas no banco da simulação.")


def risco_social(s: dict) -> float:
    r = 0.0
    renda = s.get("renda_per_capita")
    if renda is not None:
        renda_sm = float(renda) / SALARIO_MINIMO
        r += 0.35 if renda_sm < 0.5 else 0.2 if renda_sm < 1 else 0.0
    trabalho = (s.get("trabalha") or "").lower()
    r += 0.25 if "integral" in trabalho else 0.1 if "meio" in trabalho else 0.0
    minutos = s.get("tempo_deslocamento_min") or 0
    r += 0.2 if minutos > 90 else 0.1 if minutos > 60 else 0.0
    return limitar(r)


def causa_provavel(s: dict, sorteio: random.Random) -> str:
    opcoes = [("SAUDE", 1.0), ("FAMILIAR", 1.0), ("ACADEMICA", 1.2)]
    renda = s.get("renda_per_capita")
    if renda is not None and float(renda) / SALARIO_MINIMO < 1:
        opcoes.append(("FINANCEIRA", 2.5))
    if "integral" in (s.get("trabalha") or "").lower():
        opcoes.append(("TRABALHO", 2.0))
    if (s.get("tempo_deslocamento_min") or 0) > 60:
        opcoes.append(("TRANSPORTE", 1.5))
    nomes, pesos = zip(*opcoes)
    return sorteio.choices(nomes, pesos)[0]


def sortear_persona(r: float, sorteio: random.Random) -> str:
    pesos = {"engajado": 0.50 - 0.35 * r, "oscilante": 0.20, "em_queda": 0.11 + 0.08 * r, "recuperacao": 0.10,
             "evasao_silenciosa": 0.06 + 0.16 * r}
    return sorteio.choices(list(pesos), list(pesos.values()))[0]


def preparar(semente: int, refazer: bool, se_nao_existir: bool) -> int:
    url, url_postgres, origem = urls()
    if banco_existe(url_postgres) and not refazer:
        if se_nao_existir:
            aplicar_migracoes(url)
            falar(f"banco {BANCO_SIMULACAO} já existe: migrações conferidas, dados mantidos")
            return 0
        falar(f"o banco {BANCO_SIMULACAO} já existe. Use --refazer para recomeçar a simulação do zero.")
        return 1
    falar(f"copiando {origem} para {BANCO_SIMULACAO} (o banco principal não é alterado)")
    copiar_banco(url_postgres, origem)
    aplicar_migracoes(url)
    sorteio = random.Random(semente)
    engine = create_engine(url, hide_parameters=True)
    contas = []
    with engine.begin() as c:
        zerar(c)
        alunos = criar_historico(c, sorteio)
        criar_estado_inicial(c, alunos, sorteio, semente)
        contas = criar_contas(c, sorteio)
        evento(c, INICIO_LETIVO, "PREPARADA", f"Simulação preparada: {len(alunos)} alunos, semestre de "
                                               f"{INICIO_LETIVO:%d/%m/%Y} a {fim_letivo():%d/%m/%Y}, semente {semente}.")
    engine.dispose()
    destino = arquivo_credenciais()
    destino.parent.mkdir(parents=True, exist_ok=True)
    with destino.open("w", newline="", encoding="utf-8") as f:
        escritor = csv.writer(f, delimiter=";")
        escritor.writerow(["login", "perfil", "senha", "observacao"])
        escritor.writerows(contas)
    falar(f"pronto: {len(alunos)} alunos com persona, {len(contas)} contas da equipe simulada em {destino}")
    return 0


def zerar(c) -> None:
    c.exec_driver_sql(
        "TRUNCATE alertas, alerta_eventos, scores_risco, notificacoes, agendamentos, agendamentos_recusas, apoio_aluno, "
        "chat_conversas, chat_mensagens, fila_recalculo, fila_recalculo_erros, atividades_aluno, auditoria_acessos, "
        "logs_tecnicos, solicitacoes_titular, tokens_revogados, simulacao_eventos, simulacao_metricas, "
        "simulacao_matriculas, simulacao_alunos, simulacao_estado, simulacao_relogio RESTART IDENTITY CASCADE")
    c.execute(text("UPDATE matriculas SET va1 = NULL, va2 = NULL, va3 = NULL, nota_final = NULL, frequencia_pct = NULL, "
                   "situacao = 'Cursando'"))
    c.execute(text("UPDATE periodos_letivos SET inicio = :inicio, fim = :fim WHERE periodo_letivo = '2026/2'"),
              {"inicio": INICIO_LETIVO, "fim": fim_letivo()})
    c.execute(text("INSERT INTO periodos_letivos (periodo_letivo, inicio, fim) VALUES ('2026/1', '2026-02-09', "
                   "'2026-07-03') ON CONFLICT (periodo_letivo) DO NOTHING"))
    c.execute(text("INSERT INTO turmas (id_turma, id_materia, id_professor, periodo_letivo, turma, turno) "
                   "SELECT id_turma || '-261', id_materia, id_professor, '2026/1', turma, turno FROM turmas "
                   "WHERE periodo_letivo = '2026/2' ON CONFLICT (id_turma) DO NOTHING"))
    c.execute(text("UPDATE usuarios SET falhas_login = 0, bloqueado_ate = NULL"))


def criar_historico(c, sorteio: random.Random) -> dict:
    socio = {l["id_aluno"]: dict(l) for l in c.execute(text(
        "SELECT id_aluno, renda_per_capita, trabalha, horas_trabalho_dia, tempo_deslocamento_min FROM socioeconomico"
    )).mappings()}
    alunos = {}
    for l in c.execute(text("SELECT id_aluno, semestre_atual FROM alunos ORDER BY id_aluno")).mappings():
        s = socio.get(l["id_aluno"], {})
        r = risco_social(s)
        persona = sortear_persona(r, sorteio)
        alunos[l["id_aluno"]] = {"semestre": l["semestre_atual"] or 1, "r": r, "persona": persona, "socio": s}
    atuais = c.execute(text("SELECT m.id_aluno, m.id_turma, t.id_materia, t.turma FROM matriculas m "
                            "JOIN turmas t ON t.id_turma = m.id_turma WHERE t.periodo_letivo = '2026/2' "
                            "ORDER BY m.id_aluno, m.id_turma")).mappings().all()
    carga = {l["id_materia"]: float(l["carga_horaria_h"] or 60) for l in c.execute(text(
        "SELECT id_materia, carga_horaria_h FROM materias")).mappings()}
    historico, numero = [], 0
    resumo = {}
    for l in atuais:
        aluno = alunos[l["id_aluno"]]
        if aluno["semestre"] <= 1:
            continue
        materia = f"{l['id_materia'][:2]}{aluno['semestre'] - 1}{l['id_materia'][3:]}"
        base = PERSONAS[aluno["persona"]]
        nota = round(limitar(sorteio.gauss(base["habilidade"] + 0.4, 1.3), 0, 10), 2)
        freq = int(limitar(sorteio.gauss(base["frequencia"] + 2, 6), 30, 100))
        situacao = "Aprovado" if nota >= 6 and freq >= 75 else "Reprovado"
        numero += 1
        historico.append({"id": f"HIS{numero:05d}", "aluno": l["id_aluno"], "turma": f"{materia}-{l['turma']}-261",
                          "nota": nota, "freq": freq, "situacao": situacao,
                          "va1": round(limitar(nota + sorteio.gauss(0, 0.8), 0, 10), 2),
                          "va2": round(limitar(nota + sorteio.gauss(0, 0.8), 0, 10), 2),
                          "va3": round(limitar(nota + sorteio.gauss(0, 0.8), 0, 10), 2)})
        r = resumo.setdefault(l["id_aluno"], [0.0, 0.0, 0])
        peso = carga.get(materia, 60.0)
        r[0] += nota * peso
        r[1] += peso
        r[2] += situacao == "Reprovado"
    if historico:
        c.execute(text("INSERT INTO matriculas (id_matricula, id_aluno, id_turma, nota_final, frequencia_pct, situacao, "
                       "va1, va2, va3) VALUES (:id, :aluno, :turma, :nota, :freq, :situacao, :va1, :va2, :va3)"),
                  historico)
    c.execute(text("UPDATE indicadores_academicos SET media_atual = NULL, frequencia_pct = NULL, faltas_total = 0, "
                   "atividades_pendentes = 0, tendencia_media = NULL, media_semestre_anterior = NULL, "
                   "disciplinas_reprovadas_historico = 0 WHERE periodo_letivo = '2026/2'"))
    if resumo:
        c.execute(text("UPDATE indicadores_academicos SET media_semestre_anterior = :media, "
                       "disciplinas_reprovadas_historico = :reprovadas WHERE id_aluno = :aluno AND periodo_letivo = '2026/2'"),
                  [{"aluno": a, "media": round(v[0] / v[1], 2), "reprovadas": v[2]} for a, v in resumo.items()])
    c.exec_driver_sql("TRUNCATE fila_recalculo")
    return alunos


def criar_estado_inicial(c, alunos: dict, sorteio: random.Random, semente: int) -> None:
    linhas = []
    for id_aluno, a in alunos.items():
        base = PERSONAS[a["persona"]]
        queda = None
        if a["persona"] == "em_queda":
            queda = INICIO_LETIVO + timedelta(days=7 * sorteio.randint(3, 9) + sorteio.randint(0, 4))
        elif a["persona"] == "evasao_silenciosa":
            queda = INICIO_LETIVO + timedelta(days=7 * sorteio.randint(4, 10) + sorteio.randint(0, 4))
        linhas.append({"id_aluno": id_aluno, "persona": a["persona"],
                       "engajamento": round(limitar(base["engajamento"] + sorteio.gauss(0, 0.05) - 0.08 * a["r"]), 3),
                       "habilidade": round(limitar(base["habilidade"] + sorteio.gauss(0, 0.9), 2, 9.8), 2),
                       "queda_em": queda})
    c.execute(text("INSERT INTO simulacao_alunos (id_aluno, persona, persona_inicial, engajamento, habilidade, queda_em) "
                   "VALUES (:id_aluno, :persona, :persona, :engajamento, :habilidade, :queda_em)"), linhas)
    turmas = [l[0] for l in c.execute(text("SELECT id_turma FROM turmas WHERE periodo_letivo = '2026/2' ORDER BY id_turma"))]
    dias = {t: list(DIAS_TURMA[i % len(DIAS_TURMA)]) for i, t in enumerate(turmas)}
    matriculas = c.execute(text("SELECT m.id_matricula, m.id_aluno, m.id_turma FROM matriculas m JOIN turmas t "
                                "ON t.id_turma = m.id_turma WHERE t.periodo_letivo = '2026/2'")).mappings().all()
    c.execute(text("INSERT INTO simulacao_matriculas (id_matricula, id_aluno, dias_aula) VALUES (:id, :aluno, :dias)"),
              [{"id": m["id_matricula"], "aluno": m["id_aluno"], "dias": dias[m["id_turma"]]} for m in matriculas])
    c.execute(text("INSERT INTO simulacao_estado (id, semente, inicio_letivo, fim_letivo, proximo_passo) "
                   "VALUES (1, :semente, :inicio, :fim, :passo)"),
              {"semente": semente, "inicio": INICIO_LETIVO, "fim": fim_letivo(),
               "passo": momento(INICIO_LETIVO, HORAS_PASSO[0])})
    c.execute(text("INSERT INTO simulacao_relogio (id, inicio_real, inicio_simulado, velocidade, pausado_em) "
                   "VALUES (1, now(), :inicio, :velocidade, now())"),
              {"inicio": momento(INICIO_LETIVO, 7), "velocidade": VELOCIDADE_PADRAO})


def criar_contas(c, sorteio: random.Random) -> list[list[str]]:
    contas = []
    equipe = [("sim.coordenacao", "COORDENACAO", "Coordenação (simulada)", None, "CUR01")]
    equipe += [(f"sim.nae{n}", "NUCLEO_APOIO", f"Núcleo de apoio {n} (simulado)", None, "CUR01")
               for n in range(1, NAE_SIMULADOS + 1)]
    equipe.append(("sim.direcao", "DIRECAO", "Direção (simulada)", None, None))
    professor = c.execute(text("SELECT id_professor FROM professores ORDER BY id_professor LIMIT 1")).scalar()
    if professor:
        equipe.append(("sim.docente", "DOCENTE", "Docente (simulado)", professor, None))
    for login, perfil, nome, id_professor, id_curso in equipe:
        senha = senha_nova()
        c.execute(text("""
            INSERT INTO usuarios (login, senha_hash, perfil, id_professor, id_curso, nome, deve_trocar_senha,
                                  termo_versao, termo_aceito_em, demonstracao)
            VALUES (:login, :hash, :perfil, :id_professor, :id_curso, :nome, FALSE, '1.0', now(), TRUE)
            ON CONFLICT (login) DO UPDATE SET senha_hash = EXCLUDED.senha_hash, ativo = TRUE,
                deve_trocar_senha = FALSE, termo_versao = '1.0', termo_aceito_em = now()
        """), {"login": login, "hash": gerar_hash(senha), "perfil": perfil, "id_professor": id_professor,
               "id_curso": id_curso, "nome": nome})
        contas.append([login, perfil, senha, "equipe simulada"])
    c.execute(text("UPDATE usuarios SET ativo = FALSE WHERE perfil = 'NUCLEO_APOIO' AND login NOT LIKE 'sim.%'"))
    candidatos = [l["login"] for l in c.execute(text(
        "SELECT login, id_aluno FROM usuarios WHERE perfil = 'ALUNO' AND ativo ORDER BY id_aluno")).mappings()
        if l["id_aluno"] not in DEMONSTRACAO]
    for login in sorteio.sample(candidatos, min(ALUNOS_PAINEL, len(candidatos))):
        senha = senha_nova()
        c.execute(text("UPDATE usuarios SET senha_hash = :hash, deve_trocar_senha = FALSE, termo_versao = '1.0', "
                       "termo_aceito_em = now() WHERE login = :login"), {"hash": gerar_hash(senha), "login": login})
        contas.append([login, "ALUNO", senha, "aluno que usa o painel e o assistente na simulação"])
    return contas


class Equipe:
    def __init__(self, contas: dict):
        self.contas = contas
        self.api = os.environ.get("MUFASA_API_URL", "http://127.0.0.1:8000").rstrip("/") + "/api/v1"
        self.chat = os.environ.get("MUFASA_CHAT_URL", "http://127.0.0.1:8001").rstrip("/") + "/api/v1/chat"
        self.http = httpx.Client(timeout=30)
        self.tokens = {}
        arquivo = arquivo_segredos()
        self.segredos = json.loads(arquivo.read_text(encoding="utf-8")) if arquivo.exists() else {}
        self.zerar()

    def zerar(self) -> None:
        self.tempos, self.tempos_chat = [], []
        self.chamadas = self.falhas = self.perguntas = self.nao_entendidas = self.esperas = 0
        self.erros = []

    def _codigo(self, login: str) -> str | None:
        from app.api import segundo_fator
        segredo = self.segredos.get(login)
        if not segredo:
            return None
        return segundo_fator.codigo_do_passo(segredo, segundo_fator.passo_atual(time.time()))

    def _ativar_segundo_fator(self, login: str, token: str) -> None:
        from app.api import segundo_fator
        cabecalho = {"Authorization": f"Bearer {token}"}
        r = self.http.post(f"{self.api}/conta/segundo-fator/iniciar", headers=cabecalho)
        if r.status_code != 200:
            self.erros.append(f"segundo fator {login}: HTTP {r.status_code}")
            return
        segredo = r.json()["segredo"].replace(" ", "")
        codigo = segundo_fator.codigo_do_passo(segredo, segundo_fator.passo_atual(time.time()))
        r = self.http.post(f"{self.api}/conta/segundo-fator/confirmar", headers=cabecalho, json={"codigo": codigo})
        if r.status_code == 200:
            self.segredos[login] = segredo
            arquivo = arquivo_segredos()
            arquivo.parent.mkdir(parents=True, exist_ok=True)
            arquivo.write_text(json.dumps(self.segredos), encoding="utf-8")

    def _entrar(self, login: str) -> bool:
        perfil, senha = self.contas[login]
        corpo = {"login": login, "senha": senha, "perfil": perfil}
        codigo = self._codigo(login) if perfil == "ALUNO" else None
        if codigo:
            corpo["codigo"] = codigo
        try:
            r = self.http.post(f"{self.api}/auth/token", json=corpo)
        except httpx.HTTPError as erro:
            self.erros.append(f"login {login}: {erro.__class__.__name__}")
            return False
        if r.status_code != 200:
            self.erros.append(f"login {login}: HTTP {r.status_code}")
            return False
        dados = r.json()
        self.tokens[login] = dados["access_token"]
        if dados.get("segundo_fator_pendente"):
            self._ativar_segundo_fator(login, dados["access_token"])
        return True

    def chamar(self, login: str, metodo: str, caminho: str, chat: bool = False, **kw):
        base = self.chat if chat else self.api
        for tentativa in (1, 2):
            if login not in self.tokens and not self._entrar(login):
                self.falhas += 1
                return None
            inicio = time.perf_counter()
            try:
                r = self.http.request(metodo, base + caminho,
                                      headers={"Authorization": f"Bearer {self.tokens[login]}"}, **kw)
            except httpx.HTTPError as erro:
                self.falhas += 1
                self.erros.append(f"{metodo} {caminho}: {erro.__class__.__name__}")
                return None
            ms = (time.perf_counter() - inicio) * 1000
            (self.tempos_chat if chat else self.tempos).append(ms)
            self.chamadas += 1
            if r.status_code == 401 and tentativa == 1:
                self.tokens.pop(login, None)
                continue
            if r.status_code == 429 and tentativa == 1:
                self.esperas += 1
                time.sleep(min(30.0, float(r.headers.get("Retry-After") or 5)))
                continue
            if r.status_code >= 400 and r.status_code not in (409,):
                self.falhas += 1
                detalhe = ""
                try:
                    detalhe = str(r.json().get("detail", ""))[:120]
                except ValueError:
                    pass
                self.erros.append(f"{metodo} {caminho.split('?')[0]}: HTTP {r.status_code} {detalhe}")
            return r
        return None

    def resumo(self) -> dict:
        def p95(valores):
            if not valores:
                return None
            ordenados = sorted(valores)
            return round(ordenados[min(len(ordenados) - 1, int(0.95 * len(ordenados)))], 1)
        return {"api": {"chamadas": self.chamadas, "falhas": self.falhas, "p95_ms": p95(self.tempos),
                        "limite_atingido": self.esperas,
                        "media_ms": round(sum(self.tempos) / len(self.tempos), 1) if self.tempos else None},
                "chat": {"perguntas": self.perguntas, "nao_entendidas": self.nao_entendidas,
                         "p95_ms": p95(self.tempos_chat)}}


class Simulacao:
    def __init__(self, url: str):
        self.engine = create_engine(url, hide_parameters=True, pool_pre_ping=True, pool_size=8)
        with self.engine.connect() as c:
            estado = c.execute(text("SELECT * FROM simulacao_estado WHERE id = 1")).mappings().first()
        if estado is None:
            raise SystemExit("A simulação não foi preparada. Rode: python -m scripts.simulador preparar")
        self.semente = estado["semente"]
        self.inicio, self.fim = estado["inicio_letivo"], estado["fim_letivo"]
        self.carregar()
        self.equipe = Equipe(self.ler_contas())

    def ler_contas(self) -> dict:
        destino = arquivo_credenciais()
        if not destino.exists():
            raise SystemExit(f"Arquivo de contas da simulação não encontrado: {destino}. Rode preparar --refazer.")
        with destino.open(encoding="utf-8") as f:
            contas = {l["login"]: (l["perfil"], l["senha"]) for l in csv.DictReader(f, delimiter=";")}
        self.nae = sorted(l for l, (p, _) in contas.items() if p == "NUCLEO_APOIO")
        self.alunos_chat = sorted(l for l, (p, _) in contas.items() if p == "ALUNO")
        with self.engine.connect() as c:
            self.aluno_do_login = dict(c.execute(text(
                "SELECT login, id_aluno FROM usuarios WHERE perfil = 'ALUNO' AND login = ANY(:l)"),
                {"l": self.alunos_chat}).all())
        return contas

    def carregar(self) -> None:
        with self.engine.connect() as c:
            self.alunos = {l["id_aluno"]: dict(l) for l in c.execute(text("""
                SELECT s.*, so.renda_per_capita, so.trabalha, so.tempo_deslocamento_min
                  FROM simulacao_alunos s LEFT JOIN socioeconomico so ON so.id_aluno = s.id_aluno
            """)).mappings()}
            for a in self.alunos.values():
                a["engajamento"] = float(a["engajamento"])
                a["habilidade"] = float(a["habilidade"])
                a["apoio_ate"] = None
                a["r"] = risco_social(a)
            self.matriculas = {l["id_matricula"]: dict(l) for l in c.execute(text("""
                SELECT s.*, m.id_turma, m.va1, m.va2, m.va3, m.nota_final, m.frequencia_pct, m.situacao
                  FROM simulacao_matriculas s JOIN matriculas m ON m.id_matricula = s.id_matricula
            """)).mappings()}
            for m in self.matriculas.values():
                m["soma_atividades"] = float(m["soma_atividades"])
                for k in ("va1", "va2", "va3", "nota_final"):
                    m[k] = float(m[k]) if m[k] is not None else None
            self.ids_nae = {l["login"]: l["id_usuario"] for l in c.execute(text(
                "SELECT login, id_usuario FROM usuarios WHERE login LIKE 'sim.nae%'")).mappings()}
        self.por_par = {(m["id_aluno"], m["id_turma"]): k for k, m in self.matriculas.items()}

    def sorteio(self, dia: date, fase: int) -> random.Random:
        return random.Random(self.semente * 100003 + dia.toordinal() * 10 + fase)

    def efetivo(self, a: dict, dia: date) -> float:
        if a["evadiu_em"] is not None and a["evadiu_em"] <= dia:
            return 0.0
        e = a["engajamento"]
        if a["choque_ate"] is not None and a["choque_ate"] >= dia:
            e -= 0.3
        if a.get("apoio_ate") is not None and a["apoio_ate"] >= dia:
            e += 0.08
        return limitar(e)

    def evoluir(self, c, dia: date, s: random.Random) -> None:
        novos_choques, evasoes = {}, 0
        for id_aluno, a in self.alunos.items():
            if a["evadiu_em"] is not None:
                continue
            persona, e = a["persona"], a["engajamento"]
            queda = a["queda_em"] is not None and dia >= a["queda_em"]
            alvo = PERSONAS[persona]["engajamento"]
            if persona == "oscilante":
                alvo = 0.74 + s.gauss(0, 0.1)
            elif persona == "em_queda" and queda:
                alvo = 0.28
            elif persona == "oscilante" and a["intervencoes"] > 0:
                alvo = 0.84 + s.gauss(0, 0.04)
            elif persona == "recuperacao" and (a["intervencoes"] > 0 or semana_de(dia) >= 9):
                alvo = 0.86 if a["intervencoes"] > 0 else 0.8
            elif persona == "evasao_silenciosa" and queda:
                alvo = 0.0
            passo = 0.08 if persona == "evasao_silenciosa" and queda else 0.15
            e = limitar(e + (alvo - e) * passo + s.gauss(0, 0.015))
            if persona == "evasao_silenciosa" and queda and e < 0.18:
                a["evadiu_em"] = dia
                evasoes += 1
            if a["choque_ate"] is None or a["choque_ate"] < dia:
                if s.random() < 0.0018 * (1 + 3 * a["r"]):
                    a["choque_ate"] = dia + timedelta(days=s.randint(7, 25))
                    a["choque_causa"] = causa_provavel(a, s)
                    novos_choques[a["choque_causa"]] = novos_choques.get(a["choque_causa"], 0) + 1
            a["engajamento"] = round(e, 3)
        if novos_choques:
            partes = ", ".join(f"{n} {NOMES_CAUSA.get(k, k.lower())}"
                               for k, n in sorted(novos_choques.items(), key=lambda x: -x[1]))
            evento(c, dia, "CHOQUE", f"{sum(novos_choques.values())} aluno(s) com imprevisto novo: {partes}.")
        if evasoes:
            evento(c, dia, "EVASAO", f"{evasoes} aluno(s) pararam de frequentar e de entregar atividades.")

    def aulas(self, c, dia: date) -> set:
        s = self.sorteio(dia, 1)
        self.evoluir(c, dia, s)
        mudaram = set()
        primeiro_dia = dia == self.inicio
        for k, m in self.matriculas.items():
            if not primeiro_dia and dia.isoweekday() not in m["dias_aula"]:
                continue
            a = self.alunos[m["id_aluno"]]
            e = self.efetivo(a, dia)
            m["aulas"] += 1
            if e > 0 and s.random() < limitar(0.6 + 0.39 * e, 0, 0.99):
                m["presencas"] += 1
                m["ultima_presenca"] = dia
            mudaram.add(k)
        semana = semana_de(dia)
        if dia.isoweekday() == 1 and semana in SEMANAS_ATIVIDADE:
            self.publicar_atividades(c, dia, s, semana)
        mudaram |= self.entregas(c, dia, s)
        if dia.isoweekday() == 5 and semana in SEMANAS_VA:
            mudaram |= self.avaliacao(c, dia, s, SEMANAS_VA[semana])
        if dia.isoweekday() == 5 and semana - 1 in SEMANAS_VA:
            mudaram |= self.segunda_chamada(c, dia, s, SEMANAS_VA[semana - 1])
        if dia == self.fim:
            mudaram |= self.notas_finais(c, dia)
        lancar = dia == self.fim or (dia.isoweekday() == 5 and semana >= SEMANA_PRIMEIRA_FREQUENCIA)
        if lancar and dia.isoweekday() == 5 and semana == SEMANA_PRIMEIRA_FREQUENCIA:
            evento(c, dia, "FREQUENCIA", "Primeiro lançamento de frequência no sistema; daqui em diante, toda sexta.")
        if lancar:
            mudaram = set(self.matriculas)
        self.gravar(c, dia, mudaram, lancar)
        return mudaram

    def publicar_atividades(self, c, dia: date, s: random.Random, semana: int) -> None:
        turmas = sorted({m["id_turma"] for m in self.matriculas.values()})
        escolha = {t: s.choice(TIPOS_ATIVIDADE) for t in turmas}
        linhas = []
        for m in self.matriculas.values():
            titulo, tipo = escolha[m["id_turma"]]
            linhas.append({"id_aluno": m["id_aluno"], "id_turma": m["id_turma"], "titulo": f"{titulo} {semana // 2}",
                           "tipo": tipo, "prazo_em": dia + timedelta(days=7)})
        c.execute(text("INSERT INTO atividades_aluno (id_aluno, id_turma, titulo, tipo, prazo_em, simulada) "
                       "VALUES (:id_aluno, :id_turma, :titulo, :tipo, :prazo_em, TRUE)"), linhas)
        evento(c, dia, "ATIVIDADES", f"{len(turmas)} turmas publicaram atividade com prazo em "
                                     f"{dia + timedelta(days=7):%d/%m} ({len(linhas)} entregas esperadas).")

    def entregas(self, c, dia: date, s: random.Random) -> set:
        mudaram, entregues = set(), []
        abertas = c.execute(text("SELECT id_atividade, id_aluno, id_turma, prazo_em FROM atividades_aluno "
                                 "WHERE entregue_em IS NULL AND prazo_em >= :limite AND prazo_em - 7 <= :dia "
                                 "ORDER BY id_atividade"), {"limite": dia - timedelta(days=4), "dia": dia}).mappings().all()
        for at in abertas:
            k = self.por_par.get((at["id_aluno"], at["id_turma"]))
            if k is None:
                continue
            m, a = self.matriculas[k], self.alunos[at["id_aluno"]]
            atraso = (dia - at["prazo_em"]).days
            if atraso >= 4:
                m["qtd_atividades"] += 1
                mudaram.add(k)
                continue
            e = self.efetivo(a, dia)
            chance = (e ** 1.5) * (0.45 if atraso <= 0 else 0.15)
            if s.random() < chance:
                nota = limitar(s.gauss(a["habilidade"] * (0.78 + 0.28 * e), 1.1) - 0.4 * max(atraso, 0), 0, 10)
                m["soma_atividades"] += nota
                m["qtd_atividades"] += 1
                entregues.append({"id": at["id_atividade"], "dia": dia})
                mudaram.add(k)
        if entregues:
            c.execute(text("UPDATE atividades_aluno SET entregue_em = :dia WHERE id_atividade = :id"), entregues)
        return mudaram

    def avaliacao(self, c, dia: date, s: random.Random, coluna: str) -> set:
        mudaram, faltas = set(), 0
        for k, m in self.matriculas.items():
            a = self.alunos[m["id_aluno"]]
            e = self.efetivo(a, dia)
            if e <= 0 or s.random() < 0.25 * (1 - e) ** 2:
                nota = 0.0
                faltas += 1
            else:
                nota = limitar(s.gauss(a["habilidade"] * (0.72 + 0.33 * e), 1.3), 0, 10)
            m[coluna] = round(nota, 2)
            mudaram.add(k)
        evento(c, dia, "AVALIACAO", f"{coluna.upper()} lançada em todas as turmas ({faltas} ausências na prova).")
        return mudaram

    def segunda_chamada(self, c, dia: date, s: random.Random, coluna: str) -> set:
        mudaram, feitas, recuperadas = set(), 0, 0
        for k, m in self.matriculas.items():
            a = self.alunos[m["id_aluno"]]
            e = self.efetivo(a, dia)
            if e <= 0 or m[coluna] is None:
                continue
            if m[coluna] == 0.0 and s.random() < 0.55 + 0.4 * e:
                m[coluna] = round(limitar(s.gauss(a["habilidade"] * (0.72 + 0.33 * e), 1.2), 0, 10), 2)
                feitas += 1
                mudaram.add(k)
            elif 0 < m[coluna] < 6 and a["intervencoes"] > 0 and s.random() < 0.7:
                nova = limitar(s.gauss(a["habilidade"] * (0.78 + 0.3 * e) + 0.4, 1.0), 0, 10)
                if nova > m[coluna]:
                    m[coluna] = round(min(nova, 8.5), 2)
                    recuperadas += 1
                    mudaram.add(k)
        evento(c, dia, "SEGUNDA_CHAMADA", f"Segunda chamada da {coluna.upper()}: {feitas} prova(s) refeitas por quem "
                                          f"faltou e {recuperadas} recuperação(ões) de nota para alunos acompanhados.")
        return mudaram

    def nota_parcial(self, m: dict) -> float | None:
        vas = [m[k] for k in ("va1", "va2", "va3") if m[k] is not None]
        atividades = m["soma_atividades"] / m["qtd_atividades"] if m["qtd_atividades"] else None
        if vas and atividades is not None:
            return round(0.6 * sum(vas) / len(vas) + 0.4 * atividades, 2)
        if vas:
            return round(sum(vas) / len(vas), 2)
        return round(atividades, 2) if atividades is not None else None

    def notas_finais(self, c, dia: date) -> set:
        aprovados = reprovados = 0
        for m in self.matriculas.values():
            nota = self.nota_parcial(m) or 0.0
            freq = round(100 * m["presencas"] / m["aulas"]) if m["aulas"] else 0
            m["situacao"] = "Aprovado" if nota >= 6 and freq >= 75 else "Reprovado"
            aprovados += m["situacao"] == "Aprovado"
            reprovados += m["situacao"] == "Reprovado"
        evento(c, dia, "NOTAS_FINAIS", f"Notas finais lançadas: {aprovados} aprovações e {reprovados} reprovações "
                                       "nas disciplinas do semestre.")
        return set(self.matriculas)

    def gravar(self, c, dia: date, mudaram: set, lancar: bool) -> None:
        if not mudaram:
            return
        contadores, notas = [], []
        for k in mudaram:
            m = self.matriculas[k]
            contadores.append({"id": k, "aulas": m["aulas"], "presencas": m["presencas"], "soma": m["soma_atividades"],
                               "qtd": m["qtd_atividades"], "ultima": m["ultima_presenca"]})
            freq = (round(100 * m["presencas"] / m["aulas"]) if m["aulas"] else None) if lancar else m["frequencia_pct"]
            nota = self.nota_parcial(m)
            if dia == self.fim and nota is None:
                nota = 0.0
            novo = (freq, nota, m["va1"], m["va2"], m["va3"], m["situacao"])
            antigo = (m["frequencia_pct"], m["nota_final"], m.get("_va1"), m.get("_va2"), m.get("_va3"),
                      m.get("_situacao", "Cursando"))
            if novo != antigo:
                m["frequencia_pct"], m["nota_final"] = freq, nota
                m["_va1"], m["_va2"], m["_va3"], m["_situacao"] = m["va1"], m["va2"], m["va3"], m["situacao"]
                notas.append({"id": k, "freq": freq, "nota": nota, "va1": m["va1"], "va2": m["va2"], "va3": m["va3"],
                              "situacao": m["situacao"]})
        c.execute(text("UPDATE simulacao_matriculas SET aulas = :aulas, presencas = :presencas, "
                       "soma_atividades = :soma, qtd_atividades = :qtd, ultima_presenca = :ultima "
                       "WHERE id_matricula = :id"), contadores)
        if notas:
            c.execute(text("UPDATE matriculas SET frequencia_pct = :freq, nota_final = :nota, va1 = :va1, va2 = :va2, "
                           "va3 = :va3, situacao = :situacao WHERE id_matricula = :id"), notas)
        alunos = sorted({self.matriculas[k]["id_aluno"] for k in mudaram})
        c.execute(text("""
            UPDATE indicadores_academicos i
               SET faltas_total = x.faltas, atividades_pendentes = x.pendentes
              FROM (SELECT s.id_aluno, sum(s.aulas - s.presencas) AS faltas,
                           (SELECT count(*) FROM atividades_aluno a
                             WHERE a.id_aluno = s.id_aluno AND a.entregue_em IS NULL AND a.prazo_em >= :dia - 30)
                               AS pendentes
                      FROM simulacao_matriculas s WHERE s.id_aluno = ANY(:alunos) GROUP BY s.id_aluno) x
             WHERE i.id_aluno = x.id_aluno AND i.periodo_letivo = '2026/2'
               AND (i.faltas_total IS DISTINCT FROM x.faltas OR i.atividades_pendentes IS DISTINCT FROM x.pendentes)
        """), {"alunos": alunos, "dia": dia})

    def salvar_alunos(self, c) -> None:
        c.execute(text("UPDATE simulacao_alunos SET engajamento = :engajamento, choque_ate = :choque_ate, "
                       "choque_causa = :choque_causa, evadiu_em = :evadiu_em, intervencoes = :intervencoes, "
                       "primeira_intervencao = :primeira_intervencao, persona = :persona, queda_em = :queda_em, "
                       "habilidade = :habilidade WHERE id_aluno = :id_aluno"),
                  [{k: a[k] for k in ("id_aluno", "engajamento", "choque_ate", "choque_causa", "evadiu_em",
                                      "intervencoes", "primeira_intervencao", "persona", "queda_em", "habilidade")}
                   for a in self.alunos.values()])

    def intervir(self, id_aluno: str, dia: date, s: random.Random, tipo: str = "CONVERSA") -> None:
        a = self.alunos[id_aluno]
        a["intervencoes"] += 1
        a["primeira_intervencao"] = a["primeira_intervencao"] or dia
        if a["evadiu_em"] is not None:
            return
        recente = a["queda_em"] is not None and 0 <= (dia - a["queda_em"]).days <= 21
        a["engajamento"] = round(limitar(a["engajamento"] + (0.24 if recente else 0.16)), 3)
        a["apoio_ate"] = dia + timedelta(days=21)
        if a["choque_ate"] is not None and a["choque_ate"] > dia:
            if tipo == "ENCAMINHAMENTO_FINANCEIRO" or a["choque_causa"] in ("TRANSPORTE", "SAUDE"):
                a["choque_ate"] = dia
            else:
                a["choque_ate"] = max(dia, a["choque_ate"] - timedelta(days=10))
        if tipo in ("ORIENTACAO_ACADEMICA", "OUTRO", "ATENDIMENTO"):
            a["habilidade"] = round(min(9.5, a["habilidade"] + s.uniform(0.25, 0.6)), 2)
        if a["persona"] in ("evasao_silenciosa", "em_queda") and s.random() < (0.8 if recente else 0.6):
            a["persona"], a["queda_em"] = "recuperacao", None

    def trabalho_da_equipe(self, c, dia: date) -> None:
        s = self.sorteio(dia, 2)
        agora = momento(dia, 14)
        self.registrar_evasoes(c, dia)
        r = self.equipe.chamar("sim.coordenacao", "POST", "/alertas/distribuicao", json={"limite": 300})
        if r is not None and r.status_code == 200:
            corpo = r.json()
            if corpo["atribuidos"]:
                evento(c, dia, "DISTRIBUICAO", f"Coordenação distribuiu {corpo['atribuidos']} alerta(s) pela menor carga.")
            if corpo["sem_capacidade"]:
                evento(c, dia, "TETO", f"{corpo['sem_capacidade']} alerta(s) ficaram sem responsável: todos no núcleo "
                                       f"estão no teto de {corpo['teto']} alertas abertos.")
        self.redistribuir_vencidos(c, dia, agora)
        self.atendimentos_marcados(c, dia, s)
        for login in self.nae:
            self.atender(c, login, dia, s)
        self.movimento_alunos(c, dia, s)
        self.conversar(dia, s)

    def redistribuir_vencidos(self, c, dia: date, agora: datetime) -> None:
        if not self.ids_nae:
            return
        parados = c.execute(text("""
            SELECT a.id_alerta FROM alertas a
             WHERE a.situacao <> 'ENCERRADO' AND a.tipo = 'PEDAGOGICO' AND a.primeira_acao_em IS NULL
               AND a.prazo_em < :agora AND a.id_responsavel IS NOT NULL AND NOT (a.id_responsavel = ANY(:sim))
             ORDER BY a.prazo_em LIMIT 10
        """), {"agora": agora, "sim": list(self.ids_nae.values())}).scalars().all()
        movidos = 0
        for id_alerta in parados:
            carga = dict(c.execute(text("""
                SELECT u.id_usuario, count(a.id_alerta) AS n FROM usuarios u
                  LEFT JOIN alertas a ON a.id_responsavel = u.id_usuario AND a.situacao <> 'ENCERRADO'
                 WHERE u.id_usuario = ANY(:sim) GROUP BY u.id_usuario
            """), {"sim": list(self.ids_nae.values())}).all())
            destino = min(carga, key=lambda u: (carga[u], u))
            r = self.equipe.chamar("sim.coordenacao", "PATCH", f"/alertas/{id_alerta}", json={"id_responsavel": destino})
            movidos += r is not None and r.status_code == 200
        if movidos:
            evento(c, dia, "REDISTRIBUICAO", f"Coordenação repassou {movidos} alerta(s) vencido(s) de quem não atendeu.")

    def atender(self, c, login: str, dia: date, s: random.Random) -> None:
        id_usuario = self.ids_nae.get(login)
        if id_usuario is None or s.random() < 0.05:
            return
        self.equipe.chamar(login, "GET", "/alertas", params={"limite": 50})
        capacidade = s.randint(8, 13)
        fila = c.execute(text("""
            SELECT a.id_alerta, a.id_aluno, a.nivel, a.tipo, a.primeira_acao_em, a.prazo_em,
                   count(e.id_evento) FILTER (WHERE e.tipo = 'ACAO') AS acoes,
                   max(e.momento) FILTER (WHERE e.tipo = 'ACAO') AS ultima,
                   (SELECT v.nivel FROM vw_score_atual v WHERE v.id_aluno = a.id_aluno) AS nivel_atual
              FROM alertas a LEFT JOIN alerta_eventos e ON e.id_alerta = a.id_alerta
             WHERE a.id_responsavel = :u AND a.situacao <> 'ENCERRADO' AND a.tipo = 'PEDAGOGICO'
             GROUP BY a.id_alerta
             ORDER BY (a.primeira_acao_em IS NOT NULL), CASE a.nivel WHEN 'CRITICO' THEN 0 ELSE 1 END, a.prazo_em
        """), {"u": id_usuario}).mappings().all()
        for alerta in fila:
            if capacidade <= 0:
                break
            a = self.alunos.get(alerta["id_aluno"])
            if a is None:
                continue
            evadiu = a["evadiu_em"] is not None and a["evadiu_em"] <= dia
            dias_ultima = (dia - alerta["ultima"].astimezone(FUSO).date()).days if alerta["ultima"] else None
            causa = a["choque_causa"] or ("ACADEMICA" if a["persona"] != "engajado" else "NAO_IDENTIFICADA")
            if alerta["acoes"] == 0:
                self.registrar_acao(login, alerta, a, dia, s, evadiu, causa)
                capacidade -= 1
            elif evadiu and alerta["acoes"] >= 1 and (dia - a["evadiu_em"]).days >= 5:
                self.encerrar(login, alerta["id_alerta"], "EVADIU", causa, False, None,
                              "Tentativas de contato sem retorno; aluno deixou de frequentar.")
                capacidade -= 1
            elif a["intervencoes"] > 0 and alerta["nivel_atual"] in ("BAIXO", "MODERADO"):
                self.encerrar(login, alerta["id_alerta"], "PERMANECEU", causa, True, "PRESENCIAL",
                              "Conversa e plano de estudo; frequência e entregas voltaram ao normal.")
                capacidade -= 1
            elif alerta["acoes"] >= 3 or (alerta["acoes"] >= 2 and a["intervencoes"] > 0 and dias_ultima >= 5):
                self.encerrar(login, alerta["id_alerta"], "EM_ACOMPANHAMENTO", causa, a["intervencoes"] > 0,
                             "PRESENCIAL" if a["intervencoes"] > 0 else None,
                              "Ações registradas e plano combinado; segue em acompanhamento periódico pelo núcleo.")
                capacidade -= 1
            elif dias_ultima is not None and dias_ultima >= 5:
                self.registrar_acao(login, alerta, a, dia, s, evadiu, causa)
                capacidade -= 1

    def registrar_evasoes(self, c, dia: date) -> None:
        candidatos = [i for i, a in self.alunos.items()
                      if a["evadiu_em"] is not None and (dia - a["evadiu_em"]).days >= 21]
        if not candidatos:
            return
        ativos = c.execute(text("SELECT id_aluno FROM alunos WHERE situacao_vinculo = 'ATIVO' "
                                "AND id_aluno = ANY(:ids)"), {"ids": candidatos}).scalars().all()
        for id_aluno in ativos:
            self.equipe.chamar("sim.coordenacao", "PATCH", f"/alunos/{id_aluno}/vinculo", json={"situacao": "EVADIDO"})

    def registrar_acao(self, login, alerta, a, dia, s, evadiu, causa) -> None:
        sucesso = not evadiu and s.random() < 0.55 + 0.4 * a["engajamento"]
        if not sucesso:
            tipo, texto = "CONTATO_SEM_RETORNO", "Mensagem pelo ambiente virtual e ligação, sem retorno do aluno."
        elif causa == "FINANCEIRA" and s.random() < 0.5:
            tipo, texto = "ENCAMINHAMENTO_FINANCEIRO", "Encaminhado ao setor financeiro para avaliar auxílio."
        elif alerta["acoes"] == 0:
            tipo, texto = "CONVERSA", "Conversa de acolhimento com o aluno sobre frequência e entregas."
        elif causa == "ACADEMICA" and s.random() < 0.5:
            tipo, texto = "OUTRO", "Encaminhado à monitoria da disciplina, com horário semanal combinado."
        else:
            tipo, texto = "ORIENTACAO_ACADEMICA", "Plano de estudo combinado e acompanhamento das próximas entregas."
        r = self.equipe.chamar(login, "POST", f"/alertas/{alerta['id_alerta']}/acoes",
                               json={"tipo_acao": tipo, "descricao": texto, "visivel_aluno": False})
        if r is not None and r.status_code == 201 and sucesso:
            self.intervir(alerta["id_aluno"], dia, s, tipo)
            if tipo in ("CONVERSA", "ORIENTACAO_ACADEMICA") and s.random() < 0.45:
                self.marcar_retorno(login, alerta["id_aluno"], dia, s)

    def marcar_retorno(self, login: str, id_aluno: str, dia: date, s: random.Random) -> None:
        alvo = dia + timedelta(days=s.randint(2, 6))
        while alvo.isoweekday() > 5:
            alvo += timedelta(days=1)
        inicio = momento(alvo, s.choice((9, 10, 14, 15, 16))) + timedelta(minutes=s.choice((0, 30)))
        self.equipe.chamar(login, "POST", "/agendamentos",
                           json={"matricula": id_aluno, "inicio": inicio.isoformat(),
                                 "motivo_excecao": "Retorno combinado no atendimento do alerta em aberto."})

    def atendimentos_marcados(self, c, dia: date, s: random.Random) -> None:
        agora = momento(dia, 14)
        marcados = c.execute(text("""
            SELECT g.id_agendamento, g.id_aluno, g.inicio,
                   (SELECT u.login FROM alertas a JOIN usuarios u ON u.id_usuario = a.id_responsavel
                     WHERE a.id_aluno = g.id_aluno AND a.situacao <> 'ENCERRADO'
                     ORDER BY a.criado_em DESC LIMIT 1) AS quem
              FROM agendamentos g
             WHERE g.situacao = 'MARCADO' AND g.inicio < :agora
             ORDER BY g.inicio
        """), {"agora": agora}).mappings().all()
        realizados = cancelados = 0
        for g in marcados:
            a = self.alunos.get(g["id_aluno"])
            login = g["quem"] if g["quem"] in self.nae else "sim.coordenacao"
            if a is None:
                continue
            evadiu = a["evadiu_em"] is not None and a["evadiu_em"] <= dia
            compareceu = not evadiu and s.random() < 0.62 + 0.35 * self.efetivo(a, dia)
            r = self.equipe.chamar(login, "PATCH", f"/agendamentos/{g['id_agendamento']}",
                                   json={"situacao": "REALIZADO" if compareceu else "CANCELADO"})
            if r is not None and r.status_code == 200:
                if compareceu:
                    realizados += 1
                    self.intervir(g["id_aluno"], dia, s, "ATENDIMENTO")
                else:
                    cancelados += 1
        if realizados or cancelados:
            evento(c, dia, "ATENDIMENTOS", f"Núcleo realizou {realizados} atendimento(s) marcado(s); "
                                           f"{cancelados} não compareceram e foram remarcados ou encerrados.")

    def movimento_alunos(self, c, dia: date, s: random.Random) -> None:
        entraram = pediram = 0
        for login in self.alunos_chat:
            id_aluno = self.aluno_do_login.get(login)
            a = self.alunos.get(id_aluno)
            if a is None or (a["evadiu_em"] is not None and a["evadiu_em"] <= dia):
                continue
            e = self.efetivo(a, dia)
            if s.random() > 0.12 + 0.38 * e:
                continue
            entraram += 1
            self.equipe.chamar(login, "GET", "/conta/notificacoes")
            self.equipe.chamar(login, "GET", "/aluno/situacao")
            if s.random() < 0.7:
                self.equipe.chamar(login, "GET", "/aluno/jornada")
            if dia.isoweekday() == 1 and s.random() < 0.3 + 0.5 * e:
                self.equipe.chamar(login, "POST", "/aluno/jornada/semana")
            if s.random() < 0.35:
                self.equipe.chamar(login, "GET", "/aluno/disciplinas")
            if s.random() < 0.15:
                self.equipe.chamar(login, "GET", "/aluno/acompanhamento")
            precisa = (a["choque_ate"] is not None and a["choque_ate"] >= dia) or e < 0.55
            if precisa and s.random() < 0.06:
                alvo = dia + timedelta(days=s.randint(1, 5))
                while alvo.isoweekday() > 5:
                    alvo += timedelta(days=1)
                inicio = momento(alvo, s.choice((9, 10, 11, 14, 15, 16)))
                r = self.equipe.chamar(login, "POST", "/agendamentos", json={"inicio": inicio.isoformat()})
                if r is not None and r.status_code == 201:
                    pediram += 1
        if entraram:
            evento(c, dia, "ACESSOS", f"{entraram} aluno(s) entraram no painel; {pediram} pediram atendimento ao núcleo.")

    def encerrar(self, login, id_alerta, desfecho, causa, contato, canal, texto) -> None:
        self.equipe.chamar(login, "POST", f"/alertas/{id_alerta}/encerramento",
                           json={"causa": causa, "desfecho": desfecho, "houve_contato": contato,
                                 "canal_contato": canal, "acoes_executadas": texto})

    def conversar(self, dia: date, s: random.Random) -> None:
        pedidos = [("sim.coordenacao", s.choice(PERGUNTAS_EQUIPE))]
        if self.nae:
            pedidos.append((s.choice(self.nae), s.choice(PERGUNTAS_EQUIPE)))
        if "sim.direcao" in self.equipe.contas and s.random() < 0.4:
            pedidos.append(("sim.direcao", s.choice(PERGUNTAS_DIRECAO)))
        for login in s.sample(self.alunos_chat, min(len(self.alunos_chat), s.randint(1, 3))):
            pedidos.append((login, s.choice(PERGUNTAS_ALUNO)))
        for login, pergunta in pedidos:
            r = self.equipe.chamar(login, "POST", "/consultas", chat=True, json={"texto": pergunta})
            self.equipe.perguntas += 1
            if r is None or r.status_code != 200 or r.json().get("intencao") == "NAO_ENTENDI":
                self.equipe.nao_entendidas += 1

    def esperar_fila(self, limite_s: float = 40.0) -> None:
        fim = time.monotonic() + limite_s
        while time.monotonic() < fim and not PARAR["pedido"]:
            with self.engine.connect() as c:
                if not c.execute(text("SELECT EXISTS (SELECT 1 FROM fila_recalculo)")).scalar():
                    return
            time.sleep(0.5)

    def fechar_dia(self, c, dia: date, atraso_s: float) -> None:
        from app import simulacao
        extras = self.equipe.resumo()
        extras["dia_letivo"] = (dia - self.inicio).days + 1
        extras["semana"] = semana_de(dia)
        extras["simulador_atraso_s"] = round(atraso_s, 1)
        dados = simulacao.coletar(c, dia, momento(dia, 22), extras)
        c.execute(text("INSERT INTO simulacao_metricas (dia, dados) VALUES (:dia, CAST(:dados AS JSONB)) "
                       "ON CONFLICT (dia) DO UPDATE SET dados = EXCLUDED.dados, momento_real = now()"),
                  {"dia": dia, "dados": json.dumps(dados, default=str)})
        for erro in sorted(set(self.equipe.erros))[:5]:
            evento(c, dia, "FALHA", f"Falha na chamada da equipe simulada: {erro}")
        self.equipe.zerar()
        self.jornada_do_dia(dia)
        n = dados["niveis"]
        falar(f"{dia:%d/%m/%Y} fechado: Crítico {n['CRITICO']} · Alto {n['ALTO']} · Moderado {n['MODERADO']} · "
              f"Baixo {n['BAIXO']} | alertas abertos {dados['alertas']['abertos']} · vencidos "
              f"{dados['alertas']['vencidos']} | evadidos {dados['evadidos']}")

    def jornada_do_dia(self, dia: date) -> None:
        from app.jornada import diaria
        with self.engine.connect() as c:
            p = dict(c.execute(text("SELECT chave, valor FROM parametros WHERE chave IN "
                                    "('FREQUENCIA_MINIMA', 'MINIMO_GRUPO')")).all())
        from concurrent.futures import ThreadPoolExecutor
        from app.jornada import servico
        minima, grupo = float(p.get("FREQUENCIA_MINIMA", 75)), int(p.get("MINIMO_GRUPO", 5))
        with self.engine.begin() as c:
            if c.execute(diaria.REIVINDICAR, {"dia": dia}).scalar() is None:
                return
            alunos = list(c.execute(diaria.ALUNOS).scalars())

        def um(id_aluno: str) -> int:
            try:
                with self.engine.begin() as c:
                    sinc = servico.sincronizar(c, id_aluno, dia, minima, grupo)
                    return diaria.avisos_do_aluno(c, id_aluno, sinc, dia, momento(dia, 22))
            except Exception as erro:
                falar(f"jornada de {id_aluno} em {dia:%d/%m} falhou: {erro.__class__.__name__}")
                return 0

        with ThreadPoolExecutor(max_workers=6) as grupo_threads:
            lembretes = sum(grupo_threads.map(um, alunos))
        with self.engine.begin() as c:
            c.execute(diaria.CONCLUIR, {"dia": dia, "alunos": len(alunos), "lembretes": lembretes,
                                        "agora": momento(dia, 22)})

    def posicionar(self, passo: datetime) -> None:
        from app import relogio
        with self.engine.begin() as c:
            c.execute(text("UPDATE simulacao_relogio SET inicio_real = now(), inicio_simulado = :p, "
                           "velocidade = :v, pausado_em = NULL, atualizado_em = now() WHERE id = 1"),
                      {"p": passo, "v": VELOCIDADE_PASSO})
        relogio.esquecer()
        time.sleep(ESPERA_RELOGIO_S)

    def rodar_direto(self, ate: date) -> int:
        from app import relogio
        relogio.registrar_fonte(self.engine)
        with self.engine.begin() as c:
            c.execute(text("UPDATE simulacao_estado SET situacao = 'RODANDO', atualizado_em = now() WHERE id = 1"))
        falar(f"simulação passo a passo até {ate:%d/%m/%Y}. Ctrl+C encerra com segurança.")
        while not PARAR["pedido"]:
            with self.engine.connect() as c:
                passo = c.execute(text("SELECT proximo_passo FROM simulacao_estado WHERE id = 1")).scalar()
            local = passo.astimezone(FUSO)
            if local.date() > min(ate, self.fim):
                with self.engine.begin() as c:
                    c.execute(text("UPDATE simulacao_relogio SET inicio_simulado = :p, inicio_real = now(), "
                                   "pausado_em = now(), atualizado_em = now() WHERE id = 1"),
                              {"p": momento(min(ate, self.fim), 23)})
                if ate >= self.fim:
                    return self.concluir()
                caminho = salvar_relatorio(self.engine)
                falar(f"simulação parada em {ate:%d/%m/%Y}. Relatório parcial em {caminho}")
                return 0
            util = local.date().isoweekday() <= 5
            if util or local.hour == HORAS_PASSO[2]:
                self.posicionar(passo)
                self.executar(passo, 0.0)
            with self.engine.begin() as c:
                c.execute(text("UPDATE simulacao_estado SET proximo_passo = :p, atualizado_em = now() WHERE id = 1"),
                          {"p": proximo(passo)})
        with self.engine.begin() as c:
            c.execute(text("UPDATE simulacao_relogio SET pausado_em = now() WHERE id = 1 AND pausado_em IS NULL"))
        falar("simulação interrompida. Rode de novo para continuar de onde parou.")
        return 0

    def executar(self, passo: datetime, atraso_s: float) -> None:
        local = passo.astimezone(FUSO)
        dia, hora = local.date(), local.hour
        util = dia.isoweekday() <= 5
        if hora == HORAS_PASSO[0] and util:
            with self.engine.begin() as c:
                if dia == self.inicio:
                    evento(c, dia, "INICIO", "Início do semestre letivo: aula inaugural em todas as turmas.")
                self.aulas(c, dia)
                self.salvar_alunos(c)
        elif hora == HORAS_PASSO[1] and util:
            self.esperar_fila()
            with self.engine.begin() as c:
                self.trabalho_da_equipe(c, dia)
                self.salvar_alunos(c)
        elif hora == HORAS_PASSO[2]:
            if util:
                self.esperar_fila()
            with self.engine.begin() as c:
                self.fechar_dia(c, dia, atraso_s)

    def rodar(self, velocidade: float | None) -> int:
        from app import simulacao
        with self.engine.begin() as c:
            estado = c.execute(text("SELECT situacao FROM simulacao_estado WHERE id = 1")).scalar()
            if estado == "CONCLUIDA":
                falar("a simulação já terminou. Use 'relatorio' para ver o resultado ou 'preparar --refazer'.")
                return 0
            if estado == "PREPARADA":
                c.execute(text("UPDATE simulacao_relogio SET inicio_real = now(), inicio_simulado = :inicio, "
                               "pausado_em = NULL, velocidade = COALESCE(CAST(:v AS NUMERIC), velocidade) WHERE id = 1"),
                          {"inicio": momento(self.inicio, 7), "v": velocidade})
                c.execute(text("UPDATE simulacao_estado SET situacao = 'RODANDO', atualizado_em = now() WHERE id = 1"))
            else:
                if velocidade:
                    simulacao.mudar_velocidade(c, velocidade)
                simulacao.retomar(c)
        falar("simulação rodando. Ctrl+C pausa o relógio e encerra com segurança.")
        pausado_por_mim = False
        while not PARAR["pedido"]:
            with self.engine.begin() as c:
                passo = c.execute(text("SELECT proximo_passo FROM simulacao_estado WHERE id = 1")).scalar()
                rel = simulacao.relogio_atual(c)
                pausado_banco = c.execute(text("SELECT pausado_em IS NOT NULL FROM simulacao_relogio")).scalar()
            if passo.astimezone(FUSO).date() > self.fim:
                return self.concluir()
            agora_sim = rel["agora_simulado"]
            if agora_sim < passo:
                if pausado_por_mim:
                    with self.engine.begin() as c:
                        simulacao.retomar(c)
                    pausado_por_mim = False
                    continue
                espera = (passo - agora_sim).total_seconds() / rel["velocidade"]
                time.sleep(0.5 if rel["pausado"] else max(0.05, min(1.0, espera)))
                continue
            atraso = (agora_sim - passo).total_seconds() / rel["velocidade"]
            if atraso > 20 and not pausado_banco:
                with self.engine.begin() as c:
                    simulacao.pausar(c)
                pausado_por_mim = True
            self.executar(passo, atraso)
            with self.engine.begin() as c:
                c.execute(text("UPDATE simulacao_estado SET proximo_passo = :p, atualizado_em = now() WHERE id = 1"),
                          {"p": proximo(passo)})
        with self.engine.begin() as c:
            simulacao.pausar(c)
        falar("relógio da simulação pausado. Rode de novo para continuar de onde parou.")
        return 0

    def concluir(self) -> int:
        from app import simulacao
        with self.engine.begin() as c:
            c.execute(text("UPDATE simulacao_estado SET situacao = 'CONCLUIDA', atualizado_em = now() WHERE id = 1"))
            evento(c, self.fim, "CONCLUIDA", "Simulação concluída: relatório final disponível na tela Simulação.")
            c.execute(text("UPDATE simulacao_relogio SET inicio_simulado = :fim, inicio_real = now(), pausado_em = now(), "
                           "atualizado_em = now() WHERE id = 1"), {"fim": momento(self.fim, 23)})
        caminho = salvar_relatorio(self.engine)
        falar(f"simulação concluída. Relatório em {caminho}")
        return 0


def salvar_relatorio(engine) -> Path:
    from app import simulacao
    with engine.connect() as c:
        texto = simulacao.relatorio(c)
    pasta = Path(os.environ.get("MUFASA_RELATORIOS_SIMULACAO") or RAIZ / "credenciais" / "relatorios")
    pasta.mkdir(parents=True, exist_ok=True)
    caminho = pasta / f"simulacao_{datetime.now():%Y%m%d_%H%M}.md"
    caminho.write_text(texto, encoding="utf-8")
    return caminho


def controlar(acao: str, velocidade: float | None = None) -> int:
    from app import simulacao
    url, _, _ = urls()
    engine = create_engine(url, hide_parameters=True)
    with engine.begin() as c:
        if not simulacao.disponivel(c):
            falar("a simulação não foi preparada")
            return 1
        if acao == "pausar":
            simulacao.pausar(c)
        elif acao == "retomar":
            simulacao.retomar(c)
        elif acao == "velocidade":
            simulacao.mudar_velocidade(c, velocidade)
        rel = simulacao.relogio_atual(c)
        estado = c.execute(simulacao.ESTADO).mappings().first()
    engine.dispose()
    falar(f"situação {estado['situacao']} · data simulada {rel['agora_simulado'].astimezone(FUSO):%d/%m/%Y %H:%M} · "
          f"velocidade {rel['velocidade']:g}x · {'pausada' if rel['pausado'] else 'correndo'}")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(prog="python -m scripts.simulador",
                                 description="Simulador do MUFASA: um semestre letivo acelerado em banco separado.")
    sub = ap.add_subparsers(dest="comando", required=True)
    p = sub.add_parser("preparar", help="copia o banco principal para mufasa_simulacao e cria personas e contas")
    p.add_argument("--semente", type=int, default=2026)
    p.add_argument("--refazer", action="store_true", help="apaga a simulação anterior e começa do zero")
    p.add_argument("--se-nao-existir", action="store_true", help="só prepara se o banco da simulação não existir")
    r = sub.add_parser("rodar", help="roda o semestre no relógio acelerado")
    r.add_argument("--velocidade", type=float, default=None, help="segundos simulados por segundo real (1440 = 1 dia/min)")
    r.add_argument("--preparar-se-preciso", action="store_true")
    r.add_argument("--ate", type=date.fromisoformat, default=None,
                   help="roda passo a passo, sem relógio acelerado, até esta data (AAAA-MM-DD)")
    sub.add_parser("pausar")
    sub.add_parser("retomar")
    sub.add_parser("estado")
    v = sub.add_parser("velocidade")
    v.add_argument("valor", type=float)
    sub.add_parser("relatorio", help="grava o relatório da simulação em markdown")
    args = ap.parse_args()

    if args.comando == "preparar":
        return preparar(args.semente, args.refazer, args.se_nao_existir)
    if args.comando in ("pausar", "retomar", "estado"):
        return controlar(args.comando)
    if args.comando == "velocidade":
        return controlar("velocidade", args.valor)
    url, url_postgres, _ = urls()
    if args.comando == "relatorio":
        caminho = salvar_relatorio(create_engine(url, hide_parameters=True))
        falar(f"relatório gravado em {caminho}")
        return 0
    if args.preparar_se_preciso and not banco_existe(url_postgres):
        preparar(2026, False, True)
    velocidade = args.velocidade or (float(os.environ["SIMULACAO_VELOCIDADE"])
                                     if os.environ.get("SIMULACAO_VELOCIDADE") else None)
    for sinal in (signal.SIGINT, signal.SIGTERM):
        signal.signal(sinal, lambda *_: PARAR.update(pedido=True))
    if args.ate:
        return Simulacao(url).rodar_direto(args.ate)
    return Simulacao(url).rodar(velocidade)


if __name__ == "__main__":
    raise SystemExit(main())
