"""
fetch_independent.py — Coleta maliciosas "BR" com seleção INDEPENDENTE do léxico BR.

Motivação (Marco 11): o filtro de qualidade do pipeline (quality.py) escolhe URLs
por marca/keyword/TLD brasileiros — os mesmos sinais que o lexicalBR.ts pontua.
Usar essas URLs como teste do ganho do léxico é circular. Aqui o critério de
seleção é o PAÍS DE HOSPEDAGEM (geolocalização do IP), que não depende do texto
da URL. NENHUM filtro de marca/keyword/TLD é aplicado.

Fontes (sem chave obrigatória):
  phishstats  — API pública phishstats.info, campo countrycode == BR
  urlscan     — Search API, page.country:BR + veredito malicioso / tag phishing
                (usa URLSCAN_API_KEY do backend/.env se existir)

Ressalva metodológica: "hospedado no Brasil" != "visa o usuário brasileiro"
(ex.: página do Bank of America hospedada num provedor BR). A anotação manual
(coluna annotator_is_target_br) decide o que é golpe direcionado ao Brasil.

Regiões (--region):
  br    (padrão) maliciosas hospedadas NO Brasil  → indep_br_export.csv
  intl  maliciosas hospedadas FORA do Brasil      → intl_independent_export.csv
        Mesmo critério (país de hospedagem), para que os grupos BR e internacional sejam COMPARÁVEIS (ambos recentes e
        vivos). Descarta URLs com sinal brasileiro (marca, palavra, .br): o grupo internacional não deve visar o Brasil.

Uso (da raiz do projeto):
  python -m lupa_pipeline.fetch_independent
  python -m lupa_pipeline.fetch_independent --region intl --target 300
  python -m lupa_pipeline.fetch_independent --target 500 --skip-capture
  python -m lupa_pipeline.fetch_independent --output lupa_pipeline/indep_br_export.csv

Saída: CSV no mesmo formato de base_export_consolidado.csv (compatível com
collect-dataset.ts / run_dataset_safe.py), mais colunas de rastreio:
  selection_basis      — critério de seleção (hosting_country_BR)
  lexical_is_br        — o filtro léxico TERIA aceitado esta URL? (só informativo)
  lexical_reason       — por quê (brand:Itaú, tld:.br, keyword:pix...)
  annotator_is_target_br — em branco, para anotação manual
URLs já presentes no consolidado (base_export_consolidado.csv) são descartadas.
"""

import argparse
import csv
import glob
import logging
import os
import sys
import time
from collections import Counter
from datetime import date
from urllib.parse import urlsplit

import requests

from . import capture, config, content, features, writer

log = logging.getLogger(__name__)

BASE_DIR = os.path.dirname(__file__)
DEFAULT_OUTPUT = os.path.join(BASE_DIR, "indep_br_export.csv")
EXISTING_CSV = os.path.join(BASE_DIR, "base_export_consolidado.csv")

PHISHSTATS_URL = "https://api.phishstats.info/api/phishing"
PHISHSTATS_PAGE_SIZE = 100
PHISHSTATS_MAX_PAGES = 30  # até 3.000 registros mais recentes

# Queries urlscan: país BR + tag phishing, SEM filtro de domínio/marca.
# (verdicts.overall.malicious dá 403 no plano free.) A tag é colaborativa e ruidosa —
# a anotação manual remove falsos positivos.
URLSCAN_QUERIES = [
    "task.tags:phishing AND page.country:BR",
]

REGIONS = {
    "br": {
        "where": "(countrycode,eq,BR)",
        "urlscan": ["task.tags:phishing AND page.country:BR"],
        "basis": "hosting_country_BR",
        "output": "indep_br_export.csv",
        "prefix": "indep",
        "existing": ["base_export_consolidado.csv", "indep_br_export*.csv"],
        "drop_br_signals": False,
        "drop_portuguese": False,
    },
    "intl": {
        "where": "(countrycode,ne,BR)",
        "urlscan": ["task.tags:phishing AND NOT page.country:BR"],
        "basis": "hosting_country_not_BR",
        "output": "intl_independent_export.csv",
        "prefix": "intl",
        # não repetir nada que já está em QUALQUER grupo de maliciosas
        "existing": ["base_export_consolidado.csv", "indep_br_export*.csv", "intl_malicious_export.csv",
                     "intl_independent_export*.csv"],
        "drop_br_signals": True,
        # golpe em português hospedado fora do Brasil não tem sinal na URL; só o conteúdo revela
        "drop_portuguese": True,
    },
}

OUT_COLUMNS = [
    "id", "url", "domain", "tld", "url_length", "subdomain_count", "has_ip_in_url",
    "encoding_obfuscation", "ssl_valid", "redirect_chain_length", "url_alive_at_capture",
    "source", "source_id", "discovery_date", "capture_date",
    "selection_basis", "lexical_is_br", "lexical_reason", "annotator_is_target_br",
    "idioma_conteudo", "snapshot_sha256",
]

_FILE_EXTS = (".exe", ".zip", ".dll", ".ps1", ".bat", ".msi", ".jar", ".apk", ".rar", ".7z", ".iso")


def _setup_logging():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s", datefmt="%H:%M:%S")
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except Exception:
            pass


# ── Fontes ─────────────────────────────────────────────────────────────────────

def fetch_phishstats(max_pages: int, where: str = "(countrycode,eq,BR)") -> list[dict]:
    headers = {"User-Agent": config.HTTP_USER_AGENT, "Accept": "application/json"}
    rows, seen = [], set()
    for page in range(max_pages):
        params = {
            "_where": where,
            "_sort": "-date",
            "_size": PHISHSTATS_PAGE_SIZE,
            "_p": page,
        }
        try:
            resp = requests.get(PHISHSTATS_URL, params=params, headers=headers, timeout=60)
            resp.raise_for_status()
            items = resp.json()
        except Exception as e:
            log.warning("phishstats: página %d falhou: %s", page, e)
            break
        if not items:
            break
        for it in items:
            url = (it.get("url") or "").strip()
            if not url.startswith(("http://", "https://")) or url in seen:
                continue
            seen.add(url)
            rows.append({
                "url": url,
                "source": "phishstats",
                "source_id": f"PS_{it.get('id', '')}",
                "discovery_date": (it.get("date") or "")[:10] or date.today().isoformat(),
            })
        time.sleep(1)
    log.info("phishstats: %d URLs (filtro de país)", len(rows))
    return rows


def fetch_urlscan_country(queries: list[str] | None = None) -> list[dict]:
    headers = {"User-Agent": config.HTTP_USER_AGENT, "Accept": "application/json"}
    if config.URLSCAN_API_KEY:
        headers["API-Key"] = config.URLSCAN_API_KEY
    rows, seen = [], set()
    for i, query in enumerate(queries or URLSCAN_QUERIES):
        if i:
            time.sleep(3)
        try:
            resp = requests.get(config.URLSCAN_SEARCH_URL,
                                params={"q": query, "size": config.URLSCAN_FETCH_LIMIT},
                                headers=headers, timeout=60)
            if resp.status_code == 429:
                log.warning("urlscan: 429 — aguardando 60s")
                time.sleep(60)
                resp = requests.get(config.URLSCAN_SEARCH_URL,
                                    params={"q": query, "size": config.URLSCAN_FETCH_LIMIT},
                                    headers=headers, timeout=60)
            resp.raise_for_status()
            results = resp.json().get("results", [])
        except Exception as e:
            log.warning("urlscan: query #%d falhou: %s", i + 1, e)
            continue
        added = 0
        for r in results:
            scan_id = r.get("_id", "")
            page = r.get("page") or {}
            task = r.get("task") or {}
            url = (page.get("url") or task.get("url") or "").strip()
            if scan_id in seen or not url.startswith(("http://", "https://")):
                continue
            seen.add(scan_id)
            t = task.get("time") or ""
            rows.append({
                "url": url,
                "source": "urlscan",
                "source_id": f"USC_{scan_id[:8]}",
                "discovery_date": t[:10] if len(t) >= 10 else date.today().isoformat(),
            })
            added += 1
        log.info("urlscan: query #%d → %d novas", i + 1, added)
    log.info("urlscan: %d URLs (page.country:BR)", len(rows))
    return rows


# ── Filtros técnicos (NÃO léxicos) ────────────────────────────────────────────

def _technical_ok(url: str) -> bool:
    """Só descarta o que não é página web de phishing: downloads de binário."""
    try:
        path = (urlsplit(url).path or "").lower()
    except Exception:
        return False
    return not path.endswith(_FILE_EXTS)


def _load_existing(patterns: list[str] | None = None) -> set[str]:
    """URLs já conhecidas: consolidado + coletas anteriores (conforme a região)."""
    paths: list[str] = []
    for pat in patterns or ["base_export_consolidado.csv", "indep_br_export*.csv"]:
        paths += sorted(glob.glob(os.path.join(BASE_DIR, pat)))
    out: set[str] = set()
    for p in paths:
        if os.path.exists(p):
            with open(p, newline="", encoding="utf-8") as f:
                out |= {writer.normalize_url(r["url"]) for r in csv.DictReader(f)}
    return out


def _next_output(path: str) -> str:
    """Não sobrescreve coletas anteriores: acrescenta a data (e contador) se já existir."""
    if not os.path.exists(path):
        return path
    stem, ext = os.path.splitext(path)
    cand = f"{stem}_{date.today():%Y%m%d}{ext}"
    n = 2
    while os.path.exists(cand):
        cand = f"{stem}_{date.today():%Y%m%d}_{n}{ext}"
        n += 1
    return cand


def _progress(done: int, total: int):
    sys.stdout.write(f"\r  Captura: {done}/{total} ({100 * done / total if total else 0:.1f}%)")
    sys.stdout.flush()
    if done == total:
        print()


def _progress_content(done: int, total: int):
    sys.stdout.write(f"\r  Conteúdo: {done}/{total}")
    sys.stdout.flush()
    if done == total:
        print()


def main():
    _setup_logging()
    ap = argparse.ArgumentParser(description="Coleta maliciosas com seleção independente do léxico (país de hospedagem)")
    ap.add_argument("--region", choices=sorted(REGIONS), default="br", help="br = hospedadas no Brasil; intl = fora do Brasil")
    ap.add_argument("--max-per-domain", type=int, default=3, help="Máximo de URLs por domínio registrável (evita uma campanha dominar o conjunto)")
    ap.add_argument("--output", default=None)
    ap.add_argument("--target", type=int, default=500, help="Máximo de URLs a gravar (0 = sem limite)")
    ap.add_argument("--max-pages", type=int, default=PHISHSTATS_MAX_PAGES, help="Páginas do PhishStats (100 URLs/página)")
    ap.add_argument("--skip-capture", action="store_true", help="Pula captura HEAD")
    ap.add_argument("--skip-content", action="store_true", help="Pula leitura do conteúdo (idioma_conteudo e snapshot do HTML)")
    ap.add_argument("--no-urlscan", action="store_true")
    ap.add_argument("--no-phishstats", action="store_true")
    args = ap.parse_args()
    reg = REGIONS[args.region]
    args.output = _next_output(args.output or os.path.join(BASE_DIR, reg["output"]))

    raw: list[dict] = []
    if not args.no_phishstats:
        raw += fetch_phishstats(args.max_pages, reg["where"])
    if not args.no_urlscan:
        raw += fetch_urlscan_country(reg["urlscan"])
    print(f"\n[1/4] Brutas: {len(raw)}")

    existing = _load_existing(reg["existing"])
    seen, rows = set(), []
    dup_existing = non_web = 0
    for r in raw:
        key = writer.normalize_url(r["url"])
        if key in seen:
            continue
        seen.add(key)
        if key in existing:
            dup_existing += 1
            continue
        if not _technical_ok(r["url"]):
            non_web += 1
            continue
        rows.append(r)
    print(f"[2/4] Após dedup: {len(rows)} (já no consolidado: {dup_existing}, binários: {non_web})")

    # Mais recentes primeiro (maior chance de estarem vivas)
    rows.sort(key=lambda r: r["discovery_date"], reverse=True)

    # Filtros de composição (aplicados antes do corte por --target): sinal brasileiro (só intl) e limite por domínio
    excl_br = excl_dom = 0
    kept, per_domain = [], Counter()
    for r in rows:
        f = features.compute_features(r["url"])
        if reg["drop_br_signals"] and (f.get("is_br") or ".br" in (f.get("tld") or "")):
            excl_br += 1
            continue
        dom = f.get("domain") or r["url"]
        if args.max_per_domain and per_domain[dom] >= args.max_per_domain:
            excl_dom += 1
            continue
        per_domain[dom] += 1
        kept.append(r)
    rows = kept
    print(f"      excluídas por sinal brasileiro: {excl_br} | pelo limite de {args.max_per_domain} por domínio: {excl_dom}")
    pool = args.target + (max(10, args.target // 10) if reg["drop_portuguese"] else 0)
    if args.target and len(rows) > pool:
        rows = rows[:pool]

    for r in rows:
        f = features.compute_features(r["url"])
        r.update({
            "domain": f.get("domain", ""), "tld": f.get("tld", ""),
            "url_length": f.get("url_length"), "subdomain_count": f.get("subdomain_count"),
            "has_ip_in_url": f.get("has_ip_in_url"), "encoding_obfuscation": f.get("encoding_obfuscation"),
            "selection_basis": reg["basis"],
            "lexical_is_br": f.get("is_br", False), "lexical_reason": f.get("br_reason", ""),
            "annotator_is_target_br": "",
        })

    if args.skip_capture:
        print("[3/4] Captura SKIPADA")
        for r in rows:
            r.update(ssl_valid="", redirect_chain_length="", url_alive_at_capture="")
    else:
        print(f"[3/4] Captura HEAD ({len(rows)} URLs)...")
        results = capture.capture_batch([r["url"] for r in rows], progress_callback=_progress)
        for r, c in zip(rows, results):
            r.update(ssl_valid=c.ssl_valid, redirect_chain_length=c.redirect_chain_length,
                     url_alive_at_capture=c.url_alive_at_capture)
    # Idioma do conteúdo (Quadro 5) + snapshot do HTML. Só vale tentar nas URLs vivas.
    for r in rows:
        r.update(idioma_conteudo="indisponivel", snapshot_sha256="")
    if not args.skip_content:
        alvo = [r for r in rows if args.skip_capture or r.get("url_alive_at_capture")]
        print(f"[3b/4] Conteúdo e idioma ({len(alvo)} URLs vivas de {len(rows)})...")
        for r, c in zip(alvo, content.fetch_content_batch([r["url"] for r in alvo], progress_callback=_progress_content)):
            r.update(idioma_conteudo=c.idioma_conteudo, snapshot_sha256=c.snapshot_sha256)
    if reg["drop_portuguese"]:
        antes = len(rows)
        rows = [r for r in rows if r["idioma_conteudo"] not in ("pt-BR", "pt")]
        print(f"      descartadas por conteúdo em português (golpe direcionado ao Brasil): {antes - len(rows)}")
        if args.target and len(rows) > args.target:
            rows = rows[: args.target]
        if args.target and len(rows) < args.target:
            print(f"      AVISO: só {len(rows)} de {args.target}; rode de novo mais tarde (o PhishStats limita a taxa)")
    today = date.today().isoformat()
    for i, r in enumerate(rows, 1):
        r["id"] = f"{reg['prefix']}-{i:04d}"
        r["capture_date"] = today

    with open(args.output, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=OUT_COLUMNS, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)

    print(f"[4/4] Gravadas {len(rows)} URLs → {args.output}")
    print("\n  Por fonte:", dict(Counter(r["source"] for r in rows)))
    lex = sum(1 for r in rows if r["lexical_is_br"])
    print(f"  Teriam passado no filtro léxico: {lex}/{len(rows)} ({100 * lex / max(len(rows), 1):.0f}%)"
          " — o restante só existe por seleção independente")
    print("  Top lexical_reason:", Counter((r["lexical_reason"].split(":")[0] or "nenhum") for r in rows).most_common(5))
    print("  Top TLDs:", Counter(r["tld"] for r in rows).most_common(8))
    print("  idioma_conteudo:", dict(Counter(r["idioma_conteudo"] for r in rows)))
    if not args.skip_capture:
        print(f"  Vivas: {sum(1 for r in rows if r['url_alive_at_capture'])}/{len(rows)}")
    # Threads de captura presas em servidores lentos não devem segurar o encerramento.
    sys.stdout.flush()
    os._exit(0)


if __name__ == "__main__":
    main()
