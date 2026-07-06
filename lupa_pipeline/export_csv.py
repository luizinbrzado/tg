"""
export_csv.py — Exporta a aba 'base' da mestra para CSV.

Uso (da raiz do projeto):
  python lupa_pipeline/export_csv.py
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


def main():
    parser = argparse.ArgumentParser(description="Exporta aba 'base' da mestra para CSV")
    parser.add_argument("--master", default=DEFAULT_MASTER, help="Caminho da mestra .xlsx")
    parser.add_argument("--output", default=DEFAULT_OUTPUT, help="CSV de saida")
    args = parser.parse_args()

    if not os.path.exists(args.master):
        print(f"Erro: mestra nao encontrada: {args.master}", file=sys.stderr)
        sys.exit(1)

    wb = load_workbook(args.master, data_only=True)
    if "base" not in wb.sheetnames:
        print(f"Erro: aba 'base' nao encontrada em {args.master}", file=sys.stderr)
        sys.exit(1)

    ws = wb["base"]
    count = 0
    with open(args.output, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        for i, row in enumerate(ws.iter_rows(values_only=True)):
            if i == 0:
                writer.writerow(row)
                continue
            if row[0] is None:
                continue
            writer.writerow(row)
            count += 1

    print(f"Exportado: {count} URLs -> {args.output}")


if __name__ == "__main__":
    main()
