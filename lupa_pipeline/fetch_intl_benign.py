"""
fetch_intl_benign.py — Coleta domínios benignos internacionais (não-BR).

Usa a lista Tranco (https://tranco-list.eu), referência padrão em pesquisas
de segurança para domínios legítimos. Filtra .br e converte para URLs HTTPS.
Usados no experimento comparativo Marco 11 (conjunto benignas internacionais).

Uso:
  python -m lupa_pipeline.fetch_intl_benign
  python -m lupa_pipeline.fetch_intl_benign --target 300
  python -m lupa_pipeline.fetch_intl_benign --dry-run
"""

import argparse
import csv
import io
import logging
import os
import sys
import zipfile
from datetime import datetime, timezone

import requests

log = logging.getLogger(__name__)

TRANCO_URL = "https://tranco-list.eu/top-1m.csv.zip"

OUT_FILE = os.path.join(os.path.dirname(__file__), "intl_benign_export.csv")

CSV_FIELDS = [
    "id", "url", "domain", "tld", "source",
    "url_length", "subdomain_count", "has_ip_in_url", "encoding_obfuscation",
    "ssl_valid", "redirect_chain_length", "url_alive_at_capture", "discovery_date",
]

# Domínios a excluir mesmo aparecendo no Tranco (ad networks, trackers, CDNs)
_EXCLUDE_KEYWORDS = [
    "doubleclick", "googlesyndication", "googletagmanager", "googleapis",
    "cloudfront", "akamai", "fastly", "cloudflare",
    "amazon-adsystem", "adsrvr", "adnxs", "casalemedia",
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


def _download_tranco() -> list[tuple[int, str]]:
    """Baixa o top-1M do Tranco e retorna lista de (rank, domain)."""
    log.info("Baixando Tranco top-1M (pode demorar ~10-30s)...")
    resp = requests.get(TRANCO_URL, timeout=120, stream=True)
    resp.raise_for_status()

    raw = b""
    total = 0
    for chunk in resp.iter_content(chunk_size=65536):
        raw += chunk
        total += len(chunk)
        if total % (1024 * 1024) == 0:
            log.info("  %.1f MB baixados...", total / 1024 / 1024)

    log.info("Download concluído: %.1f MB", len(raw) / 1024 / 1024)

    with zipfile.ZipFile(io.BytesIO(raw)) as zf:
        name = zf.namelist()[0]
        text = zf.read(name).decode("utf-8", errors="replace")

    rows = []
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        parts = line.split(",", 1)
        if len(parts) == 2:
            try:
                rank = int(parts[0])
                domain = parts[1].strip().lower()
                rows.append((rank, domain))
            except ValueError:
                pass

    log.info("Tranco: %d domínios carregados", len(rows))
    return rows


def _is_br(domain: str) -> bool:
    return domain.endswith(".br") or ".br." in domain


def _is_excluded(domain: str) -> bool:
    return any(kw in domain for kw in _EXCLUDE_KEYWORDS)


def _get_tld(domain: str) -> str:
    parts = domain.split(".")
    if len(parts) >= 2:
        return ".".join(parts[-2:]) if len(parts[-1]) <= 3 and len(parts) > 2 else parts[-1]
    return parts[-1] if parts else ""


def main():
    _setup_logging()
    parser = argparse.ArgumentParser(description="Coleta domínios benignos internacionais (Tranco)")
    parser.add_argument("--target", type=int, default=300, help="Número de domínios (default 300)")
    parser.add_argument("--output", default=OUT_FILE, help="CSV de saída")
    parser.add_argument("--dry-run", action="store_true", help="Não salva arquivo")
    args = parser.parse_args()

    print("=" * 60)
    print("  fetch_intl_benign — domínios benignos internacionais")
    print("=" * 60)

    tranco = _download_tranco()

    selected = []
    skipped_br = skipped_excl = 0
    for rank, domain in tranco:
        if len(selected) >= args.target:
            break
        if _is_br(domain):
            skipped_br += 1
            continue
        if _is_excluded(domain):
            skipped_excl += 1
            continue
        selected.append((rank, domain))

    log.info(
        "Selecionados: %d | BR (pulados): %d | excluídos (ad/CDN): %d",
        len(selected), skipped_br, skipped_excl,
    )

    print(f"\n  Total coletado: {len(selected)} domínios benignos internacionais")
    print(f"  Rank mais alto: {selected[0][0]} ({selected[0][1]})")
    print(f"  Rank mais baixo: {selected[-1][0]} ({selected[-1][1]})")

    if args.dry_run:
        print("\n  DRY RUN — primeiros 10 domínios:")
        for rank, domain in selected[:10]:
            print(f"    [{rank}] https://{domain}/")
        return

    today = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    rows = []
    for i, (rank, domain) in enumerate(selected, 1):
        url = f"https://{domain}/"
        tld = _get_tld(domain)
        rows.append({
            "id": f"intl-ben-{i:04d}",
            "url": url,
            "domain": domain,
            "tld": tld,
            "source": "tranco",
            "url_length": len(url),
            "subdomain_count": domain.count(".") - 1,
            "has_ip_in_url": "False",
            "encoding_obfuscation": "False",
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
    print(f"  {len(rows)} domínios — rank Tranco {selected[0][0]} a {selected[-1][0]}")


if __name__ == "__main__":
    main()
