import html
import re
from datetime import date
from pathlib import Path

import streamlit as st

import ui

RAIZ = Path(__file__).resolve().parents[1]
DOCS = RAIZ / "docs"

DOCUMENTOS = {
    "privacidade": ("Política de Privacidade", "POLITICA_DE_PRIVACIDADE.md"),
    "termos": ("Termos de Uso", "TERMOS_DE_USO.md"),
    "cookies": ("Cookies e consentimento", "POLITICA_DE_COOKIES.md"),
    "seguranca": ("Segurança", "SEGURANCA.md"),
    "saude": ("Dados de saúde", "CONSENTIMENTO_DADOS_SAUDE.md"),
    "acessibilidade": ("Acessibilidade", "AUDITORIA_ACESSIBILIDADE.md"),
    "equipe": ("Equipe", "EQUIPE.md"),
}

INTEGRANTES = (
    ("João Victor Lúcio Luna de Oliveira", "Scrum Master · API, segurança, LGPD e integração"),
    ("Susyanne Sanne Souza Inácio", "Product Owner · cálculo e score de risco"),
    ("Samuel Sampaio Oliveira Lima", "Banco de dados"),
    ("Eduardo Borges Sousa Rodovalho", "Assistente Mufa (chatbot)"),
    ("Davi dos Santos Xavier Gomes", "Painel e protótipo no Figma"),
    ("Gabriel Farinha de Bastos", "Banco de dados e modelagem"),
    ("Derick Sousa Silva", "API e back-end"),
)


@st.cache_data(show_spinner=False)
def versao() -> str:
    try:
        texto = (RAIZ / "app" / "__init__.py").read_text(encoding="utf-8")
    except OSError:
        return "—"
    achado = re.search(r'__version__\s*=\s*"([^"]+)"', texto)
    return achado.group(1) if achado else "—"


def _links() -> str:
    return "".join(f'<a href="?doc={chave}" target="_blank" rel="noopener">{html.escape(titulo)}</a>'
                   for chave, (titulo, _) in DOCUMENTOS.items() if chave != "equipe")


def _css():
    c = ui.COR
    ui.css(f"""
  .mf-site-rodape {{ margin-top:24px; border-top:1px solid {c['lineSoft']}; padding:8px 72px 4px 0; font-size:11px;
      color:{c['text3']}; line-height:16px; display:flex; flex-wrap:wrap; gap:2px 14px; align-items:center; }}
  .mf-site-rodape a {{ color:{c['text2']}; text-decoration:none; }}
  .mf-site-rodape a:hover, .mf-site-rodape a:focus-visible {{ text-decoration:underline; color:{c['deep']}; }}
  .mf-site-rodape nav {{ display:flex; flex-wrap:wrap; gap:2px 12px; }}
  .mf-equipe {{ flex-basis:100%; margin:0; font-size:10.5px; line-height:15px; color:{c['text3']}; }}
""")


def equipe_html() -> str:
    nomes = " · ".join(f"{html.escape(n)} ({html.escape(p)})" for n, p in INTEGRANTES)
    return f'<p class="mf-equipe">Equipe MUFASA: {nomes}.</p>'


def mostrar(com_equipe: bool = False, extra: str = ""):
    _css()
    equipe = equipe_html() if com_equipe else ""
    complemento = f" · {html.escape(extra)}" if extra else ""
    st.markdown(
        f'<footer class="mf-site-rodape" aria-label="Rodapé"><span>MUFASA {html.escape(versao())} · Dados tratados '
        f'conforme a LGPD · © {date.today().year} Equipe MUFASA{complemento}</span>'
        f'<nav aria-label="Documentos e políticas">{_links()}'
        f'<a href="?doc=equipe" target="_blank" rel="noopener">Equipe</a></nav>{equipe}</footer>',
        unsafe_allow_html=True)


def documento_pedido() -> str | None:
    chave = st.query_params.get("doc")
    return chave if chave in DOCUMENTOS else None


def mostrar_documento(chave: str):
    titulo, arquivo = DOCUMENTOS[chave]
    st.markdown(f'<div style="display:flex;gap:12px;align-items:center;margin:28px 0 8px 0">'
                f'<img src="app/static/logo.png" alt="Logo do MUFASA" style="width:40px;height:40px;border-radius:9px">'
                f'<div><b style="display:block">MUFASA</b><span style="font-size:13px;color:{ui.COR["text2"]}">'
                f'{html.escape(titulo)}</span></div></div>', unsafe_allow_html=True)
    try:
        texto = (DOCS / arquivo).read_text(encoding="utf-8")
    except OSError:
        texto = "Documento indisponível nesta instalação. Peça o texto ao encarregado de dados."
    with st.container(border=True):
        st.markdown(texto)
    mostrar()
