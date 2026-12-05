import json

from fastapi import APIRouter, Depends, Request
from pydantic import Field
from sqlalchemy.engine import Connection

from app import relogio
from app.api import auditoria
from app.api.auth import Usuario, exigir_perfis
from app.api.banco import obter_conexao
from app.api.erros import MSG_ACESSO_NEGADO, erro_http
from app.api.esquemas import Fechado
from app.api.parametros_db import parametros_vigentes
from app.api.permissoes import ALUNO, COORDENACAO, DIRECAO, DOCENTE
from app.jornada import regras, servico, turmas

router_jornada = APIRouter(prefix="/api/v1/aluno/jornada", tags=["jornada"])
router_jornada_equipe = APIRouter(prefix="/api/v1/jornada", tags=["jornada"])

ID_ITEM = Field(default=None, min_length=1, max_length=30, pattern=r"^[a-z_]+$")


class PedidoVisual(Fechado):
    juba: str | None = ID_ITEM
    acessorio: str | None = ID_ITEM
    moldura: str | None = ID_ITEM
    fundo: str | None = ID_ITEM
    titulo: str | None = ID_ITEM


class PedidoPreferencias(Fechado):
    oculta: bool


class PedidoRanking(Fechado):
    participar: bool
    apelido: str | None = Field(default=None, max_length=20)


class PedidoVisto(Fechado):
    nivel: int = Field(ge=1, le=5)


def _aluno(usuario: Usuario) -> str:
    if not usuario.id_aluno:
        raise erro_http(403, MSG_ACESSO_NEGADO)
    return usuario.id_aluno


def _ativo(conexao: Connection, id_aluno: str) -> None:
    if not servico.ativo(conexao, id_aluno):
        raise erro_http(409, "A Jornada fica disponível enquanto o vínculo com o curso estiver ativo.")


def _minima(conexao: Connection) -> float:
    return float(parametros_vigentes(conexao)["FREQUENCIA_MINIMA"])


def _minimo(conexao: Connection) -> int:
    return int(parametros_vigentes(conexao)["MINIMO_GRUPO"])


@router_jornada.get("")
def minha_jornada(request: Request, usuario: Usuario = Depends(exigir_perfis(ALUNO)),
                  conexao: Connection = Depends(obter_conexao)):
    id_aluno = _aluno(usuario)
    _ativo(conexao, id_aluno)
    hoje = relogio.hoje()
    sinc = servico.sincronizar(conexao, id_aluno, hoje, _minima(conexao), _minimo(conexao))
    resposta = servico.montar_resposta(conexao, id_aluno, sinc, hoje)
    conexao.commit()
    auditoria.registrar(request, "LER_PROPRIA_JORNADA", "PERMITIDO", usuario=usuario, id_aluno_alvo=id_aluno)
    return resposta


@router_jornada.post("/visto")
def marcar_visto(pedido: PedidoVisto, usuario: Usuario = Depends(exigir_perfis(ALUNO)),
                 conexao: Connection = Depends(obter_conexao)):
    servico.marcar_visto(conexao, _aluno(usuario), pedido.nivel)
    conexao.commit()
    return {"ok": True}


@router_jornada.post("/semana")
def abrir_semana(usuario: Usuario = Depends(exigir_perfis(ALUNO)), conexao: Connection = Depends(obter_conexao)):
    id_aluno = _aluno(usuario)
    _ativo(conexao, id_aluno)
    hoje = relogio.hoje()
    ganhou = servico.registrar_semana_aberta(conexao, id_aluno, hoje)
    sinc = servico.sincronizar(conexao, id_aluno, hoje, _minima(conexao), _minimo(conexao))
    conexao.commit()
    return {"ganhou_xp": ganhou, **servico.minha_semana(sinc["dados"]["atividades"], hoje)}


@router_jornada.put("/visual")
def trocar_visual(pedido: PedidoVisual, usuario: Usuario = Depends(exigir_perfis(ALUNO)),
                  conexao: Connection = Depends(obter_conexao)):
    id_aluno = _aluno(usuario)
    _ativo(conexao, id_aluno)
    escolhas = {k: v for k, v in pedido.model_dump().items() if v is not None}
    if not escolhas:
        raise erro_http(422, "Escolha ao menos um item do visual.")
    resultado = servico.salvar_visual(conexao, id_aluno, escolhas, relogio.hoje(), _minima(conexao), _minimo(conexao))
    if "recusados" in resultado:
        raise erro_http(422, "Este item ainda está bloqueado. Veja o que falta para liberar.")
    conexao.commit()
    return resultado


@router_jornada.put("/preferencias")
def preferencias(pedido: PedidoPreferencias, usuario: Usuario = Depends(exigir_perfis(ALUNO)),
                 conexao: Connection = Depends(obter_conexao)):
    servico.salvar_oculta(conexao, _aluno(usuario), pedido.oculta)
    conexao.commit()
    return {"oculta": pedido.oculta}



@router_jornada.get("/turmas")
def turmas_do_aluno(usuario: Usuario = Depends(exigir_perfis(ALUNO)), conexao: Connection = Depends(obter_conexao)):
    id_aluno = _aluno(usuario)
    _ativo(conexao, id_aluno)
    return turmas.ranking_turmas(conexao, id_aluno, relogio.hoje(), _minimo(conexao))


@router_jornada.get("/ranking")
def ranking(usuario: Usuario = Depends(exigir_perfis(ALUNO)), conexao: Connection = Depends(obter_conexao)):
    id_aluno = _aluno(usuario)
    _ativo(conexao, id_aluno)
    hoje = relogio.hoje()
    menor = turmas.menor(conexao, id_aluno)
    estado = conexao.execute(servico.ESTADO, {"id_aluno": id_aluno}).mappings().first()
    resultado = turmas.ranking_individual(conexao, id_aluno, hoje, regras.temporada(hoje), _minimo(conexao))
    return {**resultado, "pode_participar": not menor, "menor": menor,
            "participa": bool(estado and estado["no_ranking"]) and not menor,
            "apelido": estado["apelido"] if estado else None, "temporada": regras.temporada(hoje)[0]}


@router_jornada.put("/ranking")
def entrar_no_ranking(pedido: PedidoRanking, usuario: Usuario = Depends(exigir_perfis(ALUNO)),
                      conexao: Connection = Depends(obter_conexao)):
    id_aluno = _aluno(usuario)
    _ativo(conexao, id_aluno)
    if pedido.participar and turmas.menor(conexao, id_aluno):
        raise erro_http(403, "O ranking individual é só para maiores de 18 anos. Sua turma ainda participa do "
                             "ranking de turmas.")
    apelido = (pedido.apelido or "").strip() or None
    if pedido.participar:
        if apelido is None:
            raise erro_http(422, "Escolha um apelido para aparecer no ranking.")
        problema = turmas.apelido_invalido(conexao, id_aluno, apelido)
        if problema:
            raise erro_http(422, problema)
    conexao.execute(servico.CRIAR_ESTADO, {"id_aluno": id_aluno, "visual": json.dumps(regras.VISUAL_PADRAO)})
    conexao.execute(turmas.SALVAR_RANKING, {"id_aluno": id_aluno, "participar": pedido.participar,
                                            "apelido": apelido if pedido.participar else None})
    conexao.commit()
    return {"participa": pedido.participar, "apelido": apelido if pedido.participar else None}


@router_jornada_equipe.get("/turmas")
def jornada_das_turmas(usuario: Usuario = Depends(exigir_perfis(DOCENTE, COORDENACAO, DIRECAO)),
                       conexao: Connection = Depends(obter_conexao)):
    hoje = relogio.hoje()
    if usuario.perfil == DOCENTE:
        if not usuario.id_professor:
            raise erro_http(403, MSG_ACESSO_NEGADO)
        return turmas.visao_da_equipe(conexao, hoje, _minimo(conexao), professor=usuario.id_professor)
    if usuario.perfil == COORDENACAO:
        if not usuario.id_curso:
            raise erro_http(403, MSG_ACESSO_NEGADO)
        return turmas.visao_da_equipe(conexao, hoje, _minimo(conexao), curso=usuario.id_curso)
    return turmas.visao_da_equipe(conexao, hoje, _minimo(conexao))
