"""
kappa.py — Concordância entre os dois anotadores (kappa de Cohen) e comparação com o rótulo de origem e com as sugestões automáticas.

Uso (dentro do Docker), depois de receber as duas planilhas preenchidas em lupa_pipeline/anotacao/preenchidas/:
  docker compose run --rm pipeline lupa_pipeline.kappa
  docker compose run --rm pipeline lupa_pipeline.kappa --a caminho/A.xlsx --b caminho/B.xlsx

Grava lupa_pipeline/anotacao/resultado_kappa.md (para colar no TG) e divergencias.csv (para o consenso).
"""

import argparse
import csv
import os
import unicodedata

from openpyxl import load_workbook

from . import annotation as an

BASE = os.path.dirname(__file__)
OUT = os.path.join(BASE, "anotacao")
CAMPOS = [("eh_phishing", 4), ("visa_brasil", 5), ("tipo_golpe", 6), ("marca", 7), ("confianca", 8)]  # índice da coluna (0 = A)


def _norm(v) -> str:
    s = "" if v is None else str(v).strip().lower()
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")


def ler_planilha(path: str) -> dict[str, dict]:
    ws = load_workbook(path, data_only=True)["Anotação"]
    out = {}
    for row in ws.iter_rows(min_row=2, values_only=True):
        if not row[0]:
            continue
        out[str(row[0]).strip()] = {nome: _norm(row[i]) for nome, i in CAMPOS} | {"observacoes": row[9] or ""}
    return out


def comparar(a: dict[str, dict], b: dict[str, dict]) -> dict:
    """Pura (sem Excel): kappa e concordância por campo; itens incompletos ficam de fora e são listados."""
    comuns = sorted(set(a) & set(b))
    res: dict = {"itens": len(comuns), "campos": {}, "incompletos": [], "divergencias": []}
    for campo, _ in CAMPOS:
        if campo == "confianca":
            continue
        x, y, ids = [], [], []
        for it in comuns:
            va, vb = a[it][campo], b[it][campo]
            if campo in ("tipo_golpe", "marca"):
                # só faz sentido onde os dois acham que é golpe
                if not (a[it]["eh_phishing"] == "sim" and b[it]["eh_phishing"] == "sim"):
                    continue
            if va == "" or vb == "":
                res["incompletos"].append((it, campo))
                continue
            x.append(va), y.append(vb), ids.append(it)
        if len(x) >= 2:
            k, po = an.cohen_kappa(x, y)
            res["campos"][campo] = {"n": len(x), "kappa": k, "concordancia": po, "leitura": an.interpretar_kappa(k)}
        else:
            res["campos"][campo] = {"n": len(x), "kappa": None, "concordancia": None, "leitura": "poucos itens"}
        for it, va, vb in zip(ids, x, y):
            if va != vb:
                res["divergencias"].append((it, campo, va, vb))
    return res


def main():
    ap = argparse.ArgumentParser(description="Kappa de Cohen entre os dois anotadores")
    ap.add_argument("--a", default=os.path.join(OUT, "preenchidas", "anotacao_anotador_A.xlsx"))
    ap.add_argument("--b", default=os.path.join(OUT, "preenchidas", "anotacao_anotador_B.xlsx"))
    args = ap.parse_args()
    for p in (args.a, args.b):
        if not os.path.exists(p):
            raise SystemExit(f"Não encontrei {p}. Coloque as duas planilhas preenchidas em lupa_pipeline/anotacao/preenchidas/.")

    A, B = ler_planilha(args.a), ler_planilha(args.b)
    r = comparar(A, B)
    gab = {g["item"]: g for g in csv.DictReader(open(os.path.join(OUT, "gabarito_NAO_DISTRIBUIR.csv"), encoding="utf-8"))}

    linhas = ["# Concordância entre anotadores", "", f"Itens comparados: **{r['itens']}**", "",
              "| Campo | N | Concordância observada | Kappa de Cohen | Leitura (Landis e Koch) |", "|---|---|---|---|---|"]
    for campo, d in r["campos"].items():
        if d["kappa"] is None:
            linhas.append(f"| {campo} | {d['n']} | — | — | {d['leitura']} |")
        else:
            linhas.append(f"| {campo} | {d['n']} | {100 * d['concordancia']:.1f}% | **{d['kappa']:.2f}** | {d['leitura']} |")
    k = r["campos"].get("eh_phishing", {}).get("kappa")
    if k is not None:
        linhas += ["", f"Meta do PTG (kappa ≥ 0,75) no campo principal (é phishing?): **{'atingida' if k >= 0.75 else 'NÃO atingida'}** ({k:.2f})."]

    # contra o rótulo de origem (as benignas foram escolhidas como benignas; as maliciosas vêm de feeds)
    linhas += ["", "## Anotadores × rótulo de origem (é phishing?)", "", "| Anotador | Concordou com o rótulo | Itens | Marcou \"não-sei\" |", "|---|---|---|---|"]
    for nome, X in (("A", A), ("B", B)):
        itens = [i for i in X if i in gab and X[i]["eh_phishing"] in ("sim", "nao", "nao-sei", "não", "não-sei", "nao-sei")]
        ok = sum(1 for i in itens if (X[i]["eh_phishing"] == "sim") == (gab[i]["rotulo_origem"] == "phishing") and X[i]["eh_phishing"] != "nao-sei")
        ns = sum(1 for i in itens if X[i]["eh_phishing"] == "nao-sei")
        linhas.append(f"| {nome} | {ok} ({100 * ok / max(len(itens), 1):.0f}%) | {len(itens)} | {ns} |")

    # sugestões automáticas × consenso (itens em que A e B concordam e consideram golpe)
    cons = [i for i in sorted(set(A) & set(B)) if A[i]["eh_phishing"] == B[i]["eh_phishing"] == "sim" and i in gab]
    ok_tipo = sum(1 for i in cons if A[i]["tipo_golpe"] == B[i]["tipo_golpe"] == _norm(gab[i]["tipo_golpe_sugerido"]))
    com_tipo = sum(1 for i in cons if A[i]["tipo_golpe"] == B[i]["tipo_golpe"] != "")
    ok_marca = sum(1 for i in cons if A[i]["marca"] == B[i]["marca"] and _norm(gab[i]["marca_sugerida"]) and _norm(gab[i]["marca_sugerida"]) in A[i]["marca"])
    linhas += ["", "## Sugestões automáticas × consenso humano (itens de golpe em que A e B concordam)", "",
               f"- Tipo de golpe: a sugestão automática acertou **{ok_tipo} de {com_tipo}** ({100 * ok_tipo / max(com_tipo, 1):.0f}%).",
               f"- Marca: a sugestão automática coincidiu em **{ok_marca}** itens de {len(cons)}."]

    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, "resultado_kappa.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(linhas) + "\n")
    with open(os.path.join(OUT, "divergencias.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["item", "campo", "anotador_A", "anotador_B", "consenso (preencher)"])
        for it, campo, va, vb in r["divergencias"]:
            w.writerow([it, campo, va, vb, ""])
    print("\n".join(linhas))
    if r["incompletos"]:
        print(f"\nAVISO: {len(r['incompletos'])} respostas em branco (itens/campos ignorados no cálculo).")


if __name__ == "__main__":
    main()
