from enum import Enum

from fastapi import APIRouter, Depends, Request
from pydantic import Field, model_validator
from sqlalchemy.engine import Connection

from app import relogio, simulacao
from app.api import auditoria
from app.api.auth import Usuario, exigir_perfis
from app.api.banco import obter_conexao
from app.api.erros import erro_http
from app.api.esquemas import Fechado
from app.api.permissoes import ADMIN, COORDENACAO, DIRECAO
from app.api.util import valor_json

router_simulacao = APIRouter(prefix="/api/v1/simulacao", tags=["simulacao"])

VEEM = (ADMIN, COORDENACAO, DIRECAO)
MSG_INATIVA = ("A simulação não está ligada nesta instalação. Use INICIAR_SIMULACAO.bat (ou "
               "python -m scripts.simulador) para rodar um semestre acelerado em banco separado.")


class Acao(str, Enum):
    pausar = "pausar"
    retomar = "retomar"
    velocidade = "velocidade"


class PedidoRelogio(Fechado):
    acao: Acao
    velocidade: float | None = Field(default=None, ge=60, le=100000,
                                     description="Segundos simulados por segundo real (1440 = 1 dia por minuto)")

    @model_validator(mode="after")
    def _velocidade(self):
        if self.acao == Acao.velocidade and self.velocidade is None:
            raise ValueError("informe a velocidade")
        return self


def _exigir_simulacao(conexao: Connection) -> None:
    if not relogio.simulacao_ativa() or not simulacao.disponivel(conexao):
        raise erro_http(404, MSG_INATIVA)


def _json(valor):
    if isinstance(valor, dict):
        return {k: _json(v) for k, v in valor.items()}
    if isinstance(valor, list):
        return [_json(v) for v in valor]
    return valor_json(valor)


@router_simulacao.get("")
def estado(request: Request, usuario: Usuario = Depends(exigir_perfis(*VEEM)),
           conexao: Connection = Depends(obter_conexao)):
    """Relógio, situação, métricas diárias e eventos da simulação (dados fictícios, banco separado)."""
    if not relogio.simulacao_ativa() or not simulacao.disponivel(conexao):
        return {"ativa": False, "mensagem": MSG_INATIVA}
    dados = simulacao.panorama(conexao)
    auditoria.registrar(request, "VER_SIMULACAO", "PERMITIDO", usuario=usuario)
    return {"ativa": True, "pode_controlar": usuario.perfil == ADMIN, **_json(dados)}


@router_simulacao.post("/relogio")
def controlar_relogio(pedido: PedidoRelogio, request: Request, usuario: Usuario = Depends(exigir_perfis(ADMIN)),
                      conexao: Connection = Depends(obter_conexao)):
    """Pausa, retoma ou muda a velocidade do relógio simulado (só administração)."""
    _exigir_simulacao(conexao)
    if pedido.acao == Acao.pausar:
        simulacao.pausar(conexao)
    elif pedido.acao == Acao.retomar:
        simulacao.retomar(conexao)
    else:
        simulacao.mudar_velocidade(conexao, pedido.velocidade)
    conexao.commit()
    auditoria.registrar(request, f"SIMULACAO_{pedido.acao.value.upper()}", "PERMITIDO", usuario=usuario)
    return _json(simulacao.relogio_atual(conexao))


@router_simulacao.get("/relatorio")
def relatorio(request: Request, usuario: Usuario = Depends(exigir_perfis(*VEEM)),
              conexao: Connection = Depends(obter_conexao)):
    """Relatório da simulação em markdown, parcial enquanto o semestre não termina."""
    _exigir_simulacao(conexao)
    auditoria.registrar(request, "RELATORIO_SIMULACAO", "PERMITIDO", usuario=usuario)
    return {"markdown": simulacao.relatorio(conexao)}
