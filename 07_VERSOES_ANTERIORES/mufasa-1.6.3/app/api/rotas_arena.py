from fastapi import APIRouter, Depends, Request
from pydantic import Field
from sqlalchemy.engine import Connection

from app import relogio
from app.api import auditoria
from app.api.auth import Usuario, exigir_perfis
from app.api.banco import obter_conexao
from app.api.erros import MSG_ACESSO_NEGADO, erro_http
from app.api.esquemas import Fechado
from app.api.permissoes import ADMIN, ALUNO
from app.arena import servico
from app.config import obter_configuracao
from app.jornada import servico as jornada

router_arena = APIRouter(prefix="/api/v1/aluno/arena", tags=["arena"])
router_arena_demo = APIRouter(prefix="/api/v1/arena/demonstracao", tags=["arena"])

ID = Field(min_length=1, max_length=30, pattern=r"^[a-z_]+$")
TEMPO = Field(default="bom", pattern=r"^(perfeito|bom|falhou|auto)$")


class Atributos(Fechado):
    vida: int = Field(default=0, ge=0, le=500)
    mana: int = Field(default=0, ge=0, le=500)
    ataque: int = Field(default=0, ge=0, le=500)
    defesa: int = Field(default=0, ge=0, le=500)
    agilidade: int = Field(default=0, ge=0, le=500)
    foco: int = Field(default=0, ge=0, le=500)


class Equipamento(Fechado):
    arma: str = ID
    armadura: str = ID
    colar: str = ID
    brincos: str = ID
    anel: str = ID


class PedidoMontagem(Fechado):
    classe: str = ID
    atributos: Atributos
    equipamento: Equipamento
    habilidades: list[str] = Field(min_length=3, max_length=3)


class PedidoLuta(Fechado):
    tipo: str = Field(pattern=r"^(campanha|duelo)$")
    regiao: int | None = Field(default=None, ge=1, le=5)
    etapa: int | None = Field(default=None, ge=1, le=5)
    eco: str | None = Field(default=None, max_length=60)


class PedidoAcao(Fechado):
    acao: str = ID
    tempo_ataque: str = TEMPO
    tempo_defesa: str = TEMPO


class PedidoPreferencias(Fechado):
    eco_publico: bool
    tempo_automatico: bool


class PedidoHistoria(Fechado):
    chave: str = Field(min_length=1, max_length=40, pattern=r"^[a-z0-9_]+$")


class PedidoDemo(Fechado):
    regiao: int = Field(ge=1, le=5)
    etapa: int = Field(ge=1, le=5)
    ciclo: int = Field(default=1, ge=1, le=5)
    montagem: PedidoMontagem | None = None


def _aluno(usuario: Usuario) -> str:
    if not usuario.id_aluno:
        raise erro_http(403, MSG_ACESSO_NEGADO)
    return usuario.id_aluno


def _ativo(conexao: Connection, id_aluno: str) -> None:
    if not jornada.ativo(conexao, id_aluno):
        raise erro_http(409, "A Arena fica disponível enquanto o vínculo com o curso estiver ativo.")


def _tratar(funcao):
    try:
        return funcao()
    except servico.ErroArena as erro:
        raise erro_http(erro.status, erro.mensagem)


def _tempo(t: str) -> str:
    return "bom" if t == "auto" else t


@router_arena.get("")
def minha_arena(request: Request, usuario: Usuario = Depends(exigir_perfis(ALUNO)),
                conexao: Connection = Depends(obter_conexao)):
    id_aluno = _aluno(usuario)
    _ativo(conexao, id_aluno)
    resposta = servico.estado(conexao, id_aluno, usuario.id_usuario, relogio.hoje())
    conexao.commit()
    auditoria.registrar(request, "LER_PROPRIA_ARENA", "PERMITIDO", usuario=usuario, id_aluno_alvo=id_aluno)
    return resposta


@router_arena.put("/montagem")
def salvar_montagem(pedido: PedidoMontagem, usuario: Usuario = Depends(exigir_perfis(ALUNO)),
                    conexao: Connection = Depends(obter_conexao)):
    id_aluno = _aluno(usuario)
    _ativo(conexao, id_aluno)
    montagem = _tratar(lambda: servico.salvar_montagem(conexao, id_aluno, pedido.model_dump(), relogio.hoje()))
    conexao.commit()
    return {"montagem": montagem}


@router_arena.put("/preferencias")
def preferencias(pedido: PedidoPreferencias, usuario: Usuario = Depends(exigir_perfis(ALUNO)),
                 conexao: Connection = Depends(obter_conexao)):
    id_aluno = _aluno(usuario)
    _tratar(lambda: servico.salvar_preferencias(conexao, id_aluno, pedido.eco_publico, pedido.tempo_automatico,
                                                relogio.hoje()))
    conexao.commit()
    return pedido.model_dump()


@router_arena.post("/historias")
def historia_vista(pedido: PedidoHistoria, usuario: Usuario = Depends(exigir_perfis(ALUNO)),
                   conexao: Connection = Depends(obter_conexao)):
    servico.marcar_historia(conexao, _aluno(usuario), pedido.chave, relogio.hoje())
    conexao.commit()
    return {"ok": True}


@router_arena.get("/ecos")
def listar_ecos(usuario: Usuario = Depends(exigir_perfis(ALUNO)), conexao: Connection = Depends(obter_conexao)):
    id_aluno = _aluno(usuario)
    _ativo(conexao, id_aluno)
    return {"ecos": servico.ecos(conexao, id_aluno, relogio.hoje())}


@router_arena.post("/lutas")
def comecar_luta(pedido: PedidoLuta, usuario: Usuario = Depends(exigir_perfis(ALUNO)),
                 conexao: Connection = Depends(obter_conexao)):
    id_aluno = _aluno(usuario)
    _ativo(conexao, id_aluno)
    tipo = "duelo" if pedido.tipo == "duelo" else "campanha"
    resposta = _tratar(lambda: servico.iniciar_luta(conexao, id_aluno, usuario.id_usuario, tipo, relogio.hoje(),
                                                    pedido.regiao, pedido.etapa, pedido.eco))
    conexao.commit()
    return resposta


@router_arena.get("/lutas/atual")
def luta_atual(usuario: Usuario = Depends(exigir_perfis(ALUNO)), conexao: Connection = Depends(obter_conexao)):
    _aluno(usuario)
    return {"luta": servico.luta_ativa(conexao, usuario.id_usuario)}


@router_arena.post("/lutas/acao")
def agir(pedido: PedidoAcao, usuario: Usuario = Depends(exigir_perfis(ALUNO)),
         conexao: Connection = Depends(obter_conexao)):
    id_aluno = _aluno(usuario)
    resposta = _tratar(lambda: servico.agir(conexao, usuario.id_usuario, pedido.acao, _tempo(pedido.tempo_ataque),
                                            _tempo(pedido.tempo_defesa), relogio.hoje(), id_aluno))
    conexao.commit()
    return resposta


@router_arena.post("/lutas/desistir")
def desistir(usuario: Usuario = Depends(exigir_perfis(ALUNO)), conexao: Connection = Depends(obter_conexao)):
    _aluno(usuario)
    _tratar(lambda: servico.desistir(conexao, usuario.id_usuario))
    conexao.commit()
    return {"ok": True}


@router_arena.post("/ciclo")
def novo_ciclo(usuario: Usuario = Depends(exigir_perfis(ALUNO)), conexao: Connection = Depends(obter_conexao)):
    id_aluno = _aluno(usuario)
    ciclo = _tratar(lambda: servico.novo_ciclo(conexao, id_aluno, relogio.hoje()))
    conexao.commit()
    return {"ciclo": ciclo}


def _demo_liberada() -> None:
    if obter_configuracao().em_producao:
        raise erro_http(403, "A demonstração da Arena fica desligada em produção.")


def _quem_demonstra(usuario: Usuario = Depends(exigir_perfis(ADMIN, ALUNO))) -> Usuario:
    if usuario.perfil == ALUNO and not usuario.mestre:
        raise erro_http(403, MSG_ACESSO_NEGADO)
    return usuario


@router_arena_demo.get("")
def demo_estado(ciclo: int = 1, kit: int = 1, usuario: Usuario = Depends(_quem_demonstra),
                conexao: Connection = Depends(obter_conexao)):
    _demo_liberada()
    return servico.estado_demo(conexao, usuario.id_usuario, max(1, min(5, ciclo)), max(1, min(5, kit)))


@router_arena_demo.post("/lutas")
def demo_luta(pedido: PedidoDemo, usuario: Usuario = Depends(_quem_demonstra),
              conexao: Connection = Depends(obter_conexao)):
    _demo_liberada()
    montagem = pedido.montagem.model_dump() if pedido.montagem else None
    resposta = _tratar(lambda: servico.iniciar_demo(conexao, usuario.id_usuario, pedido.regiao, pedido.etapa,
                                                    pedido.ciclo, montagem))
    conexao.commit()
    return resposta


@router_arena_demo.post("/lutas/acao")
def demo_agir(pedido: PedidoAcao, usuario: Usuario = Depends(_quem_demonstra),
              conexao: Connection = Depends(obter_conexao)):
    _demo_liberada()
    resposta = _tratar(lambda: servico.agir(conexao, usuario.id_usuario, pedido.acao, _tempo(pedido.tempo_ataque),
                                            _tempo(pedido.tempo_defesa), relogio.hoje()))
    conexao.commit()
    return resposta


@router_arena_demo.post("/lutas/desistir")
def demo_desistir(usuario: Usuario = Depends(_quem_demonstra), conexao: Connection = Depends(obter_conexao)):
    _demo_liberada()
    _tratar(lambda: servico.desistir(conexao, usuario.id_usuario))
    conexao.commit()
    return {"ok": True}
