import os
import threading
import time
from datetime import date, datetime, timedelta, timezone

from sqlalchemy import text

FUSO = timezone(timedelta(hours=-3))
RECARGA_S = 5.0

_LER = text("SELECT inicio_real, inicio_simulado, velocidade, pausado_em FROM simulacao_relogio WHERE id = 1")

_trava = threading.Lock()
_fonte = None
_estado = {"lido_em": 0.0, "linha": None}


def simulacao_ativa() -> bool:
    return os.environ.get("MUFASA_SIMULACAO", "").strip().lower() in ("1", "true", "sim")


def registrar_fonte(engine) -> None:
    global _fonte
    _fonte = engine


def _linha():
    if not simulacao_ativa() or _fonte is None:
        return None
    agora_mono = time.monotonic()
    with _trava:
        if agora_mono - _estado["lido_em"] < RECARGA_S:
            return _estado["linha"]
        _estado["lido_em"] = agora_mono
    try:
        engine = _fonte() if callable(_fonte) and not hasattr(_fonte, "connect") else _fonte
        with engine.connect() as c:
            linha = c.execute(_LER).mappings().first()
    except Exception:
        linha = _estado["linha"]
    with _trava:
        _estado["linha"] = dict(linha) if linha else None
    return _estado["linha"]


def converter(real: datetime, linha: dict | None) -> datetime:
    if not linha:
        return real
    referencia = linha["pausado_em"] or real
    decorrido = (min(referencia, real) - linha["inicio_real"]).total_seconds()
    return linha["inicio_simulado"] + timedelta(seconds=max(0.0, decorrido) * float(linha["velocidade"]))


def agora() -> datetime:
    return converter(datetime.now(timezone.utc), _linha())


def hoje() -> date:
    return agora().astimezone(FUSO).date()


def esquecer() -> None:
    with _trava:
        _estado["lido_em"] = 0.0
        _estado["linha"] = None
