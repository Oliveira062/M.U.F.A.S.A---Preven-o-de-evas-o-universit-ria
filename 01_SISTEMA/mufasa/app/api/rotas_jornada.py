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
from app.api.permissoes import ALUNO
from app.jornada import servico

router_jornada = APIRouter(prefix="/api/v1/aluno/jornada", tags=["jornada"])

ID_ITEM = Field(default=None, min_length=1, max_length=30, pattern=r"^[a-z_]+$")


class PedidoVisual(Fechado):
    juba: str | None = ID_ITEM
    acessorio: str | None = ID_ITEM
    moldura: str | None = ID_ITEM
    fundo: str | None = ID_ITEM
    titulo: str | None = ID_ITEM


class PedidoPreferencias(Fechado):
    oculta: bool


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


@router_jornada.get("")
def minha_jornada(request: Request, usuario: Usuario = Depends(exigir_perfis(ALUNO)),
                  conexao: Connection = Depends(obter_conexao)):
    id_aluno = _aluno(usuario)
    _ativo(conexao, id_aluno)
    hoje = relogio.hoje()
    sinc = servico.sincronizar(conexao, id_aluno, hoje, _minima(conexao))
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
    sinc = servico.sincronizar(conexao, id_aluno, hoje, _minima(conexao))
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
    resultado = servico.salvar_visual(conexao, id_aluno, escolhas, relogio.hoje(), _minima(conexao))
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

