import html
import math

JUBAS = {
    "dourada": ("#C99720", "#8C6410"),
    "caramelo": ("#B9773A", "#7A4A1E"),
    "canela": ("#8B4A2B", "#5A2C17"),
    "noite": ("#3A2A1E", "#1E140C"),
    "fogo": ("url(#jFogo)", "#B23A0A"),
    "aurora": ("url(#jAurora)", "#4B3A8C"),
    "neve": ("#EEF1F4", "#AEB8C2"),
}

FUNDOS = {
    "creme": "#FBF6EA",
    "savana": "url(#fSavana)",
    "manha": "url(#fManha)",
    "noite": "url(#fNoite)",
    "aurora": "url(#fAurora)",
}

DEFS = (
    '<linearGradient id="jFogo" x1="0" y1="1" x2="0" y2="0"><stop offset="0" stop-color="#C2410C"/>'
    '<stop offset=".6" stop-color="#F97316"/><stop offset="1" stop-color="#FBBF24"/></linearGradient>'
    '<linearGradient id="jAurora" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#7C5CD6"/>'
    '<stop offset=".5" stop-color="#3B82C4"/><stop offset="1" stop-color="#2BB39A"/></linearGradient>'
    '<linearGradient id="fSavana" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#F59E0B"/>'
    '<stop offset=".55" stop-color="#FCD34D"/><stop offset=".56" stop-color="#B7791F"/>'
    '<stop offset="1" stop-color="#8C6410"/></linearGradient>'
    '<linearGradient id="fManha" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#BFE3F5"/>'
    '<stop offset="1" stop-color="#FBF6EA"/></linearGradient>'
    '<linearGradient id="fNoite" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0F1B3D"/>'
    '<stop offset="1" stop-color="#2E2A5A"/></linearGradient>'
    '<linearGradient id="fAurora" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#1E1B4B"/>'
    '<stop offset=".5" stop-color="#5B3FA8"/><stop offset="1" stop-color="#1AA38C"/></linearGradient>'
    '<clipPath id="cRosto"><circle cx="100" cy="100" r="88"/></clipPath>'
)


def _estrela(cx, cy, raio_ext, raio_int, pontas, giro=0.0):
    pontos = []
    for i in range(pontas * 2):
        raio = raio_ext if i % 2 == 0 else raio_int
        ang = math.pi * i / pontas + giro
        pontos.append(f"{cx + raio * math.sin(ang):.1f},{cy - raio * math.cos(ang):.1f}")
    return " ".join(pontos)


def _cenario(fundo):
    if fundo == "savana":
        return ('<circle cx="140" cy="86" r="16" fill="#FDE68A" opacity=".9"/>'
                '<path d="M20 112 h60 M30 112 q20 -14 40 0" stroke="#5A3B08" stroke-width="3" fill="none"/>'
                '<rect x="48" y="112" width="4" height="22" fill="#5A3B08"/>')
    if fundo == "manha":
        return '<circle cx="150" cy="52" r="14" fill="#FCD34D"/><circle cx="150" cy="52" r="22" fill="#FCD34D" opacity=".25"/>'
    if fundo in ("noite", "aurora"):
        estrelas = [(36, 40), (60, 26), (150, 34), (166, 64), (28, 78), (140, 22), (100, 18), (176, 100)]
        return "".join(f'<circle cx="{x}" cy="{y}" r="{1.6 if i % 2 else 2.4}" fill="#FFF8E6" opacity=".9"/>'
                       for i, (x, y) in enumerate(estrelas))
    return ""


def _moldura(moldura):
    if moldura == "bronze":
        return '<circle cx="100" cy="100" r="92" fill="none" stroke="#A9743F" stroke-width="8"/>'
    if moldura == "prata":
        return ('<circle cx="100" cy="100" r="92" fill="none" stroke="#AEB6BF" stroke-width="8"/>'
                '<circle cx="100" cy="100" r="96" fill="none" stroke="#E5E9ED" stroke-width="1.5"/>')
    if moldura == "ouro":
        return ('<circle cx="100" cy="100" r="92" fill="none" stroke="#D4A017" stroke-width="9"/>'
                '<circle cx="100" cy="100" r="86.5" fill="none" stroke="#8C6410" stroke-width="1.5"/>')
    if moldura == "chamas":
        chamas = "".join(
            f'<path d="M-7 -90 Q-6 -97 0 -100 Q6 -97 7 -90 Z" fill="{"#FBBF24" if i % 2 else "#F97316"}" '
            f'transform="rotate({i * 22.5} 0 0)"/>' for i in range(16))
        return (f'<g transform="translate(100 100)">{chamas}</g>'
                '<circle cx="100" cy="100" r="89" fill="none" stroke="#EA580C" stroke-width="7"/>')
    if moldura == "real":
        joias = "".join(f'<circle cx="{100 + 92 * math.sin(math.pi * i / 4):.1f}" '
                        f'cy="{100 - 92 * math.cos(math.pi * i / 4):.1f}" r="5" fill="{"#B91C1C" if i % 2 else "#1D4ED8"}" '
                        'stroke="#FDE68A" stroke-width="1.5"/>' for i in range(8))
        return ('<circle cx="100" cy="100" r="92" fill="none" stroke="#C99720" stroke-width="10"/>' + joias)
    if moldura == "obsidiana":
        pontas = "".join(f'<path d="M-5 -88 L0 -100 L5 -88 Z" fill="#B08D57" transform="rotate({i * 30} 0 0)"/>'
                         for i in range(12))
        return (f'<g transform="translate(100 100)">{pontas}</g>'
                '<circle cx="100" cy="100" r="91" fill="none" stroke="#1F1A17" stroke-width="10"/>'
                '<circle cx="100" cy="100" r="91" fill="none" stroke="#B08D57" stroke-width="1.5"/>')
    return '<circle cx="100" cy="100" r="92" fill="none" stroke="#E6D5AC" stroke-width="5"/>'


def _acessorio(acessorio):
    if acessorio == "capelo":
        return ('<path d="M100 40 L146 56 L100 72 L54 56 Z" fill="#2B1D10"/>'
                '<path d="M74 63 v12 q26 12 52 0 v-12 L100 72 Z" fill="#3D2B1F"/>'
                '<path d="M140 58 v22" stroke="#C99720" stroke-width="2.5"/><circle cx="140" cy="82" r="4" fill="#C99720"/>')
    if acessorio == "oculos":
        return ('<g fill="none" stroke="#3D2B1F" stroke-width="3"><circle cx="86" cy="104" r="10"/>'
                '<circle cx="114" cy="104" r="10"/><path d="M96 104 h8"/></g>'
                '<circle cx="86" cy="104" r="10" fill="#FFFFFF" opacity=".18"/>'
                '<circle cx="114" cy="104" r="10" fill="#FFFFFF" opacity=".18"/>')
    if acessorio == "flor":
        petalas = "".join(f'<circle cx="{132 + 7 * math.sin(math.pi * 2 * i / 5):.1f}" '
                          f'cy="{74 - 7 * math.cos(math.pi * 2 * i / 5):.1f}" r="5.5" fill="#F472B6"/>' for i in range(5))
        return petalas + '<circle cx="132" cy="74" r="4.5" fill="#FDE047"/>'
    if acessorio == "faixa":
        return ('<path d="M66 90 q34 -12 68 0 v9 q-34 -12 -68 0z" fill="#DC2626"/>'
                '<path d="M134 92 l16 -4 l-6 10 l8 8 l-18 -6z" fill="#B91C1C"/>')
    if acessorio == "fone":
        return ('<path d="M62 104 q0 -50 38 -50 q38 0 38 50" fill="none" stroke="#3D2B1F" stroke-width="6"/>'
                '<rect x="54" y="96" width="14" height="22" rx="6" fill="#C99720"/>'
                '<rect x="132" y="96" width="14" height="22" rx="6" fill="#C99720"/>')
    if acessorio == "coroa":
        return ('<path d="M72 66 L76 40 L88 54 L100 34 L112 54 L124 40 L128 66 Z" fill="#F5C518" stroke="#B8860B" '
                'stroke-width="2"/><circle cx="100" cy="54" r="4" fill="#DC2626"/>'
                '<circle cx="84" cy="60" r="3" fill="#2563EB"/><circle cx="116" cy="60" r="3" fill="#2563EB"/>')
    return ""


def leao_svg(visual: dict, tamanho: int = 160, rotulo: str = "Leão da Jornada", animado: bool = True) -> str:
    juba, contorno = JUBAS.get(visual.get("juba"), JUBAS["dourada"])
    fundo = FUNDOS.get(visual.get("fundo"), FUNDOS["creme"])
    pelo, focinho = "#F2C27B", "#FBE6C2"
    classe = "mf-jr-leao" + (" mf-jr-anima" if animado else "")
    return (
        f'<svg class="{classe}" width="{tamanho}" height="{tamanho}" viewBox="0 0 200 200" role="img" '
        f'aria-label="{html.escape(rotulo)}" xmlns="http://www.w3.org/2000/svg"><defs>{DEFS}</defs>'
        f'<circle cx="100" cy="100" r="88" fill="{fundo}"/>'
        f'<g clip-path="url(#cRosto)">{_cenario(visual.get("fundo"))}</g>'
        f'<g class="mf-jr-cabeca">'
        f'<polygon points="{_estrela(100, 108, 66, 52, 14)}" fill="{juba}" stroke="{contorno}" stroke-width="2.5" '
        'stroke-linejoin="round"/>'
        f'<circle cx="100" cy="108" r="50" fill="{juba}"/>'
        f'<circle cx="72" cy="80" r="12" fill="{pelo}"/><circle cx="128" cy="80" r="12" fill="{pelo}"/>'
        '<circle cx="72" cy="80" r="6" fill="#E8A87C"/><circle cx="128" cy="80" r="6" fill="#E8A87C"/>'
        f'<circle cx="100" cy="110" r="36" fill="{pelo}"/>'
        f'<ellipse cx="100" cy="126" rx="19" ry="14" fill="{focinho}"/>'
        '<circle cx="86" cy="104" r="4.8" fill="#2B1D10"/><circle cx="114" cy="104" r="4.8" fill="#2B1D10"/>'
        '<circle cx="87.6" cy="102.4" r="1.6" fill="#FFF8E6"/><circle cx="115.6" cy="102.4" r="1.6" fill="#FFF8E6"/>'
        '<path d="M93 118 q7 -4 14 0 q-7 9 -14 0z" fill="#5A3B08"/>'
        '<path d="M100 124 v5 M100 129 q-6 6 -11 2 M100 129 q6 6 11 2" stroke="#5A3B08" stroke-width="2.2" '
        'fill="none" stroke-linecap="round"/>'
        f'{_acessorio(visual.get("acessorio"))}</g>'
        f'{_moldura(visual.get("moldura"))}</svg>'
    )


EMBLEMAS = {
    "pegada": '<circle cx="24" cy="28" r="7"/><circle cx="14" cy="18" r="3.5"/><circle cx="21" cy="13" r="3.5"/>'
              '<circle cx="28" cy="13" r="3.5"/><circle cx="35" cy="18" r="3.5"/>',
    "estrela": f'<polygon points="{_estrela(24, 25, 15, 6.5, 5)}"/>',
    "coroa": '<path d="M10 33 L12 15 L19 23 L24 12 L29 23 L36 15 L38 33 Z"/>',
    "sol": '<circle cx="24" cy="24" r="7"/>' + "".join(
        f'<rect x="22.5" y="6" width="3" height="7" rx="1.5" transform="rotate({i * 45} 24 24)"/>' for i in range(8)),
    "raio": '<path d="M27 8 L14 27 h9 l-3 13 L34 20 h-9 z"/>',
    "coracao": '<path d="M24 37 C10 28 9 15 17 13 c4 -1 6 1 7 4 c1 -3 3 -5 7 -4 c8 2 7 15 -7 24z"/>',
    "escudo": '<path d="M24 8 L37 13 v9 c0 9 -6 14 -13 17 c-7 -3 -13 -8 -13 -17 v-9 z"/>',
    "chama": '<path d="M24 39 c-8 0 -12 -6 -11 -12 c1 -6 6 -8 6 -15 c5 3 7 7 7 11 c2 -2 3 -4 3 -6 c5 4 7 9 6 13 '
             'c-1 6 -5 9 -11 9z"/>',
    "alcateia": '<circle cx="15" cy="27" r="6"/><circle cx="33" cy="27" r="6"/><circle cx="24" cy="19" r="7.5"/>'
                '<path d="M8 40 q7 -9 14 0 z M26 40 q7 -9 14 0 z M15 37 q9 -12 18 0 z"/>',
    "mapa": '<path d="M9 13 l10 -4 l10 4 l10 -4 v26 l-10 4 l-10 -4 l-10 4 z" fill-opacity=".85"/>'
            '<path d="M19 9 v26 M29 13 v26" stroke="#FFF8E6" stroke-width="1.5"/>',
}


def emblema_svg(emblema: str, obtida: bool, rotulo: str) -> str:
    fundo = "#F3E2B3" if obtida else "#ECE7DD"
    cor = "#8C6410" if obtida else "#B5AC9C"
    anel = "#C99720" if obtida else "#D9D2C4"
    return (f'<svg width="56" height="56" viewBox="0 0 48 48" role="img" aria-label="{html.escape(rotulo)}">'
            f'<circle cx="24" cy="24" r="22" fill="{fundo}" stroke="{anel}" stroke-width="2.5"/>'
            f'<g fill="{cor}">{EMBLEMAS.get(emblema, EMBLEMAS["estrela"])}</g></svg>')


PATA = ('<svg width="16" height="16" viewBox="0 0 48 48" aria-hidden="true"><g fill="currentColor">'
        + EMBLEMAS["pegada"] + '</g></svg>')

CSS = """
.mf-jr-heroi { display:flex; gap:28px; align-items:center; flex-wrap:wrap; }
.mf-jr-heroi .info { flex:1; min-width:240px; }
.mf-jr-titulo { font-size:13px; letter-spacing:.06em; text-transform:uppercase; font-weight:600; }
.mf-jr-nivel { font-size:30px; line-height:36px; font-weight:700; margin:2px 0 4px; }
.mf-jr-barra { height:16px; border-radius:999px; overflow:hidden; margin:10px 0 6px; }
.mf-jr-barra > span { display:block; height:100%; border-radius:999px;
  background:linear-gradient(90deg,#C99720,#E9C35C); transition:width 1s ease-out; }
.mf-jr-chips { display:flex; gap:10px; flex-wrap:wrap; margin-top:12px; }
.mf-jr-chip { display:inline-flex; gap:6px; align-items:center; padding:6px 12px; border-radius:999px;
  font-size:14px; font-weight:600; }
.mf-jr-semanas { display:flex; gap:6px; flex-wrap:wrap; margin:6px 0 2px; }
.mf-jr-semana { width:38px; height:38px; border-radius:10px; display:flex; align-items:center; justify-content:center;
  font-size:13px; font-weight:700; }
.mf-jr-missao { display:flex; gap:14px; align-items:center; padding:14px 16px; border-radius:14px; margin-bottom:10px; }
.mf-jr-missao .txt { flex:1; }
.mf-jr-missao .xp { font-weight:700; white-space:nowrap; }
.mf-jr-check { width:28px; height:28px; border-radius:999px; display:flex; align-items:center; justify-content:center;
  flex:none; }
.mf-jr-medalhas { display:grid; grid-template-columns:repeat(auto-fill,minmax(210px,1fr)); gap:12px; }
.mf-jr-medalha { display:flex; gap:12px; align-items:center; padding:12px; border-radius:14px; }
.mf-jr-medalha b { display:block; font-size:15px; }
.mf-jr-medalha small { display:block; font-size:12.5px; line-height:17px; }
.mf-jr-festa { position:relative; overflow:hidden; display:flex; gap:18px; align-items:center; padding:18px 22px;
  border-radius:18px; margin-bottom:14px; background:linear-gradient(120deg,#FBF1D4,#F3E2B3); color:#3D2B1F;
  border:1px solid #E6D5AC; }
.mf-jr-festa b { font-size:20px; display:block; }
.mf-jr-festa i { position:absolute; top:-12px; width:8px; height:14px; border-radius:2px; opacity:.9;
  animation:mfJrConfete 2.8s ease-in 1 forwards; }
@keyframes mfJrConfete { 0% { transform:translateY(0) rotate(0) } 100% { transform:translateY(160px) rotate(540deg);
  opacity:0 } }
.mf-jr-anima .mf-jr-cabeca { transform-origin:100px 120px; animation:mfJrRespira 4s ease-in-out infinite; }
.mf-jr-festa .mf-jr-anima .mf-jr-cabeca { animation:mfJrRugido .9s cubic-bezier(.34,1.56,.64,1) 2; }
@keyframes mfJrRespira { 0%,100% { transform:scale(1) } 50% { transform:scale(1.03) rotate(-1.5deg) } }
@keyframes mfJrRugido { 0%,100% { transform:scale(1) } 40% { transform:scale(1.16) rotate(-4deg) } }
@media (prefers-reduced-motion: reduce) {
  .mf-jr-anima .mf-jr-cabeca, .mf-jr-festa i, .mf-jr-festa .mf-jr-anima .mf-jr-cabeca { animation:none !important; }
}
html.mf-a-animacoes .mf-jr-anima .mf-jr-cabeca, html.mf-a-animacoes .mf-jr-festa i { animation:none !important; }
html.mf-a-animacoes .mf-jr-festa i { display:none; }
.mf-jr-cartao { display:flex; gap:16px; align-items:center; }
.mf-jr-cartao .info { flex:1; }
.mf-jr-tabela td, .mf-jr-tabela th { padding:7px 10px; }
"""


def confete() -> str:
    cores = ["#C99720", "#E9C35C", "#9A4A1E", "#3F6B2E", "#F472B6", "#3B82C4"]
    return "".join(f'<i style="left:{(i * 37) % 100}%;background:{cores[i % len(cores)]};'
                   f'animation-delay:{(i % 7) * 0.18:.2f}s"></i>' for i in range(22))
