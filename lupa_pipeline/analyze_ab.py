"""
analyze_ab.py — Análise A/B da hipótese do TG: o léxico brasileiro melhora a detecção sem aumentar demais os falsos positivos?

Compara, para cada URL já avaliada pela API (arquivos de dataset/ gerados pelo `collect`):
  A = score_final         (Lupa completo, com o léxico BR)
  B = score_final_sem_br  (mesmo score, com o léxico BR subtraído; variante exata calculada no worker)
Positivo = score >= 50 (tier alto ou crítico). Métricas por grupo, com IC 95% de Wilson, e teste de McNemar exato nos pares.

Uso (dentro do Docker):
  docker compose run --rm pipeline lupa_pipeline.analyze_ab   (lê dataset/, grava lupa_pipeline/resultados/resultado_ab.md)

Duas leituras para cada grupo, sempre separadas:
  - "analisáveis": só status=analisado (a URL respondeu e foi seguida);
  - "todas": erro conta como NÃO detectado (para maliciosas) ou como negativo (para benignas); nunca como acerto.
"""

import argparse
import csv
import glob
import math
import os
import re
from collections import defaultdict

LIMIAR = 50
GRUPOS = ["mal_br_300", "ben_br_300", "mal_intl_300", "ben_intl_300"]
BASE = os.path.dirname(__file__)


def wilson(k: int, n: int, z: float = 1.96) -> tuple[float, float]:
    if n == 0:
        return (0.0, 0.0)
    p = k / n
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def mcnemar_exato(b: int, c: int) -> float:
    """p bilateral exato (binomial, p=0,5) para as discordâncias b (A sim/B não) e c (A não/B sim)."""
    n = b + c
    if n == 0:
        return 1.0
    k = min(b, c)
    cauda = sum(math.comb(n, i) for i in range(0, k + 1)) / 2**n
    return min(1.0, 2 * cauda)


def diff_pareada(b: int, c: int, n: int) -> tuple[float, float, float]:
    """Diferença A−B em proporção (pareada), com IC 95% por aproximação normal. Devolve (diff, inf, sup)."""
    if n == 0:
        return (0.0, 0.0, 0.0)
    d = (b - c) / n
    se = math.sqrt(max((b + c) - (b - c) ** 2 / n, 0.0)) / n
    return (d, d - 1.96 * se, d + 1.96 * se)


def num(v):
    try:
        return float(v)
    except (TypeError, ValueError):
        return None


def p95(valores: list[float]) -> float | None:
    if not valores:
        return None
    v = sorted(valores)
    return v[min(len(v) - 1, math.ceil(0.95 * len(v)) - 1)]


def ler_grupo(grupo: str, pasta: str) -> list[dict]:
    arqs = [f for f in glob.glob(os.path.join(pasta, f"lupa_br_dataset_{grupo}_*.csv")) if "_partial" not in f]
    if not arqs:
        return []
    return list(csv.DictReader(open(sorted(arqs)[-1], encoding="utf-8")))


def avaliar(linhas: list[dict], maliciosa: bool, campo_a: str = "score_final", campo_b: str = "score_final_sem_br") -> dict:
    """Pura: contagens A/B sobre as analisáveis e sobre todas (erro = não detectado)."""
    res = {}
    for nome, filtro in (("analisaveis", True), ("todas", False)):
        n = a_pos = b_pos = so_a = so_b = 0
        for r in linhas:
            ok = r.get("status") == "analisado" and num(r.get(campo_a)) is not None and num(r.get(campo_b)) is not None
            if filtro and not ok:
                continue
            n += 1
            a = ok and num(r[campo_a]) >= LIMIAR
            b = ok and num(r[campo_b]) >= LIMIAR
            a_pos += a
            b_pos += b
            so_a += a and not b
            so_b += b and not a
        res[nome] = {"n": n, "a": a_pos, "b": b_pos, "so_a": so_a, "so_b": so_b}
    return res


def linha_tabela(rotulo: str, d: dict) -> str:
    n = d["n"]
    if n == 0:
        return f"| {rotulo} | 0 | — | — | — | — |"
    la, ua = wilson(d["a"], n)
    lb, ub = wilson(d["b"], n)
    diff, li, ls = diff_pareada(d["so_a"], d["so_b"], n)
    p = mcnemar_exato(d["so_a"], d["so_b"])
    return (f"| {rotulo} | {n} | {100 * d['a'] / n:.1f}% ({100 * la:.1f}–{100 * ua:.1f}) | {100 * d['b'] / n:.1f}% ({100 * lb:.1f}–{100 * ub:.1f}) "
            f"| {100 * diff:+.1f} pp ({100 * li:+.1f} a {100 * ls:+.1f}) | {p:.3f} |")


def main():
    ap = argparse.ArgumentParser(description="Análise A/B (com × sem léxico BR)")
    ap.add_argument("--dataset", default=os.path.join(BASE, "..", "dataset"))
    ap.add_argument("--out", default=os.path.join(BASE, "resultados", "resultado_ab.md"))
    args = ap.parse_args()

    dados = {g: ler_grupo(g, args.dataset) for g in GRUPOS}
    L = ["# Resultado A/B: Lupa com × sem léxico BR", "",
         f"Positivo = score ≥ {LIMIAR}. A = score final com o léxico; B = score final sem o léxico (variante exata). "
         "Taxa de detecção (maliciosas) ou de falso positivo (benignas), IC 95% de Wilson entre parênteses; "
         "diferença A−B pareada com IC 95%; p do McNemar exato.", ""]
    for g in GRUPOS:
        linhas = dados[g]
        mal = g.startswith("mal")
        L += [f"## {g}", ""]
        if not linhas:
            L += ["Sem dados (grupo ainda não avaliado).", ""]
            continue
        r = avaliar(linhas, mal)
        medida = "detecção" if mal else "falso positivo"
        L += [f"| Conjunto | N | A ({medida}) | B ({medida}) | A−B | p (McNemar) |", "|---|---|---|---|---|---|",
              linha_tabela("analisáveis", r["analisaveis"]), linha_tabela("todas (erro = não detectado)", r["todas"]), ""]
        if not mal:  # FP por estrato (popular × institucional_dificil)
            est = defaultdict(list)
            for x in linhas:
                est[x.get("benign_stratum") or "(sem estrato)"].append(x)
            if len(est) > 1 or "(sem estrato)" not in est:
                L += ["Falsos positivos por estrato:", "", "| Estrato | N | A | B | A−B | p |", "|---|---|---|---|---|---|"]
                for k, v in sorted(est.items()):
                    L.append(linha_tabela(k, avaliar(v, False)["analisaveis"]))
                L.append("")
        # sensibilidade: sem WHOIS/SSL (aditivo)
        s = avaliar(linhas, mal, "score_aditivo", "score_aditivo_sem_whois")["analisaveis"]
        if s["n"]:
            L += [f"Sensibilidade (aditivo com × sem WHOIS/SSL, analisáveis): {s['a']}/{s['n']} × {s['b']}/{s['n']} positivos.", ""]
        t = [num(x.get("tempo_analise_ms")) for x in linhas if x.get("status") == "analisado"]
        t = [v / 1000 for v in t if v is not None]
        if t:
            L += [f"Tempo de análise (s): mediana {sorted(t)[len(t) // 2]:.1f}; P95 {p95(t):.1f}; máximo {max(t):.1f} (n={len(t)}).", ""]

    # Comparação mal_br × mal_intl no ganho do léxico (hipótese: ganho maior em BR)
    L += ["## Resumo para a hipótese", "",
          "- Ganho de detecção do léxico BR em maliciosas BR (A−B, analisáveis): ver tabela de `mal_br_300`; meta do PTG ≥ 8 pp.",
          "- Falso positivo em benignas BR: ver `ben_br_300`; meta < 5%, aumento causado pelo léxico ≤ 2 pp.",
          "- Ressalva: maliciosas internacionais têm mais URLs vivas (viés de vivacidade); por isso a leitura principal é sobre as analisáveis.", ""]
    os.makedirs(os.path.dirname(args.out), exist_ok=True)
    open(args.out, "w", encoding="utf-8").write("\n".join(L) + "\n")
    print("\n".join(L))


if __name__ == "__main__":
    main()
