import hashlib
import hmac
import os
from pathlib import Path

from sqlalchemy import event
from sqlalchemy.engine import Engine

_ENV = Path(__file__).resolve().parents[1] / ".env"
_CONTEXTO = b"mufasa-socioeconomico"


def _apoio_chave() -> str | None:
    valor = os.environ.get("APOIO_CHAVE", "").strip()
    if valor:
        return valor
    if not _ENV.exists():
        return None
    for linha in _ENV.read_text(encoding="utf-8").splitlines():
        nome, _, resto = linha.strip().partition("=")
        if nome.strip() == "APOIO_CHAVE":
            resto = resto.strip()
            if len(resto) >= 2 and resto[0] == resto[-1] and resto[0] in "'\"":
                resto = resto[1:-1]
            return resto or None
    return None


def chave_socioeconomico() -> str | None:
    base = _apoio_chave()
    if not base:
        return None
    return hmac.new(base.encode("utf-8"), _CONTEXTO, hashlib.sha256).hexdigest()


@event.listens_for(Engine, "connect")
def _definir_chave(conexao_dbapi, _registro) -> None:
    if not type(conexao_dbapi).__module__.startswith("psycopg"):
        return
    chave = chave_socioeconomico()
    if not chave:
        return
    cursor = conexao_dbapi.cursor()
    try:
        cursor.execute("SELECT set_config('mufasa.chave_socio', %s, false)", (chave,))
    finally:
        cursor.close()
    conexao_dbapi.commit()
