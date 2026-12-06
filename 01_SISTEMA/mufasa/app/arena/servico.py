import hashlib
import json
import random
from datetime import date, datetime, timezone

from sqlalchemy import text
from sqlalchemy.engine import Connection

from app.arena import campanha as cp
from app.arena import dados as d
from app.arena import lore
from app.arena import motor as m
from app.jornada import regras as jr
from app.jornada import servico as js

PERFIL = text("SELECT * FROM arena_perfil WHERE id_aluno = :id_aluno")
CRIAR_PERFIL = text("""
    INSERT INTO arena_perfil (id_aluno, montagem, iniciado_em, ciclo_iniciado_em)
    VALUES (:id_aluno, CAST(:montagem AS jsonb), :hoje, :hoje)
    ON CONFLICT (id_aluno) DO NOTHING
""")
SALVAR_MONTAGEM = text("""
    UPDATE arena_perfil SET montagem = CAST(:montagem AS jsonb), atualizado_em = now() WHERE id_aluno = :id_aluno
""")
SALVAR_PREFERENCIAS = text("""
    UPDATE arena_perfil SET eco_publico = :eco, tempo_automatico = :auto, atualizado_em = now()
     WHERE id_aluno = :id_aluno
""")
SALVAR_HISTORIAS = text("""
    UPDATE arena_perfil SET historias_vistas = CAST(:vistas AS jsonb) WHERE id_aluno = :id_aluno
""")
NOVO_CICLO = text("""
    UPDATE arena_perfil SET ciclo = ciclo + 1, ciclo_iniciado_em = :hoje, atualizado_em = now()
     WHERE id_aluno = :id_aluno AND ciclo = :ciclo
""")
VITORIAS = text("SELECT ciclo, regiao, etapa, primeira_em FROM arena_vitorias WHERE id_aluno = :id_aluno")
REGISTRAR_VITORIA = text("""
    INSERT INTO arena_vitorias (id_aluno, ciclo, regiao, etapa) VALUES (:id_aluno, :ciclo, :regiao, :etapa)
    ON CONFLICT (id_aluno, ciclo, regiao, etapa) DO UPDATE SET vezes = arena_vitorias.vezes + 1
    RETURNING (xmax = 0) AS primeira
""")
LUTA_ATIVA = text("SELECT * FROM arena_lutas WHERE id_usuario = :id_usuario AND situacao = 'EM_ANDAMENTO'")
CRIAR_LUTA = text("""
    INSERT INTO arena_lutas (id_usuario, id_aluno, tipo, demonstracao, regiao, etapa, ciclo, estado)
    VALUES (:id_usuario, :id_aluno, :tipo, :demo, :regiao, :etapa, :ciclo, CAST(:estado AS jsonb))
    RETURNING id_luta
""")
ATUALIZAR_LUTA = text("""
    UPDATE arena_lutas SET estado = CAST(:estado AS jsonb), situacao = CAST(:situacao AS VARCHAR),
           encerrada_em = CASE WHEN CAST(:situacao AS VARCHAR) = 'EM_ANDAMENTO' THEN NULL ELSE now() END
     WHERE id_luta = :id_luta
""")
TENTATIVAS_HOJE = text("""
    SELECT count(*) FROM arena_lutas
     WHERE id_aluno = :id_aluno AND tipo = 'chefe' AND NOT demonstracao AND ciclo = :ciclo
       AND regiao = :regiao AND CAST(criada_em AS DATE) = :hoje
""")
ENTREGAS = text("""
    SELECT m.nome AS materia, a.entregue_em
      FROM atividades_aluno a
      JOIN turmas t ON t.id_turma = a.id_turma
      JOIN materias m ON m.id_materia = t.id_materia
     WHERE a.id_aluno = :id_aluno AND a.entregue_em IS NOT NULL AND a.entregue_em <= a.prazo_em
""")
XP = text("SELECT xp_total, visual, apelido, no_ranking FROM jornada_aluno WHERE id_aluno = :id_aluno")
IDADE = text("SELECT idade FROM alunos WHERE id_aluno = :id_aluno")
ECOS = text("""
    SELECT p.id_aluno, p.montagem, j.visual, j.apelido, j.no_ranking
      FROM arena_perfil p
      JOIN alunos al ON al.id_aluno = p.id_aluno
      LEFT JOIN jornada_aluno j ON j.id_aluno = p.id_aluno
     WHERE p.eco_publico AND p.id_aluno <> :id_aluno AND al.situacao_vinculo = 'ATIVO'
       AND COALESCE(al.idade, 0) >= 18
     ORDER BY md5(p.id_aluno || :sal)
     LIMIT 4
""")
DUELOS = text("""
    SELECT count(*) FILTER (WHERE situacao = 'VITORIA') AS vitorias, count(*) AS total
      FROM arena_lutas WHERE id_aluno = :id_aluno AND tipo = 'duelo' AND NOT demonstracao
""")
INSERIR_CONQUISTA = text("""
    INSERT INTO jornada_conquistas (id_aluno, codigo, obtida_em) VALUES (:id_aluno, :codigo, now())
    ON CONFLICT DO NOTHING RETURNING codigo
""")

NOMES_ECO = ["Eco da Savana", "Eco do Baobá", "Eco da Névoa", "Eco das Ruínas", "Eco do Cristal", "Eco das Raízes"]


class ErroArena(Exception):
    def __init__(self, status: int, mensagem: str):
        super().__init__(mensagem)
        self.status = status
        self.mensagem = mensagem


def _agora() -> datetime:
    return datetime.now(timezone.utc)


def _json(v) -> str:
    return json.dumps(v, ensure_ascii=False)


def _perfil(conexao: Connection, id_aluno: str, hoje: date) -> dict:
    conexao.execute(CRIAR_PERFIL, {"id_aluno": id_aluno, "montagem": _json(d.MONTAGEM_INICIAL), "hoje": hoje})
    return dict(conexao.execute(PERFIL, {"id_aluno": id_aluno}).mappings().first())


def _vitorias(conexao: Connection, id_aluno: str) -> dict:
    return {(x["ciclo"], x["regiao"], x["etapa"]): x["primeira_em"]
            for x in conexao.execute(VITORIAS, {"id_aluno": id_aluno}).mappings()}


def _jornada(conexao: Connection, id_aluno: str) -> dict:
    j = conexao.execute(XP, {"id_aluno": id_aluno}).mappings().first()
    return dict(j) if j else {"xp_total": 0, "visual": jr.VISUAL_PADRAO, "apelido": None, "no_ranking": False}


def _menor(conexao: Connection, id_aluno: str) -> bool:
    idade = conexao.execute(IDADE, {"id_aluno": id_aluno}).scalar()
    return idade is not None and idade < 18


def _preparo(conexao: Connection, id_aluno: str, hoje: date) -> tuple[dict, bool]:
    entregas = [dict(x) for x in conexao.execute(ENTREGAS, {"id_aluno": id_aluno}).mappings()]
    hoje_ok = any((e["entregue_em"].date() if hasattr(e["entregue_em"], "date") else e["entregue_em"]) == hoje
                  for e in entregas)
    return cp.preparo(entregas), hoje_ok


def _tentativas(conexao: Connection, id_aluno: str, ciclo: int, hoje: date) -> dict:
    return {r["numero"]: conexao.execute(TENTATIVAS_HOJE, {"id_aluno": id_aluno, "ciclo": ciclo,
                                                          "regiao": r["numero"], "hoje": hoje}).scalar()
            for r in d.REGIOES}


def _mapa(conexao, id_aluno, perfil, vitorias, hoje):
    preparo, entregou = _preparo(conexao, id_aluno, hoje)
    tent = _tentativas(conexao, id_aluno, perfil["ciclo"], hoje)
    regioes = cp.mapa(perfil["ciclo"], vitorias, hoje, perfil["ciclo_iniciado_em"], preparo, 0, entregou)
    for reg in regioes:
        chefe = reg["etapas"][4]
        req = chefe["requisitos"]
        req["tentativas"] = max(0, req["tentativas_max"] - tent[reg["numero"]])
        if chefe["situacao"] == "disponivel" or chefe["situacao"] == "preparando":
            pronto = (req["trilha"] == 4 and req["faltam_dias"] == 0 and req["preparo"] >= req["preparo_meta"]
                      and req["tentativas"] > 0)
            if reg["etapas"][3]["situacao"] == "vencida":
                chefe["situacao"] = "disponivel" if pronto else "preparando"
    return regioes


def _catalogo(liberados: set) -> dict:
    out = {}
    for espaco, nome in d.ESPACOS.items():
        out[espaco] = {"nome": nome, "itens": [
            {"id": i, "nome": it["nome"], "tipo": it.get("tipo"), "mod": it["mod"], "texto": it["texto"],
             "liberado": i in liberados, "requisito": cp.requisito_item(i)}
            for i, it in d.ITENS.items() if it["espaco"] == espaco]}
    return out


def _classes() -> list[dict]:
    return [{"id": k, "nome": c["nome"], "texto": c["texto"], "base": c["base"],
             "habilidades": [dict(d.HABILIDADES[h], id=h) for h in c["habilidades"]],
             "maxima": dict(d.HABILIDADES[c["maxima"]], id=c["maxima"])} for k, c in d.CLASSES.items()]


def _dica(regioes: list[dict], perfil: dict, pontos: int) -> str:
    livres = pontos - sum(((perfil.get("montagem") or {}).get("atributos") or {}).values())
    if livres > 0:
        return (f"Você tem {livres} ponto(s) de atributo parado(s). Passe na aba Montagem e distribua antes de "
                "lutar: ponto guardado não ajuda ninguém.")
    for reg in regioes:
        for et in reg["etapas"]:
            if et["situacao"] in ("disponivel", "preparando"):
                if et["etapa"] == 5:
                    req = et["requisitos"]
                    if req["preparo"] < req["preparo_meta"]:
                        return (f"{et['nome']} só aceita quem anda em dia. Faltam "
                                f"{req['preparo_meta'] - req['preparo']} pontos de preparo: cada entrega no prazo "
                                f"em {reg['area']} vale 2, as outras valem 1.")
                    if req["faltam_dias"]:
                        return (f"{et['nome']} ainda não recebe desafiantes. Use os {req['faltam_dias']} dia(s) que "
                                "faltam para ganhar pontos e testar montagens na trilha.")
                    return lore.DICA_CHEFE[et["id"]]
                falta = et["pontos"] - pontos
                if falta > 0:
                    return (f"{et['nome']} pede uns {et['pontos']} pontos e você tem {pontos}. Faltam {falta * d.XP_POR_PONTO} "
                            "XP da Jornada: algumas entregas no prazo e você chega lá.")
                if et.get("traco") in lore.DICA_TRACO:
                    return f"Próximo na trilha: {et['nome']}. {lore.DICA_TRACO[et['traco']]}"
                return lore.DICAS_JEFF[0]
    return lore.DICAS_JEFF[(date.today().toordinal()) % len(lore.DICAS_JEFF)]


def _visual(j: dict) -> dict:
    v = j.get("visual") or {}
    return v if isinstance(v, dict) else {}


def estado(conexao: Connection, id_aluno: str, id_usuario: int, hoje: date) -> dict:
    perfil = _perfil(conexao, id_aluno, hoje)
    j = _jornada(conexao, id_aluno)
    pontos = cp.pontos_de(j["xp_total"])
    vitorias = _vitorias(conexao, id_aluno)
    liberados = cp.itens_liberados(set(vitorias))
    regioes = _mapa(conexao, id_aluno, perfil, vitorias, hoje)
    ativa = conexao.execute(LUTA_ATIVA, {"id_usuario": id_usuario}).mappings().first()
    duelos = conexao.execute(DUELOS, {"id_aluno": id_aluno}).mappings().first()
    vistas = set(perfil["historias_vistas"] or [])
    regioes_vencidas = {r for (c, r, e) in vitorias if e == 5}
    montagem = perfil["montagem"]
    return {
        "demonstracao": False,
        "pontos": pontos, "xp": j["xp_total"], "proximo_ponto": d.XP_POR_PONTO - j["xp_total"] % d.XP_POR_PONTO,
        "montagem": montagem, "atributos": m.atributos_finais(montagem, pontos) if not m.validar_montagem(
            montagem, pontos, liberados) else m.atributos_finais(d.MONTAGEM_INICIAL, pontos),
        "ciclo": perfil["ciclo"], "ciclo_concluido": cp.ciclo_concluido(vitorias, perfil["ciclo"]),
        "regioes": regioes, "catalogo": _catalogo(liberados), "classes": _classes(),
        "luta_ativa": m.visao_publica(ativa["estado"]) if ativa else None,
        "eco_publico": perfil["eco_publico"], "tempo_automatico": perfil["tempo_automatico"],
        "menor": _menor(conexao, id_aluno), "visual": _visual(j),
        "duelos": {"vitorias": duelos["vitorias"], "total": duelos["total"]},
        "dica": _dica(regioes, perfil, pontos),
        "historias_vistas": sorted(vistas),
        "cronicas": lore.cronicas(vistas, regioes_vencidas, max([perfil["ciclo"]] + [c for c, _, _ in vitorias])),
        "bestiario": _bestiario(vitorias, perfil["ciclo"]),
        "introducao": [{"quem": q, "texto": t} for q, t in lore.INTRODUCAO],
    }


def _bestiario(vitorias: dict, ciclo: int, tudo: bool = False) -> list[dict]:
    vistos = {(r, e) for (_c, r, e) in vitorias}
    out = []
    for reg in d.REGIOES:
        for et in range(1, 6):
            conhecido = tudo or (reg["numero"], et) in vistos
            if et < 5:
                ini = reg["inimigos"][et - 1]
                out.append({"id": ini["id"], "nome": ini["nome"], "forma": ini["forma"], "regiao": reg["nome"],
                            "texto": lore.BESTIARIO[ini["id"]] if conhecido else None,
                            "traco": d.TRACOS[ini["traco"]] if conhecido else None,
                            "fraqueza": ini["fraqueza"] if conhecido else None, "chefe": False})
            else:
                ch = d.CHEFES[reg["chefe"]]
                out.append({"id": reg["chefe"], "nome": f"{ch['nome']}, {ch['titulo']}", "forma": "chefe",
                            "regiao": reg["nome"], "texto": lore.CHEFES[reg["chefe"]] if conhecido else None,
                            "traco": ch["aviso"] if conhecido else None, "fraqueza": ch["fraqueza"] if conhecido else None,
                            "chefe": True})
    return out


def salvar_montagem(conexao: Connection, id_aluno: str, montagem: dict, hoje: date) -> dict:
    _perfil(conexao, id_aluno, hoje)
    j = _jornada(conexao, id_aluno)
    pontos = cp.pontos_de(j["xp_total"])
    liberados = cp.itens_liberados(set(_vitorias(conexao, id_aluno)))
    montagem = {"classe": montagem.get("classe"), "atributos": montagem.get("atributos") or {},
                "equipamento": montagem.get("equipamento") or {}, "habilidades": montagem.get("habilidades") or []}
    erros = m.validar_montagem(montagem, pontos, liberados)
    if erros:
        raise ErroArena(422, "Montagem inválida: " + ", ".join(erros))
    conexao.execute(SALVAR_MONTAGEM, {"id_aluno": id_aluno, "montagem": _json(montagem)})
    return montagem


def salvar_preferencias(conexao: Connection, id_aluno: str, eco: bool, auto: bool, hoje: date):
    _perfil(conexao, id_aluno, hoje)
    if eco and _menor(conexao, id_aluno):
        raise ErroArena(403, "Para proteger estudantes menores de idade, o seu eco não pode ser desafiado.")
    conexao.execute(SALVAR_PREFERENCIAS, {"id_aluno": id_aluno, "eco": eco, "auto": auto})


def marcar_historia(conexao: Connection, id_aluno: str, chave: str, hoje: date):
    perfil = _perfil(conexao, id_aluno, hoje)
    vistas = set(perfil["historias_vistas"] or [])
    vistas.add(chave[:40])
    conexao.execute(SALVAR_HISTORIAS, {"id_aluno": id_aluno, "vistas": _json(sorted(vistas)[:100])})


def ecos(conexao: Connection, id_aluno: str, hoje: date) -> list[dict]:
    lista = []
    if not _menor(conexao, id_aluno):
        for x in conexao.execute(ECOS, {"id_aluno": id_aluno, "sal": hoje.isoformat()}).mappings():
            nome = x["apelido"] if x["no_ranking"] and x["apelido"] else None
            lista.append({"ref": f"aluno:{_ref(x['id_aluno'], hoje)}", "nome": nome or "Eco sem nome",
                          "classe": d.CLASSES[x["montagem"]["classe"]]["nome"], "visual": x["visual"] or {},
                          "de_aluno": True})
    rng = random.Random(f"{id_aluno}:{hoje.isoformat()}")
    while len(lista) < 4:
        i = len(lista)
        mont = _montagem_sistema(rng)
        lista.append({"ref": f"sistema:{hoje.isoformat()}:{i}", "nome": NOMES_ECO[i % len(NOMES_ECO)],
                      "classe": d.CLASSES[mont["classe"]]["nome"], "visual": {}, "de_aluno": False})
    return lista


def _ref(id_aluno: str, hoje: date) -> str:
    return hashlib.sha256(f"{id_aluno}:{hoje.isoformat()}".encode()).hexdigest()[:16]


def _montagem_sistema(rng: random.Random) -> dict:
    classe = rng.choice(list(d.CLASSES))
    eq = {esp: rng.choice([k for k, v in d.ITENS.items() if v["espaco"] == esp]) for esp in d.ESPACOS}
    pesos = {a: rng.randint(0, 4) for a in d.ATRIBUTOS}
    return {"classe": classe, "habilidades": rng.sample(d.CLASSES[classe]["habilidades"], 3), "equipamento": eq,
            "atributos": pesos}


def _eco_por_ref(conexao: Connection, id_aluno: str, ref: str, hoje: date) -> tuple[dict, str, dict]:
    if ref.startswith("sistema:"):
        _, dia, i = ref.split(":")
        if dia != hoje.isoformat():
            raise ErroArena(409, "Esse eco já se dissipou. Escolha outro.")
        rng = random.Random(f"{id_aluno}:{hoje.isoformat()}")
        mont = None
        for _ in range(int(i) + 1):
            mont = _montagem_sistema(rng)
        return mont, NOMES_ECO[int(i) % len(NOMES_ECO)], {}
    if ref.startswith("aluno:") and not _menor(conexao, id_aluno):
        alvo = ref.split(":", 1)[1]
        for x in conexao.execute(ECOS, {"id_aluno": id_aluno, "sal": hoje.isoformat()}).mappings():
            if _ref(x["id_aluno"], hoje) == alvo:
                nome = x["apelido"] if x["no_ranking"] and x["apelido"] else "Eco sem nome"
                return x["montagem"], nome, x["visual"] or {}
    raise ErroArena(404, "Eco não encontrado.")


def iniciar_luta(conexao: Connection, id_aluno: str, id_usuario: int, tipo: str, hoje: date,
                 regiao: int | None = None, etapa: int | None = None, eco: str | None = None) -> dict:
    if conexao.execute(LUTA_ATIVA, {"id_usuario": id_usuario}).first():
        raise ErroArena(409, "Termine ou abandone a luta em andamento antes de começar outra.")
    perfil = _perfil(conexao, id_aluno, hoje)
    j = _jornada(conexao, id_aluno)
    pontos = cp.pontos_de(j["xp_total"])
    vitorias = _vitorias(conexao, id_aluno)
    liberados = cp.itens_liberados(set(vitorias))
    montagem = perfil["montagem"]
    if m.validar_montagem(montagem, pontos, liberados):
        montagem = dict(d.MONTAGEM_INICIAL)
    nome = j.get("apelido") if j.get("no_ranking") and j.get("apelido") else "Você"
    semente = random.SystemRandom().randint(1, 2_000_000_000)
    if tipo == "duelo":
        if not eco:
            raise ErroArena(422, "Escolha um eco para duelar.")
        mont_eco, nome_eco, visual_eco = _eco_por_ref(conexao, id_aluno, eco, hoje)
        jog = m.combatente_jogador(montagem, d.PONTOS_DUELO, nome, _visual(j), total_fixo=d.PONTOS_DUELO)
        ini = m.combatente_eco(mont_eco, nome_eco, visual_eco)
        estado_luta = m.nova_luta(jog, ini, "duelo", semente, 1, {"cenario": random.Random(semente).randint(0, 3),
                                                                     "regiao": 0})
        regiao = etapa = None
        ciclo = 1
    else:
        if regiao not in range(1, 6) or etapa not in range(1, 6):
            raise ErroArena(422, "Etapa inválida.")
        regioes = _mapa(conexao, id_aluno, perfil, vitorias, hoje)
        ok, motivo = cp.pode_lutar(regioes, regiao, etapa)
        if not ok:
            raise ErroArena(409, motivo)
        ciclo = perfil["ciclo"]
        jog = m.combatente_jogador(montagem, pontos, nome, _visual(j))
        ini = m.combatente_inimigo(regiao, etapa, ciclo)
        tipo = "chefe" if etapa == 5 else "trilha"
        estado_luta = m.nova_luta(jog, ini, tipo, semente, ciclo,
                                  {"regiao": regiao, "etapa": etapa, "cenario": semente % 4,
                                   "falas_antes": lore.falas_da_regiao(regiao, "antes") if etapa == 5 else []})
    id_luta = conexao.execute(CRIAR_LUTA, {"id_usuario": id_usuario, "id_aluno": id_aluno, "tipo": tipo,
                                           "demo": False, "regiao": regiao, "etapa": etapa, "ciclo": ciclo,
                                           "estado": _json(estado_luta)}).scalar()
    return {"id_luta": id_luta, "luta": m.visao_publica(estado_luta)}


def agir(conexao: Connection, id_usuario: int, acao: str, tempo_ataque: str | None, tempo_defesa: str | None,
         hoje: date, id_aluno: str | None = None) -> dict:
    luta = conexao.execute(LUTA_ATIVA, {"id_usuario": id_usuario}).mappings().first()
    if not luta:
        raise ErroArena(404, "Nenhuma luta em andamento.")
    if not luta["demonstracao"] and id_aluno:
        perfil = conexao.execute(PERFIL, {"id_aluno": id_aluno}).mappings().first()
        if perfil and perfil["tempo_automatico"]:
            tempo_ataque = tempo_defesa = "bom"
    try:
        novo, eventos = m.jogar(luta["estado"], acao, tempo_ataque, tempo_defesa)
    except ValueError as erro:
        raise ErroArena(422, {"acao_invalida": "Ação inválida.", "acao_indisponivel": "Ação indisponível agora.",
                              "luta_encerrada": "A luta já terminou."}.get(str(erro), "Ação inválida."))
    situacao = {"vitoria": "VITORIA", "derrota": "DERROTA"}.get(novo["fim"], "EM_ANDAMENTO")
    recompensas = []
    if novo["fim"] == "vitoria" and not luta["demonstracao"] and luta["tipo"] != "duelo" and luta["id_aluno"]:
        recompensas = _vitoria(conexao, luta["id_aluno"], luta["ciclo"], luta["regiao"], luta["etapa"], hoje)
        if luta["etapa"] == 5:
            novo["extra"]["falas_depois"] = lore.falas_da_regiao(luta["regiao"], "depois")
            if luta["regiao"] == 5:
                novo["extra"]["falas_final"] = [{"quem": q, "texto": t} for q, t in lore.FINAL]
    if luta["demonstracao"] and novo["fim"] == "vitoria" and luta["etapa"] == 5:
        novo["extra"]["falas_depois"] = lore.falas_da_regiao(luta["regiao"], "depois")
    novo["extra"]["recompensas"] = recompensas
    conexao.execute(ATUALIZAR_LUTA, {"id_luta": luta["id_luta"], "estado": _json(novo), "situacao": situacao})
    return {"luta": m.visao_publica(novo), "eventos": eventos, "recompensas": recompensas}


def _vitoria(conexao: Connection, id_aluno: str, ciclo: int, regiao: int, etapa: int, hoje: date) -> list[dict]:
    primeira = conexao.execute(REGISTRAR_VITORIA, {"id_aluno": id_aluno, "ciclo": ciclo, "regiao": regiao,
                                                   "etapa": etapa}).scalar()
    out = []
    if not primeira:
        return out
    item = d.LIBERA_POR_ETAPA.get((regiao, etapa))
    if item and ciclo == 1:
        out.append({"tipo": "item", "id": item, "nome": d.ITENS[item]["nome"]})
    codigos = []
    if etapa == 5:
        codigos.append(d.CONQUISTA_CHEFE[d.regiao(regiao)["chefe"]][0])
        if regiao == 5 and ciclo >= 2:
            codigos.append(f"ARENA_CICLO{min(ciclo, 3)}")
    for codigo in codigos:
        if codigo in jr.CONQUISTAS and conexao.execute(INSERIR_CONQUISTA, {"id_aluno": id_aluno,
                                                                           "codigo": codigo}).scalar():
            js._inserir(conexao, id_aluno, [jr.Evento(f"conquista:{codigo}", "CONQUISTA", jr.XP["CONQUISTA"],
                                                      f"Conquista: {jr.CONQUISTAS[codigo][0]}", hoje)],
                        js._eventos(conexao, id_aluno))
            out.append({"tipo": "conquista", "id": codigo, "nome": jr.CONQUISTAS[codigo][0]})
    return out


def desistir(conexao: Connection, id_usuario: int) -> None:
    luta = conexao.execute(LUTA_ATIVA, {"id_usuario": id_usuario}).mappings().first()
    if not luta:
        raise ErroArena(404, "Nenhuma luta em andamento.")
    novo = m.desistir(luta["estado"])
    conexao.execute(ATUALIZAR_LUTA, {"id_luta": luta["id_luta"], "estado": _json(novo), "situacao": "DESISTENCIA"})


def luta_ativa(conexao: Connection, id_usuario: int) -> dict | None:
    luta = conexao.execute(LUTA_ATIVA, {"id_usuario": id_usuario}).mappings().first()
    return m.visao_publica(luta["estado"]) if luta else None


def novo_ciclo(conexao: Connection, id_aluno: str, hoje: date) -> int:
    perfil = _perfil(conexao, id_aluno, hoje)
    if not cp.ciclo_concluido(_vitorias(conexao, id_aluno), perfil["ciclo"]):
        raise ErroArena(409, "Vença Eder para começar um novo ciclo.")
    conexao.execute(NOVO_CICLO, {"id_aluno": id_aluno, "ciclo": perfil["ciclo"], "hoje": hoje})
    return perfil["ciclo"] + 1


def estado_demo(conexao: Connection, id_usuario: int, ciclo: int, regiao_kit: int) -> dict:
    liberados = set(d.ITENS)
    montagem = d.KIT_DEMO[regiao_kit]
    regioes = cp.mapa(ciclo, {}, date.today(), date.today(), {}, 0, True, demonstracao=True)
    return {
        "demonstracao": True, "pontos": d.PONTOS_DEMO, "xp": d.PONTOS_DEMO * d.XP_POR_PONTO, "proximo_ponto": 0,
        "montagem": montagem, "atributos": m.atributos_finais(montagem, d.PONTOS_DEMO), "ciclo": ciclo,
        "ciclo_concluido": True, "regioes": regioes, "catalogo": _catalogo(liberados), "classes": _classes(),
        "luta_ativa": luta_ativa(conexao, id_usuario), "eco_publico": False, "tempo_automatico": False,
        "menor": False, "visual": {"juba": "neve", "acessorio": "coroa", "moldura": "obsidiana", "fundo": "noite",
                                   "titulo": "portador_chama"},
        "duelos": {"vitorias": 0, "total": 0}, "dica": lore.DICA_CHEFE[d.regiao(regiao_kit)["chefe"]],
        "historias_vistas": [], "cronicas": lore.cronicas(set(), {1, 2, 3, 4, 5}, 3),
        "bestiario": _bestiario({}, ciclo, tudo=True), "introducao": [{"quem": q, "texto": t} for q, t in lore.INTRODUCAO],
        "kits": {str(k): v for k, v in d.KIT_DEMO.items()},
    }


def iniciar_demo(conexao: Connection, id_usuario: int, regiao: int, etapa: int, ciclo: int,
                 montagem: dict | None = None) -> dict:
    if conexao.execute(LUTA_ATIVA, {"id_usuario": id_usuario}).first():
        raise ErroArena(409, "Termine ou abandone a luta em andamento antes de começar outra.")
    if regiao not in range(1, 6) or etapa not in range(1, 6) or ciclo not in range(1, 6):
        raise ErroArena(422, "Etapa inválida.")
    mont = montagem or d.KIT_DEMO[regiao]
    if m.validar_montagem(mont, d.PONTOS_DEMO, set(d.ITENS)):
        raise ErroArena(422, "Montagem inválida.")
    semente = random.SystemRandom().randint(1, 2_000_000_000)
    jog = m.combatente_jogador(mont, d.PONTOS_DEMO, "Leão de demonstração",
                               {"juba": "neve", "acessorio": "coroa", "moldura": "obsidiana", "fundo": "noite"})
    ini = m.combatente_inimigo(regiao, etapa, ciclo)
    if etapa == 5:
        ini["vida"] = ini["vida_max"] = round(ini["vida_max"] * d.VIDA_CHEFE_DEMO)
    tipo = "chefe" if etapa == 5 else "trilha"
    est = m.nova_luta(jog, ini, tipo, semente, ciclo,
                      {"regiao": regiao, "etapa": etapa, "cenario": semente % 4, "demonstracao": True,
                       "falas_antes": lore.falas_da_regiao(regiao, "antes") if etapa == 5 else []})
    id_luta = conexao.execute(CRIAR_LUTA, {"id_usuario": id_usuario, "id_aluno": None, "tipo": tipo, "demo": True,
                                           "regiao": regiao, "etapa": etapa, "ciclo": ciclo,
                                           "estado": _json(est)}).scalar()
    return {"id_luta": id_luta, "luta": m.visao_publica(est)}


def dados_da_arena(conexao: Connection, id_aluno: str) -> dict:
    perfil = conexao.execute(PERFIL, {"id_aluno": id_aluno}).mappings().first()
    if not perfil:
        return {}
    return {
        "montagem": perfil["montagem"], "ciclo": perfil["ciclo"], "eco_publico": perfil["eco_publico"],
        "iniciado_em": perfil["iniciado_em"].isoformat(),
        "vitorias": [{"ciclo": c, "regiao": r, "etapa": e, "em": q.isoformat()}
                     for (c, r, e), q in _vitorias(conexao, id_aluno).items()],
    }
