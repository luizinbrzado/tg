#!/usr/bin/env python3
"""
run_pipeline.py — Ponto de entrada do pipeline Lupa-BR.

Uso:
  python3 -m lupa_pipeline.run_pipeline
  python3 -m lupa_pipeline.run_pipeline --skip-capture
  python3 -m lupa_pipeline.run_pipeline --target-malicious 100 --target-benign 100
"""

import argparse
import logging
import sys
import time
from collections import Counter

from . import config, sources, features, capture, writer, quality


def _fix_console_encoding():
    """Evita UnicodeEncodeError ao imprimir setas/emojis no console do Windows (cp1252)."""
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except Exception:
            pass


def setup_logging(verbose: bool = False):
    level = logging.DEBUG if verbose else logging.INFO
    logging.basicConfig(
        level=level,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
        datefmt="%H:%M:%S",
    )


def dedupe(rows: list[dict]) -> list[dict]:
    seen = set()
    out = []
    for r in rows:
        key = r["url"].lower().rstrip("/")
        if key in seen:
            continue
        seen.add(key)
        out.append(r)
    return out


def filter_br(rows: list[dict]) -> tuple[list[dict], list[dict]]:
    br_pass, br_fail = [], []
    for r in rows:
        feats = features.compute_features(r["url"])
        if not feats["is_br"] and r.get("target"):
            brand = features.detect_brand(r["target"])
            if brand:
                feats["impersonated_brand"] = brand
                feats["is_br"] = True
                feats["br_reason"] = f"phishtank_target:{brand}"
        if feats["is_br"]:
            r.update(feats)
            br_pass.append(r)
        else:
            br_fail.append(r)
    return br_pass, br_fail


def progress(done, total):
    pct = 100 * done / total if total else 0
    sys.stdout.write(f"\r  Captura: {done}/{total} ({pct:.1f}%)")
    sys.stdout.flush()
    if done == total:
        print()


def balance(rows: list[dict], target: int, label: str) -> list[dict]:
    if len(rows) <= target:
        print(f"  ⚠ {label}: só {len(rows)} URLs (target {target})")
        return rows
    by_source: dict[str, list[dict]] = {}
    for r in rows:
        by_source.setdefault(r["source"], []).append(r)
    interleaved: list[dict] = []
    sources_list = list(by_source.keys())
    while len(interleaved) < target:
        progressed = False
        for src in sources_list:
            if by_source[src]:
                interleaved.append(by_source[src].pop(0))
                progressed = True
                if len(interleaved) >= target:
                    break
        if not progressed:
            break
    return interleaved[:target]


def run_pipeline(args):
    _fix_console_encoding()
    setup_logging(args.verbose)
    master_path = args.master_path or config.MASTER_XLSX

    if args.reset_base:
        from .reset_base import reset_base
        reset_base(master_path)

    state = writer.read_master_state(master_path)

    print("=" * 70)
    print("Lupa-BR Dataset — Pipeline de Coleta v1")
    print("=" * 70)
    print(f"  Mestra:           {master_path}")
    print(f"  Já na mestra:     {state.malicious_count} maliciosas / {state.benign_count} benignas")
    print(f"  Target malicioso: {args.target_malicious}")
    print(f"  Target benigno:   {args.target_benign}")
    print(f"  Captura HTTP:     {'SIM' if not args.skip_capture else 'NÃO'}")
    print("=" * 70)

    remaining_malicious = max(0, args.target_malicious - state.malicious_count)
    remaining_benign = max(0, args.target_benign - state.benign_count)
    if remaining_malicious == 0 and remaining_benign == 0:
        print("\nTargets já atingidos na mestra — nada a coletar.")
        return

    print("\n[1/6] Buscando fontes maliciosas...")
    t0 = time.time()
    raw_malicious = sources.fetch_all_malicious()
    print(f"  Total bruto: {len(raw_malicious)} URLs em {time.time()-t0:.1f}s")
    for s, n in Counter(r["source"] for r in raw_malicious).items():
        print(f"    {s}: {n}")

    print("\n[2/6] Buscando fontes benignas...")
    t0 = time.time()
    raw_benign = sources.fetch_all_benign()
    print(f"  Total bruto: {len(raw_benign)} URLs em {time.time()-t0:.1f}s")
    for s, n in Counter(r["source"] for r in raw_benign).items():
        print(f"    {s}: {n}")

    print("\n[3/6] Deduplicação (interna + contra a mestra já existente)...")
    mal_dedup = dedupe(raw_malicious)
    ben_dedup = dedupe(raw_benign)
    mal_dedup = [r for r in mal_dedup if writer.normalize_url(r["url"]) not in state.existing_urls]
    ben_dedup = [r for r in ben_dedup if writer.normalize_url(r["url"]) not in state.existing_urls]
    print(f"  Maliciosas: {len(raw_malicious)} → {len(mal_dedup)} (novas, fora da mestra)")
    print(f"  Benignas:   {len(raw_benign)} → {len(ben_dedup)} (novas, fora da mestra)")

    print("\n[4/6] Filtro BR + features léxicas...")
    mal_br, mal_fail = filter_br(mal_dedup)
    ben_br, ben_fail = filter_br(ben_dedup)
    print(f"  Maliciosas BR: {len(mal_br)} (descartadas: {len(mal_fail)})")
    print(f"  Benignas BR:   {len(ben_br)} (descartadas: {len(ben_fail)})")

    print("\n[4b/6] Filtro de qualidade (maliciosas)...")
    mal_quality, mal_low_q = quality.apply_quality_filter(mal_br)
    print(f"  Qualidade: {len(mal_quality)} | Descartadas: {len(mal_low_q)}")
    if mal_low_q:
        reasons = Counter(r["quality_reason"] for r in mal_low_q)
        for reason, count in reasons.most_common():
            print(f"    {reason}: {count}")

    print("\n[5/6] Balanceamento...")
    mal_final = balance(mal_quality, remaining_malicious, "Maliciosas")
    ben_final = balance(ben_br, remaining_benign, "Benignas")
    print(f"  Maliciosas novas: {len(mal_final)} (faltavam {remaining_malicious})")
    print(f"  Benignas novas:   {len(ben_final)} (faltavam {remaining_benign})")

    all_rows = mal_final + ben_final
    if not all_rows:
        print("\nNenhuma URL nova encontrada nesta rodada. Tente rodar de novo em outro"
              " dia (os feeds OpenPhish/URLhaus/PhishTank mudam com o tempo).")
        return

    if not args.skip_capture:
        print("\n[6/6] Captura HEAD (ssl_valid + url_alive + redirect_chain)...")
        t0 = time.time()
        results = capture.capture_batch([r["url"] for r in all_rows],
                                        progress_callback=progress)
        elapsed = time.time() - t0
        print(f"  Captura em {elapsed:.1f}s ({elapsed/len(all_rows):.2f}s/URL)")
        for r, res in zip(all_rows, results):
            r["ssl_valid"] = res.ssl_valid
            r["url_alive_at_capture"] = res.url_alive_at_capture
            r["redirect_chain_length"] = res.redirect_chain_length
        print(f"  URL alive: {sum(1 for r in all_rows if r['url_alive_at_capture'])}/{len(all_rows)}")
        print(f"  SSL válido: {sum(1 for r in all_rows if r['ssl_valid'])}/{len(all_rows)}")
    else:
        print("\n[6/6] Captura SKIPADA")
        for r in all_rows:
            r["ssl_valid"] = None
            r["url_alive_at_capture"] = None
            r["redirect_chain_length"] = None

    print("\n[7/7] Escrevendo na mestra (modo acumulativo)...")
    result = writer.write_to_master(all_rows, args.master_path)
    print(f"  {result['written']} URLs novas adicionadas"
          f" ({result['skipped_duplicates']} já existiam, descartadas)")
    if result["skipped_capacity"]:
        print(f"  ⚠ {result['skipped_capacity']} URLs descartadas por limite de"
              f" {config.MAX_MASTER_ROWS} linhas na mestra")

    print("\n" + "=" * 70)
    print("RESUMO")
    print("=" * 70)
    print(f"  Adicionadas nesta rodada: {result['written']}")
    print(f"  Maliciosas na mestra:     {result['malicious_count']}/{args.target_malicious}")
    print(f"  Benignas na mestra:       {result['benign_count']}/{args.target_benign}")
    if not args.skip_capture:
        print(f"  URL vivas (nesta rodada): {sum(1 for r in all_rows if r['url_alive_at_capture'])}")
        print(f"  SSL válido (nesta rodada): {sum(1 for r in all_rows if r['ssl_valid'])}")
    print(f"  Marcas BR (nesta rodada): {sum(1 for r in all_rows if r.get('impersonated_brand'))}")
    for s, n in Counter(r["source"] for r in all_rows).items():
        print(f"    {s}: {n}")


def main():
    parser = argparse.ArgumentParser(description="Lupa-BR Pipeline de Coleta")
    parser.add_argument("--master-path", default=None,
                        help=f"Caminho da mestra (default: {config.MASTER_XLSX})")
    parser.add_argument("--target-malicious", type=int, default=config.TARGET_MALICIOUS)
    parser.add_argument("--target-benign", type=int, default=config.TARGET_BENIGN)
    parser.add_argument("--skip-capture", action="store_true",
                        help="Pula captura HEAD")
    parser.add_argument("--reset-base", action="store_true",
                        help="Apaga dados da aba 'base' antes de rodar (recomeça do zero)")
    parser.add_argument("-v", "--verbose", action="store_true")
    args = parser.parse_args()
    run_pipeline(args)


if __name__ == "__main__":
    main()