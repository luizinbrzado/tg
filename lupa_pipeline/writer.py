"""
writer.py — Escreve as URLs coletadas na aba 'base' da mestra v2.

Modo acumulativo: cada execução do pipeline ADICIONA linhas novas ao final
da aba 'base', sem apagar nem renumerar o que já existe. Isso preserva o
alinhamento com as anotações já feitas em 'anotador_1' (que referenciam
'base' por posição de linha) quando o pipeline é rodado em dias diferentes.
"""

import logging
import os
import re
from datetime import date
from typing import Iterable

from openpyxl import load_workbook

from . import config

log = logging.getLogger(__name__)

BASE_HEADERS = [
    "id", "url", "domain", "tld", "url_length", "subdomain_count",
    "has_ip_in_url", "encoding_obfuscation", "ssl_valid",
    "redirect_chain_length", "url_alive_at_capture",
    "source", "source_id", "discovery_date", "capture_date",
    "idioma_conteudo", "snapshot_sha256",
]

MALICIOUS_SOURCES = {"openphish", "urlhaus", "phishtank", "safernet", "urlscan"}
BENIGN_SOURCES = {"tranco", "manual"}

_ID_RE = re.compile(r"lupa-(\d+)$")


def normalize_url(url: str) -> str:
    return (url or "").strip().lower().rstrip("/")


class MasterState:
    def __init__(self, existing_urls: set[str], max_id: int,
                 malicious_count: int, benign_count: int, last_row: int):
        self.existing_urls = existing_urls
        self.max_id = max_id
        self.malicious_count = malicious_count
        self.benign_count = benign_count
        self.last_row = last_row


def read_master_state(master_path: str | None = None) -> MasterState:
    """Lê o estado atual da aba 'base' sem modificar nada."""
    path = master_path or config.MASTER_XLSX
    if not os.path.exists(path):
        raise FileNotFoundError(f"Mestra não encontrada: {path}")
    wb = load_workbook(path, data_only=True)
    if "base" not in wb.sheetnames:
        raise RuntimeError(f"Aba 'base' não encontrada em {path}")
    ws = wb["base"]
    existing_urls: set[str] = set()
    max_id = 0
    malicious_count = 0
    benign_count = 0
    last_row = 1
    for row in ws.iter_rows(min_row=2, values_only=False):
        rid = row[0].value
        if rid is None or str(rid).strip() == "":
            continue
        last_row = row[0].row
        url = row[1].value
        if url:
            existing_urls.add(normalize_url(url))
        m = _ID_RE.search(str(rid))
        if m:
            max_id = max(max_id, int(m.group(1)))
        source = row[11].value  # column L = source
        if source in MALICIOUS_SOURCES:
            malicious_count += 1
        elif source in BENIGN_SOURCES:
            benign_count += 1
    return MasterState(existing_urls, max_id, malicious_count, benign_count, last_row)


def write_to_master(rows: Iterable[dict], master_path: str | None = None) -> dict:
    """Acrescenta `rows` novas à aba 'base', pulando URLs já presentes.

    Retorna um resumo: {"written", "skipped_duplicates", "skipped_capacity",
    "malicious_count", "benign_count"}.
    """
    path = master_path or config.MASTER_XLSX
    if not os.path.exists(path):
        raise FileNotFoundError(f"Mestra não encontrada: {path}")
    log.info("Abrindo mestra: %s", path)
    wb = load_workbook(path)
    if "base" not in wb.sheetnames:
        raise RuntimeError(f"Aba 'base' não encontrada em {path}")
    ws = wb["base"]
    for col, name in ((16, "idioma_conteudo"), (17, "snapshot_sha256")):
        if ws.cell(row=1, column=col).value is None:
            ws.cell(row=1, column=col, value=name)

    state = read_master_state(path)
    existing_urls = set(state.existing_urls)
    next_id = state.max_id + 1
    next_row = state.last_row + 1
    today = date.today().isoformat()

    written = 0
    skipped_duplicates = 0
    skipped_capacity = 0
    malicious_count = state.malicious_count
    benign_count = state.benign_count

    for row in rows:
        norm = normalize_url(row.get("url", ""))
        if not norm or norm in existing_urls:
            skipped_duplicates += 1
            continue
        if next_row > config.MAX_MASTER_ROWS + 1:
            skipped_capacity += 1
            continue
        existing_urls.add(norm)
        rid = f"lupa-{next_id:04d}"
        ws.cell(row=next_row, column=1,  value=rid)
        ws.cell(row=next_row, column=2,  value=row.get("url"))
        ws.cell(row=next_row, column=3,  value=row.get("domain"))
        ws.cell(row=next_row, column=4,  value=row.get("tld"))
        ws.cell(row=next_row, column=5,  value=row.get("url_length"))
        ws.cell(row=next_row, column=6,  value=row.get("subdomain_count"))
        ws.cell(row=next_row, column=7,  value=bool(row.get("has_ip_in_url", False)))
        ws.cell(row=next_row, column=8,  value=bool(row.get("encoding_obfuscation", False)))
        ws.cell(row=next_row, column=9,  value=row.get("ssl_valid"))
        ws.cell(row=next_row, column=10, value=row.get("redirect_chain_length"))
        ws.cell(row=next_row, column=11,
                value=bool(row.get("url_alive_at_capture", False))
                if row.get("url_alive_at_capture") is not None else None)
        ws.cell(row=next_row, column=12, value=row.get("source"))
        ws.cell(row=next_row, column=13, value=row.get("source_id"))
        ws.cell(row=next_row, column=14, value=row.get("discovery_date"))
        ws.cell(row=next_row, column=15, value=today)
        ws.cell(row=next_row, column=16, value=row.get("idioma_conteudo"))
        ws.cell(row=next_row, column=17, value=row.get("snapshot_sha256"))

        if row.get("source") in MALICIOUS_SOURCES:
            malicious_count += 1
        elif row.get("source") in BENIGN_SOURCES:
            benign_count += 1

        next_id += 1
        next_row += 1
        written += 1

    if skipped_capacity:
        log.warning("Limite de %d linhas atingido; %d URLs novas descartadas",
                    config.MAX_MASTER_ROWS, skipped_capacity)

    wb.save(path)
    log.info("Mestra salva: %d linhas novas adicionadas (%d duplicadas ignoradas)",
             written, skipped_duplicates)
    return {
        "written": written,
        "skipped_duplicates": skipped_duplicates,
        "skipped_capacity": skipped_capacity,
        "malicious_count": malicious_count,
        "benign_count": benign_count,
    }