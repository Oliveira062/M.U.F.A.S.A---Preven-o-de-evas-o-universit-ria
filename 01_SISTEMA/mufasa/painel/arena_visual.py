import math
import random

TINTA = "#16110c"
PAPEL = "#e8dcc4"
BRONZE = "#b08d57"

JUBA = {
    "dourada": ("#c9963f", "#7a5420"), "caramelo": ("#b0703a", "#6a3f1c"), "canela": ("#8a4f2a", "#4d2a14"),
    "noite": ("#3a3448", "#1a1724"), "fogo": ("#b4462a", "#5e1f10"), "aurora": ("#7b6aa8", "#3d3260"),
    "neve": ("#d8d2c4", "#8f8778"),
}

PALETA_REGIAO = {
    0: {"chao": "#2a241d", "pedra": "#4a3f33", "luz": "#c9a96a", "nevoa": "#8f8573", "ceu": "#120e0a"},
    1: {"chao": "#2b2620", "pedra": "#5b4f3e", "luz": "#d6b06a", "nevoa": "#a8956f", "ceu": "#14100b"},
    2: {"chao": "#1d2230", "pedra": "#3e4660", "luz": "#c8b47a", "nevoa": "#8b93b0", "ceu": "#0b0d14"},
    3: {"chao": "#14262a", "pedra": "#2f5257", "luz": "#9fd6cf", "nevoa": "#86b3b0", "ceu": "#081214"},
    4: {"chao": "#1b2420", "pedra": "#36483d", "luz": "#c9b27a", "nevoa": "#8fa392", "ceu": "#0b100d"},
    5: {"chao": "#24191a", "pedra": "#4d3433", "luz": "#e0a35a", "nevoa": "#b39486", "ceu": "#110b0b"},
}

W, H = 960, 540


def defs(sufixo: str = "") -> str:
    s = sufixo
    return f'''<defs>
<pattern id="hach{s}" width="5" height="5" patternUnits="userSpaceOnUse" patternTransform="rotate(38)">
<line x1="0" y1="0" x2="0" y2="5" stroke="{TINTA}" stroke-width="1.1"/></pattern>
<pattern id="hachf{s}" width="3.5" height="3.5" patternUnits="userSpaceOnUse" patternTransform="rotate(-30)">
<line x1="0" y1="0" x2="0" y2="3.5" stroke="{TINTA}" stroke-width=".8"/></pattern>
<pattern id="cruz{s}" width="6" height="6" patternUnits="userSpaceOnUse">
<path d="M0 0 L6 6 M6 0 L0 6" stroke="{TINTA}" stroke-width=".7"/></pattern>
<radialGradient id="vinheta{s}" cx="50%" cy="48%" r="70%"><stop offset="55%" stop-color="#000" stop-opacity="0"/>
<stop offset="100%" stop-color="#000" stop-opacity=".82"/></radialGradient>
<radialGradient id="tocha{s}" r="50%"><stop offset="0%" stop-color="#ffcf7a" stop-opacity=".55"/>
<stop offset="100%" stop-color="#ffcf7a" stop-opacity="0"/></radialGradient>
<radialGradient id="sombra{s}" r="50%"><stop offset="0%" stop-color="#000" stop-opacity=".55"/>
<stop offset="100%" stop-color="#000" stop-opacity="0"/></radialGradient>
<linearGradient id="nevoa{s}" x1="0" y1="0" x2="0" y2="1"><stop offset="0%" stop-color="#fff" stop-opacity="0"/>
<stop offset="100%" stop-color="#fff" stop-opacity=".16"/></linearGradient>
<filter id="papel{s}"><feTurbulence type="fractalNoise" baseFrequency=".9" numOctaves="2" seed="3"/>
<feColorMatrix values="0 0 0 0 0  0 0 0 0 0  0 0 0 0 0  0 0 0 .09 0"/><feComposite in2="SourceGraphic" operator="in"/></filter>
</defs>'''


def _r(seed):
    return random.Random(seed)


def _chao(p, rng, forma="retangulo"):
    out = [f'<rect width="{W}" height="{H}" fill="{p["ceu"]}"/>']
    out.append(f'<polygon points="60,150 900,150 960,540 0,540" fill="{p["chao"]}"/>')
    linhas = []
    for i in range(1, 9):
        y = 150 + (390 * (i / 9) ** 1.35)
        linhas.append(f'<line x1="0" y1="{y:.0f}" x2="{W}" y2="{y:.0f}"/>')
    for i in range(-6, 17):
        x0 = 480 + (i - 5) * 70
        x1 = 480 + (i - 5) * 112
        linhas.append(f'<line x1="{x0}" y1="150" x2="{x1}" y2="540"/>')
    out.append(f'<g stroke="{TINTA}" stroke-width="1.2" opacity=".55">{"".join(linhas)}</g>')
    rach = []
    for _ in range(26):
        x, y = rng.uniform(40, 920), rng.uniform(170, 530)
        rach.append(f'<path d="M{x:.0f},{y:.0f} l{rng.uniform(-14, 14):.0f},{rng.uniform(-6, 6):.0f} '
                    f'l{rng.uniform(-10, 10):.0f},{rng.uniform(-5, 5):.0f}"/>')
    out.append(f'<g stroke="{TINTA}" stroke-width=".9" fill="none" opacity=".5">{"".join(rach)}</g>')
    return out


def _coluna(x, y, alt, p, quebrada=False, rng=None):
    larg = 34 + alt * 0.08
    topo = y - alt
    corpo = (f'<rect x="{x - larg / 2:.0f}" y="{topo:.0f}" width="{larg:.0f}" height="{alt:.0f}" fill="{p["pedra"]}" '
             f'stroke="{TINTA}" stroke-width="2"/>'
             f'<rect x="{x:.0f}" y="{topo:.0f}" width="{larg / 2:.0f}" height="{alt:.0f}" fill="url(#hach)" opacity=".6"/>'
             f'<ellipse cx="{x}" cy="{y}" rx="{larg * .9:.0f}" ry="8" fill="url(#sombra)"/>')
    sulcos = "".join(f'<line x1="{x - larg / 2 + k * larg / 4:.0f}" y1="{topo + 10:.0f}" x2="{x - larg / 2 + k * larg / 4:.0f}" '
                     f'y2="{y - 6:.0f}" stroke="{TINTA}" stroke-width=".8" opacity=".6"/>' for k in range(1, 4))
    if quebrada:
        cap = (f'<path d="M{x - larg / 2:.0f},{topo:.0f} l8,-10 l6,8 l9,-14 l7,12 l{larg - 30:.0f},4 Z" fill="{p["pedra"]}" '
               f'stroke="{TINTA}" stroke-width="2"/>')
    else:
        cap = (f'<rect x="{x - larg / 2 - 8:.0f}" y="{topo - 14:.0f}" width="{larg + 16:.0f}" height="14" fill="{p["pedra"]}" '
               f'stroke="{TINTA}" stroke-width="2"/>')
    return corpo + sulcos + cap


def _tocha(x, y, p):
    return (f'<circle cx="{x}" cy="{y - 6}" r="70" fill="url(#tocha)"/>'
            f'<rect x="{x - 4}" y="{y}" width="8" height="26" fill="{TINTA}"/>'
            f'<path d="M{x - 9},{y} Q{x},{y - 34} {x + 9},{y} Z" fill="{p["luz"]}" stroke="{TINTA}" stroke-width="1.5">'
            f'<animate attributeName="d" dur="1.6s" repeatCount="indefinite" values="M{x - 9},{y} Q{x},{y - 34} {x + 9},{y} Z;'
            f'M{x - 9},{y} Q{x + 4},{y - 28} {x + 9},{y} Z;M{x - 9},{y} Q{x},{y - 34} {x + 9},{y} Z"/></path>')


def _escombros(rng, p, n=14):
    out = []
    for _ in range(n):
        x, y = rng.uniform(30, 930), rng.choice([rng.uniform(170, 230), rng.uniform(470, 530)])
        if 300 < x < 660 and y > 450:
            continue
        w, h = rng.uniform(14, 40), rng.uniform(8, 18)
        out.append(f'<path d="M{x:.0f},{y:.0f} l{w * .3:.0f},{-h:.0f} l{w * .5:.0f},{h * .2:.0f} l{w * .2:.0f},{h * .8:.0f} Z" '
                   f'fill="{p["pedra"]}" stroke="{TINTA}" stroke-width="1.4"/>')
    return out


def _cristal(x, y, alt, p, rng):
    w = alt * 0.28
    return (f'<path d="M{x:.0f},{y:.0f} L{x - w:.0f},{y - alt * .55:.0f} L{x:.0f},{y - alt:.0f} L{x + w:.0f},{y - alt * .55:.0f} Z" '
            f'fill="{p["pedra"]}" stroke="{TINTA}" stroke-width="1.8"/>'
            f'<path d="M{x:.0f},{y:.0f} L{x:.0f},{y - alt:.0f} L{x + w:.0f},{y - alt * .55:.0f} Z" fill="url(#hachf)" opacity=".7"/>'
            f'<path d="M{x - w * .4:.0f},{y - alt * .5:.0f} L{x:.0f},{y - alt * .9:.0f}" stroke="{p["luz"]}" stroke-width="1.4" opacity=".8"/>'
            f'<ellipse cx="{x}" cy="{y}" rx="{w * 1.4:.0f}" ry="6" fill="url(#sombra)"/>')


def _raiz(x1, y1, x2, y2, larg, p, rng):
    mx, my = (x1 + x2) / 2 + rng.uniform(-30, 30), (y1 + y2) / 2 + rng.uniform(-20, 20)
    casca = "#3b2d1e"
    return (f'<path d="M{x1:.0f},{y1:.0f} Q{mx:.0f},{my:.0f} {x2:.0f},{y2:.0f}" stroke="{TINTA}" stroke-width="{larg + 4:.0f}" '
            f'fill="none" stroke-linecap="round"/>'
            f'<path d="M{x1:.0f},{y1:.0f} Q{mx:.0f},{my:.0f} {x2:.0f},{y2:.0f}" stroke="{casca}" stroke-width="{larg:.0f}" '
            f'fill="none" stroke-linecap="round"/>'
            f'<path d="M{x1:.0f},{y1:.0f} Q{mx:.0f},{my:.0f} {x2:.0f},{y2:.0f}" stroke="url(#hach)" stroke-width="{larg * .6:.0f}" '
            f'fill="none" opacity=".6"/>'
            f'<path d="M{x1:.0f},{y1 - larg * .2:.0f} Q{mx:.0f},{my - larg * .2:.0f} {x2:.0f},{y2 - larg * .2:.0f}" stroke="{p["luz"]}" '
            f'stroke-width="1" fill="none" opacity=".35" stroke-dasharray="6 9"/>')


def _agua(p, rng):
    out = [f'<path d="M0,300 C200,280 300,330 480,312 C660,295 760,330 960,305 L960,350 C760,372 640,340 480,356 '
           f'C300,372 200,330 0,350 Z" fill="#16302e" stroke="{TINTA}" stroke-width="2"/>']
    for i in range(12):
        x = rng.uniform(20, 940)
        out.append(f'<path d="M{x:.0f},{rng.uniform(310, 345):.0f} q8,-3 16,0" stroke="{p["luz"]}" stroke-width="1" fill="none" '
                   f'opacity=".5"/>')
    return out


def _degraus(p, n=7):
    out = []
    for i in range(n):
        y = 150 + i * 14
        recuo = 220 - i * 18
        out.append(f'<rect x="{recuo}" y="{y}" width="{W - 2 * recuo}" height="14" fill="{p["pedra"]}" stroke="{TINTA}" '
                   f'stroke-width="1.5"/>')
        out.append(f'<rect x="{recuo}" y="{y + 9}" width="{W - 2 * recuo}" height="5" fill="url(#hach)" opacity=".7"/>')
    return out


def _decoracao(regiao, variante, p, rng, chefe):
    out = []
    if regiao in (0, 1):
        for x in (110, 850) if not chefe else (90, 250, 710, 870):
            out.append(_coluna(x, rng.uniform(205, 225), rng.uniform(150, 200), p, quebrada=rng.random() < .5, rng=rng))
        out += _escombros(rng, p)
        if variante % 2 == 0:
            out.append(_coluna(60, 520, 90, p, True, rng))
    elif regiao == 2:
        out.append(f'<path d="M150,150 A330,120 0 0 1 810,150" fill="none" stroke="{TINTA}" stroke-width="10"/>'
                   f'<path d="M150,150 A330,120 0 0 1 810,150" fill="none" stroke="{p["pedra"]}" stroke-width="6"/>')
        for k in range(9):
            a = math.pi * (k / 8)
            out.append(f'<line x1="{480 - 330 * math.cos(a):.0f}" y1="{150 - 120 * math.sin(a):.0f}" x2="480" y2="150" '
                       f'stroke="{TINTA}" stroke-width="1" opacity=".5"/>')
        for x in (120, 840):
            out.append(_coluna(x, 215, 170, p, False, rng))
        out += _escombros(rng, p, 10)
        for _ in range(40):
            out.append(f'<circle cx="{rng.uniform(0, W):.0f}" cy="{rng.uniform(0, 140):.0f}" r="{rng.uniform(.6, 1.6):.1f}" '
                       f'fill="{PAPEL}" opacity="{rng.uniform(.3, .8):.2f}"/>')
    elif regiao == 3:
        for _ in range(9 if not chefe else 14):
            if rng.random() < .5:
                x, y = rng.uniform(20, 260), rng.uniform(200, 520)
            else:
                x, y = rng.uniform(700, 940), rng.uniform(190, 330)
            out.append(_cristal(x, y, rng.uniform(60, 170), p, rng))
    elif regiao == 4:
        out += _agua(p, rng) if variante % 2 == 0 or chefe else []
        for _ in range(5 if not chefe else 8):
            out.append(_raiz(rng.uniform(-40, 60), rng.uniform(200, 540), rng.uniform(120, 250), rng.uniform(150, 230),
                             rng.uniform(10, 22), p, rng))
            out.append(_raiz(rng.uniform(900, 1000), rng.uniform(150, 300), rng.uniform(700, 830), rng.uniform(150, 210),
                             rng.uniform(10, 22), p, rng))
    elif regiao == 5:
        out += _degraus(p)
        for x in (150, 810):
            out.append(_coluna(x, 245, 210, p, False, rng))
        out += _escombros(rng, p, 8)
    for x, y in ((210, 180), (750, 180)) if regiao not in (3,) else ():
        out.append(_tocha(x, y, p))
    return out


def _arena_chefe(regiao, p, rng):
    cx, cy = 480, 320
    out = [f'<ellipse cx="{cx}" cy="{cy}" rx="300" ry="120" fill="{p["pedra"]}" stroke="{TINTA}" stroke-width="3"/>',
           f'<ellipse cx="{cx}" cy="{cy}" rx="300" ry="120" fill="url(#cruz)" opacity=".35"/>',
           f'<ellipse cx="{cx}" cy="{cy}" rx="250" ry="96" fill="none" stroke="{p["luz"]}" stroke-width="1.5" opacity=".6"/>']
    if regiao == 1:
        for k in range(16):
            a = 2 * math.pi * k / 16
            x, y = cx + 275 * math.cos(a), cy + 108 * math.sin(a)
            out.append(f'<rect x="{x - 6:.0f}" y="{y - 4:.0f}" width="12" height="8" fill="none" stroke="{p["luz"]}" '
                       f'stroke-width="1.2" opacity=".8" transform="rotate({math.degrees(a):.0f} {x:.0f} {y:.0f})"/>')
    elif regiao == 2:
        out.append(f'<circle cx="480" cy="70" r="48" fill="{p["ceu"]}" stroke="{p["luz"]}" stroke-width="3"/>'
                   f'<circle cx="496" cy="64" r="46" fill="{p["ceu"]}"/>')
        for k in range(12):
            a = 2 * math.pi * k / 12
            out.append(f'<line x1="{cx + 200 * math.cos(a):.0f}" y1="{cy + 78 * math.sin(a):.0f}" x2="{cx + 250 * math.cos(a):.0f}" '
                       f'y2="{cy + 96 * math.sin(a):.0f}" stroke="{p["luz"]}" stroke-width="1.5" opacity=".7"/>')
    elif regiao == 3:
        for k in range(7):
            a = math.pi * (1.05 + 0.9 * k / 6)
            out.append(_cristal(cx + 330 * math.cos(a), cy + 120 * math.sin(a) + 10, 90 + 40 * (k % 3), p, rng))
    elif regiao == 4:
        out.append(f'<ellipse cx="{cx}" cy="{cy}" rx="140" ry="54" fill="#16302e" stroke="{TINTA}" stroke-width="2"/>')
    elif regiao == 5:
        out.append(f'<path d="M380,150 L380,40 Q480,-10 580,40 L580,150 Z" fill="{TINTA}" stroke="{BRONZE}" stroke-width="3"/>'
                   f'<path d="M400,150 L400,55 Q480,15 560,55 L560,150 Z" fill="none" stroke="{BRONZE}" stroke-width="1" opacity=".7"/>'
                   f'<line x1="480" y1="35" x2="480" y2="150" stroke="{BRONZE}" stroke-width="1.5"/>')
    return out


def cenario(regiao: int, variante: int, chefe: bool = False, semente: int = 0) -> str:
    p = PALETA_REGIAO.get(regiao, PALETA_REGIAO[0])
    rng = _r(regiao * 97 + variante * 13 + (500 if chefe else 0) + semente)
    partes = _chao(p, rng)
    partes += _decoracao(regiao, variante, p, rng, chefe)
    if chefe:
        partes += _arena_chefe(regiao, p, rng)
    partes.append(f'<rect y="300" width="{W}" height="240" fill="url(#nevoa)"/>')
    for _ in range(5):
        y = rng.uniform(380, 520)
        partes.append(f'<ellipse cx="{rng.uniform(0, W):.0f}" cy="{y:.0f}" rx="{rng.uniform(120, 260):.0f}" ry="18" '
                      f'fill="{p["nevoa"]}" opacity=".07"><animate attributeName="cx" dur="{rng.uniform(18, 30):.0f}s" '
                      f'values="-100;{W + 100};-100" repeatCount="indefinite"/></ellipse>')
    partes.append(f'<rect width="{W}" height="{H}" fill="url(#vinheta)"/>')
    partes.append(f'<rect width="{W}" height="{H}" filter="url(#papel)" fill="#fff"/>')
    return "".join(partes)


def _cores_juba(visual):
    return JUBA.get((visual or {}).get("juba"), JUBA["dourada"])


def leao_costas(visual=None, escala=1.0) -> str:
    claro, escuro = _cores_juba(visual)
    corpo = "#b8935a"
    mechas = []
    for k in range(30):
        a = 2 * math.pi * k / 30
        r1, r2 = 24 + (k % 2) * 6, 42 + (k % 3) * 3
        x1, y1 = r1 * math.cos(a), -98 + r1 * .85 * math.sin(a)
        x2, y2 = r2 * math.cos(a + .14), -98 + r2 * .85 * math.sin(a + .14)
        mechas.append(f'<path d="M{x1:.0f},{y1:.0f} Q{(x1 + x2) / 2 + 5 * math.cos(a + 1.6):.0f},{(y1 + y2) / 2 + 5 * math.sin(a + 1.6):.0f} '
                      f'{x2:.0f},{y2:.0f}" stroke="{escuro}" stroke-width="2" fill="none" stroke-linecap="round"/>')
    return f'''<g transform="scale({escala})">
<ellipse cx="0" cy="4" rx="66" ry="15" fill="url(#sombra)"/>
<path d="M28,-18 Q70,-4 62,-52 Q58,-68 68,-76" stroke="{TINTA}" stroke-width="7" fill="none" stroke-linecap="round"/>
<path d="M28,-18 Q70,-4 62,-52 Q58,-68 68,-76" stroke="{corpo}" stroke-width="4" fill="none" stroke-linecap="round"/>
<path d="M62,-70 L72,-86 L76,-74 Z" fill="{escuro}" stroke="{TINTA}" stroke-width="2"/>
<path d="M-42,-4 L-38,-34 L-24,-36 L-22,-2 Z M22,-2 L24,-36 L38,-34 L42,-4 Z" fill="{corpo}" stroke="{TINTA}" stroke-width="2.5"/>
<path d="M-38,-6 h14 M24,-6 h14" stroke="{TINTA}" stroke-width="1.5"/>
<ellipse cx="0" cy="-46" rx="44" ry="32" fill="{corpo}" stroke="{TINTA}" stroke-width="3"/>
<path d="M0,-76 Q4,-46 0,-18" stroke="{TINTA}" stroke-width="1.6" fill="none" opacity=".55"/>
<ellipse cx="18" cy="-42" rx="24" ry="24" fill="url(#hach)" opacity=".6"/>
<path d="M-24,-130 L-34,-150 L-14,-138 Z M24,-130 L34,-150 L14,-138 Z" fill="{corpo}" stroke="{TINTA}" stroke-width="2.5"/>
<ellipse cx="0" cy="-98" rx="52" ry="44" fill="{claro}" stroke="{TINTA}" stroke-width="3"/>
<ellipse cx="0" cy="-98" rx="52" ry="44" fill="url(#hachf)" opacity=".28"/>
{"".join(mechas)}
<path d="M0,-98 m-46,6 a46,38 0 0 0 92,0" fill="url(#hach)" opacity=".45"/>
<ellipse cx="0" cy="-104" rx="18" ry="14" fill="{escuro}" opacity=".35"/>
</g>'''


def leao_frente(visual=None, escala=1.0, coroa=None, escuro_extra=None) -> str:
    claro, escuro = _cores_juba(visual)
    if escuro_extra:
        claro, escuro = escuro_extra
    corpo = "#b8935a"
    mechas = []
    for k in range(26):
        a = 2 * math.pi * k / 26
        r1, r2 = 30, 60 + (k % 3) * 6
        mechas.append(f'<path d="M{r1 * math.cos(a):.0f},{-100 + r1 * math.sin(a) * .9:.0f} Q{(r1 + r2) / 2 * math.cos(a + .18):.0f},'
                      f'{-100 + (r1 + r2) / 2 * math.sin(a + .18) * .9:.0f} {r2 * math.cos(a + .1):.0f},{-100 + r2 * math.sin(a + .1) * .9:.0f}" '
                      f'stroke="{escuro}" stroke-width="2.4" fill="none"/>')
    enfeite = ""
    if coroa == "runas":
        enfeite = "".join(f'<rect x="{-30 + i * 14}" y="-176" width="8" height="12" fill="none" stroke="{BRONZE}" stroke-width="2"/>'
                          for i in range(5))
    elif coroa == "eclipse":
        enfeite = (f'<circle cx="0" cy="-170" r="20" fill="none" stroke="{BRONZE}" stroke-width="3"/>'
                   f'<circle cx="7" cy="-172" r="18" fill="{TINTA}"/>')
    elif coroa == "cristal":
        enfeite = "".join(f'<path d="M{x},-150 L{x - 7},-170 L{x},-190 L{x + 7},-170 Z" fill="#86b3b0" stroke="{TINTA}" stroke-width="2"/>'
                          for x in (-30, 0, 30))
    elif coroa == "raizes":
        enfeite = (f'<path d="M-60,-120 Q-90,-160 -60,-190 M60,-120 Q90,-160 60,-190 M-40,-150 Q-30,-185 -10,-195" '
                   f'stroke="#4d3a24" stroke-width="7" fill="none" stroke-linecap="round"/>')
    elif coroa == "portao":
        enfeite = (f'<path d="M-34,-150 L-30,-178 L-16,-162 L0,-186 L16,-162 L30,-178 L34,-150 Z" fill="{BRONZE}" stroke="{TINTA}" stroke-width="2.5"/>'
                   f'<path d="M-18,-112 L-6,-96" stroke="{TINTA}" stroke-width="3"/>')
    return f'''<g transform="scale({escala})">
<ellipse cx="0" cy="4" rx="76" ry="18" fill="url(#sombra)"/>
<path d="M-40,0 L-36,-50 L-18,-52 L-20,0 Z M20,0 L18,-52 L36,-50 L40,0 Z" fill="{corpo}" stroke="{TINTA}" stroke-width="2.5"/>
<path d="M-24,0 l-4,4 h14 Z M24,0 l4,4 h-14 Z" fill="{TINTA}"/>
<ellipse cx="0" cy="-60" rx="40" ry="34" fill="{corpo}" stroke="{TINTA}" stroke-width="3"/>
<ellipse cx="12" cy="-56" rx="26" ry="26" fill="url(#hach)" opacity=".5"/>
<ellipse cx="0" cy="-100" rx="66" ry="58" fill="{claro}" stroke="{TINTA}" stroke-width="3"/>
{"".join(mechas)}
<ellipse cx="18" cy="-96" rx="44" ry="44" fill="url(#hach)" opacity=".45"/>
<path d="M-30,-112 Q-30,-140 0,-142 Q30,-140 30,-112 L24,-84 Q0,-68 -24,-84 Z" fill="{corpo}" stroke="{TINTA}" stroke-width="3"/>
<path d="M4,-140 Q30,-138 30,-112 L24,-84 Q14,-78 4,-76 Z" fill="url(#hachf)" opacity=".6"/>
<path d="M-20,-114 L-8,-110 M20,-114 L8,-110" stroke="{TINTA}" stroke-width="3" stroke-linecap="round"/>
<circle cx="-14" cy="-110" r="2.2" fill="#e6c36a"/><circle cx="14" cy="-110" r="2.2" fill="#e6c36a"/>
<path d="M-8,-96 L8,-96 L0,-88 Z" fill="{TINTA}"/>
<path d="M0,-88 L0,-82 M-10,-80 Q0,-76 10,-80" stroke="{TINTA}" stroke-width="2" fill="none"/>
<path d="M-28,-136 L-40,-156 L-18,-146 Z M28,-136 L40,-156 L18,-146 Z" fill="{corpo}" stroke="{TINTA}" stroke-width="2.5"/>
{enfeite}
</g>'''


def _olhos(x, y, sep, cor="#d9b45a"):
    return (f'<circle cx="{x - sep}" cy="{y}" r="2.6" fill="{cor}"/><circle cx="{x + sep}" cy="{y}" r="2.6" fill="{cor}"/>')


def criatura(forma: str, escala: float = 1.0, tom: str = "#6b5a46") -> str:
    t = tom
    s = f'<ellipse cx="0" cy="4" rx="70" ry="16" fill="url(#sombra)"/>'
    if forma == "canideo":
        g = (f'<path d="M-30,0 L-28,-40 M30,0 L28,-40 M-14,0 L-14,-36 M14,0 L14,-36" stroke="{TINTA}" stroke-width="9" stroke-linecap="round"/>'
             f'<path d="M-30,0 L-28,-40 M30,0 L28,-40 M-14,0 L-14,-36 M14,0 L14,-36" stroke="{t}" stroke-width="5" stroke-linecap="round"/>'
             f'<ellipse cx="0" cy="-52" rx="40" ry="26" fill="{t}" stroke="{TINTA}" stroke-width="3"/>'
             f'<ellipse cx="10" cy="-48" rx="26" ry="18" fill="url(#hach)" opacity=".55"/>'
             f'<circle cx="-8" cy="-50" r="3" fill="{TINTA}" opacity=".6"/><circle cx="12" cy="-58" r="3" fill="{TINTA}" opacity=".6"/>'
             f'<path d="M-22,-70 L-34,-104 L-14,-84 Q0,-90 14,-84 L34,-104 L22,-70 Q24,-52 0,-40 Q-24,-52 -22,-70 Z" fill="{t}" stroke="{TINTA}" stroke-width="3"/>'
             f'<path d="M-10,-58 L0,-44 L10,-58" fill="{TINTA}"/>' + _olhos(0, -72, 9, "#d24a2a"))
    elif forma == "javali":
        g = (f'<ellipse cx="0" cy="-44" rx="56" ry="36" fill="{t}" stroke="{TINTA}" stroke-width="3"/>'
             f'<ellipse cx="14" cy="-40" rx="38" ry="26" fill="url(#cruz)" opacity=".5"/>'
             f'<path d="M-40,-6 v-14 M40,-6 v-14 M-18,-4 v-12 M18,-4 v-12" stroke="{TINTA}" stroke-width="8" stroke-linecap="round"/>'
             f'<path d="M-26,-66 Q0,-86 26,-66 L20,-36 Q0,-26 -20,-36 Z" fill="{t}" stroke="{TINTA}" stroke-width="3"/>'
             f'<ellipse cx="0" cy="-38" rx="12" ry="8" fill="#8a6b52" stroke="{TINTA}" stroke-width="2"/>'
             f'<path d="M-12,-36 Q-26,-40 -24,-56 M12,-36 Q26,-40 24,-56" stroke="{PAPEL}" stroke-width="4" fill="none" stroke-linecap="round"/>'
             f'<path d="M-30,-78 L-40,-92 L-22,-80 M30,-78 L40,-92 L22,-80" stroke="{TINTA}" stroke-width="3" fill="{t}"/>'
             + _olhos(0, -58, 10, "#d24a2a"))
    elif forma == "ave":
        g = (f'<path d="M0,-40 L-90,-78 L-70,-60 L-96,-58 L-60,-46 L-80,-36 Z" fill="{t}" stroke="{TINTA}" stroke-width="2.5"/>'
             f'<path d="M0,-40 L90,-78 L70,-60 L96,-58 L60,-46 L80,-36 Z" fill="{t}" stroke="{TINTA}" stroke-width="2.5"/>'
             f'<path d="M0,-40 L90,-78 L70,-60 L96,-58 L60,-46 L80,-36 Z" fill="url(#hach)" opacity=".6"/>'
             f'<ellipse cx="0" cy="-48" rx="20" ry="30" fill="{t}" stroke="{TINTA}" stroke-width="3"/>'
             f'<circle cx="0" cy="-86" r="15" fill="{t}" stroke="{TINTA}" stroke-width="3"/>'
             f'<path d="M-5,-82 L0,-66 L5,-82 Z" fill="#c9a96a" stroke="{TINTA}" stroke-width="1.5"/>'
             f'<path d="M-8,-12 v-8 M8,-12 v-8" stroke="{TINTA}" stroke-width="4"/>' + _olhos(0, -90, 6, "#e0c060"))
    elif forma == "escorpiao":
        g = (''.join(f'<path d="M{sx * 20},-30 Q{sx * 50},-{36 - k * 8} {sx * 64},-{4 + k * 6}" stroke="{TINTA}" stroke-width="4" fill="none"/>'
                     for sx in (-1, 1) for k in range(3))
             + f'<ellipse cx="0" cy="-34" rx="28" ry="22" fill="{t}" stroke="{TINTA}" stroke-width="3"/>'
             f'<path d="M0,-52 Q-10,-90 10,-110 Q34,-128 20,-140" stroke="{TINTA}" stroke-width="12" fill="none" stroke-linecap="round"/>'
             f'<path d="M0,-52 Q-10,-90 10,-110 Q34,-128 20,-140" stroke="{t}" stroke-width="8" fill="none" stroke-linecap="round"/>'
             f'<path d="M20,-140 L8,-150 L26,-146 Z" fill="#c9a96a" stroke="{TINTA}" stroke-width="2"/>'
             f'<path d="M-24,-40 L-56,-64 L-50,-48 L-64,-56 Z M24,-40 L56,-64 L50,-48 L64,-56 Z" fill="{t}" stroke="{TINTA}" stroke-width="2.5"/>'
             + _olhos(0, -40, 6, "#e0c060"))
    elif forma == "primata":
        g = (f'<path d="M-30,0 L-26,-34 M30,0 L26,-34" stroke="{TINTA}" stroke-width="12" stroke-linecap="round"/>'
             f'<path d="M-40,-56 L-58,-6 M40,-56 L58,-6" stroke="{TINTA}" stroke-width="14" stroke-linecap="round"/>'
             f'<path d="M-40,-56 L-58,-6 M40,-56 L58,-6" stroke="{t}" stroke-width="9" stroke-linecap="round"/>'
             f'<ellipse cx="0" cy="-52" rx="38" ry="36" fill="{t}" stroke="{TINTA}" stroke-width="3"/>'
             f'<ellipse cx="12" cy="-48" rx="24" ry="28" fill="url(#hach)" opacity=".5"/>'
             f'<ellipse cx="0" cy="-100" rx="26" ry="24" fill="{t}" stroke="{TINTA}" stroke-width="3"/>'
             f'<path d="M-14,-96 Q0,-80 14,-96 L10,-84 Q0,-78 -10,-84 Z" fill="#9a6a5a" stroke="{TINTA}" stroke-width="2"/>'
             + _olhos(0, -106, 8, "#e0a040"))
    elif forma == "serpente":
        g = (f'<path d="M-70,-6 Q-40,-30 -10,-10 Q20,10 40,-20 Q56,-50 20,-70 Q-6,-82 4,-110" stroke="{TINTA}" stroke-width="22" fill="none" stroke-linecap="round"/>'
             f'<path d="M-70,-6 Q-40,-30 -10,-10 Q20,10 40,-20 Q56,-50 20,-70 Q-6,-82 4,-110" stroke="{t}" stroke-width="16" fill="none" stroke-linecap="round"/>'
             f'<path d="M-70,-6 Q-40,-30 -10,-10 Q20,10 40,-20 Q56,-50 20,-70 Q-6,-82 4,-110" stroke="{PAPEL}" stroke-width="2" fill="none" stroke-dasharray="3 7" opacity=".5"/>'
             f'<path d="M-12,-118 Q4,-136 20,-118 L12,-102 Q4,-98 -4,-102 Z" fill="{t}" stroke="{TINTA}" stroke-width="3"/>'
             f'<path d="M4,-100 l-3,10 M4,-100 l3,10" stroke="#b4462a" stroke-width="1.5"/>' + _olhos(4, -114, 6, "#e0c060"))
    elif forma == "inseto":
        g = (f'<path d="M0,-50 Q-80,-120 -96,-60 Q-80,-30 0,-50 Z" fill="{t}" stroke="{TINTA}" stroke-width="2.5" opacity=".9"/>'
             f'<path d="M0,-50 Q80,-120 96,-60 Q80,-30 0,-50 Z" fill="{t}" stroke="{TINTA}" stroke-width="2.5" opacity=".9"/>'
             f'<path d="M0,-50 Q-60,-100 -80,-64 M0,-50 Q60,-100 80,-64" stroke="{PAPEL}" stroke-width="1" fill="none" opacity=".5"/>'
             f'<ellipse cx="0" cy="-40" rx="12" ry="34" fill="{t}" stroke="{TINTA}" stroke-width="3"/>'
             f'<path d="M-20,-30 L-34,-6 M20,-30 L34,-6 M-18,-50 L-44,-30 M18,-50 L44,-30" stroke="{TINTA}" stroke-width="3"/>'
             f'<circle cx="0" cy="-82" r="12" fill="{t}" stroke="{TINTA}" stroke-width="3"/>'
             f'<path d="M-4,-92 Q-14,-116 -24,-114 M4,-92 Q14,-116 24,-114" stroke="{TINTA}" stroke-width="2" fill="none"/>'
             + _olhos(0, -84, 5, "#9fd6cf"))
    elif forma == "felino":
        g = (f'<path d="M-30,0 L-28,-40 M30,0 L28,-40 M-14,0 L-14,-36 M14,0 L14,-36" stroke="{TINTA}" stroke-width="10" stroke-linecap="round"/>'
             f'<path d="M-30,0 L-28,-40 M30,0 L28,-40 M-14,0 L-14,-36 M14,0 L14,-36" stroke="{t}" stroke-width="6" stroke-linecap="round"/>'
             f'<ellipse cx="0" cy="-54" rx="42" ry="26" fill="{t}" stroke="{TINTA}" stroke-width="3"/>'
             f'<ellipse cx="12" cy="-50" rx="28" ry="18" fill="url(#hach)" opacity=".55"/>'
             f'<path d="M-24,-74 Q-24,-100 0,-102 Q24,-100 24,-74 L18,-56 Q0,-46 -18,-56 Z" fill="{t}" stroke="{TINTA}" stroke-width="3"/>'
             f'<path d="M-22,-96 L-30,-112 L-12,-100 Z M22,-96 L30,-112 L12,-100 Z" fill="{t}" stroke="{TINTA}" stroke-width="2.5"/>'
             f'<path d="M-6,-66 L6,-66 L0,-60 Z" fill="{TINTA}"/>' + _olhos(0, -80, 9, "#e0c060"))
    elif forma == "crocodilo":
        g = (f'<path d="M0,-30 L0,-140" stroke="{TINTA}" stroke-width="2"/>'
             f'<path d="M-30,-10 Q-36,-60 -18,-96 L-12,-150 Q0,-160 12,-150 L18,-96 Q36,-60 30,-10 Q0,6 -30,-10 Z" fill="{t}" stroke="{TINTA}" stroke-width="3"/>'
             + ''.join(f'<path d="M-{14 - k},-{30 + k * 14} h{28 - 2 * k}" stroke="{TINTA}" stroke-width="1.5"/>' for k in range(7))
             + f'<path d="M-30,-10 Q-36,-60 -18,-96 L-12,-150 Q0,-160 12,-150 L18,-96 Q36,-60 30,-10 Z" fill="url(#cruz)" opacity=".45"/>'
             f'<path d="M-44,-20 L-30,-30 M44,-20 L30,-30 M-40,-70 L-26,-64 M40,-70 L26,-64" stroke="{TINTA}" stroke-width="8" stroke-linecap="round"/>'
             + _olhos(0, -112, 12, "#d6c05a"))
    elif forma == "bovino":
        g = (f'<path d="M-40,0 v-30 M40,0 v-30 M-18,0 v-26 M18,0 v-26" stroke="{TINTA}" stroke-width="12" stroke-linecap="round"/>'
             f'<ellipse cx="0" cy="-52" rx="58" ry="38" fill="{t}" stroke="{TINTA}" stroke-width="3"/>'
             f'<ellipse cx="16" cy="-48" rx="38" ry="28" fill="url(#cruz)" opacity=".5"/>'
             f'<path d="M-26,-74 Q0,-96 26,-74 L20,-40 Q0,-30 -20,-40 Z" fill="{t}" stroke="{TINTA}" stroke-width="3"/>'
             f'<path d="M-26,-80 Q-60,-86 -64,-110 Q-46,-94 -22,-92 M26,-80 Q60,-86 64,-110 Q46,-94 22,-92" fill="{PAPEL}" stroke="{TINTA}" stroke-width="2.5"/>'
             f'<path d="M0,-50 L0,-66 L6,-58 Z" fill="{PAPEL}" stroke="{TINTA}" stroke-width="1.5"/>' + _olhos(0, -70, 12, "#d24a2a"))
    elif forma == "elefante":
        g = (f'<path d="M-44,0 v-36 M44,0 v-36 M-20,0 v-32 M20,0 v-32" stroke="{TINTA}" stroke-width="18" stroke-linecap="round"/>'
             f'<path d="M-44,0 v-36 M44,0 v-36 M-20,0 v-32 M20,0 v-32" stroke="{t}" stroke-width="13" stroke-linecap="round"/>'
             f'<ellipse cx="0" cy="-66" rx="66" ry="46" fill="{t}" stroke="{TINTA}" stroke-width="3"/>'
             f'<path d="M-30,-100 Q-100,-120 -90,-60 Q-70,-40 -34,-70 Z M30,-100 Q100,-120 90,-60 Q70,-40 34,-70 Z" fill="{t}" stroke="{TINTA}" stroke-width="3"/>'
             f'<path d="M30,-100 Q100,-120 90,-60 Q70,-40 34,-70 Z" fill="url(#hach)" opacity=".5"/>'
             f'<ellipse cx="0" cy="-96" rx="32" ry="28" fill="{t}" stroke="{TINTA}" stroke-width="3"/>'
             f'<path d="M0,-80 Q-6,-40 8,-20 Q16,-10 8,-6" stroke="{TINTA}" stroke-width="16" fill="none" stroke-linecap="round"/>'
             f'<path d="M0,-80 Q-6,-40 8,-20 Q16,-10 8,-6" stroke="{t}" stroke-width="11" fill="none" stroke-linecap="round"/>'
             f'<path d="M-14,-78 Q-30,-60 -26,-40 M14,-78 Q30,-60 26,-40" stroke="{PAPEL}" stroke-width="5" fill="none" stroke-linecap="round"/>'
             + _olhos(0, -102, 12, "#d6c05a"))
    else:
        g = leao_frente(None, 1.0)
    return f'<g transform="scale({escala})">{s}{g}</g>'


TOM_FORMA = {"canideo": "#7a6650", "javali": "#5e4a3a", "ave": "#4a4038", "escorpiao": "#7a5a32", "primata": "#6a5a4a",
             "serpente": "#4d6a62", "inseto": "#6a5f80", "felino": "#3e3830", "crocodilo": "#4a5a40", "bovino": "#4a3a30",
             "elefante": "#6e6a62"}

CHEFE_VISUAL = {
    "otoniel": ("runas", ("#6a5a40", "#2a2216")),
    "rogerio": ("eclipse", ("#3e4660", "#1a1e2c")),
    "luan": ("cristal", ("#5a8a86", "#24403e")),
    "josinaldo": ("raizes", ("#5a4a30", "#2a2014")),
    "eder": ("portao", ("#2a2220", "#0e0a08")),
}


def sprite_inimigo(inimigo: dict) -> str:
    if inimigo.get("forma") == "chefe":
        coroa, cores = CHEFE_VISUAL.get(inimigo.get("id"), (None, None))
        return leao_frente(None, 1.25, coroa, cores)
    if inimigo.get("eco") or inimigo.get("forma") == "leao":
        return leao_frente(inimigo.get("visual"), 1.0)
    return criatura(inimigo.get("forma", "canideo"), 1.0, TOM_FORMA.get(inimigo.get("forma"), "#6b5a46"))


def retrato(forma: str, ident: str | None = None, tamanho: int = 64, visual=None) -> str:
    if forma == "chefe":
        coroa, cores = CHEFE_VISUAL.get(ident, (None, None))
        g = leao_frente(None, 1.0, coroa, cores)
        vb = "-90 -205 180 215"
    elif forma == "leao":
        g = leao_frente(visual, 1.0)
        vb = "-90 -180 180 190"
    elif forma == "jeff":
        g = leao_frente({"juba": "caramelo"}, 1.0) + '<path d="M8,-118 L24,-104 M24,-118 L8,-104" stroke="#16110c" stroke-width="3"/>'
        vb = "-90 -180 180 190"
    else:
        g = criatura(forma, 1.0, TOM_FORMA.get(forma, "#6b5a46"))
        vb = "-100 -160 200 170"
    return (f'<svg width="{tamanho}" height="{tamanho}" viewBox="{vb}" aria-hidden="true">{defs("r")}'
            f'{g.replace("url(#", "url(#").replace("#hach)", "#hachr)").replace("#hachf)", "#hachfr)").replace("#cruz)", "#cruzr)").replace("#sombra)", "#sombrar)")}</svg>')


def cena(regiao: int, variante: int, chefe: bool, inimigo: dict, visual_jogador=None, semente: int = 0) -> str:
    if inimigo.get("forma") == "chefe":
        escala, y = .8, 335
    elif inimigo.get("forma") == "leao" or inimigo.get("eco"):
        escala, y = .95, 320
    else:
        escala, y = 1.3, 300
    return (f'<svg viewBox="0 0 {W} {H}" preserveAspectRatio="xMidYMid slice" class="mf-cena" role="img" '
            f'aria-label="Cenário da luta">{defs()}{cenario(regiao, variante, chefe, semente)}'
            f'<g id="mf-inimigo" transform="translate(480,{y})"><g class="mf-corpo">'
            f'<g transform="scale({escala})">{sprite_inimigo(inimigo)}</g></g></g>'
            f'<g id="mf-jogador" transform="translate(720,478)"><g class="mf-corpo">{leao_costas(visual_jogador, .9)}</g></g>'
            f'</svg>')
