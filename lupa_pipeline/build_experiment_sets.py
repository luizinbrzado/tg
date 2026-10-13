"""
build_experiment_sets.py — Monta os 4 conjuntos de 300 URLs do experimento A/B (PTG 3.3), de forma reprodutível.

Saída em lupa_pipeline/experimento/ (um CSV por grupo, no formato que o collect-dataset.ts lê):
  mal_br_300.csv        maliciosas BR, seleção INDEPENDENTE (país de hospedagem), amostra sorteada com seed fixa
  mal_br_filtro_300.csv maliciosas BR escolhidas pelo filtro léxico (as originais): só para comparar o viés de seleção
  ben_br_300.csv        benignas BR (150 iniciais + 150 novas, dois estratos)
  mal_intl_300.csv      maliciosas internacionais, seleção independente
  ben_intl_300.csv      benignas internacionais: conjunto independente, se existir; senão o topo do Tranco (intl_benign_export.csv)

Sorteio com seed 42: o mesmo comando gera os mesmos conjuntos. NÃO filtra por URL viva (filtrar por vivas favoreceria quem detecta
mais e distorceria a comparação); a análise por "vivas" é feita depois, sobre o resultado.

Uso:  docker compose run --rm pipeline lupa_pipeline.build_experiment_sets
"""

import csv
import glob
import os
import random
from collections import Counter

from . import writer

BASE = os.path.dirname(__file__)
OUT = os.path.join(BASE, "experimento")
SEED = 42
N = 300


def _read(pattern: str, keep=lambda r: True) -> list[dict]:
    rows, seen = [], set()
    for p in sorted(glob.glob(os.path.join(BASE, pattern))):
        with open(p, newline="", encoding="utf-8-sig") as f:
            for r in csv.DictReader(f):
                k = writer.normalize_url(r.get("url", ""))
                if k and k not in seen and keep(r):
                    seen.add(k)
                    rows.append(r)
    return rows


def _sample(rows: list[dict], n: int) -> list[dict]:
    if len(rows) <= n:
        return list(rows)
    return random.Random(SEED).sample(rows, n)


def _write(name: str, rows: list[dict]):
    if not rows:
        print(f"  {name:24} (vazio, nada gravado)")
        return
    fields: list[str] = []
    for r in rows:
        for k in r:
            if k not in fields:
                fields.append(k)
    os.makedirs(OUT, exist_ok=True)
    with open(os.path.join(OUT, name), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore", restval="")
        w.writeheader()
        w.writerows(rows)
    alive = sum((r.get("url_alive_at_capture") or "").lower() in ("true", "1") for r in rows)
    print(f"  {name:24} N={len(rows):4} | vivas na captura {alive:4} | fontes {dict(Counter(r.get('source') for r in rows))}")


def main():
    benign = ("tranco", "manual")
    print(f"Montando conjuntos (seed={SEED}, N={N}) em {OUT}")
    _write("mal_br_300.csv", _sample(_read("indep_br_export*.csv"), N))
    _write("mal_br_filtro_300.csv", _read("sample_mal_br.csv")[:N])
    _write("ben_br_300.csv",
           _read("base_export_consolidado.csv", keep=lambda r: r.get("source") in benign)
           + _read("benign_br_extra_export.csv"))
    _write("mal_intl_300.csv", _sample(_read("intl_independent_export*.csv"), N))
    ben_intl = _read("intl_benign_independent_export*.csv")
    if not ben_intl:
        # Alternativa: as 300 do topo do Tranco (intl_benign_export.csv). Servem para começar, mas são sites populares
        # (google.com, youtube.com), sem captura e sem páginas "difíceis"; declarar como limitação do grupo.
        ben_intl = _read("intl_benign_export.csv")
        print("  AVISO: usando intl_benign_export.csv (topo do Tranco, sem captura) como ben_intl_300; limitação do grupo.")
    _write("ben_intl_300.csv", _sample(ben_intl, N))


if __name__ == "__main__":
    main()
