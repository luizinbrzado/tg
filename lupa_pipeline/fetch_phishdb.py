"""
fetch_phishdb.py — Coleta phishing BR do Phishing.Database e salva em cópia da mestra.

Fontes:
  mitchellkrogza/Phishing.Database (GitHub) — phishing-links-ACTIVE.txt
  Feed atualizado diariamente, ~800K URLs, sem chave necessária.

Uso:
  python lupa_pipeline/fetch_phishdb.py
  python lupa_pipeline/fetch_phishdb.py --skip-capture
  python lupa_pipeline/fetch_phishdb.py --output lupa_pipeline/phishdb_mestra.xlsx
  python lupa_pipeline/fetch_phishdb.py --limit 3000
  python lupa_pipeline/fetch_phishdb.py --pool-size 300 --seed 42

Saída: cópia da mestra com aba 'base' preenchida pelas URLs BR de qualidade.
Não modifica a mestra original.

Saídas auxiliares (mitigação de circularidade no Marco 11):
  *_selection_signals.csv  — por URL aceita: quais sinais do filtro a selecionaram
                             (tld_br / brand / keyword / ...). Permite estratificar o
                             ganho do léxico BR por sinal de seleção.
  *_pool_anotacao.csv      — amostra ALEATÓRIA do pool bruto (sem filtro BR) para
                             anotação manual. Ground truth independente do léxico.
"""

import argparse
import csv
import logging
import os
import random
import shutil
import sys
import time
from collections import Counter
from datetime import date

import requests

from . import capture, config, content, features, quality, writer

log = logging.getLogger(__name__)

PHISHDB_URL = (
    "https://raw.githubusercontent.com/mitchellkrogza/Phishing.Database"
    "/master/phishing-links-ACTIVE.txt"
)
DEFAULT_OUTPUT = os.path.join(os.path.dirname(__file__), "phishdb_mestra.xlsx")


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


def _fetch_phishdb() -> list[str]:
    log.info("Phishing.Database: baixando %s", PHISHDB_URL)
    resp = requests.get(
        PHISHDB_URL,
        headers={"User-Agent": config.HTTP_USER_AGENT},
        timeout=120,
    )
    resp.raise_for_status()
    urls = []
    for line in resp.text.splitlines():
        line = line.strip()
        if not line or line.startswith("#"):
            continue
        if not line.startswith(("http://", "https://")):
            line = "https://" + line
        urls.append(line)
    log.info("Phishing.Database: %d URLs brutas", len(urls))
    return urls


def _dedupe(urls: list[str]) -> list[str]:
    seen = set()
    out = []
    for u in urls:
        key = writer.normalize_url(u)
        if key not in seen:
            seen.add(key)
            out.append(u)
    return out


def _filter_br_quality(urls: list[str]) -> tuple[list[dict], Counter]:
    """Aplica filtro BR + qualidade. Retorna (aceitas, motivos_rejeicao)."""
    accepted = []
    rejections = Counter()
    total = len(urls)

    for i, url in enumerate(urls):
        if i % 10000 == 0 and i > 0:
            log.info("  Filtro: %d/%d processadas, %d aceitas até agora", i, total, len(accepted))
        try:
            feats = features.compute_features(url)
            row = {
                "url": url,
                "domain": feats.get("domain", ""),
                "tld": feats.get("tld", ""),
                "source": "phishing_database",
                "source_id": f"PDB_{i:07d}",
                "discovery_date": date.today().isoformat(),
            }
            row.update(feats)

            if not feats.get("is_br", False):
                rejections["not_br"] += 1
                continue

            ok, reason = quality.quality_filter(row)
            if ok:
                row["quality_reason"] = reason
                accepted.append(row)
            else:
                rejections[reason] += 1
        except Exception as e:
            rejections["error"] += 1

    return accepted, rejections


def _selection_signals(row: dict) -> str:
    """Sinais BR presentes na URL aceita (pode haver mais de um) — base da estratificação."""
    signals = []
    if ".br" in (row.get("tld") or ""):
        signals.append("tld_br")
    if row.get("impersonated_brand"):
        signals.append("brand")
    if (row.get("br_reason") or "").startswith("keyword:"):
        signals.append("keyword")
    reason = row.get("quality_reason", "")
    if reason.startswith(("domain_kw", "hosting_br_subdomain", "storage_br_bucket", "github_io_brand")):
        signals.append(reason.split(":")[0])
    return "|".join(signals) or "other"


def _write_signals(rows: list[dict], path: str):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["url", "quality_reason", "br_reason", "selection_signals", "n_signals"])
        for r in rows:
            sig = _selection_signals(r)
            w.writerow([r["url"], r.get("quality_reason", ""), r.get("br_reason", ""),
                        sig, 0 if sig == "other" else len(sig.split("|"))])


def _write_annotation_pool(urls: list[str], size: int, seed: int, path: str) -> int:
    """Amostra aleatória do pool BRUTO (antes de qualquer filtro BR) para anotação manual."""
    sample = random.Random(seed).sample(urls, min(size, len(urls)))
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["url", "heuristic_is_br", "annotator_is_br", "annotator_notes"])
        for u in sample:
            try:
                h = features.compute_features(u).get("is_br", False)
            except Exception:
                h = False
            w.writerow([u, h, "", ""])
    return len(sample)


def _progress(done: int, total: int):
    pct = 100 * done / total if total else 0
    sys.stdout.write(f"\r  Captura: {done}/{total} ({pct:.1f}%)")
    sys.stdout.flush()
    if done == total:
        print()


def _prepare_output(output_path: str):
    """Copia a mestra original e limpa a aba 'base'."""
    master = config.MASTER_XLSX
    if not os.path.exists(master):
        raise FileNotFoundError(f"Mestra original não encontrada: {master}")
    shutil.copy2(master, output_path)
    log.info("Cópia criada: %s", output_path)

    from openpyxl import load_workbook
    wb = load_workbook(output_path)
    if "base" in wb.sheetnames:
        ws = wb["base"]
        ws.delete_rows(2, ws.max_row)
        wb.save(output_path)
    log.info("Aba 'base' da cópia limpa.")


def main():
    _setup_logging()
    parser = argparse.ArgumentParser(description="Coleta phishing BR do Phishing.Database")
    parser.add_argument("--output", default=DEFAULT_OUTPUT,
                        help=f"Caminho do Excel de saída (default: {DEFAULT_OUTPUT})")
    parser.add_argument("--skip-capture", action="store_true",
                        help="Pula captura HEAD (ssl_valid, url_alive, redirect_chain)")
    parser.add_argument("--pool-size", type=int, default=300,
                        help="Tamanho da amostra aleatória do pool bruto para anotação manual (0 = não gerar)")
    parser.add_argument("--seed", type=int, default=42,
                        help="Seed da amostragem aleatória (reprodutibilidade)")
    parser.add_argument("--skip-content", action="store_true",
                        help="Pula leitura do conteúdo (idioma_conteudo e snapshot do HTML)")
    parser.add_argument("--limit", type=int, default=0,
                        help="Limite máximo de URLs a gravar (0 = sem limite)")
    args = parser.parse_args()

    print("=" * 70)
    print("  Phishing.Database → Mestra Lupa-BR")
    print("=" * 70)

    # 1. Fetch
    t0 = time.time()
    raw_urls = _fetch_phishdb()
    print(f"\n[1/5] Fetch: {len(raw_urls)} URLs brutas em {time.time()-t0:.1f}s")

    # 2. Dedup
    deduped = _dedupe(raw_urls)
    print(f"[2/5] Dedup: {len(raw_urls)} → {len(deduped)} únicas")

    # 3. Filtro BR + qualidade
    print(f"[3/5] Filtro BR + qualidade ({len(deduped)} URLs)...")
    t0 = time.time()
    accepted, rejections = _filter_br_quality(deduped)
    elapsed = time.time() - t0
    print(f"  Aceitas: {len(accepted)} | Rejeitadas: {len(deduped)-len(accepted)} | {elapsed:.1f}s")
    print("  Top motivos de rejeição:")
    for reason, n in rejections.most_common(8):
        print(f"    {reason}: {n}")

    # Pool bruto para anotação manual (seleção independente do léxico)
    out_base = os.path.splitext(args.output)[0]
    if args.pool_size:
        n = _write_annotation_pool(deduped, args.pool_size, args.seed, out_base + "_pool_anotacao.csv")
        print(f"  Pool de anotação: {n} URLs aleatórias → {out_base}_pool_anotacao.csv")

    if not accepted:
        print("\nNenhuma URL BR de qualidade encontrada. Encerrando.")
        return

    # Aplica limite se solicitado
    if args.limit and len(accepted) > args.limit:
        print(f"\n  Limitando a {args.limit} URLs (de {len(accepted)} aceitas)")
        accepted = accepted[: args.limit]

    _write_signals(accepted, out_base + "_selection_signals.csv")
    print("  Sinais de seleção (estratos):")
    for k, n in Counter(_selection_signals(r) for r in accepted).most_common(10):
        print(f"    {k}: {n}")

    # 4. Captura HEAD
    if not args.skip_capture:
        print(f"\n[4/5] Captura HEAD ({len(accepted)} URLs)...")
        t0 = time.time()
        results = capture.capture_batch(
            [r["url"] for r in accepted],
            progress_callback=_progress,
        )
        elapsed = time.time() - t0
        for row, res in zip(accepted, results):
            row["ssl_valid"] = res.ssl_valid
            row["url_alive_at_capture"] = res.url_alive_at_capture
            row["redirect_chain_length"] = res.redirect_chain_length
        alive = sum(1 for r in accepted if r.get("url_alive_at_capture"))
        ssl_ok = sum(1 for r in accepted if r.get("ssl_valid"))
        print(f"  Captura em {elapsed:.1f}s | Vivas: {alive}/{len(accepted)} | SSL: {ssl_ok}/{len(accepted)}")
    else:
        print(f"\n[4/5] Captura SKIPADA")
        for row in accepted:
            row["ssl_valid"] = None
            row["url_alive_at_capture"] = None
            row["redirect_chain_length"] = None

    # 4b. Idioma do conteúdo (Quadro 5) + snapshot do HTML, só nas URLs vivas
    for row in accepted:
        row["idioma_conteudo"], row["snapshot_sha256"] = "indisponivel", ""
    if not args.skip_content:
        alvo = [r for r in accepted if args.skip_capture or r.get("url_alive_at_capture")]
        print(f"\n[4b/5] Conteúdo e idioma ({len(alvo)} URLs vivas de {len(accepted)})...")
        for row, c in zip(alvo, content.fetch_content_batch([r["url"] for r in alvo])):
            row["idioma_conteudo"], row["snapshot_sha256"] = c.idioma_conteudo, c.snapshot_sha256
        print("  idioma_conteudo:", dict(Counter(r["idioma_conteudo"] for r in accepted)))

    # 5. Salvar na cópia da mestra
    print(f"\n[5/5] Preparando cópia da mestra → {args.output}")
    _prepare_output(args.output)

    # Temporariamente ajusta MAX_MASTER_ROWS para comportar o volume
    original_max = config.MAX_MASTER_ROWS
    config.MAX_MASTER_ROWS = max(original_max, len(accepted) + 10)

    result = writer.write_to_master(accepted, master_path=args.output)
    config.MAX_MASTER_ROWS = original_max

    print(f"  {result['written']} URLs gravadas ({result['skipped_duplicates']} duplicatas ignoradas)")

    print("\n" + "=" * 70)
    print("  RESUMO")
    print("=" * 70)
    print(f"  Fonte:           Phishing.Database (GitHub)")
    print(f"  URLs brutas:     {len(raw_urls)}")
    print(f"  Após dedup:      {len(deduped)}")
    print(f"  Qualidade BR:    {len(accepted)}")
    print(f"  Gravadas:        {result['written']}")
    print(f"  Arquivo:         {args.output}")
    if not args.skip_capture:
        alive = sum(1 for r in accepted if r.get("url_alive_at_capture"))
        print(f"  URLs vivas:      {alive}/{len(accepted)}")

    # Distribuição por motivo de aceite
    brand_counter = Counter()
    tld_counter = Counter()
    for r in accepted:
        brand = r.get("impersonated_brand", "")
        tld = r.get("tld", "")
        if brand:
            brand_counter[brand] += 1
        if tld:
            tld_counter[tld] += 1
    print("\n  Top marcas impersonadas:")
    for b, n in brand_counter.most_common(10):
        print(f"    {b}: {n}")
    print("\n  Top TLDs:")
    for t, n in tld_counter.most_common(10):
        print(f"    {t}: {n}")


if __name__ == "__main__":
    main()
