import json
import time

import streamlit as st
import streamlit.components.v1 as componentes

COOKIE_SESSAO = "mufasa_sessao"
COOKIE_TEMA = "mufasa_tema"
UM_ANO = 365 * 24 * 3600


def ler_cookie(nome: str) -> str | None:
    try:
        return st.context.cookies.get(nome)
    except Exception:
        return None


def gravar_cookie(nome: str, valor: str, segundos: int) -> None:
    pendentes = st.session_state.setdefault("_cookies_pendentes", {})
    pendentes[nome] = (valor, max(0, int(segundos)))


def apagar_cookie(nome: str) -> None:
    gravar_cookie(nome, "", 0)


def aplicar_scripts(extras: list[str] | None = None) -> None:
    pendentes = st.session_state.pop("_cookies_pendentes", None) or {}
    itens = json.dumps([[n, v, s] for n, (v, s) in pendentes.items()])
    escuro = "true" if st.session_state.get("tema_escuro") else "false"
    componentes.html(
        "<script>(function(){var w=window.parent,d=w.document;var seguro=w.location.protocol==='https:';"
        "JSON.parse(" + json.dumps(itens) + ").forEach(function(c){d.cookie=c[0]+'='+encodeURIComponent(c[1])+"
        "'; Max-Age='+c[2]+'; Path=/; SameSite=Strict'+(seguro?'; Secure':'');});"
        "d.documentElement.classList.toggle('mf-tema-escuro'," + escuro + ");})();"
        + "".join(extras or []) + "</script>", height=0)


def lembrar_sessao(token: str, expira_em_segundos: int) -> None:
    gravar_cookie(COOKIE_SESSAO, token, expira_em_segundos)


def esquecer_sessao() -> None:
    st.session_state["_sem_restaurar"] = True
    apagar_cookie(COOKIE_SESSAO)


def restaurar_sessao() -> bool:
    if "token" in st.session_state or st.session_state.get("_sem_restaurar"):
        return False
    token = ler_cookie(COOKIE_SESSAO)
    st.session_state["_sem_restaurar"] = True
    if not token or len(token) > 4096:
        return False
    st.session_state["token"] = token
    st.session_state["token_expira"] = time.time() + 30
    return True


def avisar(mensagem: str, icone: str = ":material/check_circle:") -> None:
    st.session_state.setdefault("_avisos", []).append((mensagem, icone))


def mostrar_avisos() -> None:
    for mensagem, icone in st.session_state.pop("_avisos", []):
        st.toast(mensagem, icon=icone)


def tema_escuro() -> bool:
    if "tema_escuro" not in st.session_state:
        st.session_state["tema_escuro"] = ler_cookie(COOKIE_TEMA) == "escuro"
    return bool(st.session_state["tema_escuro"])


def alternar_tema() -> None:
    escuro = not tema_escuro()
    st.session_state["tema_escuro"] = escuro
    gravar_cookie(COOKIE_TEMA, "escuro" if escuro else "claro", UM_ANO)
