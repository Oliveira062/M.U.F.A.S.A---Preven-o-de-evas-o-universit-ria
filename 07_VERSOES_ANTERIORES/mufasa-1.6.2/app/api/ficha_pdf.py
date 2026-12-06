from datetime import datetime

from fpdf import FPDF

from app.relogio import FUSO

CRITICO = (154, 74, 30)
ALTO = (82, 62, 29)
MODERADO = (138, 106, 18)
BAIXO = (46, 107, 79)
TINTA = (31, 41, 55)
SUAVE = (100, 110, 125)
LINHA = (220, 224, 230)
CORES = {"CRITICO": CRITICO, "ALTO": ALTO, "MODERADO": MODERADO, "BAIXO": BAIXO}
ROTULOS_NIVEL = {"CRITICO": "Crítico", "ALTO": "Alto", "MODERADO": "Moderado", "BAIXO": "Baixo",
                 "PENDENTE": "Pendente"}
ROTULOS_VINCULO = {"ATIVO": "Ativo", "TRANCADO": "Trancado", "EVADIDO": "Evadido", "TRANSFERIDO": "Transferido",
                   "CONCLUIDO": "Concluído"}
TROCAS = {"—": "-", "–": "-", "“": '"', "”": '"', "‘": "'", "’": "'", "…": "...", "•": "-", "≥": ">=", "≤": "<=",
          "→": "->", "✓": "v", "×": "x"}
AVISO_CONFIDENCIAL = ("CONFIDENCIAL - dados pessoais tratados conforme a LGPD (Lei 13.709/2018). Uso restrito ao "
                      "acompanhamento acadêmico do aluno; não compartilhe, não imprima sem necessidade e descarte "
                      "com segurança.")


def texto(valor) -> str:
    if valor is None:
        return "-"
    s = str(valor)
    for a, b in TROCAS.items():
        s = s.replace(a, b)
    return s.encode("latin-1", "replace").decode("latin-1")


def data_br(valor) -> str:
    if not valor:
        return "-"
    try:
        momento = datetime.fromisoformat(str(valor))
    except ValueError:
        return texto(valor)
    if momento.tzinfo is not None:
        momento = momento.astimezone(FUSO)
    return momento.strftime("%d/%m/%Y %H:%M") if "T" in str(valor) else momento.strftime("%d/%m/%Y")


def numero_br(valor, casas: int = 1) -> str:
    if valor is None:
        return "-"
    return f"{float(valor):.{casas}f}".replace(".", ",")


class _Ficha(FPDF):
    def __init__(self, rodape: str):
        super().__init__(format="A4")
        self.rodape_texto = rodape
        self.set_auto_page_break(True, margin=26)
        self.set_margins(16, 16, 16)
        self.alias_nb_pages()
        self.set_title("Ficha individual do aluno - MUFASA")
        self.set_author("MUFASA")
        self.set_creator("MUFASA")

    def header(self):
        self.set_font("Helvetica", "B", 9)
        self.set_text_color(*SUAVE)
        self.cell(0, 5, "MUFASA - Ficha individual do aluno", align="L")
        self.cell(0, 5, "CONFIDENCIAL", align="R", new_x="LMARGIN", new_y="NEXT")
        self.set_draw_color(*LINHA)
        self.line(16, self.get_y() + 1, 194, self.get_y() + 1)
        self.ln(4)

    def footer(self):
        self.set_y(-22)
        self.set_draw_color(*LINHA)
        self.line(16, self.get_y(), 194, self.get_y())
        self.ln(1.5)
        self.set_font("Helvetica", "", 7)
        self.set_text_color(*SUAVE)
        self.multi_cell(0, 3.4, texto(AVISO_CONFIDENCIAL + " " + self.rodape_texto), align="L")
        self.set_y(-8)
        self.cell(0, 4, f"Página {self.page_no()} de {{nb}}", align="R")


def _titulo(pdf: _Ficha, rotulo: str):
    if pdf.get_y() > pdf.h - 60:
        pdf.add_page()
    pdf.ln(3)
    pdf.set_font("Helvetica", "B", 12)
    pdf.set_text_color(*TINTA)
    pdf.cell(0, 7, texto(rotulo), new_x="LMARGIN", new_y="NEXT")
    pdf.set_draw_color(*LINHA)
    pdf.line(16, pdf.get_y(), 194, pdf.get_y())
    pdf.ln(2)


def _par(pdf: _Ficha, rotulo: str, valor):
    pdf.set_font("Helvetica", "B", 9.5)
    pdf.set_text_color(*SUAVE)
    pdf.cell(52, 5.5, texto(rotulo))
    pdf.set_font("Helvetica", "", 9.5)
    pdf.set_text_color(*TINTA)
    pdf.multi_cell(0, 5.5, texto(valor), new_x="LMARGIN", new_y="NEXT")


def _paragrafo(pdf: _Ficha, valor, tamanho: float = 9.5):
    pdf.set_font("Helvetica", "", tamanho)
    pdf.set_text_color(*TINTA)
    pdf.multi_cell(0, 5, texto(valor), new_x="LMARGIN", new_y="NEXT")


def _tabela(pdf: _Ficha, cabecalho: list[str], linhas: list[list], larguras: list[float]):
    pdf.set_font("Helvetica", "B", 8.5)
    pdf.set_fill_color(242, 244, 247)
    pdf.set_text_color(*TINTA)
    for c, w in zip(cabecalho, larguras):
        pdf.cell(w, 6, texto(c), border="B", fill=True)
    pdf.ln()
    pdf.set_font("Helvetica", "", 8.5)
    for i, linha in enumerate(linhas):
        altura = 5.4
        if pdf.get_y() + altura > pdf.h - 28:
            pdf.add_page()
        if i % 2:
            pdf.set_fill_color(250, 251, 252)
        else:
            pdf.set_fill_color(255, 255, 255)
        x0 = pdf.get_x()
        y0 = pdf.get_y()
        alturas = []
        for valor, w in zip(linha, larguras):
            alturas.append(len(pdf.multi_cell(w, altura, texto(valor), dry_run=True, output="LINES", align="L")))
        total = altura * max(alturas or [1])
        if y0 + total > pdf.h - 28:
            pdf.add_page()
            y0 = pdf.get_y()
        x = x0
        for valor, w in zip(linha, larguras):
            pdf.set_xy(x, y0)
            pdf.multi_cell(w, altura, texto(valor), fill=True, max_line_height=altura, align="L")
            x += w
        pdf.set_xy(x0, y0 + total)


def gerar_ficha(perfil_aluno: dict, score: dict, historico: list[dict] | None, acompanhamento: dict | None,
                quem: str, perfil_usuario: str, momento: datetime) -> bytes:
    if momento.tzinfo is not None:
        momento = momento.astimezone(FUSO)
    pdf = _Ficha(f"Gerado em {momento.strftime('%d/%m/%Y %H:%M')} por {quem} ({perfil_usuario}). "
                 f"Este acesso fica registrado na auditoria.")
    pdf.add_page()
    pdf.set_font("Helvetica", "B", 18)
    pdf.set_text_color(*TINTA)
    pdf.cell(0, 9, texto(perfil_aluno.get("nome")), new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 10)
    pdf.set_text_color(*SUAVE)
    pdf.cell(0, 6, texto(f"Matrícula {perfil_aluno.get('matricula')} · {perfil_aluno.get('curso') or ''} · "
                         f"{perfil_aluno.get('semestre') or '-'}º semestre"), new_x="LMARGIN", new_y="NEXT")
    pdf.ln(2)

    nivel = score.get("nivel") or "PENDENTE"
    cor = CORES.get(nivel, SUAVE)
    pdf.set_fill_color(*cor)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 11)
    rotulo = f"  Risco {ROTULOS_NIVEL.get(nivel, nivel)}"
    if score.get("score") is not None:
        rotulo += f" · score {score['score']} de 100"
    pdf.cell(90, 9, texto(rotulo), fill=True)
    vinculo = perfil_aluno.get("situacao_vinculo") or "ATIVO"
    pdf.set_text_color(*TINTA)
    pdf.set_font("Helvetica", "", 10)
    pdf.cell(0, 9, texto(f"   Situação da matrícula: {ROTULOS_VINCULO.get(vinculo, vinculo)}"),
             new_x="LMARGIN", new_y="NEXT")
    pdf.ln(2)
    _paragrafo(pdf, score.get("explicacao"))
    if score.get("calculado_em"):
        pdf.set_font("Helvetica", "", 8.5)
        pdf.set_text_color(*SUAVE)
        pdf.cell(0, 5, texto(f"Calculado em {data_br(score['calculado_em'])} · modelo {score.get('versao_modelo')}"),
                 new_x="LMARGIN", new_y="NEXT")

    fatores = score.get("fatores") or []
    if fatores:
        _titulo(pdf, "Fatores que mais pesaram")
        _tabela(pdf, ["Fator", "Peso no score", "O que o dado mostra"],
                [[f.get("nome") or f.get("fator"),
                  f"{numero_br(f.get('contribuicao_pct'))}%" if f.get("contribuicao_pct") is not None else "-",
                  f.get("explicacao") or ""] for f in fatores[:8]],
                [44, 26, 108])
    recomendacoes = score.get("recomendacoes") or []
    if recomendacoes:
        _titulo(pdf, "Recomendações")
        for r in recomendacoes[:8]:
            _paragrafo(pdf, f"- {r.get('texto')} ({r.get('fator_rotulo') or r.get('fator')})")

    academico = perfil_aluno.get("academico")
    if academico:
        _titulo(pdf, "Situação acadêmica")
        _par(pdf, "Período letivo", academico.get("periodo_letivo"))
        _par(pdf, "Frequência", f"{numero_br(academico.get('frequencia_pct'))}%")
        _par(pdf, "Média atual", numero_br(academico.get("media_atual")))
        _par(pdf, "Tendência da média", numero_br(academico.get("tendencia_media")))
        _par(pdf, "Faltas no período", academico.get("faltas_total"))
        _par(pdf, "Atividades pendentes", academico.get("atividades_pendentes"))

    socio = perfil_aluno.get("socioeconomico")
    if socio:
        _titulo(pdf, "Contexto socioeconômico")
        _par(pdf, "Renda per capita", f"R$ {numero_br(socio.get('renda_per_capita'), 2)}")
        _par(pdf, "Trabalha", f"{socio.get('trabalha') or '-'} ({socio.get('horas_trabalho_dia') or 0} h/dia)")
        _par(pdf, "Deslocamento", f"{socio.get('tempo_deslocamento_min') or '-'} min")
        _par(pdf, "Auxílio ou bolsa", socio.get("auxilio_bolsa"))
    elif perfil_aluno.get("vulnerabilidade_socioeconomica"):
        _titulo(pdf, "Contexto socioeconômico")
        _par(pdf, "Vulnerabilidade", perfil_aluno["vulnerabilidade_socioeconomica"])
    financeiro = perfil_aluno.get("financeiro")
    if financeiro:
        _titulo(pdf, "Situação financeira")
        _par(pdf, "Renda per capita", f"R$ {numero_br(financeiro.get('renda_per_capita'), 2)} "
                                      f"({numero_br(financeiro.get('renda_per_capita_sm'), 2)} SM)")
        _par(pdf, "Auxílio ou bolsa", financeiro.get("auxilio_bolsa"))

    if historico:
        _titulo(pdf, "Histórico do score")
        _tabela(pdf, ["Data", "Score", "Nível", "Completude"],
                [[data_br(h["calculado_em"]), h["score"], ROTULOS_NIVEL.get(h["nivel"], h["nivel"]),
                  f"{numero_br((h.get('completude') or 0) * 100 if (h.get('completude') or 0) <= 1 else h.get('completude'), 0)}%"]
                 for h in historico[:15]],
                [50, 30, 50, 48])

    alertas = (acompanhamento or {}).get("alertas") or []
    if alertas:
        _titulo(pdf, "Acompanhamento (alertas e ações)")
        linhas = []
        for a in alertas:
            for e in a.get("eventos") or []:
                linhas.append([data_br(e.get("momento")),
                               f"#{a['id_alerta']} {(e.get('tipo') or '').replace('_', ' ').capitalize()}",
                               e.get("autor") or "-", e.get("descricao") or ""])
        _tabela(pdf, ["Data", "Alerta / evento", "Por", "Descrição"], linhas[:60], [30, 38, 30, 80])

    pdf.ln(4)
    pdf.set_font("Helvetica", "I", 8)
    pdf.set_text_color(*SUAVE)
    pdf.multi_cell(0, 4, texto(score.get("aviso") or ""), new_x="LMARGIN", new_y="NEXT")
    return bytes(pdf.output())
