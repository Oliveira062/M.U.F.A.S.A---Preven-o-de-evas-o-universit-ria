import logging
from datetime import date, datetime, timedelta, timezone

from sqlalchemy import text
from sqlalchemy.engine import Engine

from app.jornada import regras as r
from app.jornada import servico

log = logging.getLogger("mufasa.jornada")

REIVINDICAR = text("""
    INSERT INTO jornada_execucoes (dia) VALUES (:dia) ON CONFLICT (dia) DO NOTHING RETURNING dia
""")
CONCLUIR = text("""
    UPDATE jornada_execucoes SET alunos = :alunos, lembretes = :lembretes, executada_em = :agora WHERE dia = :dia
""")
ALUNOS = text("""
    SELECT DISTINCT a.id_aluno FROM atividades_aluno a
      JOIN alunos al ON al.id_aluno = a.id_aluno
     WHERE al.situacao_vinculo = 'ATIVO'
     ORDER BY a.id_aluno
""")
USUARIO_DO_ALUNO = text("SELECT id_usuario FROM usuarios WHERE id_aluno = :id_aluno AND ativo ORDER BY id_usuario LIMIT 1")
LEMBRETE = text("""
    INSERT INTO jornada_lembretes (id_aluno, chave) VALUES (:id_aluno, :chave)
    ON CONFLICT DO NOTHING RETURNING chave
""")
NOTIFICAR = text("SELECT notificar_agrupado(:id_usuario, :agora, 'JORNADA', :titulo, :texto, NULL)")


def _avisar(conexao, id_usuario, id_aluno, chave, titulo, texto, agora) -> int:
    if id_usuario is None:
        return 0
    if not conexao.execute(LEMBRETE, {"id_aluno": id_aluno, "chave": chave[:80]}).scalar():
        return 0
    conexao.execute(NOTIFICAR, {"id_usuario": id_usuario, "agora": agora, "titulo": titulo[:120], "texto": texto[:300]})
    return 1


def avisos_do_aluno(conexao, id_aluno: str, sinc: dict, hoje: date, agora: datetime) -> int:
    id_usuario = conexao.execute(USUARIO_DO_ALUNO, {"id_aluno": id_aluno}).scalar()
    total = 0
    if sinc["subiu_de"] is not None and not sinc["primeira"]:
        n = sinc["nivel"]
        total += _avisar(conexao, id_usuario, id_aluno, f"nivel:{n['numero']}", f"Você chegou ao nível {n['nome']}!",
                         "Abra a Jornada para ver o seu leão novo e os visuais liberados.", agora)
    for codigo in [] if sinc["primeira"] else sinc["novas_conquistas"]:
        nome, texto, _ = r.CONQUISTAS[codigo]
        total += _avisar(conexao, id_usuario, id_aluno, f"conquista:{codigo}", f"Nova conquista: {nome}",
                         f"{texto} Ela vale {r.XP['CONQUISTA']} XP.", agora)
    amanha = hoje + timedelta(days=1)
    for a in sinc["dados"]["atividades"]:
        if a["entregue_em"] is None and a["prazo_em"] == amanha:
            total += _avisar(conexao, id_usuario, id_aluno, f"prazo:{a['id_atividade']}",
                             "Falta 1 dia para uma entrega",
                             f"“{a['titulo']}” de {a['disciplina']} vence amanhã e vale {r.XP['ENTREGA_NO_PRAZO']} XP "
                             "se for entregue no prazo.", agora)
    if hoje.weekday() == 0:
        semana = servico.minha_semana(sinc["dados"]["atividades"], hoje)
        vencem = sum(1 for i in semana["itens"] if i["situacao"] in ("HOJE", "A_VENCER"))
        missoes = sum(1 for m in sinc["missoes"] if m["semana"] == r.segunda(hoje))
        total += _avisar(conexao, id_usuario, id_aluno, f"semana:{hoje.isoformat()}", "Sua semana começou",
                         f"Esta semana vencem {vencem} entrega(s) e você tem {missoes} missões novas na Jornada.", agora)
    return total


def rodar(engine: Engine, hoje: date, frequencia_minima: float, minimo_grupo: int = 5) -> dict | None:
    with engine.begin() as conexao:
        if conexao.execute(REIVINDICAR, {"dia": hoje}).scalar() is None:
            return None
        alunos = list(conexao.execute(ALUNOS).scalars())
    feitos = lembretes = 0
    for id_aluno in alunos:
        try:
            with engine.begin() as conexao:
                agora = datetime.now(timezone.utc)
                sinc = servico.sincronizar(conexao, id_aluno, hoje, frequencia_minima, minimo_grupo)
                lembretes += avisos_do_aluno(conexao, id_aluno, sinc, hoje, agora)
            feitos += 1
        except Exception:
            log.exception("jornada: falha ao atualizar o aluno %s", id_aluno)
    with engine.begin() as conexao:
        conexao.execute(CONCLUIR, {"dia": hoje, "alunos": feitos, "lembretes": lembretes,
                                   "agora": datetime.now(timezone.utc)})
    log.info("jornada: %s aluno(s) atualizados, %s aviso(s)", feitos, lembretes)
    return {"alunos": feitos, "lembretes": lembretes}
