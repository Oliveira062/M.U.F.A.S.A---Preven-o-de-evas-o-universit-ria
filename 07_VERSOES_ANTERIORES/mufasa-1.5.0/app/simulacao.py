from datetime import date, datetime, timedelta, timezone
from statistics import median

from sqlalchemy import text
from sqlalchemy.engine import Connection

from app import relogio

FUSO = relogio.FUSO
NIVEIS = ("CRITICO", "ALTO", "MODERADO", "BAIXO", "INDETERMINADO")
NOME_NIVEL = {"CRITICO": "Crítico", "ALTO": "Alto", "MODERADO": "Moderado", "BAIXO": "Baixo",
              "INDETERMINADO": "Indeterminado"}

EXISTE = text("SELECT to_regclass('public.simulacao_relogio') IS NOT NULL")
RELOGIO = text("SELECT inicio_real, inicio_simulado, velocidade, pausado_em FROM simulacao_relogio WHERE id = 1")
ESTADO = text("SELECT semente, inicio_letivo, fim_letivo, proximo_passo, situacao, preparada_em, atualizado_em "
              "FROM simulacao_estado WHERE id = 1")
PAUSAR = text("UPDATE simulacao_relogio SET pausado_em = now(), atualizado_em = now() "
              "WHERE id = 1 AND pausado_em IS NULL")
REANCORAR = text("""
    UPDATE simulacao_relogio
       SET inicio_simulado = inicio_simulado + (GREATEST(LEAST(COALESCE(pausado_em, now()), now()) - inicio_real,
                                                         interval '0') * CAST(velocidade AS DOUBLE PRECISION)),
           inicio_real = now(),
           pausado_em = CASE WHEN CAST(:pausar AS BOOLEAN) THEN now() ELSE NULL END,
           velocidade = COALESCE(CAST(:velocidade AS NUMERIC), velocidade),
           atualizado_em = now()
     WHERE id = 1
""")
METRICAS = text("SELECT dia, momento_real, dados FROM simulacao_metricas ORDER BY dia")
EVENTOS = text("SELECT dia, tipo, descricao FROM simulacao_eventos ORDER BY dia DESC, id_evento DESC LIMIT :limite")

DISTRIBUICAO = text("SELECT nivel, count(*) AS n, round(avg(score)) AS media FROM vw_score_atual GROUP BY nivel")
ALERTAS = text("""
    SELECT count(*) FILTER (WHERE situacao = 'ABERTO') AS abertos,
           count(*) FILTER (WHERE situacao = 'EM_ATENDIMENTO') AS em_atendimento,
           count(*) FILTER (WHERE situacao <> 'ENCERRADO' AND id_responsavel IS NULL AND tipo = 'PEDAGOGICO')
               AS sem_responsavel,
           count(*) FILTER (WHERE situacao <> 'ENCERRADO' AND primeira_acao_em IS NULL AND prazo_em < :agora)
               AS vencidos,
           count(*) FILTER (WHERE situacao = 'ENCERRADO') AS encerrados,
           count(*) FILTER (WHERE criado_em >= :inicio AND criado_em < :fim) AS criados_dia,
           count(*) FILTER (WHERE encerrado_em >= :inicio AND encerrado_em < :fim) AS encerrados_dia,
           count(*) FILTER (WHERE tipo = 'DADOS' AND situacao <> 'ENCERRADO') AS tarefas_dados,
           avg(EXTRACT(EPOCH FROM primeira_acao_em - criado_em) / 3600)
               FILTER (WHERE primeira_acao_em IS NOT NULL) AS horas_primeira_acao,
           count(*) FILTER (WHERE primeira_acao_em IS NOT NULL AND primeira_acao_em > prazo_em) AS acao_fora_prazo,
           count(*) FILTER (WHERE primeira_acao_em IS NOT NULL) AS com_acao
      FROM alertas
""")
CARGA = text("""
    SELECT COALESCE(max(n), 0) AS maior, COALESCE(round(avg(n), 1), 0) AS media
      FROM (SELECT u.id_usuario, count(a.id_alerta) AS n
              FROM usuarios u
              LEFT JOIN alertas a ON a.id_responsavel = u.id_usuario AND a.situacao <> 'ENCERRADO'
             WHERE u.perfil = 'NUCLEO_APOIO' AND u.ativo
             GROUP BY u.id_usuario) c
""")
NOTIFICACOES = text("""
    SELECT count(*) AS linhas, COALESCE(sum(quantidade), 0) AS avisos,
           count(*) FILTER (WHERE criada_em >= :inicio AND criada_em < :fim) AS linhas_dia,
           count(*) FILTER (WHERE lida_em IS NULL) AS nao_lidas
      FROM notificacoes
""")
ACADEMICO = text("""
    SELECT round(avg(m.frequencia_pct), 1) AS frequencia, round(avg(m.nota_final), 2) AS media
      FROM matriculas m JOIN turmas t ON t.id_turma = m.id_turma
     WHERE t.periodo_letivo = (SELECT max(periodo_letivo) FROM turmas)
""")
EVASAO = text("""
    SELECT count(*) FILTER (WHERE evadiu_em IS NOT NULL) AS evadidos,
           count(*) FILTER (WHERE intervencoes > 0) AS com_intervencao,
           count(*) FILTER (WHERE choque_ate IS NOT NULL AND choque_ate >= :dia) AS em_choque
      FROM simulacao_alunos
""")
FILA = text("SELECT count(*) AS pendentes, COALESCE(EXTRACT(EPOCH FROM now() - min(enfileirado_em)), 0) AS atraso_s "
            "FROM fila_recalculo")
ERROS_FILA = text("SELECT count(*) FROM fila_recalculo_erros")
TAMANHO = text("SELECT pg_database_size(current_database())")
SCORES = text("SELECT count(*) FROM scores_risco")

DETECCAO = text("""
    SELECT s.id_aluno, s.evadiu_em, s.intervencoes,
           (SELECT min(a.criado_em) FROM alertas a
             WHERE a.id_aluno = s.id_aluno AND a.tipo = 'PEDAGOGICO' AND a.nivel IN ('ALTO', 'CRITICO')) AS primeiro_alerta,
           (SELECT min(r.calculado_em) FROM scores_risco r
             WHERE r.id_aluno = s.id_aluno AND r.nivel IN ('ALTO', 'CRITICO')) AS primeiro_risco
      FROM simulacao_alunos s
     WHERE s.evadiu_em IS NOT NULL
""")
EM_RISCO_E_DESFECHO = text("""
    SELECT count(*) FILTER (WHERE intervencoes > 0) AS atendidos,
           count(*) FILTER (WHERE intervencoes > 0 AND evadiu_em IS NOT NULL) AS atendidos_evadiram,
           count(*) FILTER (WHERE intervencoes = 0) AS sem_atendimento,
           count(*) FILTER (WHERE intervencoes = 0 AND evadiu_em IS NOT NULL) AS sem_atendimento_evadiram
      FROM simulacao_alunos s
     WHERE EXISTS (SELECT 1 FROM alertas a WHERE a.id_aluno = s.id_aluno AND a.tipo = 'PEDAGOGICO'
                     AND a.nivel IN ('ALTO', 'CRITICO'))
""")
DESFECHOS = text("SELECT desfecho, count(*) AS n FROM alertas WHERE situacao = 'ENCERRADO' AND tipo = 'PEDAGOGICO' "
                 "GROUP BY desfecho ORDER BY n DESC")
PERSONAS = text("SELECT persona_inicial AS persona, count(*) AS n, "
                "count(*) FILTER (WHERE evadiu_em IS NOT NULL) AS evadidos, "
                "count(*) FILTER (WHERE persona <> persona_inicial) AS mudaram "
                "FROM simulacao_alunos GROUP BY persona_inicial ORDER BY n DESC")
REABERTOS = text("""
    SELECT count(*) AS encerrados, count(DISTINCT id_aluno) AS alunos,
           count(*) FILTER (WHERE a.criado_em > (SELECT min(b.encerrado_em) FROM alertas b
                                                 WHERE b.id_aluno = a.id_aluno AND b.desfecho = 'EVADIU')) AS depois
      FROM alertas a WHERE a.tipo = 'PEDAGOGICO'
       AND EXISTS (SELECT 1 FROM alertas b WHERE b.id_aluno = a.id_aluno AND b.desfecho = 'EVADIU')
""")


def disponivel(conexao: Connection) -> bool:
    return bool(conexao.execute(EXISTE).scalar()) and conexao.execute(RELOGIO).first() is not None


def relogio_atual(conexao: Connection) -> dict | None:
    linha = conexao.execute(RELOGIO).mappings().first()
    if not linha:
        return None
    linha = dict(linha)
    agora_sim = relogio.converter(datetime.now(timezone.utc), linha)
    return {"agora_simulado": agora_sim, "velocidade": float(linha["velocidade"]),
            "pausado": linha["pausado_em"] is not None}


def pausar(conexao: Connection) -> None:
    conexao.execute(PAUSAR)
    relogio.esquecer()


def retomar(conexao: Connection) -> None:
    conexao.execute(REANCORAR, {"pausar": False, "velocidade": None})
    relogio.esquecer()


def mudar_velocidade(conexao: Connection, velocidade: float) -> None:
    pausado = conexao.execute(text("SELECT pausado_em IS NOT NULL FROM simulacao_relogio WHERE id = 1")).scalar()
    conexao.execute(REANCORAR, {"pausar": bool(pausado), "velocidade": velocidade})
    relogio.esquecer()


def limites_do_dia(dia: date) -> tuple[datetime, datetime]:
    inicio = datetime(dia.year, dia.month, dia.day, tzinfo=FUSO)
    return inicio, inicio + timedelta(days=1)


def coletar(conexao: Connection, dia: date, agora: datetime, extras: dict | None = None) -> dict:
    inicio, fim = limites_do_dia(dia)
    niveis = {n: 0 for n in NIVEIS}
    soma, total = 0.0, 0
    for l in conexao.execute(DISTRIBUICAO).mappings():
        niveis[l["nivel"]] = int(l["n"])
        if l["media"] is not None:
            soma += float(l["media"]) * int(l["n"])
            total += int(l["n"])
    alertas = dict(conexao.execute(ALERTAS, {"agora": agora, "inicio": inicio, "fim": fim}).mappings().one())
    carga = dict(conexao.execute(CARGA).mappings().one())
    notif = dict(conexao.execute(NOTIFICACOES, {"inicio": inicio, "fim": fim}).mappings().one())
    acad = dict(conexao.execute(ACADEMICO).mappings().one())
    evasao = dict(conexao.execute(EVASAO, {"dia": dia}).mappings().one())
    fila = dict(conexao.execute(FILA).mappings().one())
    dados = {
        "niveis": niveis,
        "score_medio": round(soma / total, 1) if total else None,
        "alertas": {k: (round(float(v), 1) if k == "horas_primeira_acao" and v is not None else
                        (int(v) if v is not None else None)) for k, v in alertas.items()},
        "carga_nae": {"maior": int(carga["maior"]), "media": float(carga["media"])},
        "notificacoes": {k: int(v) for k, v in notif.items()},
        "frequencia_media": float(acad["frequencia"]) if acad["frequencia"] is not None else None,
        "media_parcial": float(acad["media"]) if acad["media"] is not None else None,
        "evadidos": int(evasao["evadidos"]),
        "com_intervencao": int(evasao["com_intervencao"]),
        "em_choque": int(evasao["em_choque"]),
        "fila": {"pendentes": int(fila["pendentes"]), "atraso_s": round(float(fila["atraso_s"]), 1),
                 "erros": int(conexao.execute(ERROS_FILA).scalar())},
        "banco_mb": round(conexao.execute(TAMANHO).scalar() / 1048576, 1),
        "scores_gravados": int(conexao.execute(SCORES).scalar()),
    }
    dados.update(extras or {})
    return dados


def panorama(conexao: Connection, eventos: int = 40) -> dict:
    estado = conexao.execute(ESTADO).mappings().first()
    metricas = [{"dia": l["dia"].isoformat(), **l["dados"]} for l in conexao.execute(METRICAS).mappings()]
    return {
        "relogio": relogio_atual(conexao),
        "estado": dict(estado) if estado else None,
        "metricas": metricas,
        "eventos": [dict(l) for l in conexao.execute(EVENTOS, {"limite": eventos}).mappings()],
    }


def _pct(parte, todo) -> str:
    return "—" if not todo else f"{100 * parte / todo:.1f}%".replace(".", ",")


def _br(valor, casas=1) -> str:
    if valor is None:
        return "—"
    return f"{valor:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def _serie(metricas: list[dict], chave) -> list:
    return [chave(m) for m in metricas if chave(m) is not None]


def problemas(metricas: list[dict], deteccao: dict) -> list[str]:
    achados = []
    if not metricas:
        return achados
    sem_resp = max(m["alertas"]["sem_responsavel"] for m in metricas)
    if sem_resp >= 10:
        dia = next(m["dia"] for m in metricas if m["alertas"]["sem_responsavel"] == sem_resp)
        achados.append(f"Até {sem_resp} alertas ficaram sem responsável (pico em {_data(dia)}): o teto de alertas por "
                       "pessoa do núcleo foi atingido. Avaliar mais pessoas no núcleo ou um teto maior.")
    vencidos = max(m["alertas"]["vencidos"] for m in metricas)
    if vencidos >= 5:
        dia = next(m["dia"] for m in metricas if m["alertas"]["vencidos"] == vencidos)
        achados.append(f"Até {vencidos} alertas passaram do prazo sem primeira ação (pico em {_data(dia)}).")
    horas = _serie(metricas, lambda m: m["alertas"].get("horas_primeira_acao"))
    if horas and horas[-1] > 48:
        achados.append(f"Tempo médio até a primeira ação de {_br(horas[-1])} horas, acima do prazo de Crítico (48 h).")
    carga = max(m["carga_nae"]["maior"] for m in metricas)
    achados.append(f"Maior carga individual no núcleo: {carga} alertas abertos ao mesmo tempo.")
    atraso = max(m["fila"]["atraso_s"] for m in metricas)
    if atraso > 60:
        achados.append(f"A fila de recálculo chegou a {_br(atraso, 0)} s de atraso: avaliar mais um processo de cálculo.")
    erros = metricas[-1]["fila"]["erros"]
    if erros:
        achados.append(f"{erros} aluno(s) foram para a lista de erros do recálculo depois de 3 tentativas.")
    p95 = _serie(metricas, lambda m: (m.get("api") or {}).get("p95_ms"))
    if p95 and max(p95) > 800:
        achados.append(f"Tempo de resposta da API chegou a {_br(max(p95), 0)} ms no p95 em algum dia.")
    limite = sum((m.get("api") or {}).get("limite_atingido", 0) for m in metricas)
    if limite:
        achados.append(f"A equipe simulada bateu {limite} vez(es) no limite de 120 requisições por minuto da API "
                       "(acontece na velocidade máxima; operações em lote da coordenação precisam esperar).")
    falhas = sum((m.get("api") or {}).get("falhas", 0) for m in metricas)
    if falhas:
        achados.append(f"{falhas} chamadas da equipe simulada falharam na API (ver eventos).")
    perguntas = sum((m.get("chat") or {}).get("perguntas", 0) for m in metricas)
    nao = sum((m.get("chat") or {}).get("nao_entendidas", 0) for m in metricas)
    if perguntas and nao / perguntas > 0.1:
        achados.append(f"O assistente não entendeu {_pct(nao, perguntas)} das perguntas simuladas.")
    if deteccao["evadidos"] and deteccao["sem_alerta"]:
        achados.append(f"{deteccao['sem_alerta']} dos {deteccao['evadidos']} alunos que evadiram nunca chegaram a "
                       "Alto ou Crítico antes de sair.")
    tarefas = max(m["alertas"].get("tarefas_dados") or 0 for m in metricas)
    if tarefas >= 10:
        dia = next(m["dia"] for m in metricas if (m["alertas"].get("tarefas_dados") or 0) == tarefas)
        achados.append(f"Até {tarefas} tarefas de correção de dados abertas ao mesmo tempo (pico em {_data(dia)}): no "
                       "começo do semestre ainda não há nota nem frequência lançada e o aluno fica Indeterminado. "
                       "Avaliar não abrir tarefa de dados nas primeiras semanas do período.")
    return achados


def _data(iso: str) -> str:
    return date.fromisoformat(iso).strftime("%d/%m/%Y")


def deteccao(conexao: Connection) -> dict:
    linhas = conexao.execute(DETECCAO).mappings().all()
    antecedencias, sem_alerta, depois = [], 0, 0
    for l in linhas:
        if l["primeiro_alerta"] is None:
            sem_alerta += 1
            continue
        dia_alerta = l["primeiro_alerta"].astimezone(FUSO).date()
        if dia_alerta <= l["evadiu_em"]:
            antecedencias.append((l["evadiu_em"] - dia_alerta).days)
        else:
            depois += 1
    return {"evadidos": len(linhas), "antes": len(antecedencias), "depois": depois, "sem_alerta": sem_alerta,
            "antecedencia_mediana": median(antecedencias) if antecedencias else None}


def relatorio(conexao: Connection) -> str:
    dados = panorama(conexao, eventos=15)
    metricas, estado = dados["metricas"], dados["estado"] or {}
    if not metricas:
        return "# Relatório da simulação\n\nA simulação ainda não fechou nenhum dia letivo.\n"
    primeiro, ultimo = metricas[0], metricas[-1]
    det = deteccao(conexao)
    resultado = dict(conexao.execute(EM_RISCO_E_DESFECHO).mappings().one())
    desfechos = conexao.execute(DESFECHOS).mappings().all()
    personas = conexao.execute(PERSONAS).mappings().all()
    total_alunos = sum(primeiro["niveis"].values())
    dias = len(metricas)
    situacao = {"CONCLUIDA": "concluída", "RODANDO": "em andamento", "PREPARADA": "preparada"}.get(
        estado.get("situacao"), "—")

    def niveis(m):
        return " · ".join(f"{NOME_NIVEL[n]} {m['niveis'].get(n, 0)}" for n in NIVEIS if m["niveis"].get(n))

    meio = metricas[len(metricas) // 2]
    linhas = [
        "# Relatório da simulação do MUFASA",
        "",
        f"Situação: **{situacao}**. Período simulado de {_data(primeiro['dia'])} a {_data(ultimo['dia'])} "
        f"({dias} dias fechados, semestre letivo de {_data(str(estado.get('inicio_letivo')))} a "
        f"{_data(str(estado.get('fim_letivo')))}). Dados fictícios, gerados em banco separado (mufasa_simulacao); "
        "o banco principal não é tocado.",
        "",
        "## Evolução do risco",
        "",
        "| Momento | Distribuição por nível | Score médio | Frequência média | Média parcial |",
        "|---|---|---|---|---|",
    ]
    for rotulo, m in (("Início", primeiro), ("Meio", meio), ("Fim", ultimo)):
        linhas.append(f"| {rotulo} ({_data(m['dia'])}) | {niveis(m)} | {_br(m['score_medio'])} | "
                      f"{_br(m['frequencia_media'])}% | {_br(m['media_parcial'], 2)} |")
    linhas += [
        "",
        "## O modelo encontrou quem ia sair?",
        "",
        f"- Alunos que evadiram na simulação: **{det['evadidos']}** de {total_alunos} "
        f"({_pct(det['evadidos'], total_alunos)}).",
        f"- Com alerta Alto ou Crítico **antes** de sair: **{det['antes']}** ({_pct(det['antes'], det['evadidos'])}); "
        f"antecedência mediana de **{_br(det['antecedencia_mediana'], 0)} "
        "dias**.",
        f"- Alerta só depois de sair: {det['depois']}. Nunca chegaram a Alto ou Crítico: {det['sem_alerta']}.",
        f"- Alunos com alerta Alto/Crítico que receberam ação do núcleo: {resultado['atendidos']}, dos quais "
        f"{resultado['atendidos_evadiram']} evadiram ({_pct(resultado['atendidos_evadiram'], resultado['atendidos'])}). "
        f"Sem ação: {resultado['sem_atendimento']}, dos quais {resultado['sem_atendimento_evadiram']} evadiram "
        f"({_pct(resultado['sem_atendimento_evadiram'], resultado['sem_atendimento'])}).",
        "",
        "Personas usadas (comportamento de cada aluno no semestre):",
        "",
        "| Persona no início | Alunos | Evadiram | Mudaram de rumo com o atendimento |",
        "|---|---|---|---|",
    ]
    linhas += [f"| {p['persona'].replace('_', ' ')} | {p['n']} | {p['evadidos']} | {p['mudaram']} |" for p in personas]
    a = ultimo["alertas"]
    picos = {chave: max(m["alertas"][chave] for m in metricas) for chave in ("sem_responsavel", "vencidos")}
    linhas += [
        "",
        "## Atendimento",
        "",
        f"- Alertas encerrados: **{a['encerrados']}**; abertos no fim: {a['abertos']}; em atendimento: "
        f"{a['em_atendimento']}.",
        f"- Tempo médio até a primeira ação: **{_br(a['horas_primeira_acao'])} horas**; "
        f"primeira ação fora do prazo: {a['acao_fora_prazo']} de {a['com_acao']}.",
        f"- Pico de alertas sem responsável: {picos['sem_responsavel']}; pico de vencidos sem ação: {picos['vencidos']}.",
        f"- Maior carga individual no núcleo: {max(m['carga_nae']['maior'] for m in metricas)} alertas abertos.",
        "- Desfechos registrados: " + (", ".join(f"{d['desfecho'].lower().replace('_', ' ')} {d['n']}"
                                                for d in desfechos) or "nenhum") + ".",
        "",
        "## Notificações",
        "",
        f"- {ultimo['notificacoes']['avisos']} avisos chegaram em {ultimo['notificacoes']['linhas']} notificações "
        f"(agrupamento: {_pct(ultimo['notificacoes']['avisos'] - ultimo['notificacoes']['linhas'], ultimo['notificacoes']['avisos'])} "
        "a menos na tela).",
        "",
        "## Desempenho e crescimento",
        "",
    ]
    p95 = _serie(metricas, lambda m: (m.get("api") or {}).get("p95_ms"))
    chamadas = sum((m.get("api") or {}).get("chamadas", 0) for m in metricas)
    crescimento = ultimo["banco_mb"] - primeiro["banco_mb"]
    por_dia = crescimento / max(dias - 1, 1)
    perguntas = sum((m.get("chat") or {}).get("perguntas", 0) for m in metricas)
    nao = sum((m.get("chat") or {}).get("nao_entendidas", 0) for m in metricas)
    linhas += [
        f"- Chamadas da equipe simulada à API: {chamadas}; p95 diário entre {_br(min(p95), 0) if p95 else '—'} e "
        f"{_br(max(p95), 0) if p95 else '—'} ms.",
        f"- Maior atraso da fila de recálculo: {_br(max(m['fila']['atraso_s'] for m in metricas), 0)} s; "
        f"scores gravados: {ultimo['scores_gravados']}.",
        f"- Banco: de {_br(primeiro['banco_mb'])} MB para {_br(ultimo['banco_mb'])} MB "
        f"({_br(por_dia, 2)} MB por dia; projeção de {_br(ultimo['banco_mb'] + por_dia * 365, 0)} MB em um ano).",
        f"- Assistente: {perguntas} perguntas simuladas, {nao} não entendidas ({_pct(nao, perguntas)}).",
        "",
        "## Problemas encontrados",
        "",
    ]
    achados = problemas(metricas, det)
    reabertos = conexao.execute(REABERTOS).mappings().one()
    if reabertos["depois"]:
        achados.append(f"Depois do desfecho Evadiu, {reabertos['alunos']} aluno(s) continuaram gerando alerta novo "
                       f"({reabertos['depois']} alertas abertos depois da saída). Falta um jeito de marcar a matrícula "
                       "como encerrada para o cálculo parar de alertar sobre quem já saiu.")
    linhas += [f"- {p}" for p in achados] or ["- Nenhum problema relevante."]
    linhas += ["", "## Últimos eventos", ""]
    linhas += [f"- {e['dia']:%d/%m} · {e['descricao']}" for e in dados["eventos"]]
    linhas += ["", "Score calculado por modelo determinístico de pesos heurísticos, versão 1.1. A simulação usa "
                   "comportamentos fictícios e serve para testar o sistema, não para validar o modelo.", ""]
    return "\n".join(linhas)
