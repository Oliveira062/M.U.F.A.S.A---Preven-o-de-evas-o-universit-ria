import html
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as componentes

import arena_visual as av
import cliente
import ui

_componente = componentes.declare_component(
    "arena_savana", path=str(Path(__file__).resolve().parent.parent / "componentes" / "arena"))

BASE_ALUNO = "/api/v1/aluno/arena"
BASE_DEMO = "/api/v1/arena/demonstracao"

TIPOS = {"corte": ["Corte", "⟋"], "impacto": ["Impacto", "◉"], "perfuracao": ["Perfuração", "➶"],
         "sol": ["Sol", "☀"], "agua": ["Água", "≈"], "vento": ["Vento", "༄"]}
ATRIBUTOS = [("vida", "Vida"), ("mana", "Mana"), ("ataque", "Ataque"), ("defesa", "Defesa"),
             ("agilidade", "Agilidade"), ("foco", "Foco")]
BASICAS = {"atacar": "Golpe com o tipo da sua arma. Acertar o tempo enche o ímpeto mais rápido.",
           "defender": "Segura o próximo golpe com mais firmeza e recupera 12 de mana.",
           "observar": "Estuda o inimigo: revela fraqueza e resistências nesta rodada."}
CHEFES_NOME = {"Otoniel": "otoniel", "Rogério": "rogerio", "Luan": "luan", "Josinaldo": "josinaldo", "Eder": "eder"}
SITUACAO = {"vencida": "Vencida", "disponivel": "Disponível", "bloqueada": "Bloqueada", "preparando": "Preparando"}


FUNDO_HISTORIA = {"regiao1": "r1/fundo_trilha1.webp", "antes1": "r1/fundo_chefe.webp", "chefe1": "r1/fundo_chefe.webp"}


def _css():
    c = ui.COR
    ui.css(f"""
    .mf-site-rodape {{ font-size:9.5px !important; line-height:13px !important; opacity:.5; margin-top:56px !important; }}
    .mf-site-rodape .mf-equipe {{ font-size:9px !important; }}
    .mf-ar-jeff {{ display:flex; gap:14px; align-items:center; padding:12px 16px; border-radius:12px;
      background:#1d1610; border:1px solid #4d3a24; color:#e8dcc4; font-family:"Palatino Linotype","Book Antiqua",Palatino,Georgia,serif; }}
    .mf-ar-jeff b {{ color:#f2c46a; font-weight:normal; letter-spacing:.04em; }}
    .mf-ar-jeff p {{ margin:2px 0 0; font-size:14.5px; line-height:1.5; }}
    .mf-ar-numeros {{ display:flex; gap:10px; flex-wrap:wrap; margin:10px 0 4px; }}
    .mf-ar-num {{ padding:6px 12px; border-radius:10px; background:{c['creamSoft']}; border:1px solid {c['line']}; color:{c['text']}; font-size:13px; }}
    .mf-ar-num b {{ font-size:15px; color:{c['deep']}; }}
    .mf-ar-ficha {{ padding:10px 12px; border:1px solid {c['line']}; border-radius:10px; background:{c['bg']}; color:{c['text']}; margin-bottom:8px; }}
    .mf-ar-ficha small {{ color:{c['text2']}; }}
    .mf-ar-best {{ display:flex; gap:12px; align-items:flex-start; padding:10px 12px; border:1px solid {c['line']}; border-radius:10px;
      background:{c['bg']}; margin-bottom:8px; color:{c['text']}; }}
    .mf-ar-best .ret {{ flex:0 0 64px; height:64px; background:#1d1610; border-radius:8px; display:grid; place-items:center; }}
    .mf-ar-best.oculto {{ opacity:.6; }}
    .mf-ar-best p {{ margin:3px 0 0; font-size:13.5px; line-height:1.45; color:{c['text2']}; }}
    """)


def _retratos(nomes=(), formas=()):
    out = {}
    for quem in nomes:
        if quem == "Jeff":
            out[quem] = av.retrato("jeff", None, 112)
        elif quem in CHEFES_NOME:
            out[quem] = av.retrato("chefe", CHEFES_NOME[quem], 112)
        else:
            out[quem] = av.retrato("leao", None, 112)
    for ident, forma in formas:
        out[ident] = av.retrato(forma, ident, 46)
    return out


def _tela(modo: str, id_tela: str, **dados):
    return _componente(modo=modo, tipos=TIPOS, key=f"arena_{modo}_{id_tela}", default=None, **dados)


def _novo(valor) -> bool:
    if not valor or not isinstance(valor, dict):
        return False
    if valor.get("n") == st.session_state.get("arena_n"):
        return False
    st.session_state["arena_n"] = valor.get("n")
    return True


def _chamar(metodo, caminho, **kw):
    try:
        return cliente.chamar(metodo, caminho, **kw)
    except cliente.ErroAPI as erro:
        if erro.status in (403, 409, 422, 404):
            st.session_state["arena_aviso"] = erro.mensagem
            return None
        raise


def _aviso():
    msg = st.session_state.pop("arena_aviso", None)
    if msg:
        ui.aviso("Arena", msg, "info")


def _jeff(texto: str):
    st.markdown(f'<div class="mf-ar-jeff">{av.retrato("jeff", None, 58)}<div><b>Jeff, o batedor</b>'
                f'<p>{html.escape(texto)}</p></div></div>', unsafe_allow_html=True)


def _descricoes(estado):
    out = dict(BASICAS)
    for c in estado.get("classes", []):
        for h in c["habilidades"] + [c["maxima"]]:
            out[h["id"]] = h.get("texto", "")
    return out


def _classe_nome(estado, classe):
    return next((c["nome"] for c in estado.get("classes", []) if c["id"] == classe), "")


def _cena(luta):
    extra = luta.get("extra") or {}
    ini = luta["inimigo"]
    if luta["tipo"] == "duelo":
        return av.cena(0, extra.get("cenario", 0), False, ini, luta["jogador"].get("visual"))
    regiao, etapa = extra.get("regiao") or ini.get("regiao") or 1, extra.get("etapa") or ini.get("etapa") or 1
    return av.cena(regiao, (etapa - 1 + extra.get("cenario", 0)) % 4, etapa == 5, ini, luta["jogador"].get("visual"))


def _arena_3d(luta):
    extra = luta.get("extra") or {}
    ini = luta["inimigo"]
    if luta["tipo"] == "duelo":
        return None
    regiao, etapa = extra.get("regiao") or ini.get("regiao") or 1, extra.get("etapa") or ini.get("etapa") or 1
    if regiao != 1:
        return None
    chefe = etapa == 5 and ini.get("id") == "otoniel"
    return {"pasta": "r1", "fundo": "chefe" if etapa == 5 else f"trilha{(etapa - 1 + extra.get('cenario', 0)) % 4 + 1}",
            "chefe": chefe, "musica": "otoniel.ogg" if chefe else None}


def _historia(chave: str, titulo: str, falas: list, depois: str | None = None, marcar: bool = True):
    st.session_state["arena_historia"] = {"chave": chave, "titulo": titulo, "falas": falas, "depois": depois,
                                          "marcar": marcar}


def _mostrar_historia(base: str) -> bool:
    h = st.session_state.get("arena_historia")
    if not h:
        return False
    nomes = {f["quem"] for f in h["falas"]}
    valor = _tela("historia", h["chave"], chave=h["chave"], titulo=h["titulo"], falas=h["falas"],
                  retratos=_retratos(nomes), fundo=FUNDO_HISTORIA.get(h["chave"]))
    if _novo(valor) and valor.get("tipo") == "historia_fim":
        st.session_state.pop("arena_historia", None)
        if h.get("marcar") and base == BASE_ALUNO:
            _chamar("POST", f"{base}/historias", json={"chave": h["chave"]})
        if h.get("depois") == "luta":
            st.session_state["arena_em_luta"] = True
        st.rerun()
    return True


def _luta(estado, base: str):
    luta = st.session_state.get("arena_luta") or estado.get("luta_ativa")
    if not luta:
        st.session_state.pop("arena_em_luta", None)
        return False
    ev = st.session_state.get("arena_ev") or {}
    j = luta["jogador"]
    arena3d = _arena_3d(luta)
    cena = (("" if arena3d["chefe"] else av.camada_3d(luta["inimigo"])) if arena3d else _cena(luta))
    valor = _tela("luta", "palco", luta=luta, cena=cena, arena3d=arena3d, eventos=ev.get("eventos", []), lote=ev.get("lote"),
                  recompensas=[{"texto": ("Novo item: " if r["tipo"] == "item" else "Conquista: ") + r["nome"]}
                               for r in ev.get("recompensas", [])],
                  automatico=bool(estado.get("tempo_automatico")), descricoes=_descricoes(estado),
                  classe_nome=_classe_nome(estado, j.get("classe")),
                  titulo_vitoria="Mestre vencido" if luta["inimigo"].get("forma") == "chefe" else "Vitória")
    if _novo(valor):
        if valor.get("tipo") == "acao":
            r = _chamar("POST", f"{base}/lutas/acao", json={"acao": valor["acao"], "tempo_ataque": valor.get("ta") or "bom",
                                                             "tempo_defesa": valor.get("td") or "bom"})
            if r:
                st.session_state["arena_luta"] = r["luta"]
                st.session_state["arena_ev"] = {"lote": valor["n"], "eventos": r["eventos"],
                                                "recompensas": r.get("recompensas", [])}
            st.rerun()
        if valor.get("tipo") == "continuar":
            _encerrar_luta(luta, base)
            st.rerun()
    if not luta.get("fim"):
        _, col = st.columns([5, 1])
        with col:
            if st.button("Abandonar", key="arena_desistir", help="Sai da luta. Conta como derrota, sem perder nada."):
                _chamar("POST", f"{base}/lutas/desistir")
                for k in ("arena_luta", "arena_ev", "arena_em_luta"):
                    st.session_state.pop(k, None)
                st.rerun()
    return True


def _encerrar_luta(luta, base):
    extra = luta.get("extra") or {}
    for k in ("arena_luta", "arena_ev", "arena_em_luta"):
        st.session_state.pop(k, None)
    regiao = extra.get("regiao") or luta["inimigo"].get("regiao")
    if luta.get("fim") == "vitoria" and extra.get("falas_depois"):
        falas = list(extra["falas_depois"]) + list(extra.get("falas_final") or [])
        _historia(f"chefe{regiao}", luta["inimigo"]["nome"], falas, marcar=base == BASE_ALUNO)


def _comecar(base, estado, corpo, regiao=None, etapa=None):
    vistas = set(estado.get("historias_vistas") or [])
    r = _chamar("POST", f"{base}/lutas", json=corpo)
    if not r:
        return
    luta = r["luta"]
    st.session_state["arena_luta"] = luta
    st.session_state.pop("arena_ev", None)
    st.session_state["arena_em_luta"] = True
    if regiao and base == BASE_ALUNO and f"regiao{regiao}" not in vistas and etapa == 1:
        cronica = [f for f in estado.get("cronicas", []) if f["chave"] == f"regiao{regiao}"]
        if cronica:
            _historia(f"regiao{regiao}", cronica[0]["titulo"], cronica[0]["falas"], "luta")
            return
    falas = (luta.get("extra") or {}).get("falas_antes") or []
    if etapa == 5 and falas and (base == BASE_DEMO or f"antes{regiao}" not in vistas):
        _historia(f"antes{regiao}", luta["inimigo"]["nome"], falas, "luta", marcar=base == BASE_ALUNO)


def _mapa(estado, base, corpo_extra=None):
    formas = [(e["id"], e["forma"]) for r in estado["regioes"] for e in r["etapas"]]
    valor = _tela("mapa", "trilha", regioes=estado["regioes"], retratos=_retratos(formas=formas),
                  demonstracao=bool(estado.get("demonstracao")))
    if _novo(valor) and valor.get("tipo") == "etapa":
        corpo = {"regiao": valor["regiao"], "etapa": valor["etapa"]}
        corpo.update(corpo_extra or {"tipo": "campanha"})
        _comecar(base, estado, corpo, valor["regiao"], valor["etapa"])
        st.rerun()


def _montagem(estado):
    mont = estado.get("montagem") or {}
    classes = {c["id"]: c for c in estado["classes"]}
    ids = list(classes)
    classe = st.selectbox("Classe", ids, index=ids.index(mont.get("classe")) if mont.get("classe") in ids else 0,
                          format_func=lambda k: classes[k]["nome"], key="ar_classe")
    c = classes[classe]
    st.caption(c["texto"])
    hab_ids = [h["id"] for h in c["habilidades"]]
    nomes_hab = {h["id"]: f'{h["nome"]} · {h.get("custo", 0)} mana' for h in c["habilidades"]}
    atuais = [h for h in mont.get("habilidades", []) if h in hab_ids] or hab_ids[:3]
    escolhidas = st.multiselect("Três habilidades para levar", hab_ids, default=atuais[:3], max_selections=3,
                                format_func=lambda k: nomes_hab[k], key=f"ar_hab_{classe}")
    st.caption(f'Máxima da classe: **{c["maxima"]["nome"]}**. {c["maxima"].get("texto", "")}')
    st.markdown(f"**Atributos** · {estado['pontos']} pontos ganhos com o XP da Jornada")
    cols = st.columns(3)
    distrib = {}
    base_attr = mont.get("atributos") or {}
    for i, (k, rot) in enumerate(ATRIBUTOS):
        with cols[i % 3]:
            distrib[k] = st.number_input(rot, 0, estado["pontos"], int(base_attr.get(k, 0)), key=f"ar_at_{k}")
    livres = estado["pontos"] - sum(distrib.values())
    if livres < 0:
        st.error(f"Você distribuiu {-livres} ponto(s) a mais do que tem.")
    else:
        st.caption(f"Pontos livres: {livres}. Atributos só valem na trilha e contra os Mestres; no Círculo de Duelo "
                   "todos lutam com a mesma base.")
    st.markdown("**Equipamento**")
    equip = {}
    cols = st.columns(5)
    atual_eq = mont.get("equipamento") or {}
    for i, (espaco, info) in enumerate(estado["catalogo"].items()):
        lib = [it for it in info["itens"] if it["liberado"]]
        opcoes = [it["id"] for it in lib]
        nomes = {it["id"]: it["nome"] for it in info["itens"]}
        with cols[i]:
            idx = opcoes.index(atual_eq.get(espaco)) if atual_eq.get(espaco) in opcoes else 0
            equip[espaco] = st.selectbox(info["nome"], opcoes, index=idx, format_func=lambda k, n=nomes: n[k],
                                         key=f"ar_eq_{espaco}")
            item = next(it for it in info["itens"] if it["id"] == equip[espaco])
            st.caption(item["texto"])
    with st.expander("Itens ainda trancados"):
        for espaco, info in estado["catalogo"].items():
            for it in info["itens"]:
                if not it["liberado"]:
                    st.markdown(f"- **{it['nome']}** ({info['nome'].lower()}): {it['texto']} "
                                f"<small>· {html.escape(it.get('requisito') or '')}</small>", unsafe_allow_html=True)
    if st.button("Salvar montagem", type="primary", key="ar_salvar", disabled=livres < 0 or len(escolhidas) != 3):
        corpo = {"classe": classe, "atributos": distrib, "equipamento": equip, "habilidades": escolhidas}
        if _chamar("PUT", f"{BASE_ALUNO}/montagem", json=corpo) is not None:
            st.toast("Montagem salva.")
            st.rerun()
    if estado.get("atributos"):
        a = estado["atributos"]
        st.caption("Na trilha: " + " · ".join(f"{rot} {a.get(k, 0)}" for k, rot in ATRIBUTOS))


def _duelo(estado):
    st.markdown("Duelos contra **ecos**: cópias controladas pelo sistema da montagem de outros estudantes que "
                "aceitaram ser desafiados. Ninguém precisa estar on-line, e todos lutam com os mesmos atributos: "
                "vence a montagem e a leitura da luta.")
    st.caption(f"Seu histórico: {estado['duelos']['vitorias']} vitórias em {estado['duelos']['total']} duelos.")
    lista = _chamar("GET", f"{BASE_ALUNO}/ecos") or []
    if isinstance(lista, dict):
        lista = lista.get("ecos", [])
    cols = st.columns(2)
    for i, eco in enumerate(lista):
        with cols[i % 2]:
            st.markdown(f'<div class="mf-ar-best">{av.retrato("leao", None, 56, eco.get("visual"))}<div>'
                        f'<b>{html.escape(eco["nome"])}</b><p>{html.escape(eco["classe"])} · '
                        f'{"montagem de estudante" if eco.get("de_aluno") else "eco do sistema"}</p></div></div>',
                        unsafe_allow_html=True)
            if st.button("Desafiar", key=f"ar_eco_{i}"):
                _comecar(BASE_ALUNO, estado, {"tipo": "duelo", "eco": eco["ref"]})
                st.rerun()


def _bestiario(estado):
    for b in estado.get("bestiario", []):
        conhecido = b.get("texto") is not None
        forma = "chefe" if b["chefe"] else b["forma"]
        ret = av.retrato(forma, b["id"], 60)
        if not conhecido:
            ret = f'<span style="filter:brightness(0);opacity:.55">{ret}</span>'
        texto = (f"<p>{html.escape(b['texto'])}</p><p><i>{html.escape(b.get('traco') or '')}</i>"
                 + (f" · fraco a {TIPOS[b['fraqueza']][1]} {TIPOS[b['fraqueza']][0].lower()}" if b.get("fraqueza") else "")
                 + "</p>") if conhecido else "<p>Vença esta criatura para registrar o que se sabe dela.</p>"
        st.markdown(f'<div class="mf-ar-best {"" if conhecido else "oculto"}"><div class="ret">{ret}</div><div>'
                    f'<b>{html.escape(b["nome"] if conhecido else "???")}</b> <small>· {html.escape(b["regiao"])}</small>'
                    f'{texto}</div></div>', unsafe_allow_html=True)


def _cronicas(estado, base):
    for i, c in enumerate(estado.get("cronicas", [])):
        col1, col2 = st.columns([4, 1])
        col1.markdown(f"**{c['titulo']}**  \n<small>{html.escape(c['falas'][0]['texto'][:110])}…</small>",
                      unsafe_allow_html=True)
        if col2.button("Ler de novo", key=f"ar_cr_{i}"):
            _historia(c["chave"], c["titulo"], c["falas"], marcar=False)
            st.rerun()


def _ajustes(estado):
    menor = estado.get("menor")
    eco = st.toggle("Deixar meu eco ser desafiado no Círculo de Duelo", value=bool(estado.get("eco_publico")),
                    disabled=bool(menor), key="ar_pref_eco",
                    help="Outros estudantes lutam contra uma cópia da sua montagem. Seu nome real nunca aparece: "
                         "só o apelido do ranking, se você usa um.")
    if menor:
        st.caption("Para proteger estudantes menores de idade, o eco fica sempre privado.")
    auto = st.toggle("Tempo automático (sem precisar acertar o tempo dos golpes e defesas)",
                     value=bool(estado.get("tempo_automatico")), key="ar_pref_auto",
                     help="Todo golpe e toda defesa contam como 'bom'. Útil para quem usa leitor de tela, tem "
                          "dificuldade motora ou só quer jogar com calma.")
    if (eco, auto) != (bool(estado.get("eco_publico")), bool(estado.get("tempo_automatico"))):
        if _chamar("PUT", f"{BASE_ALUNO}/preferencias", json={"eco_publico": eco, "tempo_automatico": auto}) is not None:
            st.toast("Preferências salvas.")
            st.rerun()


def _como_funciona():
    st.markdown("""
- **Turnos**: você escolhe a ação do seu leão; a criatura age sozinha. A faixa no alto avisa o que ela vai fazer.
- **Tempo**: ao atacar, aperte Espaço (ou toque) quando o anel encostar no círculo dourado. Na defesa, o mesmo.
  Perfeito dá mais dano, segura mais o golpe e enche o ímpeto.
- **Selos**: quando a criatura concentra forças, aparecem selos com símbolos de dano. Acerte esses tipos para
  quebrar todos e interromper o golpe forte.
- **Ímpeto**: enche com golpes e tempos perfeitos. Cheio, libera a Máxima da sua classe.
- **Trilha**: quatro criaturas antes de cada Mestre, cada uma mais dura. Travou? Ganhe XP na Jornada, distribua
  pontos e volte.
- **Mestres**: pedem a trilha vencida, um intervalo desde o último Mestre e entregas no prazo nas matérias da área.
- **Ciclos**: depois de Eder a Névoa volta mais forte. Você mantém tudo o que conquistou.
- Nada aqui mexe em nota, frequência ou indicador de risco. Vencer dá conquista e visual, nunca vantagem acadêmica.
""")


def _cabecalho_numeros(estado):
    st.markdown(
        '<div class="mf-ar-numeros">'
        f'<span class="mf-ar-num">Pontos de atributo <b>{estado["pontos"]}</b></span>'
        + (f'<span class="mf-ar-num">Próximo ponto em <b>{estado["proximo_ponto"]} XP</b></span>'
           if estado.get("proximo_ponto") else "")
        + f'<span class="mf-ar-num">Ciclo <b>{estado["ciclo"]}</b></span>'
        f'<span class="mf-ar-num">Duelos <b>{estado["duelos"]["vitorias"]}/{estado["duelos"]["total"]}</b></span></div>',
        unsafe_allow_html=True)


def pagina():
    ui.cabecalho("Arena da Savana", "Um RPG de turnos ligado à sua Jornada. Seus pontos vêm do XP; o resto é "
                 "montagem e leitura de luta. Só você vê esta página.", "Jornada do Leão")
    _css()
    _aviso()
    try:
        estado = cliente.chamar("GET", BASE_ALUNO)
    except cliente.ErroAPI as erro:
        if erro.status in (403, 409):
            ui.aviso("Arena indisponível", erro.mensagem, "info")
            return
        raise
    vistas = set(estado.get("historias_vistas") or [])
    if "introducao" not in vistas and not st.session_state.get("arena_historia"):
        _historia("introducao", "A Savana de Aurum", estado["introducao"])
    if _mostrar_historia(BASE_ALUNO):
        return
    if st.session_state.get("arena_em_luta") or estado.get("luta_ativa") or st.session_state.get("arena_luta"):
        if _luta(estado, BASE_ALUNO):
            return
    _jeff(estado.get("dica") or "Escolha um ponto disponível no mapa.")
    _cabecalho_numeros(estado)
    if estado.get("ciclo_concluido"):
        st.success("Você venceu Eder. A Névoa vai voltar mais forte, e você leva tudo o que conquistou.")
        if st.button(f"Começar o ciclo {estado['ciclo'] + 1}", type="primary", key="ar_ciclo"):
            r = _chamar("POST", f"{BASE_ALUNO}/ciclo")
            if r:
                cr = next((c for c in estado["cronicas"] if c["chave"] == "ciclo"), None)
                if cr:
                    _historia(f"ciclo{r['ciclo']}", cr["titulo"], cr["falas"])
            st.rerun()
    abas = st.tabs(["Mapa", "Montagem", "Círculo de Duelo", "Bestiário", "Crônicas", "Ajustes", "Como funciona"])
    with abas[0]:
        _mapa(estado, BASE_ALUNO)
    with abas[1]:
        with ui.secao("Seu leão na Pedra-Marco", "Troque classe, habilidades, pontos e equipamento quando quiser."):
            _montagem(estado)
    with abas[2]:
        with ui.secao("Círculo de Duelo"):
            _duelo(estado)
    with abas[3]:
        with ui.secao("Bestiário", "O que a savana conta sobre cada criatura e cada Mestre."):
            _bestiario(estado)
    with abas[4]:
        with ui.secao("Crônicas", "As histórias que você já ouviu, para ler de novo quando quiser."):
            _cronicas(estado, BASE_ALUNO)
    with abas[5]:
        with ui.secao("Ajustes"):
            _ajustes(estado)
    with abas[6]:
        with ui.secao("Como funciona"):
            _como_funciona()


def demonstracao_total():
    demonstracao("Arena da Savana", "Demonstração total: leão no nível máximo, todos os mapas abertos e cada "
                 "caminho quantas vezes quiser. Nada conta para a Jornada de ninguém.", "Portal do aluno")


def demonstracao(titulo="Arena (demonstração)", subtitulo="Leão no nível máximo com o melhor kit de cada região. "
                 "Escolha qualquer ponto, em qualquer ciclo, quantas vezes quiser. Desligada em produção.",
                 area="Administração"):
    ui.cabecalho(titulo, subtitulo, area)
    _css()
    _aviso()
    c1, c2, _ = st.columns([1, 1, 2])
    ciclo = c1.selectbox("Ciclo", [1, 2, 3, 4, 5], key="ar_demo_ciclo",
                         format_func=lambda c: f"Ciclo {c}" + (" (base)" if c == 1 else f" (+{(c - 1) * 25}%)"))
    kit = c2.selectbox("Kit exibido", [1, 2, 3, 4, 5], key="ar_demo_kit",
                       format_func=lambda k: f"Melhor kit para a região {k}")
    try:
        estado = cliente.chamar("GET", BASE_DEMO, params={"ciclo": ciclo, "kit": kit})
    except cliente.ErroAPI as erro:
        if erro.status == 403:
            ui.aviso("Demonstração desligada", erro.mensagem, "info")
            return
        raise
    if _mostrar_historia(BASE_DEMO):
        return
    if st.session_state.get("arena_em_luta") or estado.get("luta_ativa") or st.session_state.get("arena_luta"):
        if _luta(estado, BASE_DEMO):
            return
    _jeff(estado.get("dica") or "")
    a = estado["atributos"]
    mont = estado["montagem"]
    st.caption(f"{_classe_nome(estado, mont['classe'])} · {estado['pontos']} pontos · "
               + " · ".join(f"{rot} {a.get(k, 0)}" for k, rot in ATRIBUTOS))
    st.caption("Ao clicar num ponto, a luta começa com o melhor kit da região escolhida.")
    _mapa(estado, BASE_DEMO, {"ciclo": ciclo})
    with st.expander("Bestiário completo"):
        _bestiario(estado)
    with st.expander("Todas as crônicas"):
        _cronicas(estado, BASE_DEMO)
