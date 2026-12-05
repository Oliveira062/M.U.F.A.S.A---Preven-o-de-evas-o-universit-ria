import os
from pathlib import Path

CHAVES = ("DATABASE_URL", "CHAT_DATABASE_URL", "CALCULO_DATABASE_URL", "DATABASE_URL_ADMIN")


def _ler_env(arquivo: Path) -> None:
    if not arquivo.exists():
        return
    for linha in arquivo.read_text(encoding="utf-8").splitlines():
        linha = linha.strip()
        if not linha or linha.startswith("#") or "=" not in linha:
            continue
        nome, valor = linha.split("=", 1)
        nome, valor = nome.strip(), valor.strip()
        if len(valor) >= 2 and valor[0] == valor[-1] and valor[0] in "'\"":
            valor = valor[1:-1]
        if nome in CHAVES:
            os.environ.setdefault(nome, valor)


def aplicar() -> None:
    banco = os.environ.get("MUFASA_BANCO", "").strip()
    if not banco:
        return
    _ler_env(Path(__file__).resolve().parents[1] / ".env")
    from sqlalchemy.engine import make_url
    for chave in CHAVES:
        url = os.environ.get(chave)
        if url:
            os.environ[chave] = make_url(url).set(database=banco).render_as_string(hide_password=False)
