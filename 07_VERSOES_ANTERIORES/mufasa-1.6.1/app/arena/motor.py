import copy
import random

from app.arena import dados as d

ACOES_BASICAS = ("atacar", "defender", "observar")
LIMITE_LOG = 40


def _valor_tempo(t: str | None) -> str:
    return t if t in d.TEMPO else "bom"


def atributos_finais(montagem: dict, pontos: int, total_fixo: int | None = None) -> dict:
    classe = d.CLASSES[montagem["classe"]]
    distrib = {a: max(0, int(montagem.get("atributos", {}).get(a, 0))) for a in d.ATRIBUTOS}
    soma = sum(distrib.values())
    limite = pontos if total_fixo is None else total_fixo
    if total_fixo is not None:
        if soma == 0:
            distrib = {a: 0 for a in d.ATRIBUTOS}
            for i in range(limite):
                distrib[d.ATRIBUTOS[i % len(d.ATRIBUTOS)]] += 1
        else:
            escala = limite / soma
            distrib = {a: int(v * escala) for a, v in distrib.items()}
            resto = limite - sum(distrib.values())
            for a in sorted(distrib, key=lambda x: -montagem["atributos"].get(x, 0)):
                if resto <= 0:
                    break
                distrib[a] += 1
                resto -= 1
    elif soma > limite:
        raise ValueError("pontos_demais")
    final = {a: classe["base"][a] + distrib[a] * d.POR_PONTO[a] for a in d.ATRIBUTOS}
    for espaco in d.ESPACOS:
        item = d.ITENS.get(montagem["equipamento"].get(espaco))
        if item:
            for a, v in item["mod"].items():
                final[a] += v
    final["vida"] = max(30, final["vida"])
    final["mana"] = max(10, final["mana"])
    for a in ("ataque", "defesa", "agilidade", "foco"):
        final[a] = max(1, final[a])
    return final


def validar_montagem(montagem: dict, pontos: int, liberados: set) -> list[str]:
    erros = []
    if montagem.get("classe") not in d.CLASSES:
        return ["classe_invalida"]
    classe = d.CLASSES[montagem["classe"]]
    attrs = montagem.get("atributos", {})
    if set(attrs) - set(d.ATRIBUTOS) or any(not isinstance(v, int) or v < 0 for v in attrs.values()):
        erros.append("atributos_invalidos")
    elif sum(attrs.values()) > pontos:
        erros.append("pontos_demais")
    eq = montagem.get("equipamento", {})
    for espaco in d.ESPACOS:
        item = eq.get(espaco)
        if item not in d.ITENS or d.ITENS[item]["espaco"] != espaco:
            erros.append(f"item_invalido:{espaco}")
        elif item not in liberados:
            erros.append(f"item_bloqueado:{espaco}")
    hab = montagem.get("habilidades", [])
    if len(hab) != 3 or len(set(hab)) != 3 or any(h not in classe["habilidades"] for h in hab):
        erros.append("habilidades_invalidas")
    return erros


def combatente_jogador(montagem: dict, pontos: int, nome: str, visual: dict | None = None,
                       total_fixo: int | None = None) -> dict:
    at = atributos_finais(montagem, pontos, total_fixo)
    efeitos = [d.ITENS[i]["efeito"] for i in montagem["equipamento"].values() if d.ITENS.get(i, {}).get("efeito")]
    resist = {}
    for e in efeitos:
        if e.startswith("resiste_"):
            resist[e.split("_", 1)[1]] = 0.3
    if "anti_magia" in efeitos:
        for el in d.ELEMENTOS:
            resist[el] = resist.get(el, 0) + 0.25
        for f in d.FISICOS:
            resist[f] = resist.get(f, 0) - 0.10
    return {
        "lado": "jogador", "nome": nome, "classe": montagem["classe"], "visual": visual or {},
        "vida_max": at["vida"], "mana_max": at["mana"], "vida": at["vida"], "mana": at["mana"],
        "ataque": at["ataque"], "defesa": at["defesa"], "agilidade": at["agilidade"], "foco": at["foco"],
        "tipo_basico": d.ITENS[montagem["equipamento"]["arma"]]["tipo"],
        "efeitos": efeitos, "habilidades": list(montagem["habilidades"]),
        "maxima": d.CLASSES[montagem["classe"]]["maxima"], "resist": resist, "fraqueza": None,
        "recargas": {}, "estados": {}, "impeto": 0, "golpes_recebidos": 0, "ultima_acao": None,
    }


def _status_inimigo(pontos: int, mult: float) -> dict:
    return {
        "vida": round((110 + 7.5 * pontos) * mult),
        "ataque": round((12 + 0.8 * pontos) * mult),
        "defesa": round(9 + 0.7 * pontos),
        "agilidade": round(11 + 0.55 * pontos),
        "foco": round((11 + 0.8 * pontos) * mult),
    }


def _forca_ciclo(ciclo: int) -> float:
    return 1 + d.FORCA_POR_CICLO * max(0, ciclo - 1)


def combatente_inimigo(numero_regiao: int, etapa: int, ciclo: int = 1) -> dict:
    reg = d.regiao(numero_regiao)
    pontos = reg["pontos"][etapa - 1]
    forca = _forca_ciclo(ciclo) * d.AJUSTE.get(f"{numero_regiao}.{etapa}", 1.0)
    if etapa == 5:
        chefe = d.CHEFES[reg["chefe"]]
        st = _status_inimigo(pontos, 1.0)
        vida = round(st["vida"] * chefe["vida"] * forca)
        base = {"id": reg["chefe"], "nome": chefe["nome"], "titulo": chefe["titulo"], "forma": "chefe",
                "tipo": chefe["tipo"], "fraqueza": chefe["fraqueza"], "resiste": chefe["resiste"],
                "traco": None, "mecanica": chefe["mecanica"]}
        ataque = round(st["ataque"] * chefe["ataque"] * forca)
    else:
        ini = reg["inimigos"][etapa - 1]
        st = _status_inimigo(pontos, ini["mult"])
        vida = round(st["vida"] * forca)
        ataque = round(st["ataque"] * forca)
        base = dict(ini, titulo=None, mecanica=None)
    resist = {}
    if base.get("resiste"):
        resist[base["resiste"]] = 0.3
    comb = {
        "lado": "inimigo", "id": base["id"], "nome": base["nome"], "titulo": base.get("titulo"),
        "forma": base["forma"], "regiao": numero_regiao, "etapa": etapa,
        "vida_max": vida, "vida": vida, "mana_max": 0, "mana": 0,
        "ataque": ataque, "defesa": round(st["defesa"] * forca), "agilidade": st["agilidade"],
        "foco": round(st["foco"] * forca), "tipo_basico": base["tipo"], "fraqueza": base.get("fraqueza"),
        "resist": resist, "traco": base.get("traco"), "mecanica": base.get("mecanica"), "efeitos": [],
        "estados": {}, "recargas": {}, "impeto": 0, "golpes_recebidos": 0, "contador": 0, "fase": 1,
        "intencao": None, "carga": None, "ciclo": ciclo, "uso_tipos": {}, "camadas": 0, "fugiu": False,
        "furia": False, "max_rodadas": d.CHEFES[base["id"]].get("rodadas") if etapa == 5 else None,
    }
    if comb["mecanica"] == "integridade":
        comb["camadas"] = 4
    if comb["mecanica"] == "banca":
        comb["camadas"] = 0
    return comb


def combatente_eco(montagem: dict, nome: str, visual: dict | None = None) -> dict:
    c = combatente_jogador(montagem, d.PONTOS_DUELO, nome, visual, total_fixo=d.PONTOS_DUELO)
    c["lado"] = "inimigo"
    c["eco"] = True
    c["intencao"] = None
    c["carga"] = None
    c["mecanica"] = None
    c["traco"] = None
    c["forma"] = "leao"
    return c


def nova_luta(jogador: dict, inimigo: dict, tipo: str, semente: int, ciclo: int = 1, extra: dict | None = None,
              normalizar: bool = False) -> dict:
    if normalizar:
        jogador = dict(jogador)
    estado = {
        "versao": 1, "tipo": tipo, "semente": semente, "rodada": 1, "max_rodadas": inimigo.get("max_rodadas") or d.RODADAS_MAXIMAS,
        "ciclo": ciclo, "fim": None, "jogador": jogador, "inimigo": inimigo, "log": [], "revelado": False,
        "extra": extra or {},
    }
    _planejar(estado)
    return estado


def _rng(estado: dict, salto: int = 0) -> random.Random:
    return random.Random(estado["semente"] * 1000003 + estado["rodada"] * 7919 + salto)


def _log(estado: dict, texto: str, tipo: str = "info"):
    estado["log"].append({"r": estado["rodada"], "t": texto, "k": tipo})
    estado["log"] = estado["log"][-LIMITE_LOG:]


def _selos(rng: random.Random, n: int, preferidos: list[str]) -> list[str]:
    tipos = list(d.TIPOS)
    out = []
    for i in range(n):
        if preferidos and i < len(preferidos):
            out.append(preferidos[i])
        else:
            out.append(rng.choice(tipos))
    return out


def _planejar(estado: dict):
    ini = estado["inimigo"]
    if estado["fim"]:
        return
    rng = _rng(estado, 11)
    if ini.get("eco"):
        acao = escolher_acao(estado, "inimigo")
        ini["intencao"] = {"acao": acao, "texto": _texto_acao(ini, acao)}
        return
    if ini["carga"]:
        ini["intencao"] = {"acao": "solta_carga", "texto": f"Vai soltar {ini['carga']['nome']}",
                           "selos": ini["carga"]["selos"]}
        return
    mec = ini.get("mecanica")
    traco = ini.get("traco")
    fase_mec = _mecanica_da_fase(ini)
    forte_a_cada = 4 if traco == "carga" else 5
    if fase_mec == "equacao":
        ini["contador"] = ini.get("contador", 0) + 1
        if ini["contador"] >= 2:
            ini["contador"] = 0
            n = 3 if estado["ciclo"] < 3 else 4
            ini["carga"] = {"nome": "a Resolução", "poder": 3.2, "selos": _selos(rng, n, []), "tipo": ini["tipo_basico"]}
            ini["intencao"] = {"acao": "carregar", "texto": "Monta a Equação: na próxima rodada vem a Resolução",
                               "selos": ini["carga"]["selos"]}
            return
    if traco == "carga" or mec in ("padroes", "aprende", "integridade", "banca") or estado["rodada"] % forte_a_cada == 0:
        if estado["rodada"] % forte_a_cada == 0 and not ini["estados"].get("atordoado"):
            n = 2 if ini["regiao"] < 3 else 3
            if mec:
                n += 1
            nome = "Golpe Esmagador" if traco == "carga" else "Golpe Feroz"
            ini["carga"] = {"nome": nome, "poder": 2.6 if not mec else 2.9, "selos": _selos(rng, n, []),
                            "tipo": ini["tipo_basico"]}
            ini["intencao"] = {"acao": "carregar", "texto": f"Prepara {nome}", "selos": ini["carga"]["selos"]}
            return
    if traco == "foge" and ini["vida"] < 0.4 * ini["vida_max"] and not ini.get("fugiu"):
        ini["intencao"] = {"acao": "fugir", "texto": "Prepara a fuga para voltar curada"}
        return
    if traco == "cura" and estado["rodada"] % 3 == 0:
        ini["intencao"] = {"acao": "curar", "texto": "Vai recuperar vida"}
        return
    if traco == "rajada":
        ini["intencao"] = {"acao": "rajada", "texto": "Prepara uma rajada de 3 golpes"}
        return
    ini["intencao"] = {"acao": "golpe", "texto": f"Vai atacar com {d.TIPOS[_tipo_inimigo(ini, estado)][0].lower()}"}


def _mecanica_da_fase(ini: dict) -> str | None:
    if ini.get("mecanica") != "banca":
        return ini.get("mecanica")
    return {1: "padroes", 2: "equacao", 3: "integridade"}[ini.get("fase", 1)]


def _tipo_inimigo(ini: dict, estado: dict) -> str:
    if _mecanica_da_fase(ini) == "aprende" or (ini.get("mecanica") == "banca" and ini.get("fase") == 3):
        return d.ELEMENTOS[(estado["rodada"] // 2) % 3]
    return ini["tipo_basico"]


def _texto_acao(c: dict, acao: str) -> str:
    if acao == "atacar":
        return "Vai atacar"
    if acao == "defender":
        return "Vai se defender"
    if acao == "observar":
        return "Observa você"
    h = d.HABILIDADES.get(acao)
    return f"Vai usar {h['nome']}" if h else "Age"


def acoes_disponiveis(estado: dict, lado: str = "jogador") -> list[dict]:
    c = estado[lado]
    out = [{"id": "atacar", "nome": "Atacar", "tipo": c["tipo_basico"], "custo": 0, "pode": True},
           {"id": "defender", "nome": "Defender", "tipo": None, "custo": 0, "pode": True},
           {"id": "observar", "nome": "Observar", "tipo": None, "custo": 0, "pode": True}]
    for h in c["habilidades"]:
        hab = d.HABILIDADES[h]
        custo = _custo(c, hab)
        rec = c["recargas"].get(h, 0)
        out.append({"id": h, "nome": hab["nome"], "tipo": hab.get("tipo"), "custo": custo, "recarga": rec,
                    "pode": c["mana"] >= custo and rec == 0})
    maxima = d.HABILIDADES[c["maxima"]]
    out.append({"id": c["maxima"], "nome": maxima["nome"], "tipo": maxima.get("tipo"), "custo": 0, "maxima": True,
                "pode": c["impeto"] >= 100})
    return out


def _custo(c: dict, hab: dict) -> int:
    custo = hab.get("custo", 0)
    if "mana_barata" in c["efeitos"]:
        custo = int(round(custo * 0.8))
    return custo


def escolher_acao(estado: dict, lado: str) -> str:
    c = estado[lado]
    alvo = estado["inimigo" if lado == "jogador" else "jogador"]
    acoes = {a["id"]: a for a in acoes_disponiveis(estado, lado) if a["pode"]}
    if c["maxima"] in acoes:
        return c["maxima"]
    vida_pct = c["vida"] / c["vida_max"]
    if vida_pct < 0.4:
        for h in ("cura_oasis", "juramento"):
            if h in acoes:
                return h
    selos = (alvo.get("carga") or {}).get("selos") or []
    if selos:
        melhor, quebra = None, 0
        for aid, a in acoes.items():
            hab = d.HABILIDADES.get(aid, {})
            tipo = a["tipo"] if aid != "atacar" else c["tipo_basico"]
            golpes = hab.get("golpes", 2 if aid == "atacar" and "duplo" in c["efeitos"] else 1)
            q = min(golpes, selos.count(tipo)) if tipo else 0
            if q > quebra:
                melhor, quebra = aid, q
        if melhor and quebra >= len(selos):
            return melhor
        if melhor and quebra > 0 and len(selos) <= 2:
            return melhor
    if (alvo.get("intencao") or {}).get("acao") == "solta_carga" and vida_pct < 0.6:
        for h in ("muralha", "veu_lunar", "espinhos", "esquiva"):
            if h in acoes and not c["estados"].get("escudo") and not c["estados"].get("esquiva"):
                return h
        return "defender"
    if vida_pct < 0.55 and "bencao" in acoes and (c["estados"].get("queimar") or c["estados"].get("sangrar")):
        return "bencao"
    for h in ("rastrear",):
        if h in acoes and not alvo["estados"].get("marca"):
            return h
    for h in ("sangrar", "chama_crepuscular", "sol_meio_dia"):
        estado_dot = "sangrar" if h == "sangrar" else "queimar"
        if h in acoes and not alvo["estados"].get(estado_dot):
            return h
    for h in ("muralha", "veu_lunar", "espinhos", "esquiva"):
        if h in acoes and not c["estados"].get("escudo") and not c["estados"].get("esquiva") and vida_pct < 0.7 and c["mana"] > 30:
            return h
    melhor, valor = "atacar", _valor_dano(c, alvo, "atacar")
    for aid in acoes:
        if aid in ("atacar", "defender", "observar") or aid == c["maxima"]:
            continue
        v = _valor_dano(c, alvo, aid)
        if v > valor:
            melhor, valor = aid, v
    if c.get("ultima_acao") == melhor and _mecanica_da_fase(alvo) == "padroes":
        alternativas = [a for a in acoes if a not in (melhor, "observar")]
        if alternativas:
            alternativas.sort(key=lambda a: -_valor_dano(c, alvo, a))
            return alternativas[0]
    return melhor


def _valor_dano(c: dict, alvo: dict, acao: str) -> float:
    if acao == "atacar":
        tipo, poder, golpes = c["tipo_basico"], 1.0, 2 if "duplo" in c["efeitos"] else 1
        mult_g = 0.6 if golpes == 2 else 1.0
        base = (c["ataque"] + 6) * poder * mult_g * golpes
    else:
        hab = d.HABILIDADES.get(acao, {})
        if "poder" not in hab:
            return 0
        tipo, golpes = hab.get("tipo"), hab.get("golpes", 1)
        base = c[hab["escala"]] * hab["poder"] * golpes + 6 * golpes
    fator = 1.25 if tipo and alvo.get("fraqueza") == tipo else 1.0
    fator *= 1 - alvo.get("resist", {}).get(tipo, 0)
    if alvo.get("camadas", 0) > 0:
        return golpes * 10
    return base * fator


def _efetivo(c: dict, atributo: str) -> float:
    v = c[atributo]
    if atributo == "ataque" and c["estados"].get("enfraquecido"):
        v *= 0.8
    if atributo == "ataque" and c.get("furia"):
        v *= 1.3
    return v


def _dano(estado: dict, atacante: dict, alvo: dict, poder_base: float, tipo: str | None, mult: float,
          rng: random.Random, critico_garantido: bool = False, ignora_def: float = 0.0) -> dict:
    defesa = alvo["defesa"] * (1 - ignora_def)
    if alvo.get("defesa_extra"):
        defesa += alvo["defesa_extra"]
    bruto = (poder_base + 6) * mult * 40 / (40 + defesa)
    if tipo and alvo.get("fraqueza") == tipo:
        bruto *= 1.25
    if tipo:
        bruto *= 1 - min(0.75, alvo.get("resist", {}).get(tipo, 0))
    if alvo["estados"].get("marca"):
        bruto *= 1.25
    if "desespero" in atacante["efeitos"] and atacante["vida"] < 0.5 * atacante["vida_max"]:
        bruto *= 1.25
    chance_crit = 0.05 + atacante["foco"] * 0.004
    critico = critico_garantido or rng.random() < chance_crit
    if critico:
        bruto *= 1.5
    esquiva = 0.0
    if "esquiva" in alvo["efeitos"]:
        esquiva += 0.12
    if alvo["estados"].get("esquiva"):
        esquiva += 0.5
    if alvo.get("traco") == "esquiva" and tipo != "vento":
        esquiva += 0.25
    esquiva += max(0, alvo["agilidade"] - atacante["agilidade"]) * 0.004
    if tipo == "vento" and alvo.get("traco") == "esquiva":
        esquiva = 0
    if not critico_garantido and rng.random() < min(0.65, esquiva):
        return {"dano": 0, "critico": False, "esquivou": True}
    if alvo.get("traco") == "carapaca" and tipo in d.FISICOS:
        bruto *= 0.6
    return {"dano": max(1, int(round(bruto))), "critico": critico, "esquivou": False}


def _aplicar_dano(estado: dict, alvo: dict, valor: int, atacante: dict, tipo: str | None, eventos: list,
                  tempo_def: float = 1.0) -> int:
    if alvo["lado"] == "jogador":
        valor = int(round(valor * tempo_def))
        if "primeiro_golpe" in alvo["efeitos"] and alvo["golpes_recebidos"] == 0:
            valor = int(round(valor * 0.5))
        if alvo["estados"].get("defendendo"):
            valor = int(round(valor * 0.5))
    elif alvo["estados"].get("defendendo"):
        valor = int(round(valor * 0.5))
    alvo["golpes_recebidos"] += 1
    escudo = alvo["estados"].get("escudo", 0)
    if escudo:
        absorvido = min(escudo, valor)
        alvo["estados"]["escudo"] = escudo - absorvido
        if alvo["estados"]["escudo"] <= 0:
            alvo["estados"].pop("escudo", None)
        valor -= absorvido
        if absorvido:
            eventos.append({"e": "escudo", "alvo": alvo["lado"], "v": absorvido})
    alvo["vida"] = max(0, alvo["vida"] - valor)
    if tipo in d.FISICOS and atacante is not None and valor > 0:
        refl = 0
        if "reflete" in alvo["efeitos"]:
            refl += 0.15
        if alvo["estados"].get("espinhos"):
            refl += 0.3
        if alvo.get("traco") == "reflete":
            refl += 0.2
        if refl:
            volta = max(1, int(round(valor * refl)))
            atacante["vida"] = max(0, atacante["vida"] - volta)
            eventos.append({"e": "reflete", "alvo": atacante["lado"], "v": volta})
            _log(estado, f"{alvo['nome']} devolve {volta} de dano.", "dano")
    return valor


def _ganhar_impeto(c: dict, valor: int):
    if "maxima" not in c:
        return
    if "impeto" in c["efeitos"]:
        valor = int(round(valor * 1.25))
    c["impeto"] = min(100, c["impeto"] + valor)


def _quebrar_selos(estado: dict, alvo: dict, tipo: str | None, eventos: list):
    carga = alvo.get("carga")
    if not carga or not tipo:
        return
    if tipo in carga["selos"]:
        carga["selos"].remove(tipo)
        eventos.append({"e": "selo", "tipo": tipo, "restam": len(carga["selos"])})
        if not carga["selos"]:
            alvo["carga"] = None
            alvo["estados"]["atordoado"] = 1
            alvo["estados"]["quebrado"] = 1
            alvo["intencao"] = {"acao": "atordoado", "texto": "Selos quebrados: perdeu o golpe e ficou atordoado"}
            eventos.append({"e": "quebra", "alvo": alvo["lado"]})
            _log(estado, f"Todos os selos quebrados. {alvo['nome']} perde {carga['nome']} e fica atordoado.", "bom")


def _golpear(estado: dict, atacante: dict, alvo: dict, tipo: str | None, poder: float, golpes: int, mult: float,
             rng: random.Random, eventos: list, critico_garantido=False, rotulo="", roubo=0.0,
             dot: tuple | None = None, atordoar: float = 0.0) -> int:
    total = 0
    for g in range(golpes):
        if alvo["vida"] <= 0:
            break
        ignora = 0.3 if (rotulo == "básico" and "perfura" in atacante["efeitos"]) else 0.0
        mult_g = mult
        if alvo.get("camadas", 0) > 0:
            alvo["camadas"] -= 1
            eventos.append({"e": "camada", "restam": alvo["camadas"]})
            mult_g *= 0.2
            if alvo["camadas"] == 0:
                alvo["estados"]["atordoado"] = 1
                _log(estado, f"A Integridade de {alvo['nome']} desaba. Ele fica exposto por uma rodada.", "bom")
        r = _dano(estado, atacante, alvo, poder, tipo, mult_g, rng, critico_garantido, ignora)
        if r["esquivou"]:
            eventos.append({"e": "esquiva", "alvo": alvo["lado"]})
            _log(estado, f"{alvo['nome']} esquiva.", "info")
            continue
        aplicado = _aplicar_dano(estado, alvo, r["dano"], atacante, tipo, eventos)
        total += aplicado
        eventos.append({"e": "dano", "alvo": alvo["lado"], "v": aplicado, "critico": r["critico"], "tipo": tipo})
        if atacante["lado"] == "jogador" or atacante.get("eco"):
            _ganhar_impeto(atacante, 10)
        if alvo.get("mecanica") == "aprende" or (alvo.get("mecanica") == "banca" and alvo.get("fase") == 3):
            alvo["uso_tipos"][tipo or "nenhum"] = alvo["uso_tipos"].get(tipo or "nenhum", 0) + 1
        _quebrar_selos(estado, alvo, tipo, eventos)
        if r["critico"] and "sangra_critico" in atacante["efeitos"]:
            _por_dot(alvo, "sangrar", 2, atacante)
        if dot:
            _por_dot(alvo, dot[0], dot[1], atacante)
        if atordoar and rng.random() < atordoar:
            _atordoar(estado, alvo, eventos)
    if total and roubo:
        cura = int(round(total * roubo))
        atacante["vida"] = min(atacante["vida_max"], atacante["vida"] + cura)
        eventos.append({"e": "cura", "alvo": atacante["lado"], "v": cura})
    if total and "roubo" in atacante["efeitos"]:
        cura = int(round(total * 0.12))
        atacante["vida"] = min(atacante["vida_max"], atacante["vida"] + cura)
        if cura:
            eventos.append({"e": "cura", "alvo": atacante["lado"], "v": cura})
    return total


def _atordoar(estado: dict, alvo: dict, eventos: list):
    if "imune" in alvo["efeitos"] or alvo.get("mecanica") in ("banca",) and alvo.get("fase") == 3:
        _log(estado, f"{alvo['nome']} resiste ao atordoamento.", "info")
        return
    if alvo.get("forma") == "chefe" and alvo["estados"].get("atordoado_recente"):
        _log(estado, f"{alvo['nome']} já se recuperou do último atordoamento e resiste.", "info")
        return
    alvo["estados"]["atordoado"] = 1
    if alvo.get("forma") == "chefe":
        alvo["estados"]["atordoado_recente"] = 3
    if alvo.get("carga"):
        alvo["carga"] = None
    eventos.append({"e": "atordoado", "alvo": alvo["lado"]})
    _log(estado, f"{alvo['nome']} fica atordoado.", "bom" if alvo["lado"] == "inimigo" else "ruim")


def _por_dot(alvo: dict, tipo: str, rodadas: int, atacante: dict):
    forca = max(3, int(round(atacante["foco" if tipo == "queimar" else "ataque"] * 0.35)))
    if "brasa" in atacante["efeitos"]:
        rodadas += 1
        forca = int(round(forca * 1.2))
    atual = alvo["estados"].get(tipo)
    if not atual or atual["t"] < rodadas:
        alvo["estados"][tipo] = {"t": rodadas, "v": forca}


def _usar(estado: dict, ator: dict, alvo: dict, acao: str, tempo: str, rng: random.Random, eventos: list):
    mult_t = d.TEMPO[tempo][0]
    if ator["lado"] == "jogador" and estado["rodada"] == 1 and "primeiro" in ator["efeitos"]:
        mult_t *= 1.3
    erro = False
    eventos.append({"e": "acao", "lado": ator["lado"], "nome": _nome_acao(acao)})
    if _mecanica_da_fase(alvo) == "padroes" and ator.get("ultima_acao") == acao and acao not in ("defender",):
        erro = True
        _log(estado, f"{alvo['nome']} leu o seu padrão: {_nome_acao(acao)} de novo. O golpe volta contra você.", "ruim")
        eventos.append({"e": "padrao", "alvo": ator["lado"]})
    ator["ultima_acao"] = acao
    if tempo == "perfeito" and ator["lado"] == "jogador" and acao not in ("defender", "observar"):
        _ganhar_impeto(ator, 10)
        eventos.append({"e": "tempo", "q": "perfeito"})
    if acao == "defender":
        ator["estados"]["defendendo"] = 1
        ator["mana"] = min(ator["mana_max"], ator["mana"] + 12)
        _log(estado, f"{ator['nome']} se defende e recupera 12 de mana.", "info")
        return
    if acao == "observar":
        estado["revelado"] = True
        ator["estados"]["foco_total"] = 1
        _ganhar_impeto(ator, 15)
        _log(estado, f"{ator['nome']} observa: o próximo golpe crítico é garantido.", "info")
        return
    if acao == "atacar":
        golpes = 2 if "duplo" in ator["efeitos"] else 1
        poder = ator["ataque"] if "enfraquecido" not in ator["estados"] else ator["ataque"] * 0.8
        mult = mult_t * (0.6 if golpes == 2 else 1.0)
        if erro:
            mult *= 0.5
        crit = bool(ator["estados"].pop("foco_total", None))
        total = _golpear(estado, ator, alvo, ator["tipo_basico"], poder, golpes, mult, rng, eventos, crit, "básico")
        _log(estado, f"{ator['nome']} ataca: {total} de dano.", "dano")
        if "atordoa" in ator["efeitos"] and total and rng.random() < 0.2:
            _atordoar(estado, alvo, eventos)
        if erro and total:
            _refletir_padrao(estado, ator, total, eventos)
        return
    hab = d.HABILIDADES[acao]
    if hab.get("maxima"):
        ator["impeto"] = 0
    else:
        ator["mana"] -= _custo(ator, hab)
        if hab.get("recarga"):
            ator["recargas"][acao] = hab["recarga"] + 1
    _executar_habilidade(estado, ator, alvo, acao, hab, mult_t * (0.5 if erro else 1.0), rng, eventos, erro)
    if "eco" in ator["efeitos"] and not hab.get("maxima") and rng.random() < 0.2:
        _log(estado, f"O Brinco do Eco repete {hab['nome']}.", "bom")
        _executar_habilidade(estado, ator, alvo, acao, hab, mult_t * 0.5, rng, eventos, False)


def _nome_acao(acao: str) -> str:
    if acao in ("atacar", "defender", "observar"):
        return {"atacar": "Atacar", "defender": "Defender", "observar": "Observar"}[acao]
    return d.HABILIDADES[acao]["nome"]


def _nome_intencao(ini: dict, acao: str) -> str:
    if acao == "solta_carga" and ini.get("carga"):
        return ini["carga"]["nome"][0].upper() + ini["carga"]["nome"][1:]
    return {"carregar": "Concentra forças", "fugir": "Recua na névoa", "curar": "Recupera o fôlego",
            "rajada": "Rajada", "golpe": "Golpe"}.get(acao, "Golpe")


def _refletir_padrao(estado: dict, ator: dict, total: int, eventos: list):
    volta = max(1, int(round(total * 0.3)))
    ator["vida"] = max(0, ator["vida"] - volta)
    eventos.append({"e": "dano", "alvo": ator["lado"], "v": volta, "critico": False, "tipo": None})


def _executar_habilidade(estado, ator, alvo, acao, hab, mult, rng, eventos, erro):
    nome = hab["nome"]
    feito = []
    if hab.get("cura_pct"):
        cura = int(round(ator["vida_max"] * hab["cura_pct"]))
        ator["vida"] = min(ator["vida_max"], ator["vida"] + cura)
        eventos.append({"e": "cura", "alvo": ator["lado"], "v": cura})
        feito.append(f"recupera {cura} de vida")
    if hab.get("cura"):
        attr, fator = hab["cura"]
        cura = int(round(ator[attr] * fator + 10))
        ator["vida"] = min(ator["vida_max"], ator["vida"] + cura)
        eventos.append({"e": "cura", "alvo": ator["lado"], "v": cura})
        feito.append(f"recupera {cura} de vida")
    if hab.get("escudo"):
        attr, fator, base = hab["escudo"]
        valor = int(round(ator[attr] * fator + base))
        ator["estados"]["escudo"] = ator["estados"].get("escudo", 0) + valor
        feito.append(f"ganha escudo de {valor}")
    if hab.get("refletir"):
        ator["estados"]["espinhos"] = hab["refletir"]
    if hab.get("esquiva"):
        ator["estados"]["esquiva"] = hab["esquiva"]
        feito.append("fica mais difícil de acertar")
    if hab.get("preparar"):
        ator["estados"]["foco_total"] = 1
    if hab.get("marca"):
        alvo["estados"]["marca"] = hab["marca"]
        feito.append(f"marca {alvo['nome']}")
    if hab.get("purificar"):
        for k in ("queimar", "sangrar", "enfraquecido", "veneno"):
            ator["estados"].pop(k, None)
    if hab.get("regenerar"):
        ator["estados"]["regenerar"] = hab["regenerar"]
        feito.append("regenera")
    if hab.get("enfraquecer"):
        alvo["estados"]["enfraquecido"] = hab["enfraquecer"]
        feito.append(f"enfraquece {alvo['nome']}")
    if "poder" in hab:
        crit = hab.get("critico", False) or bool(ator["estados"].pop("foco_total", None))
        dot = None
        if hab.get("queimar"):
            dot = ("queimar", hab["queimar"])
        if hab.get("sangrar"):
            dot = ("sangrar", hab["sangrar"])
        poder = _efetivo(ator, hab["escala"]) * hab["poder"]
        total = _golpear(estado, ator, alvo, hab.get("tipo"), poder, hab.get("golpes", 1), mult, rng, eventos,
                         crit, nome, hab.get("roubo", 0.0), dot, hab.get("atordoar", 0.0))
        feito.insert(0, f"{total} de dano")
        if erro and total:
            _refletir_padrao(estado, ator, total, eventos)
    elif hab.get("atordoar"):
        if rng.random() < hab["atordoar"]:
            _atordoar(estado, alvo, eventos)
        else:
            feito.append(f"{alvo['nome']} não se abala")
    _log(estado, f"{ator['nome']} usa {nome}: " + (", ".join(feito) if feito else "efeito aplicado") + ".", "dano")


def _acao_inimigo(estado: dict, tempo_def: str, rng: random.Random, eventos: list):
    ini, jog = estado["inimigo"], estado["jogador"]
    if ini["vida"] <= 0:
        return
    if ini["estados"].get("atordoado"):
        _log(estado, f"{ini['nome']} está atordoado e perde a vez.", "bom")
        return
    if ini.get("eco"):
        acao = escolher_acao(estado, "inimigo")
        _usar(estado, ini, jog, acao, "bom", rng, eventos)
        return
    intent = ini.get("intencao") or {"acao": "golpe"}
    acao = intent["acao"]
    eventos.append({"e": "acao", "lado": "inimigo", "nome": _nome_intencao(ini, acao)})
    td = d.TEMPO[tempo_def][1]
    if tempo_def == "perfeito":
        _ganhar_impeto(jog, 8)
        eventos.append({"e": "bloqueio", "q": "perfeito"})
    atk = _efetivo(ini, "ataque")
    tipo = _tipo_inimigo(ini, estado)
    if acao == "carregar":
        _log(estado, f"{ini['nome']} concentra forças. Selos: {' '.join(d.TIPOS[s][1] for s in ini['carga']['selos'])}.", "aviso")
        return
    if acao == "solta_carga":
        carga = ini["carga"]
        ini["carga"] = None
        r = _dano(estado, ini, jog, atk * carga["poder"], carga["tipo"], 1.0, rng)
        if r["esquivou"]:
            _log(estado, f"{jog['nome']} esquiva de {carga['nome']}!", "bom")
            eventos.append({"e": "esquiva", "alvo": "jogador"})
            return
        v = _aplicar_dano(estado, jog, r["dano"], ini, carga["tipo"], eventos, td)
        eventos.append({"e": "dano", "alvo": "jogador", "v": v, "critico": True, "tipo": carga["tipo"], "forte": True})
        _log(estado, f"{ini['nome']} solta {carga['nome']}: {v} de dano.", "ruim")
        return
    if acao == "fugir":
        if ini["estados"].get("queimar") or ini["estados"].get("sangrar"):
            _log(estado, f"{ini['nome']} tenta fugir, mas o ferimento a segura.", "bom")
            return
        cura = int(round(ini["vida_max"] * 0.3))
        ini["vida"] = min(ini["vida_max"], ini["vida"] + cura)
        ini["fugiu"] = True
        eventos.append({"e": "cura", "alvo": "inimigo", "v": cura})
        _log(estado, f"{ini['nome']} some no mato e volta com {cura} de vida a mais.", "ruim")
        return
    if acao == "curar":
        cura = int(round(ini["vida_max"] * 0.12))
        ini["vida"] = min(ini["vida_max"], ini["vida"] + cura)
        eventos.append({"e": "cura", "alvo": "inimigo", "v": cura})
        _log(estado, f"{ini['nome']} recupera {cura} de vida.", "ruim")
        return
    golpes = 3 if acao == "rajada" else 1
    poder = atk * (0.5 if golpes == 3 else 1.0)
    if ini.get("traco") == "furia" and ini["vida"] < 0.5 * ini["vida_max"]:
        poder *= 1.3
    total = 0
    for _ in range(golpes):
        r = _dano(estado, ini, jog, poder, tipo, 1.0, rng)
        if r["esquivou"]:
            eventos.append({"e": "esquiva", "alvo": "jogador"})
            continue
        v = _aplicar_dano(estado, jog, r["dano"], ini, tipo, eventos, td)
        total += v
        eventos.append({"e": "dano", "alvo": "jogador", "v": v, "critico": r["critico"], "tipo": tipo})
    if ini.get("traco") == "drena" and total:
        cura = int(round(total * 0.4))
        ini["vida"] = min(ini["vida_max"], ini["vida"] + cura)
    if ini.get("traco") == "veneno" and total:
        jog["estados"]["veneno"] = {"t": 3, "v": max(3, int(round(ini["ataque"] * 0.3)))}
    _log(estado, f"{ini['nome']} ataca: {total} de dano." if total else f"{ini['nome']} erra o ataque.",
         "ruim" if total else "bom")


def _fim_de_rodada(estado: dict, eventos: list):
    for lado in ("jogador", "inimigo"):
        c = estado[lado]
        if c["vida"] <= 0:
            continue
        for dot, nome in (("queimar", "queimadura"), ("sangrar", "sangramento"), ("veneno", "veneno")):
            e = c["estados"].get(dot)
            if e:
                c["vida"] = max(0, c["vida"] - e["v"])
                eventos.append({"e": "dano", "alvo": lado, "v": e["v"], "critico": False, "tipo": dot})
                _log(estado, f"{c['nome']} sofre {e['v']} de {nome}.", "dano")
                e["t"] -= 1
                if e["t"] <= 0:
                    c["estados"].pop(dot, None)
        regen = 0
        if "regenera" in c["efeitos"]:
            regen += int(round(c["vida_max"] * 0.03))
        if c["estados"].get("regenerar"):
            regen += int(round(c["vida_max"] * 0.06))
        if regen and c["vida"] > 0:
            c["vida"] = min(c["vida_max"], c["vida"] + regen)
        if "mana_max" in c and c["mana_max"]:
            c["mana"] = min(c["mana_max"], c["mana"] + 4 + (8 if "mana_extra" in c["efeitos"] else 0))
        for k in ("defendendo", "quebrado"):
            c["estados"].pop(k, None)
        for k in ("enfraquecido", "marca", "esquiva", "espinhos", "regenerar", "atordoado_recente"):
            if c["estados"].get(k):
                c["estados"][k] -= 1
                if c["estados"][k] <= 0:
                    c["estados"].pop(k, None)
        for h in list(c["recargas"]):
            c["recargas"][h] -= 1
            if c["recargas"][h] <= 0:
                c["recargas"].pop(h)
    ini = estado["inimigo"]
    mec = _mecanica_da_fase(ini)
    if mec == "aprende" and estado["rodada"] % 2 == 0 and ini["uso_tipos"]:
        tipo = max(ini["uso_tipos"], key=ini["uso_tipos"].get)
        if tipo in d.TIPOS:
            ini["resist"] = {tipo: 0.5}
            ini["uso_tipos"] = {}
            eventos.append({"e": "aprende", "tipo": tipo})
            _log(estado, f"{ini['nome']} aprendeu com você e agora resiste a {d.TIPOS[tipo][0].lower()}.", "aviso")
    if mec == "integridade" and estado["rodada"] % 3 == 0 and ini["vida"] > 0:
        antes = ini["camadas"]
        ini["camadas"] = min(4, ini["camadas"] + 2)
        if ini["camadas"] > antes:
            _log(estado, f"{ini['nome']} refaz a Integridade: {ini['camadas']} camadas.", "aviso")
    if ini.get("mecanica") == "banca" and ini["vida"] > 0:
        pct = ini["vida"] / ini["vida_max"]
        nova = 1 if pct > 0.66 else 2 if pct > 0.33 else 3
        if nova > ini["fase"]:
            ini["fase"] = nova
            ini["carga"] = None
            ini["contador"] = 0
            nomes = {2: "Defesa", 3: "Arguição"}
            if nova == 3:
                ini["camadas"] = 4
            eventos.append({"e": "fase", "fase": nova})
            _log(estado, f"A Banca muda de fase: {nomes[nova]}.", "aviso")
    if estado["ciclo"] >= 3 and ini.get("forma") == "chefe" and not ini.get("furia") and 0 < ini["vida"] < 0.2 * ini["vida_max"]:
        ini["furia"] = True
        eventos.append({"e": "furia"})
        _log(estado, f"{ini['nome']} entra em fúria: ataque 30% maior.", "aviso")
    if ini["estados"].get("atordoado"):
        ini["estados"]["atordoado"] -= 1
        if ini["estados"]["atordoado"] <= 0:
            ini["estados"].pop("atordoado", None)
    jog = estado["jogador"]
    if jog["estados"].get("atordoado"):
        jog["estados"]["atordoado"] -= 1
        if jog["estados"]["atordoado"] <= 0:
            jog["estados"].pop("atordoado", None)


def _ordem(estado: dict) -> list[str]:
    jog, ini = estado["jogador"], estado["inimigo"]
    if estado["rodada"] == 1 and "primeiro" in jog["efeitos"]:
        return ["jogador", "inimigo"]
    if "ultimo" in jog["efeitos"]:
        return ["inimigo", "jogador"]
    if ini.get("eco") and "ultimo" in ini["efeitos"]:
        return ["jogador", "inimigo"]
    if (ini.get("intencao") or {}).get("acao") in ("carregar",):
        return ["jogador", "inimigo"]
    return ["jogador", "inimigo"] if jog["agilidade"] >= ini["agilidade"] else ["inimigo", "jogador"]


def jogar(estado: dict, acao: str, tempo_ataque: str | None = "bom", tempo_defesa: str | None = "bom") -> tuple[dict, list]:
    if estado["fim"]:
        raise ValueError("luta_encerrada")
    estado = copy.deepcopy(estado)
    jog, ini = estado["jogador"], estado["inimigo"]
    validas = {a["id"]: a for a in acoes_disponiveis(estado)}
    if acao not in validas:
        raise ValueError("acao_invalida")
    if not validas[acao]["pode"]:
        raise ValueError("acao_indisponivel")
    ta, td = _valor_tempo(tempo_ataque), _valor_tempo(tempo_defesa)
    rng = _rng(estado)
    eventos = []
    estado["revelado"] = False
    ordem = _ordem(estado)
    eventos.append({"e": "ordem", "ordem": ordem})
    for lado in ordem:
        if jog["vida"] <= 0 or ini["vida"] <= 0:
            break
        if lado == "jogador":
            if jog["estados"].get("atordoado"):
                _log(estado, f"{jog['nome']} está atordoado e perde a vez.", "ruim")
                continue
            _usar(estado, jog, ini, acao, ta, rng, eventos)
        else:
            _acao_inimigo(estado, td, rng, eventos)
    if jog["vida"] > 0 and ini["vida"] > 0:
        _fim_de_rodada(estado, eventos)
    _verificar_fim(estado)
    if not estado["fim"]:
        estado["rodada"] += 1
        if estado["rodada"] > estado["max_rodadas"]:
            pj = jog["vida"] / jog["vida_max"]
            pi = ini["vida"] / ini["vida_max"]
            estado["fim"] = "vitoria" if pj > pi else "derrota"
            _log(estado, "O tempo acabou. Vence quem tem mais vida em porcentagem.", "aviso")
        else:
            _planejar(estado)
    eventos.append({"e": "fim", "resultado": estado["fim"]} if estado["fim"] else {"e": "rodada", "n": estado["rodada"]})
    return estado, eventos


def _verificar_fim(estado: dict):
    jog, ini = estado["jogador"], estado["inimigo"]
    if ini["vida"] <= 0 and jog["vida"] <= 0:
        estado["fim"] = "vitoria" if estado["tipo"] != "chefe" else "derrota"
    elif ini["vida"] <= 0:
        estado["fim"] = "vitoria"
        _log(estado, f"{ini['nome']} cai. Vitória.", "bom")
    elif jog["vida"] <= 0:
        estado["fim"] = "derrota"
        _log(estado, f"{jog['nome']} cai. Derrota.", "ruim")


def desistir(estado: dict) -> dict:
    estado = copy.deepcopy(estado)
    estado["fim"] = "desistencia"
    _log(estado, "Você recuou da luta.", "info")
    return estado


def simular(estado: dict, tempo: str = "bom", limite: int = 60) -> dict:
    n = 0
    while not estado["fim"] and n < limite:
        acao = escolher_acao(estado, "jogador")
        estado, _ = jogar(estado, acao, tempo, tempo)
        n += 1
    return estado


def visao_publica(estado: dict) -> dict:
    jog, ini = estado["jogador"], estado["inimigo"]

    def lado(c, mostrar_tudo):
        base = {k: c.get(k) for k in ("nome", "titulo", "classe", "forma", "visual", "vida", "vida_max", "mana",
                                       "mana_max", "impeto", "camadas", "fase", "id", "regiao", "etapa", "furia",
                                       "eco", "tipo_basico")}
        base["estados"] = {k: v if not isinstance(v, dict) else v.get("t") for k, v in c["estados"].items()
                           if k not in ("atordoado_recente",)}
        base["resist"] = c.get("resist") if mostrar_tudo or estado.get("revelado") else None
        base["fraqueza"] = c.get("fraqueza") if mostrar_tudo or estado.get("revelado") else None
        if mostrar_tudo:
            base.update({k: c[k] for k in ("ataque", "defesa", "agilidade", "foco")})
        return base

    intent = ini.get("intencao") or {}
    return {
        "tipo": estado["tipo"], "rodada": estado["rodada"], "max_rodadas": estado["max_rodadas"],
        "ciclo": estado["ciclo"], "fim": estado["fim"], "jogador": lado(jog, True), "inimigo": lado(ini, False),
        "intencao": {"acao": intent.get("acao"), "texto": intent.get("texto"),
                     "selos": list((ini.get("carga") or {}).get("selos") or [])},
        "acoes": acoes_disponiveis(estado), "log": estado["log"][-12:], "ordem": _ordem(estado) if not estado["fim"] else None,
        "aviso_padrao": _mecanica_da_fase(ini) == "padroes" and jog.get("ultima_acao"),
        "ultima_acao": jog.get("ultima_acao"), "extra": estado.get("extra", {}),
    }
