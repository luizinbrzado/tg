"""
enrich_content.py — Acrescenta `idioma_conteudo` e `snapshot_sha256` a CSVs de URLs já coletadas.

Para CSVs gerados antes de o pipeline guardar o idioma (base_export_consolidado.csv,
indep_br_export*.csv, sample_mal_br.csv...). Lê o conteúdo de cada URL (sem executar JavaScript),
detecta o idioma e grava um snapshot comprimido do HTML em lupa_pipeline/snapshots/ (fora do git).

Atenção: a maioria das URLs de phishing já saiu do ar; essas recebem `indisponivel`. Rode logo
após a coleta para ter o maior aproveitamento.

Uso (da raiz do projeto):
  python -m lupa_pipeline.enrich_content lupa_pipeline/indep_br_export.csv
  python -m lupa_pipeline.enrich_content entrada.csv --output saida.csv
  python -m lupa_pipeline.enrich_content entrada.csv --only-alive   # só tenta onde url_alive_at_capture=True
  python -m lupa_pipeline.enrich_content entrada.csv --limit 50     # amostra rápida

Por padrão grava `<entrada>_com_idioma.csv` (não altera o original).
"""

import argparse
import csv
import logging
import os
import sys
from collections import Counter

from . import content

NEW_COLUMNS = ["idioma_conteudo", "snapshot_sha256"]


def _progress(done: int, total: int):
    sys.stdout.write(f"\r  Conteúdo: {done}/{total}")
    sys.stdout.flush()
    if done == total:
        print()


def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s", datefmt="%H:%M:%S")
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except Exception:
            pass

    ap = argparse.ArgumentParser(description="Acrescenta idioma_conteudo e snapshot a um CSV de URLs")
    ap.add_argument("input")
    ap.add_argument("--output")
    ap.add_argument("--only-alive", action="store_true", help="Tenta só as linhas com url_alive_at_capture=True")
    ap.add_argument("--limit", type=int, default=0, help="Processa no máximo N URLs (amostra)")
    ap.add_argument("--no-snapshot", action="store_true", help="Não grava o HTML")
    args = ap.parse_args()

    out_path = args.output or os.path.splitext(args.input)[0] + "_com_idioma.csv"

    with open(args.input, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        fields = list(reader.fieldnames or [])
        rows = list(reader)
    if "url" not in fields:
        sys.exit("Erro: o CSV precisa ter a coluna 'url'.")

    idx = [i for i, r in enumerate(rows)
           if not args.only_alive or (r.get("url_alive_at_capture") or "").strip().lower() in ("true", "1")]
    if args.limit:
        idx = idx[: args.limit]
    print(f"{len(rows)} linhas; lendo o conteúdo de {len(idx)}...")

    snap = None if args.no_snapshot else content.SNAPSHOT_DIR
    results = content.fetch_content_batch([rows[i]["url"] for i in idx], snapshot_dir=snap, progress_callback=_progress)

    for r in rows:
        r["idioma_conteudo"], r["snapshot_sha256"] = "indisponivel", ""
    for i, c in zip(idx, results):
        rows[i]["idioma_conteudo"], rows[i]["snapshot_sha256"] = c.idioma_conteudo, c.snapshot_sha256

    out_fields = fields + [c for c in NEW_COLUMNS if c not in fields]
    with open(out_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=out_fields)
        w.writeheader()
        w.writerows(rows)

    print(f"Gravado: {out_path}")
    print("idioma_conteudo:", dict(Counter(r["idioma_conteudo"] for r in rows)))
    os._exit(0)  # threads presas em servidores lentos não devem segurar o encerramento


if __name__ == "__main__":
    main()
