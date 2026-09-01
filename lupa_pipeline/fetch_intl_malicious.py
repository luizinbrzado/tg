"""
fetch_intl_malicious.py — Coleta URLs de phishing internacionais (não-BR).

Usa o mesmo feed mitchellkrogza/Phishing.Database do pipeline principal,
mas INVERTE o filtro: pega URLs que NÃO têm sinal brasileiro.
Usadas no experimento comparativo Marco 11 (conjunto maliciosas internacionais).

Uso:
  python -m lupa_pipeline.fetch_intl_malicious
  python -m lupa_pipeline.fetch_intl_malicious --target 300
  python -m lupa_pipeline.fetch_intl_malicious --dry-run
"""

import argparse
import csv
import logging
import os
import random
import sys
import time
from datetime import datetime, timezone
from urllib.parse import urlsplit

import requests
import tldextract as tldex

from .quality import quality_filter, _IP_RE, _FILE_EXTS

log = logging.getLogger(__name__)

PHISHDB_URL = (
    "https://raw.githubusercontent.com/mitchellkrogza/Phishing.Database"
    "/master/phishing-links-ACTIVE.txt"
)

OUT_FILE = os.path.join(os.path.dirname(__file__), "intl_malicious_export.csv")

CSV_FIELDS = [
    "id", "url", "domain", "tld", "source",
    "url_length", "subdomain_count", "has_ip_in_url", "encoding_obfuscation",
    "ssl_valid", "redirect_chain_length", "url_alive_at_capture", "discovery_date",
]


def _setup_logging():
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        datefmt="%H:%M:%S",
    )
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8")
        except Exception:
            pass


def _is_valid_url(url: str) -> bool:
    try:
        p = urlsplit(url)
        return p.scheme in ("http", "https") and bool(p.netloc)
    except Exception:
        return False


def _is_garbage(url: str) -> bool:
    try:
        p = urlsplit(url)
        host = p.netloc.split(":")[0].lower()
        path = p.path.lower()
        if _IP_RE.match(host):
            return True
        if any(path.endswith(ext) or f"{ext}?" in path for ext in _FILE_EXTS):
            return True
        return False
    except Exception:
        return True


def _is_br(url: str) -> bool:
    """Retorna True se a URL passaria no filtro BR de qualidade."""
    try:
        ext = tldex.extract(url)
        domain = f"{ext.domain}.{ext.suffix}" if ext.suffix else ext.domain
        row = {
            "url": url,
            "domain": domain,
            "tld": ext.suffix or "",
            "source": "phishing_database",
        }
        ok, _ = quality_filter(row)
        return ok
    except Exception:
        return False


def _download(url: str, label: str) -> list[str]:
    log.info("Baixando %s...", label)
    resp = requests.get(url, timeout=60)
    resp.raise_for_status()
    lines = [ln.strip() for ln in resp.text.splitlines() if ln.strip()]
    log.info("%s: %d linhas brutas", label, len(lines))
    return lines


def _collect(lines: list[str], target: int) -> list[str]:
    random.shuffle(lines)
    result = []
    skipped_invalid = skipped_garbage = skipped_br = 0
    for url in lines:
        if len(result) >= target:
            break
        if not _is_valid_url(url):
            skipped_invalid += 1
            continue
        if _is_garbage(url):
            skipped_garbage += 1
            continue
        if _is_br(url):
            skipped_br += 1
            continue
        result.append(url)

    log.info(
        "Selecionadas: %d | inválidas: %d | garbage: %d | BR (puladas): %d",
        len(result), skipped_invalid, skipped_garbage, skipped_br,
    )
    return result


def main():
    _setup_logging()
    parser = argparse.ArgumentParser(description="Coleta phishing internacionais (não-BR)")
    parser.add_argument("--target", type=int, default=300, help="Número de URLs (default 300)")
    parser.add_argument("--output", default=OUT_FILE, help="CSV de saída")
    parser.add_argument("--dry-run", action="store_true", help="Não salva arquivo")
    parser.add_argument("--seed", type=int, default=42, help="Seed do random (reproducibilidade)")
    args = parser.parse_args()

    random.seed(args.seed)

    print("=" * 60)
    print("  fetch_intl_malicious — phishing não-BR")
    print("=" * 60)

    lines = _download(PHISHDB_URL, "ACTIVE")
    urls = _collect(lines, args.target)

    print(f"\n  Total coletado: {len(urls)} URLs internacionais")

    if args.dry_run:
        print("\n  DRY RUN — primeiras 10 URLs:")
        for u in urls[:10]:
            print(f"    {u}")
        return

    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    rows = []
    for i, url in enumerate(urls, 1):
        ext = tldex.extract(url)
        rows.append({
            "id": f"intl-mal-{i:04d}",
            "url": url,
            "domain": f"{ext.domain}.{ext.suffix}" if ext.suffix else ext.domain,
            "tld": ext.suffix or "",
            "source": "phishing_database",
            "url_length": len(url),
            "subdomain_count": url.count(".") - 1,
            "has_ip_in_url": "",
            "encoding_obfuscation": "",
            "ssl_valid": "",
            "redirect_chain_length": "",
            "url_alive_at_capture": "",
            "discovery_date": today,
        })

    with open(args.output, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_FIELDS)
        writer.writeheader()
        writer.writerows(rows)

    print(f"\n  Salvo: {args.output}")
    print(f"  {len(rows)} URLs de phishing internacional")


if __name__ == "__main__":
    main()
