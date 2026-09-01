"""
test_quality_v2.py — Compara quality.py vs quality_v2.py numa amostra do URLScan.

Busca URLs do URLScan com os mesmos critérios do pipeline, aplica os dois filtros
e mostra o diff: o que v2 aceita que v1 rejeita. Para essas URLs novas, roda o
content check (GET real) para ver quais realmente têm conteúdo BR.

Uso:
  python -m lupa_pipeline.test_quality_v2
  python -m lupa_pipeline.test_quality_v2 --no-content   # pula GET, só compara filtros
  python -m lupa_pipeline.test_quality_v2 --limit 200    # limita URLs do URLScan
"""

import argparse
import logging
import sys
import time
from collections import Counter

import requests

from . import config, features
from .quality import quality_filter
from .quality_v2 import quality_filter_v2, content_check_br

log = logging.getLogger(__name__)

# Usa as mesmas queries do pipeline principal (free tier compatível)
URLSCAN_QUERIES = config.URLSCAN_QUERIES


def _setup_logging():
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(message)s",
        datefmt="%H:%M:%S",
    )
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except Exception:
            pass


def _fetch_urlscan(limit: int) -> list[str]:
    """Busca URLs do URLScan com os critérios do pipeline."""
    api_key = config.URLSCAN_API_KEY
    if not api_key:
        log.error("URLSCAN_API_KEY não encontrada no backend/.env")
        return []

    headers = {
        "API-Key": api_key,
        "User-Agent": config.HTTP_USER_AGENT,
    }

    seen = set()
    urls = []

    per_query = max(50, limit // len(URLSCAN_QUERIES))

    for query in URLSCAN_QUERIES:
        if len(urls) >= limit:
            break
        try:
            resp = requests.get(
                "https://urlscan.io/api/v1/search/",
                params={"q": query, "size": min(per_query, 100)},
                headers=headers,
                timeout=20,
            )
            resp.raise_for_status()
            for result in resp.json().get("results", []):
                u = (result.get("task", {}).get("url") or "").strip()
                if u and u not in seen:
                    seen.add(u)
                    urls.append(u)
            time.sleep(1)
        except Exception as e:
            log.warning("URLScan query falhou (%s): %s", query[:40], e)

    log.info("URLScan: %d URLs brutas coletadas", len(urls))
    return urls[:limit]


def main():
    _setup_logging()
    parser = argparse.ArgumentParser(description="Testa quality_v2 vs quality no URLScan")
    parser.add_argument("--limit", type=int, default=300, help="Máx URLs do URLScan (default 300)")
    parser.add_argument("--no-content", action="store_true", help="Pula content check (GET)")
    parser.add_argument("--content-threshold", type=int, default=3,
                        help="Score mínimo para aceitar via content check (default 3)")
    args = parser.parse_args()

    print("=" * 70)
    print("  Teste quality_v2 vs quality — URLScan sample")
    print("=" * 70)

    # 1. Busca URLs
    print(f"\n[1/4] Buscando {args.limit} URLs do URLScan...")
    raw_urls = _fetch_urlscan(args.limit)
    if not raw_urls:
        print("  Nenhuma URL coletada. Verifique URLSCAN_API_KEY.")
        return

    # 2. Aplica features + ambos os filtros
    print(f"\n[2/4] Aplicando features + filtros em {len(raw_urls)} URLs...")
    v1_accepted, v1_rejected = [], []
    v2_only = []           # aceitas por v2 mas rejeitadas por v1
    v1_reasons = Counter()
    v2_new_reasons = Counter()

    for url in raw_urls:
        try:
            feats = features.compute_features(url)
            row = {
                "url": url,
                "domain": feats.get("domain", ""),
                "tld": feats.get("tld", ""),
                "source": "urlscan",
            }
            row.update(feats)

            if not feats.get("is_br", False):
                v1_reasons["not_br"] += 1
                continue

            ok_v1, reason_v1 = quality_filter(row)
            ok_v2, reason_v2 = quality_filter_v2(row, content_check=False)

            if ok_v1:
                v1_accepted.append((url, reason_v1))
            else:
                v1_reasons[reason_v1] += 1
                if ok_v2:
                    v2_only.append((url, reason_v1, reason_v2))
                    v2_new_reasons[reason_v2] += 1
                else:
                    v1_rejected.append((url, reason_v1))

        except Exception:
            v1_reasons["error"] += 1

    print(f"\n  quality.py  (v1): {len(v1_accepted)} aceitas")
    print(f"  quality_v2  (v2): {len(v1_accepted) + len(v2_only)} aceitas")
    print(f"  Ganho v2 vs v1:   +{len(v2_only)} URLs")

    print(f"\n  Motivos de rejeição v1:")
    for r, n in v1_reasons.most_common(8):
        print(f"    {r}: {n}")

    if v2_only:
        print(f"\n  Razões de aceite novas (v2):")
        for r, n in v2_new_reasons.most_common():
            print(f"    {r}: {n}")

        print(f"\n  Exemplos das {min(10, len(v2_only))} primeiras URLs aceitas por v2:")
        for url, old_reason, new_reason in v2_only[:10]:
            print(f"    [{old_reason}] → [{new_reason}]")
            print(f"      {url}")

    # 3. Content check nas URLs v2-only
    if v2_only and not args.no_content:
        print(f"\n[3/4] Content check nas {len(v2_only)} URLs novas (GET real)...")
        content_pass = []
        content_fail = []
        content_dead = []

        for i, (url, _, _) in enumerate(v2_only):
            sys.stdout.write(f"\r  {i+1}/{len(v2_only)}")
            sys.stdout.flush()
            score, signals = content_check_br(url, timeout=8)
            if score == 0 and not signals:
                content_dead.append(url)
            elif score >= args.content_threshold:
                content_pass.append((url, score, signals))
            else:
                content_fail.append((url, score, signals))

        print(f"\n\n  Content check — threshold={args.content_threshold}:")
        print(f"    Sem resposta (offline):  {len(content_dead)}")
        print(f"    Score >= {args.content_threshold} (BR confirmado): {len(content_pass)}")
        print(f"    Score < {args.content_threshold} (incerto):        {len(content_fail)}")

        if content_pass:
            print(f"\n  URLs com conteúdo BR confirmado ({len(content_pass)}):")
            for url, score, signals in content_pass[:10]:
                print(f"    score={score} sinais={signals[:4]}")
                print(f"      {url}")

        if content_fail:
            print(f"\n  URLs com score baixo (primeiras 5):")
            for url, score, signals in content_fail[:5]:
                print(f"    score={score} sinais={signals}")
                print(f"      {url}")
    else:
        print(f"\n[3/4] Content check PULADO (--no-content)")

    # 4. Resumo
    print(f"\n{'=' * 70}")
    print("  RESUMO")
    print(f"{'=' * 70}")
    print(f"  URLs brutas URLScan:    {len(raw_urls)}")
    print(f"  quality.py aceita:      {len(v1_accepted)}")
    print(f"  quality_v2.py aceita:   {len(v1_accepted) + len(v2_only)}")
    print(f"  Ganho líquido:          +{len(v2_only)} ({100*len(v2_only)/max(1,len(raw_urls)):.1f}% das brutas)")
    if v2_only and not args.no_content:
        confirmed = len([x for x in locals().get('content_pass', [])])
        print(f"  Confirmadas por conteúdo: {confirmed}/{len(v2_only)}")


if __name__ == "__main__":
    main()
