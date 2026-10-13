"""
dataset_status.py — Situação do Lupa-BR Dataset frente ao PTG (4 grupos de 300 URLs).

Responde "o que ainda falta coletar?" com números, a partir dos CSVs do repositório. Não acessa a rede.

Uso (da raiz do projeto, dentro do Docker):
  docker compose run --rm pipeline lupa_pipeline.dataset_status
"""

import csv
import glob
import os
from collections import Counter

from . import writer

BASE = os.path.dirname(__file__)
TARGET = 300  # PTG 3.3: 4 grupos de 300 URLs


def _read(path: str) -> list[dict]:
    with open(path, newline="", encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))


def _files(pattern: str) -> list[str]:
    return sorted(glob.glob(os.path.join(BASE, pattern)))


def _load_group(patterns: list[str], keep=lambda r: True) -> list[dict]:
    rows, seen = [], set()
    for pat in patterns:
        for p in _files(pat):
            for r in _read(p):
                k = writer.normalize_url(r.get("url", ""))
                if k and k not in seen and keep(r):
                    seen.add(k)
                    rows.append(r)
    return rows


def _alive(r: dict) -> bool:
    return (r.get("url_alive_at_capture") or "").strip().lower() in ("true", "1")


def _has_language(r: dict) -> bool:
    return (r.get("idioma_conteudo") or "") not in ("", "indisponivel")


def main():
    benign_src = ("tranco", "manual")
    groups = {
        "Maliciosas BR (amostra do filtro léxico)": _load_group(["sample_mal_br.csv"]),
        "Maliciosas BR (seleção independente, país de hospedagem)": _load_group(["indep_br_export*.csv"]),
        "Maliciosas INTERNACIONAIS (seleção independente, recentes)": _load_group(["intl_independent_export*.csv"]),
        "Maliciosas INTERNACIONAIS (antigas, Phishing.Database, sem captura)": _load_group(["intl_malicious_export.csv"]),
        "Benignas BR": _load_group(["base_export_consolidado.csv"], keep=lambda r: r.get("source") in benign_src)
        + _load_group(["benign_br_extra_export.csv"]),
        "Benignas INTERNACIONAIS": _load_group(["intl_benign_export.csv"]),
    }

    print("=" * 96)
    print(f"{'Grupo':58} {'N':>5} {'meta':>5} {'vivas':>7} {'idioma':>7} {'domínios':>9}")
    print("=" * 96)
    for name, rows in groups.items():
        n = len(rows)
        alive = sum(_alive(r) for r in rows)
        lang = sum(_has_language(r) for r in rows)
        doms = len({r.get("domain", "") for r in rows})
        pct = lambda x: f"{100 * x / n:.0f}%" if n else "-"
        flag = "" if n >= TARGET else "  <-- abaixo da meta"
        print(f"{name:58} {n:>5} {TARGET:>5} {pct(alive):>7} {pct(lang):>7} {doms:>9}{flag}")
    print("=" * 96)

    mal_br = groups["Maliciosas BR (seleção independente, país de hospedagem)"]
    mal_intl = groups["Maliciosas INTERNACIONAIS (seleção independente, recentes)"]
    print("\nComparabilidade das maliciosas com seleção independente (importa para o experimento A/B):")
    for label, rows in (("BR", mal_br), ("INTERNACIONAIS", mal_intl)):
        n = len(rows)
        print(f"  {label:15} vivas na captura: {sum(_alive(r) for r in rows)}/{n} ({100 * sum(_alive(r) for r in rows) / n:.0f}%)" if n else f"  {label}: vazio")
    print("  Fontes (internacionais):", dict(Counter(r.get("source") for r in mal_intl)))
    print("  Idioma lido (internacionais, só vivas):", dict(Counter(r.get("idioma_conteudo") for r in mal_intl if _has_language(r))))

    overlap = 0
    keys = {writer.normalize_url(r["url"]) for r in mal_intl}
    for r in mal_br:
        overlap += writer.normalize_url(r["url"]) in keys
    print(f"  Sobreposição BR × internacionais: {overlap}")


if __name__ == "__main__":
    main()
