"""
validate.py — Valida o lupa_br_dataset.csv contra o schema.json (Lupa-BR Dataset).

Usa só a biblioteca padrão do Python (3.9+). Implementa o subconjunto do JSON Schema usado no esquema:
type (string, integer, boolean, null), enum, pattern, minLength, minimum, maximum, required, additionalProperties.
No CSV, campo vazio = null nos campos inteiros e booleanos.

Uso:  python validate.py [lupa_br_dataset.csv] [schema.json]
Saída: código 0 se tudo é válido; 1 com a lista de erros (no máximo 50).
"""

import csv
import json
import os
import re
import sys

AQUI = os.path.dirname(os.path.abspath(__file__))


def converter(valor: str, tipos: list):
    """Converte o texto do CSV para o tipo declarado no esquema."""
    if valor == "" and "null" in tipos:
        return None
    if "integer" in tipos:
        if re.fullmatch(r"-?\d+", valor):
            return int(valor)
        raise ValueError(f"esperado inteiro, veio {valor!r}")
    if "boolean" in tipos:
        if valor in ("true", "false"):
            return valor == "true"
        raise ValueError(f"esperado true/false, veio {valor!r}")
    return valor


def validar_registro(reg: dict, schema: dict) -> list:
    erros = []
    props = schema["properties"]
    for campo in schema.get("required", []):
        if campo not in reg:
            erros.append(f"campo obrigatório ausente: {campo}")
    if schema.get("additionalProperties") is False:
        for campo in reg:
            if campo not in props:
                erros.append(f"campo não previsto no esquema: {campo}")
    for campo, regra in props.items():
        if campo not in reg:
            continue
        tipos = regra["type"] if isinstance(regra["type"], list) else [regra["type"]]
        try:
            v = converter(reg[campo], tipos)
        except ValueError as e:
            erros.append(f"{campo}: {e}")
            continue
        if v is None:
            continue
        if "enum" in regra and v not in regra["enum"]:
            erros.append(f"{campo}: valor {v!r} fora do vocabulário")
        if isinstance(v, str):
            if "pattern" in regra and not re.search(regra["pattern"], v):
                erros.append(f"{campo}: {v!r} não segue o padrão {regra['pattern']}")
            if len(v) < regra.get("minLength", 0):
                erros.append(f"{campo}: vazio")
        if isinstance(v, int) and not isinstance(v, bool):
            if "minimum" in regra and v < regra["minimum"]:
                erros.append(f"{campo}: {v} < {regra['minimum']}")
            if "maximum" in regra and v > regra["maximum"]:
                erros.append(f"{campo}: {v} > {regra['maximum']}")
    return erros


def validar_csv(caminho_csv: str, caminho_schema: str) -> list:
    with open(caminho_schema, encoding="utf-8") as f:
        schema = json.load(f)
    erros, ids = [], set()
    with open(caminho_csv, encoding="utf-8", newline="") as f:
        leitor = csv.DictReader(f)
        faltando = [c for c in schema["required"] if c not in (leitor.fieldnames or [])]
        if faltando:
            return [f"cabeçalho sem as colunas: {', '.join(faltando)}"]
        for n, reg in enumerate(leitor, start=2):
            for e in validar_registro(reg, schema):
                erros.append(f"linha {n} ({reg.get('id', '?')}): {e}")
            if reg.get("id") in ids:
                erros.append(f"linha {n}: id repetido {reg['id']}")
            ids.add(reg.get("id"))
            try:
                json.loads(reg.get("features_lexicas") or "")
            except json.JSONDecodeError:
                erros.append(f"linha {n}: features_lexicas não é JSON válido")
    return erros


def main():
    caminho_csv = sys.argv[1] if len(sys.argv) > 1 else os.path.join(AQUI, "lupa_br_dataset.csv")
    caminho_schema = sys.argv[2] if len(sys.argv) > 2 else os.path.join(AQUI, "schema.json")
    erros = validar_csv(caminho_csv, caminho_schema)
    if erros:
        print(f"INVÁLIDO: {len(erros)} erro(s)")
        for e in erros[:50]:
            print("  -", e)
        sys.exit(1)
    with open(caminho_csv, encoding="utf-8") as f:
        n = sum(1 for _ in f) - 1
    print(f"OK: {n} registros válidos segundo {os.path.basename(caminho_schema)}")


if __name__ == "__main__":
    main()
