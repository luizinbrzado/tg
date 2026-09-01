"""
probe_sources.py — Testa fontes alternativas de phishing BR.

Uso:
  python lupa_pipeline/probe_sources.py

Não modifica a mestra. Apenas imprime resultados para avaliação.
"""

import csv
import io
import json
import logging
import time
from collections import Counter
from urllib.parse import urlsplit

import requests

from . import config, features, quality

log = logging.getLogger(__name__)
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(message)s", datefmt="%H:%M:%S")

HEADERS = {"User-Agent": config.HTTP_USER_AGENT, "Accept": "application/json"}
TIMEOUT = 30


# ── Helpers ────────────────────────────────────────────────────────────────────

def _is_br_quality(url: str, source: str) -> tuple[bool, bool, str]:
    """Retorna (is_br, is_quality, reason)."""
    try:
        feats = features.compute_features(url)
        row = {"url": url, "domain": feats.get("domain", ""), "tld": feats.get("tld", ""), "source": source}
        row.update(feats)
        is_br = feats.get("is_br", False)
        ok, reason = quality.quality_filter(row)
        return is_br, ok, reason
    except Exception:
        return False, False, "error"


def _print_section(title: str, total: int, br: int, quality_ok: int, samples: list[str], rejections: Counter):
    print(f"\n{'='*60}")
    print(f"  {title}")
    print(f"{'='*60}")
    print(f"  Total bruto:       {total}")
    print(f"  Passam filtro BR:  {br}  ({100*br/total:.1f}%)" if total else "  Total bruto: 0")
    print(f"  Passam qualidade:  {quality_ok}  ({100*quality_ok/total:.1f}%)" if total else "")
    if rejections:
        print("  Motivos rejeicao (qualidade):")
        for r, n in rejections.most_common(5):
            print(f"    {r}: {n}")
    if samples:
        print(f"  Exemplos aceitos ({min(5, len(samples))}):")
        for s in samples[:5]:
            print(f"    {s}")


# ── 1. PhishStats ──────────────────────────────────────────────────────────────

def probe_phishstats() -> dict:
    """
    phishstats.info — API pública, sem chave.
    Filtra por TLD .br e por domínios com marcas BR.
    Docs: https://phishstats.info/#apidoc
    """
    print("\n[PhishStats] Buscando...")
    urls_raw = []

    # Query 1: URLs com .br no endereço
    queries = [
        "https://phishstats.info:2096/api/phishing?_where=(url,like,%.br%)&_size=200&_sort=-date",
        "https://phishstats.info:2096/api/phishing?_where=(url,like,%itau%)&_size=100&_sort=-date",
        "https://phishstats.info:2096/api/phishing?_where=(url,like,%bradesco%)&_size=100&_sort=-date",
        "https://phishstats.info:2096/api/phishing?_where=(url,like,%nubank%)&_size=100&_sort=-date",
        "https://phishstats.info:2096/api/phishing?_where=(url,like,%pix%)&_size=100&_sort=-date",
    ]

    seen = set()
    for q in queries:
        try:
            resp = requests.get(q, headers=HEADERS, timeout=TIMEOUT)
            resp.raise_for_status()
            for item in resp.json():
                url = (item.get("url") or "").strip()
                if url and url not in seen:
                    seen.add(url)
                    urls_raw.append(url)
            time.sleep(1)
        except Exception as e:
            log.warning("PhishStats query falhou: %s", e)

    br_count = quality_count = 0
    samples = []
    rejections = Counter()
    for url in urls_raw:
        is_br, ok, reason = _is_br_quality(url, "phishstats")
        if is_br:
            br_count += 1
        if ok:
            quality_count += 1
            samples.append(url)
        else:
            rejections[reason] += 1

    _print_section("PhishStats", len(urls_raw), br_count, quality_count, samples, rejections)
    return {"source": "phishstats", "total": len(urls_raw), "br": br_count, "quality": quality_count}


# ── 2. Phishing.Database (GitHub) ─────────────────────────────────────────────

def probe_phishing_database() -> dict:
    """
    mitchellkrogza/Phishing.Database no GitHub.
    Arquivo phishing-links-ACTIVE.txt — URLs ativas de phishing, atualizado diariamente.
    """
    print("\n[Phishing.Database] Buscando...")
    url_file = (
        "https://raw.githubusercontent.com/mitchellkrogza/Phishing.Database"
        "/master/phishing-links-ACTIVE.txt"
    )
    try:
        resp = requests.get(url_file, headers={"User-Agent": config.HTTP_USER_AGENT}, timeout=60)
        resp.raise_for_status()
        all_lines = [l.strip() for l in resp.text.splitlines() if l.strip() and not l.startswith("#")]
    except Exception as e:
        log.error("Phishing.Database falhou: %s", e)
        _print_section("Phishing.Database", 0, 0, 0, [], Counter())
        return {"source": "phishing_database", "total": 0, "br": 0, "quality": 0}

    total = len(all_lines)
    br_count = quality_count = 0
    samples = []
    rejections = Counter()

    for url in all_lines:
        if not url.startswith(("http://", "https://")):
            url = "https://" + url
        is_br, ok, reason = _is_br_quality(url, "phishing_database")
        if is_br:
            br_count += 1
        if ok:
            quality_count += 1
            samples.append(url)
        else:
            rejections[reason] += 1

    _print_section("Phishing.Database (GitHub)", total, br_count, quality_count, samples, rejections)
    return {"source": "phishing_database", "total": total, "br": br_count, "quality": quality_count}


# ── 3. ThreatFox (abuse.ch) ───────────────────────────────────────────────────

def probe_threatfox() -> dict:
    """
    ThreatFox API (abuse.ch) — IOCs com tag 'phishing', sem chave.
    Docs: https://threatfox.abuse.ch/api/
    """
    print("\n[ThreatFox] Buscando...")
    try:
        resp = requests.post(
            "https://threatfox-api.abuse.ch/api/v1/",
            json={"query": "get_iocs", "ioc_type": "url", "days": 30},
            headers=HEADERS,
            timeout=TIMEOUT,
        )
        resp.raise_for_status()
        data = resp.json()
        items = data.get("data") or []
    except Exception as e:
        log.error("ThreatFox falhou: %s", e)
        _print_section("ThreatFox", 0, 0, 0, [], Counter())
        return {"source": "threatfox", "total": 0, "br": 0, "quality": 0}

    urls_raw = []
    for item in items:
        ioc = (item.get("ioc") or "").strip()
        tags = item.get("tags") or []
        malware = (item.get("malware") or "").lower()
        # Filtra apenas phishing/banker (não malware genérico)
        if "phishing" in tags or "banker" in malware or "phish" in malware:
            if ioc.startswith(("http://", "https://")):
                urls_raw.append(ioc)

    br_count = quality_count = 0
    samples = []
    rejections = Counter()
    for url in urls_raw:
        is_br, ok, reason = _is_br_quality(url, "threatfox")
        if is_br:
            br_count += 1
        if ok:
            quality_count += 1
            samples.append(url)
        else:
            rejections[reason] += 1

    _print_section("ThreatFox (abuse.ch)", len(urls_raw), br_count, quality_count, samples, rejections)
    return {"source": "threatfox", "total": len(urls_raw), "br": br_count, "quality": quality_count}


# ── 4. PhishTank (CSV público sem chave) ──────────────────────────────────────

def probe_phishtank() -> dict:
    """
    PhishTank — tenta o endpoint público sem chave.
    Desde 2024 requer app key, mas vale verificar o estado atual.
    """
    print("\n[PhishTank] Buscando...")
    try:
        resp = requests.get(
            config.PHISHTANK_CSV,
            headers={"User-Agent": config.HTTP_USER_AGENT},
            timeout=30,
        )
        if resp.status_code != 200:
            print(f"  HTTP {resp.status_code} — endpoint requer chave (app key).")
            return {"source": "phishtank", "total": 0, "br": 0, "quality": 0}

        reader = csv.DictReader(io.StringIO(resp.text))
        urls_raw = []
        for row in reader:
            url = (row.get("url") or "").strip()
            if url.startswith(("http://", "https://")):
                urls_raw.append(url)
    except Exception as e:
        print(f"  Erro: {e}")
        return {"source": "phishtank", "total": 0, "br": 0, "quality": 0}

    br_count = quality_count = 0
    samples = []
    rejections = Counter()
    for url in urls_raw[:2000]:  # limita processamento
        is_br, ok, reason = _is_br_quality(url, "phishtank")
        if is_br:
            br_count += 1
        if ok:
            quality_count += 1
            samples.append(url)
        else:
            rejections[reason] += 1

    _print_section("PhishTank", len(urls_raw), br_count, quality_count, samples, rejections)
    return {"source": "phishtank", "total": len(urls_raw), "br": br_count, "quality": quality_count}


# ── Main ──────────────────────────────────────────────────────────────────────

def main():
    print("=" * 60)
    print("  Probe de Fontes Alternativas — Lupa-BR")
    print("=" * 60)
    print("  Aplica o mesmo filtro BR + qualidade do pipeline.")
    print("  Nenhuma URL e gravada na mestra.")

    results = []
    results.append(probe_phishstats())
    results.append(probe_phishing_database())
    results.append(probe_threatfox())
    results.append(probe_phishtank())

    print("\n" + "=" * 60)
    print("  RESUMO COMPARATIVO")
    print("=" * 60)
    print(f"  {'Fonte':<25} {'Bruto':>7} {'BR':>6} {'Qualidade':>10}")
    print(f"  {'-'*25} {'-'*7} {'-'*6} {'-'*10}")
    for r in results:
        q = r['quality']
        t = r['total']
        pct = f"({100*q/t:.0f}%)" if t else ""
        print(f"  {r['source']:<25} {t:>7} {r['br']:>6} {q:>6} {pct}")


if __name__ == "__main__":
    main()
