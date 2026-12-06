import html

import streamlit as st

import cliente
import jornada_visual as jv
import sessao
import ui

SEMANA_VISUAL = {
    "COMPLETA": ("✓", "Semana completa"),
    "PATA": ("pata", "Pata de descanso usada"),
    "PROTEGIDA": ("escudo", "Ofensiva protegida"),
    "PERDIDA": ("·", "Semana com pendência"),
    "SEM_PRAZO": ("–", "Sem entregas nesta semana"),
    "EM_ANDAMENTO": ("…", "Semana atual"),
}
SITUACAO_ITEM = {"ATRASADA": ("Atrasada", "errBg", "errFg"), "HOJE": ("Vence hoje", "goldSoft", "deep"),
                 "A_VENCER": ("A vencer", "infoBg", "infoFg"), "ENTREGUE": ("Entregue", "okBg", "okFg")}


def _carregar():
    try:
        return cliente.chamar("GET", "/api/v1/aluno/jornada")
    except cliente.ErroAPI as erro:
        if erro.status == 409:
            ui.aviso("Jornada indisponível", erro.mensagem, "info")
            return None
        raise


def _css():
    c = ui.COR
    ui.css(jv.CSS + f"""
    .mf-jr-titulo {{ color:{c['deep']}; }}
    .mf-jr-nivel {{ color:{c['text']}; }}
    .mf-jr-barra {{ background:{c['cream']}; }}
    .mf-jr-chip {{ background:{c['creamSoft']}; color:{c['text']}; border:1px solid {c['line']}; }}
    .mf-jr-missao {{ background:{c['bg']}; border:1px solid {c['line']}; color:{c['text']}; }}
    .mf-jr-missao.feita {{ background:{c['okBg']}; }}
    .mf-jr-medalha {{ background:{c['bg']}; border:1px solid {c['line']}; color:{c['text']}; }}
    .mf-jr-medalha.bloq {{ opacity:.75; }}
    .mf-jr-medalha small, .mf-jr-sub {{ color:{c['text2']}; }}
    .mf-jr-galeria {{ display:flex; gap:8px; flex-wrap:wrap; margin:2px 0 16px; }}
    .mf-jr-item {{ position:relative; width:104px; text-align:center; padding:8px 6px; border-radius:12px;
      background:{c['creamSoft']}; border:1px solid {c['line']}; }}
    .mf-jr-item b {{ display:block; font-size:12px; line-height:15px; margin-top:4px; color:{c['text']}; }}
    .mf-jr-item small {{ display:block; font-size:10.5px; line-height:13px; color:{c['text3']}; }}
    .mf-jr-cad {{ position:absolute; top:6px; right:8px; color:{c['text2']}; }}
    """)


def _heroi(j, tamanho=168):
    n = j["nivel"]
    falta = (f"Faltam <b>{j['nivel']['falta']} XP</b> para {html.escape(n['proximo'])}" if n["proximo"]
             else "Você chegou ao topo da jornada!")
    of = j["ofensiva"]
    restantes = of["patas_restantes"]
    st.markdown(
        f'<div class="mf-jr-heroi">{jv.leao_svg(j["visual"], tamanho, "Seu leão: " + n["nome"])}'
        f'<div class="info"><div class="mf-jr-titulo">{html.escape(_titulo(j))}</div>'
        f'<div class="mf-jr-nivel">Nível {n["numero"]} · {html.escape(n["nome"])}</div>'
        f'<div class="mf-jr-sub">{html.escape(n["descricao"])}</div>'
        f'<div class="mf-jr-barra" role="progressbar" aria-valuemin="0" aria-valuemax="100" '
        f'aria-valuenow="{round(n["progresso"] * 100)}" aria-label="Progresso até o próximo nível">'
        f'<span style="width:{max(3, round(n["progresso"] * 100))}%"></span></div>'
        f'<div class="mf-jr-sub">{falta}</div>'
        f'<div class="mf-jr-chips"><span class="mf-jr-chip">{ui.icone("zap", 15)} {j["xp"]} XP no total</span>'
        f'<span class="mf-jr-chip">🔥 Ofensiva de {of["atual"]} semana{"s" if of["atual"] != 1 else ""}</span>'
        f'<span class="mf-jr-chip" title="Patas de descanso que ainda salvam a sua ofensiva neste mês">'
        f'{jv.PATA} {restantes} pata{"s" if restantes != 1 else ""} de descanso</span>'
        f'<span class="mf-jr-chip">{ui.icone("calendar", 15)} Temporada {html.escape(j["temporada"]["nome"])}: '
        f'{j["temporada"]["xp"]} XP</span></div></div></div>', unsafe_allow_html=True)


def _titulo(j):
    return "Jornada do Leão" if j["titulo"] == j["nivel"]["nome"] else "Título: " + j["titulo"]


def _data(iso):
    return f"{iso[8:10]}/{iso[5:7]}/{iso[0:4]}" if iso else "—"


def _festa(j):
    novidades = j.get("novidades") or []
    if not novidades:
        return
    niveis = [n for n in novidades if n["tipo"] == "nivel"]
    conquistas = [n for n in novidades if n["tipo"] == "conquista"]
    if niveis:
        cabeca, nome, texto = "Você subiu de nível!", niveis[0]["nome"], niveis[0]["texto"]
        if conquistas:
            texto += " E ainda ganhou: " + ", ".join(c["nome"] for c in conquistas) + "."
    elif len(conquistas) == 1:
        cabeca, nome, texto = "Nova conquista!", conquistas[0]["nome"], conquistas[0]["texto"]
    else:
        cabeca, nome = "Novas conquistas!", f"{len(conquistas)} conquistas desde a sua última visita"
        texto = ", ".join(c["nome"] for c in conquistas) + ". Veja na aba Conquistas."
    st.markdown(f'<div class="mf-jr-festa" role="status">{jv.confete()}'
                f'{jv.leao_svg(j["visual"], 84, "Leão comemorando")}'
                f'<div><span class="mf-jr-titulo">{cabeca}</span><b>{html.escape(nome)}</b>'
                f'<span>{html.escape(texto)}</span></div></div>', unsafe_allow_html=True)
    try:
        cliente.post("/api/v1/aluno/jornada/visto", json={"nivel": j["nivel"]["numero"]})
    except cliente.ErroAPI:
        pass


def _semanas(of):
    c = ui.COR
    cores = {"COMPLETA": (c["gold"], "#FFFFFF"), "PATA": (c["goldSoft"], c["deep"]),
             "PROTEGIDA": (c["infoBg"], c["infoFg"]), "PERDIDA": (c["cream"], c["text3"]),
             "SEM_PRAZO": (c["lineSoft"], c["text3"]), "EM_ANDAMENTO": (c["bg"], c["deep"])}
    blocos = []
    for s in of["semanas"]:
        simbolo, nome = SEMANA_VISUAL[s["situacao"]]
        fundo, cor = cores[s["situacao"]]
        miolo = jv.PATA if simbolo == "pata" else ui.icone("shield", 15) if simbolo == "escudo" else simbolo
        dia = s["inicio"][8:10] + "/" + s["inicio"][5:7]
        borda = f"border:2px dashed {c['gold']};" if s["situacao"] == "EM_ANDAMENTO" else ""
        blocos.append(f'<span class="mf-jr-semana" style="background:{fundo};color:{cor};{borda}" '
                      f'title="Semana de {dia}: {nome}" aria-label="Semana de {dia}: {nome}">{miolo}</span>')
    st.markdown(f'<div class="mf-jr-semanas">{"".join(blocos)}</div>'
                f'<div class="mf-jr-sub" style="font-size:13px">Últimas semanas. Dourado: tudo no prazo. '
                f'Pata: descanso usado. Escudo: imprevisto registrado com o apoio, a ofensiva não quebra. '
                f'Sua melhor ofensiva: {of["melhor"]} semanas.</div>', unsafe_allow_html=True)


def _missoes(j):
    c = ui.COR
    linhas = []
    for m in j["missoes"]:
        feita = m["situacao"] == "CONCLUIDA"
        marca = (f'<span class="mf-jr-check" style="background:{c["okFg"]};color:#fff">{ui.icone("check", 16)}</span>'
                 if feita else f'<span class="mf-jr-check" style="border:2px solid {c["line"]}"></span>')
        linhas.append(f'<div class="mf-jr-missao{" feita" if feita else ""}">{marca}'
                      f'<div class="txt">{html.escape(m["titulo"])}</div>'
                      f'<div class="xp" style="color:{c["deep"]}">+{m["xp"]} XP</div></div>')
    st.markdown("".join(linhas) or "Nenhuma missão nesta semana.", unsafe_allow_html=True)
    feitas = sum(1 for m in j["missoes"] if m["situacao"] == "CONCLUIDA")
    st.caption(f"{feitas} de {len(j['missoes'])} missões cumpridas. Novas missões chegam toda segunda-feira.")


def _minha_semana(j):
    chave = "jr_semana_aberta"
    if not st.session_state.get(chave):
        rotulo = "Ver minha semana" + ("" if j["semana_aberta"] else " (+5 XP)")
        if st.button(rotulo, type="primary", key="jr_ver_semana", icon=":material/event_note:"):
            st.session_state[chave] = True
            st.rerun()
        return
    semana = cliente.post("/api/v1/aluno/jornada/semana")
    if semana.get("ganhou_xp"):
        sessao.avisar("+5 XP e missão cumprida por planejar a semana!", ":material/bolt:")
        st.rerun()
    c = ui.COR
    if not semana["itens"]:
        ui.aviso("Semana livre", "Nenhuma entrega pendente ou vencendo nesta semana.", "circle-check")
        return
    linhas = []
    for i in semana["itens"]:
        rotulo, fundo, cor = SITUACAO_ITEM[i["situacao"]]
        linhas.append([f'<b>{html.escape(i["titulo"])}</b><br><small>{html.escape(i["disciplina"])}</small>',
                       html.escape(i["dia"]), ui.pilula(rotulo, c[fundo], c[cor]),
                       f'<b style="color:{c["deep"]}">+{i["xp"]} XP</b>' if i["xp"] else "—"])
    ui.grade(["Atividade", "Prazo", "Situação", "Vale"], linhas, rotulo="Entregas da semana")


def _conquistas(j):
    blocos = []
    for cq in j["conquistas"]:
        obtida = cq["obtida_em"] is not None
        quando = f"Ganha em {_data(cq['obtida_em'])}" if obtida else "Ainda não conquistada"
        blocos.append(f'<div class="mf-jr-medalha{"" if obtida else " bloq"}">'
                      f'{jv.emblema_svg(cq["emblema"], obtida, cq["nome"])}'
                      f'<div><b>{html.escape(cq["nome"])}</b><small>{html.escape(cq["texto"])}</small>'
                      f'<small><i>{quando}</i></small></div></div>')
    total = sum(1 for cq in j["conquistas"] if cq["obtida_em"])
    st.caption(f"{total} de {len(j['conquistas'])} conquistas. Cada uma vale 50 XP e pode liberar visuais novos.")
    st.markdown(f'<div class="mf-jr-medalhas">{"".join(blocos)}</div>', unsafe_allow_html=True)


def _galeria(cat, itens, escolha):
    c = ui.COR
    blocos = []
    for i in itens:
        if cat == "titulo":
            figura = (f'<span style="display:inline-block;padding:6px 10px;border-radius:999px;font-size:12px;'
                      f'font-weight:600;background:{c["goldSoft"]};color:{c["deep"]}">{html.escape(i["nome"])}</span>')
        else:
            figura = jv.leao_svg({**escolha, cat: i["id"]}, 56, i["nome"], animado=False)
        cadeado = "" if i["liberado"] else f'<span class="mf-jr-cad">{ui.icone("lock", 12)}</span>'
        legenda = "Liberado" if i["liberado"] else i["requisito"]
        estilo = "" if i["liberado"] else "filter:grayscale(1);opacity:.55;"
        marcado = f"outline:2px solid {c['gold']};" if escolha.get(cat) == i["id"] else ""
        blocos.append(f'<div class="mf-jr-item" style="{marcado}" title="{html.escape(i["nome"] + ": " + legenda)}">'
                      f'<div style="position:relative;{estilo}">{figura}</div>{cadeado}'
                      f'<b>{html.escape(i["nome"])}</b><small>{html.escape(legenda)}</small></div>')
    return f'<div class="mf-jr-galeria" aria-label="Opções de {html.escape(cat)}">{"".join(blocos)}</div>'


def _visual(j):
    escolha = dict(j["visual"])
    esq, dir_ = st.columns([3, 2], gap="large")
    with esq:
        for cat, nome in j["categorias"].items():
            itens = j["catalogo"][cat]
            livres = [i for i in itens if i["liberado"]]
            ids = [i["id"] for i in livres]
            atual = escolha.get(cat) if escolha.get(cat) in ids else ids[0]
            escolha[cat] = st.selectbox(nome, ids, index=ids.index(atual), key=f"jr_vis_{cat}",
                                        format_func=lambda x, itens=itens: next(i["nome"] for i in itens if i["id"] == x))
            st.markdown(_galeria(cat, itens, escolha), unsafe_allow_html=True)
    with dir_:
        titulo = j["titulo"] if escolha.get("titulo") == j["visual"].get("titulo") else next(
            (i["nome"] for i in j["catalogo"]["titulo"] if i["id"] == escolha.get("titulo")), j["titulo"])
        if escolha.get("titulo") == "nivel":
            titulo = j["nivel"]["nome"]
        st.markdown(f'<div style="text-align:center">{jv.leao_svg(escolha, 220, "Prévia do seu leão")}'
                    f'<div class="mf-jr-titulo" style="margin-top:8px">{html.escape(titulo)}</div></div>',
                    unsafe_allow_html=True)
        if escolha != j["visual"]:
            if st.button("Salvar visual", type="primary", key="jr_salvar_visual", width="stretch"):
                cliente.put("/api/v1/aluno/jornada/visual", json=escolha)
                sessao.avisar("Visual do leão salvo!")
                st.rerun()
        else:
            st.caption("Este é o visual em uso.")
    st.caption("Os visuais são só seus e não dão vantagem. Eles mostram a sua dedicação: suba de nível e ganhe "
               "conquistas para liberar mais.")


def _barra_pct(pct, meta):
    c = ui.COR
    cor = c["okFg"] if pct >= meta else c["gold"]
    return (f'<div style="position:relative;height:12px;border-radius:999px;background:{c["cream"]};min-width:120px">'
            f'<span style="position:absolute;left:0;top:0;bottom:0;width:{pct}%;border-radius:999px;background:{cor}">'
            f'</span><span style="position:absolute;left:{meta}%;top:-3px;bottom:-3px;width:2px;background:{c["text2"]}" '
            f'title="Meta Alcateia: {meta}%"></span></div>')


def _turmas():
    t = cliente.chamar("GET", "/api/v1/aluno/jornada/turmas")
    c = ui.COR
    if t.get("mes_anterior"):
        st.caption(f"O mês atual ainda não tem prazos vencidos suficientes. Mostrando o resultado fechado de {t['mes']}.")
    if t["minhas"]:
        for m in t["minhas"]:
            if t.get("mes_anterior"):
                falta = "Meta Alcateia batida nesse mês." if m["meta"] else f"Fechou abaixo da meta de {t['meta']}%."
            else:
                falta = "Meta Alcateia batida! Todos ganham a conquista no fim do mês." if m["meta"] else \
                    f"Faltam {t['meta'] - m['pct']} pontos para a meta Alcateia ({t['meta']}%)."
            st.markdown(
                f'<div class="mf-jr-missao"><div class="txt"><b>{html.escape(m["turma"])}</b>'
                f'<div class="mf-jr-sub" style="font-size:13px">{m["posicao"]}º de {t["total"]} turmas · {falta}</div>'
                f'<div style="margin-top:6px">{_barra_pct(m["pct"], t["meta"])}</div></div>'
                f'<div class="xp" style="color:{c["deep"]};font-size:20px">{m["pct"]}%</div></div>',
                unsafe_allow_html=True)
    else:
        st.caption("Suas turmas ainda não têm entregas suficientes neste mês para entrar no ranking.")
    if t["suprimidas"]:
        st.caption(f"{t['suprimidas']} turma(s) sua(s) com menos de {t['minimo']} alunos não aparecem, para proteger "
                   "quem está nelas.")
    if t["ranking"]:
        ui.titulo_painel(f"Top 10 do curso em {t['mes']}")
        linhas = [[f"<b>{x['posicao']}º</b>", html.escape(x["turma"]) + (" <b>(sua)</b>" if x["minha"] else ""),
                   _barra_pct(x["pct"], t["meta"]), f"<b>{x['pct']}%</b>"] for x in t["ranking"]]
        ui.grade(["", "Turma", "Entregas no prazo", "%"], linhas, rotulo="Ranking de turmas")
    st.caption("Ajude a turma: lembrar um colega do prazo vale mais que qualquer ranking.")


def _ranking():
    rk = cliente.chamar("GET", "/api/v1/aluno/jornada/ranking")
    c = ui.COR
    if rk["menor"]:
        ui.aviso("Ranking só para maiores de 18", "Para proteger estudantes menores de idade, você participa só do "
                 "ranking de turmas. Sua Jornada continua valendo tudo.", "shield")
    else:
        with st.container(key="jr_ranking_form"):
            a, b = st.columns([3, 2], vertical_alignment="bottom")
            with a:
                apelido = st.text_input("Seu apelido no ranking", value=rk.get("apelido") or "", max_chars=20,
                                        placeholder="Ex.: Juba Veloz",
                                        help="Não use seu nome, matrícula ou algo que identifique você.")
            with b:
                if rk["participa"]:
                    if st.button("Sair do ranking", key="jr_sair_rk", width="stretch"):
                        cliente.put("/api/v1/aluno/jornada/ranking", json={"participar": False})
                        sessao.avisar("Você saiu do ranking. Seu apelido foi apagado.")
                        st.rerun()
                else:
                    if st.button("Participar", type="primary", key="jr_entrar_rk", width="stretch"):
                        try:
                            cliente.put("/api/v1/aluno/jornada/ranking", json={"participar": True, "apelido": apelido})
                            sessao.avisar("Você entrou no ranking!")
                            st.rerun()
                        except cliente.ErroAPI as erro:
                            st.error(erro.mensagem)
    if not rk["visivel"]:
        st.caption(f"O ranking aparece quando houver pelo menos 5 participantes no curso. Agora: {rk['participantes']}.")
        return

    def linha(x):
        destaque = f"background:{c['goldSoft']};" if x["eu"] else ""
        return (f'<div class="mf-jr-missao" style="{destaque}padding:8px 14px">'
                f'<b style="width:34px">{x["posicao"]}º</b>{jv.leao_svg(x["visual"] or {}, 44, x["apelido"], False)}'
                f'<div class="txt"><b>{html.escape(x["apelido"])}</b>{" (você)" if x["eu"] else ""}'
                f'<div class="mf-jr-sub" style="font-size:12.5px">Nível {x["nivel"]}</div></div>'
                f'<div class="xp" style="color:{c["deep"]}">{x["xp"]} XP</div></div>')

    st.caption(f"Temporada {rk['temporada']} · {rk['participantes']} participantes · XP ganho na temporada")
    st.markdown("".join(linha(x) for x in rk["top"]), unsafe_allow_html=True)
    if rk["vizinhos"]:
        st.markdown('<div class="mf-jr-sub" style="text-align:center;margin:4px 0">· · ·</div>'
                    + "".join(linha(x) for x in rk["vizinhos"]), unsafe_allow_html=True)


def _progresso(j):
    p = j["progresso"]
    a, b = st.columns(2)
    with a:
        ui.card("Entregas no prazo este mês", "sem prazos ainda" if p["mes_atual"] is None else f"{p['mes_atual']}%",
                f"{p['prazos_mes_atual']} prazo(s) até hoje", "calendar-check")
    with b:
        ui.card("No mês passado", "sem prazos" if p["mes_anterior"] is None else f"{p['mes_anterior']}%",
                f"{p['prazos_mes_anterior']} prazo(s)", "history")
    if p["diferenca"] is not None:
        if p["diferenca"] > 0:
            ui.aviso("Você está melhorando", f"Este mês você entregou {p['diferenca']} pontos percentuais a mais no "
                     "prazo do que no mês passado. Continue assim!", "trending-up")
        elif p["diferenca"] == 0:
            ui.aviso("Constância", "Você manteve o mesmo ritmo do mês passado.", "target")
        else:
            ui.aviso("Bora retomar", "Este mês está um pouco abaixo do anterior. Uma entrega de cada vez: "
                     "as missões da semana ajudam a voltar ao ritmo.", "sprout")
    ui.titulo_painel("Últimos XP ganhos")
    if not j["historico"]:
        st.caption("Ainda não há XP registrado.")
    for h in j["historico"]:
        st.markdown(f'<div class="mf-tempo"><b>+{h["xp"]} XP</b><small>{_data(h["data"])}</small>'
                    f'<p>{html.escape(h["descricao"])}</p></div>', unsafe_allow_html=True)


def _como_funciona(j):
    linhas = [[html.escape(t["acao"]), f'<b>+{t["xp"]} XP</b>'] for t in j["tabela_xp"]]
    ui.grade(["O que você faz", "XP"], linhas, rotulo="Tabela de XP")
    niveis = " → ".join(f"{n['nome']} ({n['xp']} XP)" for n in j["niveis"])
    st.markdown(
        f"**Níveis:** {niveis}.\n\n"
        f"**Teto diário:** até {j['teto_diario']} XP por dia, para valer o hábito e não a pressa.\n\n"
        "**Ofensiva:** cada semana com todas as entregas no prazo soma 1. Você tem 2 patas de descanso por mês, "
        "usadas sozinhas quando uma semana escapa. Imprevisto registrado com o apoio também não quebra a ofensiva.\n\n"
        "**Nota não dá XP.** A Jornada premia o hábito: entregar, comparecer, planejar e pedir ajuda.\n\n"
        "**Privacidade:** só você vê o seu XP, o seu nível e as suas conquistas. A equipe não vê, e a Jornada não "
        "muda a sua situação de acompanhamento.")
    with st.container(key="jr_ocultar"):
        oculta = st.toggle("Esconder a Jornada do meu Início", value=j["oculta"], key="jr_oculta")
        if oculta != j["oculta"]:
            cliente.put("/api/v1/aluno/jornada/preferencias", json={"oculta": oculta})
            sessao.avisar("Preferência salva.")
            st.rerun()


def pagina():
    ui.cabecalho("Jornada do Leão", "Cumpra os prazos, ganhe XP, suba de nível e personalize o seu leão. "
                 "Só você vê esta página.", "Portal do aluno")
    _css()
    j = _carregar()
    if j is None:
        return
    _festa(j)
    with ui.secao():
        _heroi(j)
    abas = st.tabs(["Esta semana", "Conquistas", "Visual do leão", "Turmas e ranking", "Meu progresso",
                    "Como funciona"])
    with abas[0]:
        with ui.secao("Missões da semana", "Pensadas para o seu momento. Cumpra e ganhe XP."):
            _missoes(j)
        with ui.secao("Ofensiva"):
            _semanas(j["ofensiva"])
        with ui.secao("Minha semana", "O que vence até domingo e o que ficou para trás."):
            _minha_semana(j)
    with abas[1]:
        with ui.secao():
            _conquistas(j)
    with abas[2]:
        with ui.secao():
            _visual(j)
    with abas[3]:
        with ui.secao("Turma contra turma", "Percentual de entregas no prazo neste mês. Sem nomes: só turmas com "
                      "5 alunos ou mais."):
            _turmas()
        with ui.secao("Ranking da temporada", "Opcional, com apelido. Mostra só o top 10 e quem está perto de você."):
            _ranking()
    with abas[4]:
        with ui.secao():
            _progresso(j)
    with abas[5]:
        with ui.secao():
            _como_funciona(j)


def cartao_inicio():
    try:
        j = cliente.chamar("GET", "/api/v1/aluno/jornada")
    except cliente.ErroAPI:
        return
    if j.get("oculta"):
        return
    _css()
    n = j["nivel"]
    falta = f"faltam {n['falta']} XP para {n['proximo']}" if n["proximo"] else "nível máximo"
    missoes = [m for m in j["missoes"] if m["situacao"] != "CONCLUIDA"]
    proxima = f"Próxima missão: {missoes[0]['titulo']}" if missoes else "Todas as missões da semana cumpridas!"
    with ui.secao():
        e, d = st.columns([5, 1], vertical_alignment="center")
        with e:
            st.markdown(
                f'<div class="mf-jr-cartao">{jv.leao_svg(j["visual"], 84, "Seu leão")}<div class="info">'
                f'<div class="mf-jr-titulo">{html.escape(_titulo(j))}</div>'
                f'<div style="font-size:20px;font-weight:700">Nível {n["numero"]} · {html.escape(n["nome"])} · '
                f'{j["xp"]} XP</div>'
                f'<div class="mf-jr-barra" style="height:10px;margin:6px 0"><span style="width:'
                f'{max(3, round(n["progresso"] * 100))}%"></span></div>'
                f'<div class="mf-jr-sub" style="font-size:13.5px">🔥 {j["ofensiva"]["atual"]} semana(s) de ofensiva · '
                f'{html.escape(falta)}<br>{html.escape(proxima)}</div></div></div>', unsafe_allow_html=True)
        with d:
            if ui.texto_link("Abrir", "jr_abrir_inicio"):
                ui.ir("jornada")


ESCOPO_EQUIPE = {"DOCENTE": "das suas turmas", "COORDENACAO": "das turmas do curso", "DIRECAO": "de todas as turmas"}


def _variacao(v):
    if v is None:
        return ui.txt(None)
    c = ui.COR
    if v > 0:
        return f'<b style="color:{c["okFg"]}">▲ {v}</b>'
    if v < 0:
        return f'<b style="color:{c["errFg"]}">▼ {-v}</b>'
    return "="


def equipe():
    perfil = st.session_state.get("perfil", "")
    ui.cabecalho("Jornada nas turmas", f"Entregas no prazo {ESCOPO_EQUIPE.get(perfil, 'das turmas')} neste mês e no "
                 "anterior, para apoiar quem precisa.", "Jornada do Leão")
    ui.aviso("Só números da turma", "A equipe não vê XP, nível, ranking nem apelido de nenhum aluno. Turmas com menos "
             "de 5 alunos ficam de fora.", "lock")
    v = cliente.chamar("GET", "/api/v1/jornada/turmas")
    with ui.secao(f"Resumo de {v['mes']}"):
        ui.resumo([("Turmas", len(v["turmas"]), "neutro"),
                   ("Média no prazo", "—" if v["media"] is None else f"{v['media']}%", "neutro"),
                   (f"Na meta Alcateia ({v['meta']}%)", v["na_meta"], "ok"),
                   ("Abaixo de 60%", sum(1 for t in v["turmas"] if t["pct_mes"] is not None and t["pct_mes"] < 60),
                    "alerta")])
    with ui.secao("Turmas", "Ordenadas pelo percentual do mês. A linha marca a meta Alcateia."):
        if not v["turmas"]:
            st.caption("Ainda não há entregas suficientes para mostrar.")
        else:
            linhas = [[html.escape(t["turma"]) + (" " + ui.pilula("Alcateia", ui.COR["okBg"], ui.COR["okFg"])
                                                  if t["meta"] else ""),
                       ui.txt(t["alunos"]),
                       _barra_pct(t["pct_mes"] or 0, v["meta"]) if t["pct_mes"] is not None else ui.txt(None),
                       ui.txt(None if t["pct_mes"] is None else f"{t['pct_mes']}%"),
                       ui.txt(None if t["pct_anterior"] is None else f"{t['pct_anterior']}%"),
                       _variacao(t["variacao"]), ui.txt(t["na_jornada"])] for t in v["turmas"]]
            ui.grade(["Turma", ("Alunos", "d"), "No prazo", ("Mês", "d"), ("Anterior", "d"), ("Variação", "d"),
                      ("Na Jornada", "d")], linhas,
                     "Na Jornada = alunos da turma com XP que não esconderam a Jornada. Só contam prazos já vencidos ou entregues.",
                     "Jornada nas turmas")
        if v["suprimidas"]:
            st.caption(f"{v['suprimidas']} turma(s) com menos de {v['minimo']} alunos não aparecem (LGPD).")
