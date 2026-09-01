"""
consolidate.py — Mescla mestra principal (URLScan/OpenPhish) + phishdb_mestra
(Phishing.Database) em um único arquivo consolidado, deduplicando por URL.

A mestra principal tem prioridade: em caso de URL duplicada entre as duas
fontes, a versão da mestra (com captura mais recente) é mantida.

Uso:
  python -m lupa_pipeline.consolidate
  python -m lupa_pipeline.consolidate --output lupa_pipeline/Lupa-BR_Consolidado_v1.xlsx
"""

import argparse
import logging
import os
import shutil
import sys
from datetime import date

from openpyxl import load_workbook

from . import config, writer

log = logging.getLogger(__name__)

PHISHDB_PATH = os.path.join(os.path.dirname(__file__), "phishdb_mestra.xlsx")
DEFAULT_OUTPUT = os.path.join(
    os.path.dirname(__file__),
    "Lupa-BR_Consolidado_URLScan_PhishDB_v1.xlsx",
)


def _setup_logging():
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        datefmt="%H:%M:%S",
    )
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except Exception:
            pass


def _read_base(path: str) -> list[dict]:
    """Lê aba 'base' de um arquivo mestra como lista de dicts."""
    wb = load_workbook(path, data_only=True)
    if "base" not in wb.sheetnames:
        raise RuntimeError(f"Aba 'base' não encontrada em {path}")
    ws = wb["base"]
    rows = []
    for row in ws.iter_rows(min_row=2, values_only=True):
        if row[0] is None or str(row[0]).strip() == "":
            continue
        d = {}
        for i, h in enumerate(writer.BASE_HEADERS):
            d[h] = row[i] if i < len(row) else None
        rows.append(d)
    return rows


def _write_base(ws, rows: list[dict]):
    """Regrava aba 'base' a partir de lista de dicts, re-numerando IDs."""
    ws.delete_rows(2, ws.max_row)
    today = date.today().isoformat()
    for i, row in enumerate(rows, start=1):
        r = i + 1  # linha no sheet (linha 1 = header)
        ws.cell(row=r, column=1,  value=f"lupa-{i:04d}")
        ws.cell(row=r, column=2,  value=row.get("url"))
        ws.cell(row=r, column=3,  value=row.get("domain"))
        ws.cell(row=r, column=4,  value=row.get("tld"))
        ws.cell(row=r, column=5,  value=row.get("url_length"))
        ws.cell(row=r, column=6,  value=row.get("subdomain_count"))
        ws.cell(row=r, column=7,  value=row.get("has_ip_in_url"))
        ws.cell(row=r, column=8,  value=row.get("encoding_obfuscation"))
        ws.cell(row=r, column=9,  value=row.get("ssl_valid"))
        ws.cell(row=r, column=10, value=row.get("redirect_chain_length"))
        ws.cell(row=r, column=11, value=row.get("url_alive_at_capture"))
        ws.cell(row=r, column=12, value=row.get("source"))
        ws.cell(row=r, column=13, value=row.get("source_id"))
        ws.cell(row=r, column=14, value=row.get("discovery_date"))
        ws.cell(row=r, column=15, value=row.get("capture_date") or today)


def main():
    _setup_logging()
    parser = argparse.ArgumentParser(
        description="Consolida mestra URLScan + PhishDB em arquivo único"
    )
    parser.add_argument(
        "--output", default=DEFAULT_OUTPUT,
        help=f"Caminho do Excel de saída (default: {DEFAULT_OUTPUT})",
    )
    args = parser.parse_args()

    mestra_path = config.MASTER_XLSX

    print("=" * 70)
    print("  Lupa-BR — Consolidação URLScan/OpenPhish + Phishing.Database")
    print("=" * 70)

    # 1. Lê as duas fontes
    print(f"\n[1/4] Lendo mestra principal ({mestra_path})...")
    mestra_rows = _read_base(mestra_path)
    mal_m = sum(1 for r in mestra_rows if r.get("source") not in writer.BENIGN_SOURCES)
    ben_m = sum(1 for r in mestra_rows if r.get("source") in writer.BENIGN_SOURCES)
    print(f"  {len(mestra_rows)} linhas  ({mal_m} maliciosas / {ben_m} benignas)")

    print(f"\n[2/4] Lendo PhishDB ({PHISHDB_PATH})...")
    phishdb_rows = _read_base(PHISHDB_PATH)
    print(f"  {len(phishdb_rows)} linhas")

    # 2. Mescla com deduplicação (mestra tem prioridade)
    print("\n[3/4] Mesclando e deduplicando...")
    seen: set[str] = set()
    merged: list[dict] = []

    for row in mestra_rows:
        key = writer.normalize_url(row.get("url", ""))
        if key and key not in seen:
            seen.add(key)
            merged.append(row)

    added = 0
    dupes = 0
    for row in phishdb_rows:
        key = writer.normalize_url(row.get("url", ""))
        if key and key not in seen:
            seen.add(key)
            merged.append(row)
            added += 1
        else:
            dupes += 1

    print(f"  Mestra:   {len(mestra_rows)} (todas mantidas)")
    print(f"  PhishDB:  {added} novas  |  {dupes} duplicatas ignoradas")
    print(f"  Total:    {len(merged)} URLs")

    # 3. Copia estrutura da mestra e regrava 'base'
    print(f"\n[4/4] Escrevendo → {args.output}")
    shutil.copy2(mestra_path, args.output)
    wb = load_workbook(args.output)
    _write_base(wb["base"], merged)
    wb.save(args.output)

    # Resumo
    mal = sum(1 for r in merged if r.get("source") not in writer.BENIGN_SOURCES)
    ben = sum(1 for r in merged if r.get("source") in writer.BENIGN_SOURCES)
    sources: dict[str, int] = {}
    for r in merged:
        s = r.get("source") or "desconhecido"
        sources[s] = sources.get(s, 0) + 1

    print(f"\n{'=' * 70}")
    print("  RESUMO")
    print(f"{'=' * 70}")
    print(f"  Mestra principal:  {len(mestra_rows)} URLs")
    print(f"  PhishDB adicionadas: {added}  (+ {dupes} duplicatas ignoradas)")
    print(f"  Total consolidado: {len(merged)} URLs")
    print(f"  Maliciosas:        {mal}")
    print(f"  Benignas:          {ben}")
    print(f"\n  Distribuição por fonte:")
    for src, n in sorted(sources.items(), key=lambda x: -x[1]):
        print(f"    {src}: {n}")
    print(f"\n  Arquivo: {args.output}")


if __name__ == "__main__":
    main()
