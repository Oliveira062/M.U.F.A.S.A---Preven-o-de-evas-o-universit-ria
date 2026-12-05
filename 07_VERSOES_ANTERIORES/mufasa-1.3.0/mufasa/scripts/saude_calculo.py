import os
import sys
from datetime import datetime, timezone

from sqlalchemy import create_engine, text

from scripts._ambiente import carregar_env

LIMITE_SEGUNDOS = 90


def main() -> int:
    carregar_env()
    url = os.environ.get("CALCULO_DATABASE_URL")
    if not url:
        print("CALCULO_DATABASE_URL ausente", file=sys.stderr)
        return 2
    engine = create_engine(url, connect_args={"connect_timeout": 3}, hide_parameters=True)
    try:
        with engine.connect() as c:
            ultimo = c.execute(text("SELECT ultimo_sinal FROM servicos_status WHERE servico = 'calculo'")).scalar()
    except Exception as exc:
        print(f"banco inacessivel: {type(exc).__name__}", file=sys.stderr)
        return 1
    finally:
        engine.dispose()
    if ultimo is None:
        print("sem sinal de vida", file=sys.stderr)
        return 1
    atraso = (datetime.now(timezone.utc) - ultimo).total_seconds()
    if atraso > LIMITE_SEGUNDOS:
        print(f"ultimo sinal ha {atraso:.0f} s", file=sys.stderr)
        return 1
    print(f"ok: ultimo sinal ha {atraso:.0f} s")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
