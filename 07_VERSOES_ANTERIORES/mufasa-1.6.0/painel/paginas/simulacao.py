import html
from datetime import datetime, timedelta, timezone

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import cliente
import graficos
import ui

VELOCIDADES = {"1 dia a cada 5 minutos": 288.0, "1 dia por minuto": 1440.0, "1 dia a cada 10 segundos": 8640.0,
               "O mais rápido possível": 100000.0}
NIVEIS = ("BAIXO", "MODERADO", "ALTO", "CRITICO")


def _base():
    return dict(paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)", font=dict(color=ui.COR["text"], size=13),
                margin=dict(l=10, r=10, t=10, b=10), hoverlabel=dict(bgcolor=ui.COR["bg"], font_color=ui.COR["text"]),
                legend=dict(orientation="h", y=1.18, x=0), hovermode="x unified")
CONFIG = {"displayModeBar": False}


def _velocidade_texto(v: float) -> str:
    for nome, valor in VELOCIDADES.items():
        if abs(valor - v) < 1:
            return nome
    segundos = 86400 / v
    return f"1 dia a cada {segundos:.0f} segundos" if segundos < 120 else f"1 dia a cada {segundos / 60:.0f} minutos"


def _data(texto: str | None, com_hora: bool = False) -> str:
    if not texto:
        return "—"
    valor = datetime.fromisoformat(texto)
    if com_hora and valor.tzinfo:
        valor = valor.astimezone(timezone(timedelta(hours=-3)))
    return valor.strftime("%d/%m/%Y %H:%M" if com_hora else "%d/%m/%Y")


def _css():
    c = ui.COR
    ui.css(f"""
  .mf-sim-faixa {{ display:flex; flex-wrap:wrap; gap:10px 28px; align-items:center; background:{c['creamSoft']};
      border:1px solid {c['line']}; border-radius:14px; padding:14px 18px; margin:4px 0 14px 0; }}
  .mf-sim-faixa b {{ display:block; font-size:20px; color:{c['text']}; line-height:26px; }}
  .mf-sim-faixa small {{ display:block; font-size:12px; color:{c['text2']}; text-transform:uppercase; letter-spacing:.05em; }}
  .mf-sim-status {{ display:inline-flex; gap:6px; align-items:center; font-weight:700; font-size:13px; padding:4px 10px;
      border-radius:999px; }}
  .mf-sim-status.correndo {{ background:{c['okBg']}; color:{c['okFg']}; }}
  .mf-sim-status.parada {{ background:{c['infoBg']}; color:{c['infoFg']}; }}
  .mf-sim-status.fim {{ background:{c['goldSoft']}; color:{c['deep']}; }}
  .mf-sim-eventos {{ list-style:none; padding:0; margin:0; }}
  .mf-sim-eventos li {{ display:flex; gap:12px; padding:7px 0; border-bottom:1px solid {c['lineSoft']}; font-size:13px; }}
  .mf-sim-eventos time {{ flex:none; width:44px; color:{c['text3']}; font-variant-numeric:tabular-nums; }}
""")


def _grafico(fig, altura=280):
    fig.update_layout(**_base(), height=altura, yaxis=dict(rangemode="tozero", gridcolor=ui.COR["lineSoft"], title=None),
                      xaxis=dict(title=None, type="category", nticks=10))
    st.plotly_chart(fig, use_container_width=True, config=CONFIG)
    graficos.tabela_da_figura(fig, "Valores do gráfico da simulação")


def _niveis(df: pd.DataFrame):
    fig = go.Figure()
    for nivel in NIVEIS:
        fig.add_trace(go.Scatter(x=df["rotulo"], y=df["niveis"].map(lambda n: n.get(nivel, 0)), name=ui.NOME_NIVEL[nivel],
                                 stackgroup="um", mode="lines", line=dict(width=0.5, color=ui.COR_GRAFICO[nivel]),
                                 fillcolor=ui.COR_GRAFICO[nivel]))
    _grafico(fig, 300)


def _linhas(df: pd.DataFrame, series: list[tuple], altura=260):
    fig = go.Figure()
    for nome, valores, cor in series:
        fig.add_trace(go.Scatter(x=df["rotulo"], y=valores, name=nome, mode="lines", connectgaps=True,
                                 line=dict(color=cor, width=2.4)))
    _grafico(fig, altura)


def _controles(rel: dict, situacao: str):
    if situacao == "CONCLUIDA":
        return
    c = st.columns([1, 2, 3])
    with c[0]:
        if rel["pausado"]:
            if st.button("Retomar", key="sim_retomar", type="primary", use_container_width=True):
                cliente.post("/api/v1/simulacao/relogio", {"acao": "retomar"})
                st.rerun()
        elif st.button("Pausar", key="sim_pausar", use_container_width=True):
            cliente.post("/api/v1/simulacao/relogio", {"acao": "pausar"})
            st.rerun()
    with c[1]:
        nomes = list(VELOCIDADES)
        atual = next((n for n, v in VELOCIDADES.items() if abs(v - rel["velocidade"]) < 1), nomes[1])
        escolha = st.selectbox("Velocidade", nomes, index=nomes.index(atual), key="sim_velocidade",
                               label_visibility="collapsed")
        if escolha != atual:
            cliente.post("/api/v1/simulacao/relogio", {"acao": "velocidade", "velocidade": VELOCIDADES[escolha]})
            st.rerun()


def _relatorio():
    with ui.secao("Relatório da simulação", "Parcial enquanto o semestre não termina"):
        if st.button("Gerar relatório agora", key="sim_relatorio"):
            st.session_state["sim_relatorio_md"] = cliente.get("/api/v1/simulacao/relatorio")["markdown"]
        texto = st.session_state.get("sim_relatorio_md")
        if texto:
            st.download_button("Baixar relatório (.md)", texto.encode("utf-8"), "mufasa_relatorio_simulacao.md",
                               "text/markdown", key="sim_baixar")
            with st.container(border=True):
                st.markdown(texto)


def pagina():
    ui.cabecalho("Simulação", "Um semestre letivo acelerado, com alunos, equipe e assistente agindo sozinhos",
                 "Modo simulação")
    _css()
    dados = cliente.get("/api/v1/simulacao")
    if not dados.get("ativa"):
        ui.aviso("Simulação desligada", dados.get("mensagem", ""), "info")
        return
    ui.aviso("Dados fictícios", "Tudo nesta instalação vem do banco mufasa_simulacao, uma cópia do banco principal. "
             "Alunos com comportamento simulado, equipe agindo pela API real e relógio acelerado. O banco principal "
             "não é alterado.", "lock")
    _ao_vivo(dados.get("pode_controlar", False))
    _relatorio()


@st.fragment(run_every="5s")
def _ao_vivo(pode_controlar: bool):
    dados = cliente.get("/api/v1/simulacao")
    rel, estado, metricas = dados["relogio"], dados["estado"] or {}, dados["metricas"]
    situacao = estado.get("situacao", "PREPARADA")
    atualizado = estado.get("atualizado_em")
    recente = bool(atualizado) and (datetime.now(timezone.utc) - datetime.fromisoformat(atualizado)).total_seconds() < 20
    if situacao == "CONCLUIDA":
        classe, rotulo = "fim", "Concluída"
    elif rel["pausado"] and situacao == "RODANDO" and recente:
        classe, rotulo = "correndo", "Processando os dias"
    elif rel["pausado"] or situacao == "PREPARADA":
        classe, rotulo = "parada", "Pausada"
    else:
        classe, rotulo = "correndo", "Correndo"
    ultimo = metricas[-1] if metricas else {}
    dia_letivo = ultimo.get("dia_letivo")
    total_dias = None
    if estado.get("inicio_letivo") and estado.get("fim_letivo"):
        total_dias = (datetime.fromisoformat(estado["fim_letivo"]) - datetime.fromisoformat(estado["inicio_letivo"])).days + 1
    st.markdown(
        f'<div class="mf-sim-faixa" role="status" aria-live="polite">'
        f'<div><small>Data simulada</small><b>{_data(rel["agora_simulado"], True)}</b></div>'
        f'<div><small>Dia do semestre</small><b>{dia_letivo or "—"}{f" de {total_dias}" if total_dias else ""}</b></div>'
        f'<div><small>Velocidade</small><b>{html.escape(_velocidade_texto(rel["velocidade"]))}</b></div>'
        f'<span class="mf-sim-status {classe}">{rotulo}</span></div>', unsafe_allow_html=True)
    if pode_controlar:
        _controles(rel, situacao)
    if not metricas:
        st.caption("O primeiro dia ainda não fechou. Os gráficos aparecem assim que o simulador fechar o dia.")
        return
    df = pd.DataFrame(metricas)
    df["rotulo"] = pd.to_datetime(df["dia"]).dt.strftime("%d/%m")
    a = ultimo["alertas"]
    n = ultimo["niveis"]
    c = st.columns(4)
    with c[0]:
        ui.card("Alto + Crítico", n.get("ALTO", 0) + n.get("CRITICO", 0), f"{n.get('CRITICO', 0)} em nível crítico",
                "triangle-alert")
    with c[1]:
        ui.card("Alertas ativos", a["abertos"] + a["em_atendimento"], f"{a['sem_responsavel']} sem responsável",
                "bell-ring")
    with c[2]:
        horas = a.get("horas_primeira_acao")
        ui.card("Primeira ação", "—" if horas is None else f"{ui.numero_br(horas)} h", f"{a['vencidos']} vencidos sem ação",
                "clock")
    with c[3]:
        ui.card("Evasões simuladas", ultimo["evadidos"], f"{ultimo['com_intervencao']} alunos já atendidos", "user-x")
    esquerda, direita = st.columns(2)
    with esquerda:
        with ui.secao("Alunos por nível de risco", "Score atual de cada aluno, dia a dia"):
            _niveis(df)
    with direita:
        with ui.secao("Fila de alertas", "Ativos, sem responsável e vencidos sem primeira ação"):
            _linhas(df, [("Ativos", df["alertas"].map(lambda x: x["abertos"] + x["em_atendimento"]), ui.COR["deep"]),
                         ("Sem responsável", df["alertas"].map(lambda x: x["sem_responsavel"]), ui.COR_GRAFICO["MODERADO"]),
                         ("Vencidos", df["alertas"].map(lambda x: x["vencidos"]), ui.COR_GRAFICO["CRITICO"])], 300)
    esquerda, direita = st.columns(2)
    with esquerda:
        with ui.secao("Frequência e média parcial", "Média de todas as disciplinas do semestre"):
            fig = go.Figure()
            fig.add_trace(go.Scatter(x=df["rotulo"], y=df["frequencia_media"], name="Frequência (%)", mode="lines",
                                     line=dict(color=ui.COR["deep"], width=2.4)))
            fig.add_trace(go.Scatter(x=df["rotulo"], y=df["media_parcial"], name="Média parcial", mode="lines",
                                     yaxis="y2", line=dict(color=ui.COR_GRAFICO["CRITICO"], width=2.4, dash="dot")))
            fig.update_layout(yaxis2=dict(overlaying="y", side="right", range=[0, 10], showgrid=False, title=None))
            _grafico(fig, 260)
    with direita:
        with ui.secao("Evasão e atendimento", "Acumulado no semestre simulado"):
            _linhas(df, [("Evadiram", df["evadidos"], ui.COR_GRAFICO["CRITICO"]),
                         ("Atendidos pelo núcleo", df["com_intervencao"], ui.COR["okFg"]),
                         ("Com imprevisto ativo", df["em_choque"], ui.COR_GRAFICO["MODERADO"])], 260)
    esquerda, direita = st.columns(2)
    with esquerda:
        with ui.secao("Desempenho do sistema", "p95 da API nas chamadas da equipe e atraso da fila de recálculo"):
            _linhas(df, [("API p95 (ms)", df["api"].map(lambda x: (x or {}).get("p95_ms")), ui.COR["deep"]),
                         ("Fila de recálculo (s)", df["fila"].map(lambda x: x["atraso_s"]), ui.COR_GRAFICO["MODERADO"])],
                    240)
            st.caption(f"Banco da simulação: {ui.numero_br(ultimo['banco_mb'])} MB · "
                       f"{ultimo['scores_gravados']} scores gravados · "
                       f"{ultimo['notificacoes']['avisos']} avisos em {ultimo['notificacoes']['linhas']} notificações.")
    with direita:
        with ui.secao("O que aconteceu", "Eventos mais recentes"):
            itens = "".join(f'<li><time>{datetime.fromisoformat(e["dia"]).strftime("%d/%m")}</time>'
                            f'<span>{html.escape(e["descricao"])}</span></li>' for e in dados["eventos"][:14])
            st.markdown(f'<ul class="mf-sim-eventos">{itens}</ul>', unsafe_allow_html=True)
