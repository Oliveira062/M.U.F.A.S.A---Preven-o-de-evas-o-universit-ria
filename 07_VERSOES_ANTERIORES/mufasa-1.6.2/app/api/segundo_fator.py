import base64
import hashlib
import hmac
import io
import secrets
import struct
from urllib.parse import quote

PASSO_SEGUNDOS = 30
DIGITOS = 6
JANELA = 1
QUANTIDADE_RECUPERACAO = 8
_ALFABETO_RECUPERACAO = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"


def novo_segredo() -> str:
    return base64.b32encode(secrets.token_bytes(20)).decode("ascii").rstrip("=")


def _chave(segredo: str) -> bytes:
    return base64.b32decode(segredo + "=" * (-len(segredo) % 8))


def codigo_do_passo(segredo: str, passo: int) -> str:
    resumo = hmac.new(_chave(segredo), struct.pack(">Q", passo), hashlib.sha1).digest()
    deslocamento = resumo[-1] & 0x0F
    numero = (struct.unpack(">I", resumo[deslocamento:deslocamento + 4])[0] & 0x7FFFFFFF) % 10 ** DIGITOS
    return f"{numero:0{DIGITOS}d}"


def passo_atual(momento_unix: float) -> int:
    return int(momento_unix // PASSO_SEGUNDOS)


def conferir_codigo(segredo: str, codigo: str, momento_unix: float, ultimo_passo: int | None) -> int | None:
    if not codigo or not codigo.isdigit() or len(codigo) != DIGITOS:
        return None
    atual = passo_atual(momento_unix)
    for passo in range(atual - JANELA, atual + JANELA + 1):
        if ultimo_passo is not None and passo <= ultimo_passo:
            continue
        if hmac.compare_digest(codigo_do_passo(segredo, passo), codigo):
            return passo
    return None


def uri_autenticador(segredo: str, conta: str) -> str:
    return (f"otpauth://totp/MUFASA:{quote(conta)}?secret={segredo}&issuer=MUFASA"
            f"&algorithm=SHA1&digits={DIGITOS}&period={PASSO_SEGUNDOS}")


def qr_svg(conteudo: str) -> str | None:
    try:
        import segno
    except ImportError:
        return None
    saida = io.BytesIO()
    segno.make(conteudo, error="m").save(saida, kind="svg", scale=5, border=2, xmldecl=False, svgns=True,
                                          title="QR code para o aplicativo autenticador")
    return saida.getvalue().decode("utf-8")


def normalizar_recuperacao(codigo: str) -> str:
    return codigo.upper().replace("-", "").replace(" ", "")


def hash_recuperacao(codigo: str) -> str:
    return hashlib.sha256(normalizar_recuperacao(codigo).encode("ascii")).hexdigest()


def novos_codigos_recuperacao() -> list[str]:
    codigos = []
    for _ in range(QUANTIDADE_RECUPERACAO):
        bruto = "".join(secrets.choice(_ALFABETO_RECUPERACAO) for _ in range(8))
        codigos.append(f"{bruto[:4]}-{bruto[4:]}")
    return codigos


def usar_recuperacao(codigo: str, hashes: list[str] | None) -> list[str] | None:
    if not hashes or not codigo or len(normalizar_recuperacao(codigo)) != 8:
        return None
    alvo = hash_recuperacao(codigo)
    for h in hashes:
        if hmac.compare_digest(h, alvo):
            return [x for x in hashes if x != h]
    return None
