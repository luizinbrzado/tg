"""
export_csv.py — Exporta a aba 'base' da mestra para CSV.

Uso (da raiz do projeto):
  python lupa_pipeline/export_csv.py
  python lupa_pipeline/export_csv.py --quality        # só URLs de qualidade
  python lupa_pipeline/export_csv.py --output lupa_pipeline/base_export.csv
"""

import argparse
import csv
import os
import sys

try:
    from openpyxl import load_workbook
except ImportError:
    print("Erro: openpyxl nao instalado. Execute: pip install openpyxl", file=sys.stderr)
    sys.exit(1)

BASE_DIR = os.path.dirname(__file__)
DEFAULT_MASTER = os.path.join(BASE_DIR, "Lupa-BR_Anotacao_v2_mestra.xlsx")
DEFAULT_OUTPUT = os.path.join(BASE_DIR, "base_export.csv")

MALICIOUS_SOURCES = {"openphish", "urlhaus", "phishtank", "safernet", "urlscan"}

# Índice da coluna 'source' na aba base (0-based, coluna L = índice 11)
COL_SOURCE = 11


def _load_quality_filter():
    """Importa o filtro de qualidade do pacote lupa_pipeline."""
    try:
        sys.path.insert(0, os.path.dirname(BASE_DIR))
        from lupa_pipeline.quality import quality_filter  # type: ignore
        return quality_filter
    except ImportError:
        print("Aviso: nao foi possivel importar quality.py — exportando sem filtro.", file=sys.stderr)
        return None


def main():
    parser = argparse.ArgumentParser(description="Exporta aba 'base' da mestra para CSV")
    parser.add_argument("--master", default=DEFAULT_MASTER, help="Caminho da mestra .xlsx")
    parser.add_argument("--output", default=DEFAULT_OUTPUT, help="CSV de saida")
    parser.add_argument(
        "--quality", action="store_true",
        help="Aplica filtro de qualidade: descarta maliciosas de baixa qualidade"
    )
    args = parser.parse_args()

    if not os.path.exists(args.master):
        print(f"Erro: mestra nao encontrada: {args.master}", file=sys.stderr)
        sys.exit(1)

    quality_filter_fn = _load_quality_filter() if args.quality else None

    wb = load_workbook(args.master, data_only=True)
    if "base" not in wb.sheetnames:
        print(f"Erro: aba 'base' nao encontrada em {args.master}", file=sys.stderr)
        sys.exit(1)

    ws = wb["base"]
    count = 0
    skipped = 0
    headers = None

    with open(args.output, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        for i, row in enumerate(ws.iter_rows(values_only=True)):
            if i == 0:
                headers = list(row)
                writer.writerow(row)
                continue
            if row[0] is None:
                continue

            # Aplica filtro de qualidade se solicitado
            if quality_filter_fn and headers:
                source = str(row[COL_SOURCE] or "").strip().lower()
                if source in MALICIOUS_SOURCES:
                    row_dict = dict(zip(headers, row))
                    # features léxicas podem não estar preenchidas se captura foi pulada
                    # usa o que estiver disponível
                    ok, _ = quality_filter_fn(row_dict)
                    if not ok:
                        skipped += 1
                        continue

            writer.writerow(row)
            count += 1

    msg = f"Exportado: {count} URLs -> {args.output}"
    if args.quality and skipped:
        msg += f"  ({skipped} maliciosas de baixa qualidade descartadas)"
    print(msg)


if __name__ == "__main__":
    main()
