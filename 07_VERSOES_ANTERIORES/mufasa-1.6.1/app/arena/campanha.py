from datetime import date

from app.arena import dados as d


def pontos_de(xp: int) -> int:
    return max(0, int(xp)) // d.XP_POR_PONTO


def itens_liberados(vitorias: set) -> set:
    liberados = set(d.INICIAIS)
    for (_ciclo, reg, et) in vitorias:
        item = d.LIBERA_POR_ETAPA.get((reg, et))
        if item:
            liberados.add(item)
    return liberados


def requisito_item(item: str) -> str | None:
    if item in d.INICIAIS:
        return None
    for (reg, et), i in d.LIBERA_POR_ETAPA.items():
        if i == item:
            alvo = d.CHEFES[d.regiao(reg)["chefe"]]["nome"] if et == 5 else d.regiao(reg)["inimigos"][et - 1]["nome"]
            return f"Vença {alvo} ({d.regiao(reg)['nome']})"
    return None


def preparo(entregas: list[dict]) -> dict:
    por_regiao = {r["numero"]: 0 for r in d.REGIOES}
    for e in entregas:
        area = d.area_de(e.get("materia") or "")
        for r in por_regiao:
            por_regiao[r] += 2 if area == r else 1
    return por_regiao


def intervalo(ciclo: int) -> int:
    return d.DIAS_ENTRE_CHEFES if ciclo == 1 else d.DIAS_ENTRE_CHEFES_CICLO


def mapa(ciclo: int, vitorias: dict, hoje: date, ciclo_iniciado_em: date, pontos_preparo: dict,
         tentativas_hoje: int, entregou_hoje: bool, demonstracao: bool = False) -> list[dict]:
    do_ciclo = {(r, e): quando for (c, r, e), quando in vitorias.items() if c == ciclo}
    tentativas_max = d.TENTATIVAS_CHEFE_DIA + (1 if entregou_hoje else 0)
    regioes = []
    anterior_chefe = ciclo_iniciado_em
    liberada = True
    for reg in d.REGIOES:
        n = reg["numero"]
        etapas = []
        for et in range(1, 6):
            vencida = (n, et) in do_ciclo
            if demonstracao:
                situacao = "vencida" if vencida else "disponivel"
            elif vencida:
                situacao = "vencida"
            elif not liberada:
                situacao = "bloqueada"
            elif et == 1 or (n, et - 1) in do_ciclo:
                situacao = "disponivel"
            else:
                situacao = "bloqueada"
            item = {"etapa": et, "situacao": situacao, "pontos": reg["pontos"][et - 1],
                    "vencida_em": do_ciclo.get((n, et)).isoformat() if do_ciclo.get((n, et)) else None}
            if et < 5:
                ini = reg["inimigos"][et - 1]
                item.update({"id": ini["id"], "nome": ini["nome"], "forma": ini["forma"], "traco": ini["traco"]})
            else:
                chefe = d.CHEFES[reg["chefe"]]
                dias = (hoje - (anterior_chefe.date() if hasattr(anterior_chefe, "date") else anterior_chefe)).days
                faltam_dias = max(0, intervalo(ciclo) - dias)
                req = {
                    "trilha": sum(1 for e in range(1, 5) if (n, e) in do_ciclo),
                    "faltam_dias": faltam_dias,
                    "preparo": pontos_preparo.get(n, 0), "preparo_meta": reg["preparo"],
                    "tentativas": max(0, tentativas_max - tentativas_hoje), "tentativas_max": tentativas_max,
                }
                pronto = (req["trilha"] == 4 and faltam_dias == 0 and req["preparo"] >= reg["preparo"]
                          and req["tentativas"] > 0)
                if demonstracao:
                    situacao = "disponivel"
                elif vencida:
                    situacao = "vencida"
                elif item["situacao"] == "disponivel" and not pronto:
                    situacao = "preparando"
                item.update({"id": reg["chefe"], "nome": chefe["nome"], "titulo": chefe["titulo"], "forma": "chefe",
                             "requisitos": req, "situacao": situacao, "aviso": chefe["aviso"]})
            etapas.append(item)
        venceu_chefe = (n, 5) in do_ciclo
        regioes.append({"numero": n, "nome": reg["nome"], "area": reg["area"], "etapas": etapas,
                        "aberta": demonstracao or liberada, "concluida": venceu_chefe})
        if venceu_chefe:
            anterior_chefe = do_ciclo[(n, 5)]
        else:
            liberada = False
    return regioes


def pode_lutar(regioes: list[dict], regiao: int, etapa: int) -> tuple[bool, str]:
    et = regioes[regiao - 1]["etapas"][etapa - 1]
    if et["situacao"] in ("disponivel", "vencida"):
        return True, ""
    if et["situacao"] == "preparando":
        req = et["requisitos"]
        if req["trilha"] < 4:
            return False, "Vença a trilha inteira antes do Mestre."
        if req["faltam_dias"]:
            return False, f"O Mestre ainda não aceita o desafio. Faltam {req['faltam_dias']} dia(s)."
        if req["preparo"] < req["preparo_meta"]:
            return False, "Faltam entregas no prazo para enfrentar este Mestre."
        return False, "Você já usou as tentativas de hoje contra este Mestre."
    return False, "Esta etapa ainda está bloqueada."


def ciclo_concluido(vitorias: dict, ciclo: int) -> bool:
    return (ciclo, 5, 5) in vitorias
