from datetime import timedelta
from enum import Enum

from fastapi import APIRouter, Depends, Request
from fastapi.responses import Response
from sqlalchemy.engine import Connection

from app.api import auditoria, consultas_painel as sqlp
from app.api.auth import Usuario, exigir_perfis
from app.api.banco import obter_conexao
from app.api.erros import erro_http
from app.api.esquemas import Fechado, Matricula
from app.api.parametros_db import parametros_vigentes
from app.api.permissoes import COORDENACAO, DIRECAO, DOCENTE, FINANCEIRO, NUCLEO_APOIO, verificar_escopo_aluno
from app.api.util import agora, valor_json

router_ficha = APIRouter(prefix="/api/v1", tags=["ficha"])


class SituacaoVinculo(str, Enum):
    ATIVO = "ATIVO"
    TRANCADO = "TRANCADO"
    EVADIDO = "EVADIDO"
    TRANSFERIDO = "TRANSFERIDO"
    CONCLUIDO = "CONCLUIDO"


class PedidoVinculo(Fechado):
    situacao: SituacaoVinculo


@router_ficha.patch("/alunos/{matricula}/vinculo")
def alterar_vinculo(matricula: Matricula, pedido: PedidoVinculo, request: Request,
                    usuario: Usuario = Depends(exigir_perfis(COORDENACAO)),
                    conexao: Connection = Depends(obter_conexao)):
    verificar_escopo_aluno(request, conexao, usuario, matricula, "ALTERAR_VINCULO")
    alterou = conexao.execute(sqlp.ATUALIZAR_VINCULO, {"situacao": pedido.situacao.value, "agora": agora(),
                                                       "id_aluno": matricula}).rowcount
    conexao.commit()
    auditoria.registrar(request, f"VINCULO_{pedido.situacao.value}", "PERMITIDO", usuario=usuario,
                        id_aluno_alvo=matricula)
    return {"matricula": matricula, "situacao_vinculo": pedido.situacao.value, "alterado": bool(alterou)}


ORDEM_NIVEL = {"BAIXO": 0, "MODERADO": 1, "ALTO": 2, "CRITICO": 3}


@router_ficha.get("/paineis/turmas", tags=["paineis"])
def turmas_e_professores(request: Request, usuario: Usuario = Depends(exigir_perfis(COORDENACAO, DIRECAO)),
                         conexao: Connection = Depends(obter_conexao)):
    id_curso = usuario.id_curso if usuario.perfil == COORDENACAO else None
    if usuario.perfil == COORDENACAO and id_curso is None:
        raise erro_http(403, "Seu usuário não está vinculado a um curso.")
    minimo = int(parametros_vigentes(conexao)["MINIMO_GRUPO"]) if usuario.perfil == DIRECAO else 0
    itens = []
    for l in conexao.execute(sqlp.TURMAS_E_PROFESSORES, {"id_curso": id_curso}).mappings():
        alunos = int(l["alunos"])
        em_risco = None if minimo and alunos < minimo else int(l["em_risco"])
        itens.append({"id_turma": l["id_turma"], "materia": l["materia"], "semestre": l["semestre_grade"],
                      "periodo_letivo": l["periodo_letivo"], "turma": l["turma"], "turno": l["turno"],
                      "professor": l["professor"], "id_professor": l["id_professor"], "alunos": alunos,
                      "em_risco": em_risco,
                      "em_risco_pct": None if em_risco is None or not alunos else round(100 * em_risco / alunos, 1)})
    auditoria.registrar(request, "LER_TURMAS", "PERMITIDO", usuario=usuario)
    return {"itens": itens, "minimo_grupo": minimo or None}


@router_ficha.get("/paineis/mudancas", tags=["paineis"])
def o_que_mudou(request: Request, usuario: Usuario = Depends(exigir_perfis(COORDENACAO)),
                conexao: Connection = Depends(obter_conexao)):
    if usuario.id_curso is None:
        raise erro_http(403, "Seu usuário não está vinculado a um curso.")
    momento = agora()
    desde = momento - timedelta(hours=24)
    filtros = {"id_curso": usuario.id_curso, "desde": desde, "agora": momento}
    subiram, sairam_critico, desceram, novos = [], [], [], 0
    for l in conexao.execute(sqlp.MUDANCAS_DE_NIVEL, filtros).mappings():
        if l["nivel_antes"] is None:
            novos += 1
            continue
        item = {"matricula": l["id_aluno"], "nome": l["nome"], "nivel_antes": l["nivel_antes"],
                "nivel_agora": l["nivel_agora"], "score_antes": l["score_antes"], "score_agora": l["score_agora"]}
        if ORDEM_NIVEL.get(l["nivel_agora"], 0) > ORDEM_NIVEL.get(l["nivel_antes"], 0):
            subiram.append(item)
        elif l["nivel_antes"] == "CRITICO":
            sairam_critico.append(item)
        else:
            desceram.append(item)
    vencidos = [{k: valor_json(v) for k, v in l.items()}
                for l in conexao.execute(sqlp.ALERTAS_VENCIDOS_DESDE, filtros).mappings()]
    movimento = conexao.execute(sqlp.ALERTAS_MOVIMENTO_DESDE, filtros).mappings().first()
    auditoria.registrar(request, "LER_MUDANCAS", "PERMITIDO", usuario=usuario)
    return {"desde": desde.isoformat(), "ate": momento.isoformat(), "subiram": subiram,
            "sairam_do_critico": sairam_critico, "desceram": desceram, "primeiro_calculo": novos,
            "alertas_vencidos": vencidos, "alertas_novos": int(movimento["novos"] or 0),
            "alertas_encerrados": int(movimento["encerrados"] or 0)}


@router_ficha.get("/alunos/{matricula}/ficha.pdf", tags=["alunos"])
def ficha_em_pdf(matricula: Matricula, request: Request,
                 usuario: Usuario = Depends(exigir_perfis(DOCENTE, COORDENACAO, NUCLEO_APOIO, FINANCEIRO)),
                 conexao: Connection = Depends(obter_conexao)):
    from app.api.ficha_pdf import gerar_ficha
    from app.api.rotas import historico_do_aluno, perfil_do_aluno, score_do_aluno
    from app.api.rotas_aluno import acompanhamento_do_aluno

    perfil = perfil_do_aluno(matricula, request, usuario, conexao)
    score = score_do_aluno(matricula, request, usuario, conexao)
    historico = None if usuario.perfil == FINANCEIRO else historico_do_aluno(matricula, request, usuario, conexao)
    acompanhamento = acompanhamento_do_aluno(matricula, request, usuario, conexao)
    conteudo = gerar_ficha(perfil, score, historico, acompanhamento, usuario.nome or usuario.login,
                           usuario.perfil, agora())
    auditoria.registrar(request, "EXPORTAR_FICHA_PDF", "PERMITIDO", usuario=usuario, id_aluno_alvo=matricula)
    return Response(conteudo, media_type="application/pdf", headers={
        "Content-Disposition": f'attachment; filename="ficha_{matricula}.pdf"', "Cache-Control": "no-store"})
