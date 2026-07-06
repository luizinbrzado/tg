"""
reset_base.py — Apaga os dados da aba 'base' da mestra, mantendo o cabeçalho.

Usar antes de reprocessar o dataset com o filtro de qualidade.
As abas 'anotador_1' e 'consolidado' NÃO são tocadas.

Uso:
  python lupa_pipeline/reset_base.py
  python lupa_pipeline/reset_base.py --master lupa_pipeline/Lupa-BR_Anotacao_v2_mestra.xlsx
"""

import argparse
import os
import sys

try:
    from openpyxl import load_workbook
except ImportError:
    print("Erro: openpyxl nao instalado. Execute: pip install openpyxl", file=sys.stderr)
    sys.exit(1)

BASE_DIR = os.path.dirname(__file__)
DEFAULT_MASTER = os.path.join(BASE_DIR, "Lupa-BR_Anotacao_v2_mestra.xlsx")


def reset_base(master_path: str) -> int:
    if not os.path.exists(master_path):
        print(f"Erro: mestra nao encontrada: {master_path}", file=sys.stderr)
        sys.exit(1)

    wb = load_workbook(master_path)
    if "base" not in wb.sheetnames:
        print(f"Erro: aba 'base' nao encontrada em {master_path}", file=sys.stderr)
        sys.exit(1)

    ws = wb["base"]
    # Conta linhas com dados antes de apagar
    data_rows = sum(1 for row in ws.iter_rows(min_row=2, values_only=True) if row[0] is not None)

    # Apaga todas as linhas de dados (mantém cabeçalho na linha 1)
    ws.delete_rows(2, ws.max_row)

    wb.save(master_path)
    print(f"Mestra resetada: {data_rows} linhas removidas da aba 'base'.")
    print(f"  Cabeçalho preservado. Abas 'anotador_1'/'consolidado' intocadas.")
    return data_rows


def main():
    parser = argparse.ArgumentParser(description="Reseta aba 'base' da mestra")
    parser.add_argument("--master", default=DEFAULT_MASTER)
    parser.add_argument(
        "--confirm", action="store_true",
        help="Confirma a operação sem prompt interativo"
    )
    args = parser.parse_args()

    if not args.confirm:
        ans = input(f"Apagar dados da aba 'base' em '{args.master}'? [s/N] ").strip().lower()
        if ans != "s":
            print("Cancelado.")
            return

    reset_base(args.master)


if __name__ == "__main__":
    main()
