"""
sources.py — Fetchers para OpenPhish, URLhaus, SaferNet (scraping), Tranco.
"""

import csv
import io
import logging
import re
import time
import zipfile
from datetime import date

import requests
from bs4 import BeautifulSoup

from . import config

log = logging.getLogger(__name__)


def _today_iso() -> str:
    return date.today().isoformat()


def fetch_openphish() -> list[dict]:
    log.info("OpenPhish: baixando feed %s", config.OPENPHISH_FEED)
    try:
        resp = requests.get(config.OPENPHISH_FEED, timeout=30,
                            headers={"User-Agent": config.HTTP_USER_AGENT})
        resp.raise_for_status()
    except Exception as e:
        log.error("OpenPhish falhou: %s", e)
        return []
    urls = []
    for i, line in enumerate(resp.text.splitlines()):
        url = line.strip()
        if not url or not url.startswith(("http://", "https://")):
            continue
        urls.append({
            "url": url,
            "source": "openphish",
            "source_id": f"OPH_{i:06d}",
            "discovery_date": _today_iso(),
        })
        if len(urls) >= config.OPENPHISH_FETCH_LIMIT:
            break
    log.info("OpenPhish: %d URLs brutas", len(urls))
    return urls


def fetch_urlhaus() -> list[dict]:
    # O endpoint entrega um ZIP contendo csv.txt (colunas entre aspas):
    # id,dateadded,url,url_status,last_online,threat,tags,urlhaus_link,reporter
    log.info("URLhaus: baixando %s", config.URLHAUS_CSV)
    try:
        resp = requests.get(config.URLHAUS_CSV, timeout=30,
                            headers={"User-Agent": config.HTTP_USER_AGENT})
        resp.raise_for_status()
    except Exception as e:
        log.error("URLhaus falhou: %s", e)
        return []
    try:
        zf = zipfile.ZipFile(io.BytesIO(resp.content))
        with zf.open(zf.namelist()[0]) as f:
            text = f.read().decode("utf-8", errors="replace")
    except zipfile.BadZipFile:
        text = resp.text  # fallback: caso volte a ser CSV puro
    urls = []
    for parts in csv.reader(line for line in text.splitlines() if not line.startswith("#")):
        if len(parts) < 4:
            continue
        urlhaus_id, dateadded, url, url_status = parts[0], parts[1], parts[2], parts[3]
        if not url.startswith(("http://", "https://")):
            continue
        if url_status and url_status.lower() not in ("online", "online_redirect", ""):
            continue
        urls.append({
            "url": url,
            "source": "urlhaus",
            "source_id": f"UH_{urlhaus_id}",
            "discovery_date": dateadded.split(" ")[0] if dateadded else _today_iso(),
        })
        if len(urls) >= config.URLHAUS_FETCH_LIMIT:
            break
    log.info("URLhaus: %d URLs brutas", len(urls))
    return urls


def fetch_phishtank() -> list[dict]:
    log.info("PhishTank: baixando %s", config.PHISHTANK_CSV)
    try:
        resp = requests.get(config.PHISHTANK_CSV, timeout=30,
                            headers={"User-Agent": config.HTTP_USER_AGENT})
        resp.raise_for_status()
    except Exception as e:
        log.warning("PhishTank falhou (pode exigir registro/app key): %s", e)
        return []
    urls = []
    try:
        reader = csv.DictReader(io.StringIO(resp.text))
        for row in reader:
            url = (row.get("url") or "").strip()
            if not url.startswith(("http://", "https://")):
                continue
            online = (row.get("online") or "").strip().lower()
            if online and online != "yes":
                continue
            phish_id = (row.get("phish_id") or "").strip()
            submission = (row.get("submission_time") or "").strip()
            urls.append({
                "url": url,
                "source": "phishtank",
                "source_id": f"PT_{phish_id}" if phish_id else f"PT_{len(urls):06d}",
                "discovery_date": submission.split("T")[0] if submission else _today_iso(),
                "target": (row.get("target") or "").strip(),
            })
            if len(urls) >= config.PHISHTANK_FETCH_LIMIT:
                break
    except Exception as e:
        log.error("PhishTank parse falhou: %s", e)
        return []
    log.info("PhishTank: %d URLs brutas", len(urls))
    return urls


def fetch_safernnet() -> list[dict]:
    results = []
    try:
        import os
        if os.path.exists(config.SAFERNET_MANUAL_CSV):
            log.info("SaferNet: lendo CSV manual %s", config.SAFERNET_MANUAL_CSV)
            with open(config.SAFERNET_MANUAL_CSV, "r", encoding="utf-8") as f:
                reader = csv.DictReader(f)
                for i, row in enumerate(reader):
                    url = row.get("url", "").strip()
                    if not url:
                        continue
                    disc = (row.get("date") or "").strip() or _today_iso()
                    results.append({
                        "url": url,
                        "source": "safernet",
                        "source_id": f"SN_{i:06d}",
                        "discovery_date": disc,
                    })
            log.info("SaferNet (manual CSV): %d URLs", len(results))
            return results
    except Exception as e:
        log.warning("SaferNet CSV manual falhou: %s", e)

    log.info("SaferNet: tentando scraping do portal %s", config.SAFERNET_PORTAL)
    try:
        resp = requests.get(config.SAFERNET_PORTAL, timeout=20,
                            headers={"User-Agent": config.HTTP_USER_AGENT})
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "html.parser")
        found_urls = set()
        for a in soup.find_all("a", href=True):
            href = a["href"]
            if href.startswith(("http://", "https://")) and "safernet.org.br" not in href:
                found_urls.add(href)
        text_urls = re.findall(r"https?://[^\s<>\"]+", resp.text)
        for u in text_urls:
            if "safernet.org.br" not in u:
                found_urls.add(u.rstrip(".,;"))
        for i, url in enumerate(sorted(found_urls)):
            results.append({
                "url": url,
                "source": "safernet",
                "source_id": f"SN_{i:06d}",
                "discovery_date": _today_iso(),
            })
            if len(results) >= config.SAFERNET_FETCH_LIMIT:
                break
        log.info("SaferNet (scraping): %d URLs", len(results))
    except Exception as e:
        log.warning("SaferNet scraping falhou (esperado): %s", e)
        log.warning("SaferNet: crie o arquivo %s com colunas 'url,date'",
                    config.SAFERNET_MANUAL_CSV)
    return results


def fetch_tranco_br() -> list[dict]:
    log.info("Tranco: baixando %s", config.TRANCO_CSV_ZIP)
    try:
        resp = requests.get(config.TRANCO_CSV_ZIP, timeout=120,
                            headers={"User-Agent": config.HTTP_USER_AGENT})
        resp.raise_for_status()
    except Exception as e:
        log.error("Tranco falhou: %s", e)
        return []
    urls = []
    try:
        zf = zipfile.ZipFile(io.BytesIO(resp.content))
        csv_name = zf.namelist()[0]
        with zf.open(csv_name) as f:
            text = f.read().decode("utf-8")
        reader = csv.reader(io.StringIO(text))
        for row in reader:
            if len(row) < 2:
                continue
            rank, domain = row[0], row[1]
            if not domain.endswith(".br"):
                continue
            urls.append({
                "url": f"https://{domain}",
                "source": "tranco",
                "source_id": f"TR_{rank}",
                "discovery_date": _today_iso(),
            })
            if len(urls) >= config.TRANCO_FETCH_LIMIT:
                break
    except Exception as e:
        log.error("Tranco unzip/parse falhou: %s", e)
        return []
    log.info("Tranco: %d domínios .br", len(urls))
    return urls


def fetch_benign_curated() -> list[dict]:
    log.info("Benign curados: %d URLs", len(config.BENIGN_CURATED))
    return [
        {
            "url": u,
            "source": "manual",
            "source_id": f"MC_{i:04d}",
            "discovery_date": _today_iso(),
        }
        for i, u in enumerate(config.BENIGN_CURATED)
    ]


def fetch_urlscan() -> list[dict]:
    """Busca phishing BR via URLScan.io Search API (https://urlscan.io/docs/api/).

    Executa cada query em URLSCAN_QUERIES e deduplica por scan ID.
    API key opcional: sem ela o free tier suporta ~4-5 requests/min.
    """
    headers = {"User-Agent": config.HTTP_USER_AGENT, "Accept": "application/json"}
    if config.URLSCAN_API_KEY:
        headers["API-Key"] = config.URLSCAN_API_KEY

    all_rows: list[dict] = []
    seen_ids: set[str] = set()

    for i, query in enumerate(config.URLSCAN_QUERIES):
        if i > 0:
            time.sleep(3)  # respeita rate limit do free tier (~20 req/min sem chave)
        try:
            resp = requests.get(
                config.URLSCAN_SEARCH_URL,
                params={"q": query, "size": config.URLSCAN_FETCH_LIMIT},
                headers=headers,
                timeout=30,
            )
            if resp.status_code == 429:
                log.warning("urlscan: rate limit (429) — aguardando 60s e retentando")
                time.sleep(60)
                resp = requests.get(
                    config.URLSCAN_SEARCH_URL,
                    params={"q": query, "size": config.URLSCAN_FETCH_LIMIT},
                    headers=headers,
                    timeout=30,
                )
            resp.raise_for_status()
            data = resp.json()
        except Exception as e:
            log.warning("urlscan: query #%d falhou: %s", i + 1, e)
            continue

        results = data.get("results", [])
        added = 0
        for result in results:
            scan_id = result.get("_id", "")
            if scan_id in seen_ids:
                continue
            seen_ids.add(scan_id)

            # Preferir URL final da página; fallback para URL da tarefa
            page = result.get("page", {}) or {}
            task = result.get("task", {}) or {}
            url = page.get("url") or task.get("url") or ""
            url = url.strip()
            if not url or not url.startswith(("http://", "https://")):
                continue

            task_time = task.get("time", "") or ""
            discovery = task_time[:10] if len(task_time) >= 10 else _today_iso()

            all_rows.append({
                "url": url,
                "source": "urlscan",
                "source_id": f"US_{scan_id[:8]}",
                "discovery_date": discovery,
            })
            added += 1

        log.info("urlscan: query #%d → %d novas (total acum. %d)", i + 1, added, len(all_rows))

    log.info("urlscan: %d URLs únicas de %d queries", len(all_rows), len(config.URLSCAN_QUERIES))
    return all_rows


def fetch_all_malicious() -> list[dict]:
    results = fetch_openphish() + fetch_urlscan() + fetch_safernnet()
    if config.URLHAUS_ENABLED:
        results += fetch_urlhaus()
    return results


def fetch_all_benign() -> list[dict]:
    return fetch_tranco_br() + fetch_benign_curated()