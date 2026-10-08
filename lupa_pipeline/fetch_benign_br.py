"""
fetch_benign_br.py — Coleta benignas BR adicionais, em dois estratos, para o experimento A/B.

Problema: as 150 benignas BR iniciais eram páginas iniciais de sites populares (Tranco) e curados. Esse
conjunto é fácil: quase não contém marcas, Pix, boleto ou CPF no caminho da URL, então um falso positivo do
léxico BR seria improvável de aparecer. Para medir falsos positivos de verdade é preciso incluir páginas
LEGÍTIMAS que se parecem com golpes.

Estratos (coluna `benign_stratum`):
  institucional_dificil — páginas reais de bancos, governo, e-commerce, telecom e seguros do Brasil cujo caminho
                          traz palavras de golpe (/pix, /boleto, /seguranca, /fgts...). Verificadas ao vivo.
  popular               — próximos domínios `.br` do ranking Tranco, ainda não usados (ordem de ranking, sem sorteio).

ATENÇÃO ao interpretar: o estrato "institucional_dificil" é escolhido de propósito para ser adversarial.
Reporte os falsos positivos POR ESTRATO; misturar os dois esconderia o resultado.

Segurança: só lê páginas legítimas como texto (sem JavaScript). Não altera a mestra.

Uso (da raiz do projeto):
  python -m lupa_pipeline.fetch_benign_br
  python -m lupa_pipeline.fetch_benign_br --hard 75 --popular 75
  python -m lupa_pipeline.fetch_benign_br --output lupa_pipeline/benign_br_extra_export.csv
"""

import argparse
import csv
import gzip
import logging
import os
import re
import sys
import unicodedata
from collections import Counter
from datetime import date
from urllib.parse import urlsplit

from . import capture, config, content, features, sources, writer

log = logging.getLogger(__name__)

BASE_DIR = os.path.dirname(__file__)
EXISTING_CSV = os.path.join(BASE_DIR, "base_export_consolidado.csv")
DEFAULT_OUTPUT = os.path.join(BASE_DIR, "benign_br_extra_export.csv")

# Domínios oficiais (instituições reais). Cada um é testado com caminhos que um golpe imitaria.
HARD_DOMAINS = [
    # bancos e fintechs
    "www.itau.com.br", "banco.bradesco", "www.bradesco.com.br", "www.santander.com.br", "www.bb.com.br",
    "www.caixa.gov.br", "nubank.com.br", "www.bancointer.com.br", "www.c6bank.com.br", "www.mercadopago.com.br",
    "pagbank.com.br", "www.cielo.com.br", "www.sicoob.com.br", "www.sicredi.com.br", "www.safra.com.br",
    "www.banrisul.com.br", "www.brb.com.br", "www.original.com.br", "www.neon.com.br", "www.xpi.com.br",
    "www.bcb.gov.br", "www.picpay.com",
    # governo
    "www.gov.br", "www.correios.com.br", "www.serpro.gov.br", "www.detran.sp.gov.br", "www.detran.rj.gov.br",
    "www.detran.mg.gov.br", "www.tse.jus.br", "www.cnj.jus.br", "www.anatel.gov.br", "www.ibge.gov.br",
    "www.bndes.gov.br", "www.procon.sp.gov.br", "www.cgu.gov.br",
    # e-commerce
    "www.magazineluiza.com.br", "www.mercadolivre.com.br", "www.americanas.com.br", "www.casasbahia.com.br",
    "www.amazon.com.br", "www.shopee.com.br", "www.kabum.com.br", "www.netshoes.com.br", "www.submarino.com.br",
    "www.carrefour.com.br", "www.leroymerlin.com.br", "www.ifood.com.br",
    # telecom e seguros
    "www.vivo.com.br", "www.claro.com.br", "www.tim.com.br", "www.oi.com.br", "www.portoseguro.com.br",
    "www.sulamerica.com.br", "www.hapvida.com.br",
    # mais bancos, seguros, varejo e serviços (ampliam o conjunto sem repetir os mesmos 27 domínios)
    "www.bancopan.com.br", "www.bancobmg.com.br", "www.agibank.com.br", "www.inter.co", "www.btgpactual.com",
    "www.banese.com.br", "www.bancodaamazonia.com.br", "www.bnb.gov.br", "www.sabesp.com.br", "www.cpfl.com.br",
    "www.extra.com.br", "www.pontofrio.com.br", "www.fastshop.com.br", "www.shoptime.com.br", "www.lojasrenner.com.br",
    "www.riachuelo.com.br", "www.drogasil.com.br", "www.raiadrogasil.com.br", "www.azul.com.br", "www.latam.com",
    "www.unimed.coop.br", "www.bradescoseguros.com.br", "www.tjsp.jus.br", "www.trf1.jus.br", "www.mpf.mp.br",
]
# Caminhos típicos de golpe, em ordem de preferência
HARD_PATHS = [
    "/pix", "/boleto", "/seguranca", "/central-de-seguranca", "/golpes", "/fgts", "/cpf", "/emprestimo",
    "/cartoes", "/atendimento", "/login", "/cadastro", "/consulta", "/ajuda",
    "/segunda-via", "/negociacao", "/fale-conosco", "/canais-de-atendimento", "/dicas-de-seguranca", "/pagamentos",
]
# Palavras que a página deve realmente conter (sem acento), por caminho. Evita aceitar páginas que só
# "respondem 200" porque o servidor devolve a home ou uma busca para qualquer caminho.
RELEVANCE = {
    "/pix": ["pix"], "/boleto": ["boleto"], "/seguranca": ["seguranca"], "/central-de-seguranca": ["seguranca"],
    "/golpes": ["golpe"], "/fgts": ["fgts"], "/cpf": ["cpf"], "/emprestimo": ["emprestimo"],
    "/cartoes": ["cartao", "cartoes"], "/atendimento": ["atendimento"], "/login": ["login", "senha", "entrar"],
    "/cadastro": ["cadastro", "cadastr"], "/consulta": ["consult"], "/ajuda": ["ajuda"],
    "/segunda-via": ["segunda via", "2a via", "2 via"], "/negociacao": ["negoci"], "/fale-conosco": ["fale conosco", "contato"],
    "/canais-de-atendimento": ["atendimento", "canais"], "/dicas-de-seguranca": ["seguranca"], "/pagamentos": ["pagamento"],
}
MIN_HITS = 3  # ocorrências mínimas da palavra no texto visível
# Páginas conhecidas do governo (caminhos longos reais; entram só se responderem)
HARD_EXPLICIT = [
    "https://www.gov.br/pt-br/servicos",
    "https://www.gov.br/receitafederal/pt-br",
    "https://www.gov.br/receitafederal/pt-br/assuntos/meu-imposto-de-renda",
    "https://www.gov.br/inss/pt-br",
    "https://www.gov.br/inss/pt-br/assuntos/meu-inss",
    "https://www.gov.br/saude/pt-br",
    "https://www.gov.br/pt-br/servicos/consultar-cpf",
    "https://www.bcb.gov.br/estabilidadefinanceira/pix",
    "https://www.bcb.gov.br/meubc/faqs/p/o-que-e-o-pix",
    "https://www.caixa.gov.br/beneficios-trabalhador/fgts/Paginas/default.aspx",
    "https://www.caixa.gov.br/voce/poupanca-e-investimentos/Paginas/default.aspx",
]
CANARY = "/lupa-teste-pagina-inexistente-8f3a2c"  # se responder 200, o site devolve 200 para qualquer caminho

# Evita estrato "popular" com apostas, adulto e pirataria
# Filtro do estrato "popular": exclui SÓ conteúdo adulto explícito e pirataria. Apostas reguladas NÃO são excluídas:
# são legais no Brasil e usam o vocabulário que o léxico BR penaliza ("ganhe", "prêmio", "bônus", "resgate"); removê-las
# esconderia falsos positivos reais e baixaria artificialmente a taxa de FP. Cuidado com falsos bloqueios por nome: um filtro
# por trecho já excluiu por engano um site de empregos (riovagas.com.br) e bloquearia transparencia.gov.br ("trans").
# Por isso: trechos longos e inequívocos, palavras curtas só como palavra inteira do host, e o resto pelo CONTEÚDO da página.
_BLOCK_SUBSTRINGS = ("porn", "xvideo", "xnxx", "redtube", "putaria", "hentai", "onlyfans", "escort", "acompanhante",
                     "travesti", "torrent", "nudes")
_BLOCK_TOKENS = {"sex", "xxx", "erotico", "erotica", "fetiche"}


def _blocked_domain(host: str) -> bool:
    host = host.lower()
    if any(w in host for w in _BLOCK_SUBSTRINGS):
        return True
    return any(t in _BLOCK_TOKENS for t in re.split(r"[^a-z0-9]+", host) if t)


# Conteúdo adulto/pirataria: o domínio pode ser inocente e a página não ser.
_BLOCK_CONTENT = ("acompanhante", "garota de programa", "pornografia", "porn", "xvideos", "putaria", "conteudo adulto",
                  "maiores de 18", "baixar filmes", "torrent")
BLOCK_CONTENT_HITS = 3

OUT_COLUMNS = [
    "id", "url", "domain", "tld", "url_length", "subdomain_count", "has_ip_in_url", "encoding_obfuscation",
    "ssl_valid", "redirect_chain_length", "url_alive_at_capture", "source", "source_id", "discovery_date",
    "capture_date", "benign_stratum", "selection_basis", "idioma_conteudo", "snapshot_sha256",
]


def _setup_logging():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s", datefmt="%H:%M:%S")
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except Exception:
            pass


def _reg_domain(url: str) -> str:
    return features.extract_domain_tld(url)[0] or ""


def _progress(done: int, total: int):
    sys.stdout.write(f"\r  {done}/{total}")
    sys.stdout.flush()
    if done == total:
        print()


def _load_existing() -> tuple[set[str], set[str]]:
    urls, domains = set(), set()
    if os.path.exists(EXISTING_CSV):
        with open(EXISTING_CSV, newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                if r.get("source") in ("tranco", "manual"):
                    urls.add(writer.normalize_url(r["url"]))
                    domains.add(_reg_domain(r["url"]))
    return urls, domains


def _norm(text: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", text.lower()) if unicodedata.category(c) != "Mn")


def _page_text(res: content.ContentResult) -> str:
    """Texto visível (sem acento, minúsculo) lido do snapshot que o content.py acabou de gravar."""
    if not res.snapshot_sha256:
        return ""
    path = os.path.join(content.SNAPSHOT_DIR, res.snapshot_sha256[:16] + ".html.gz")
    try:
        with gzip.open(path, "rb") as fh:
            html = fh.read().decode("utf-8", errors="replace")
        return _norm(content._visible_text(html)[0])
    except Exception:
        return ""


def _relevant(res: content.ContentResult, suf: str) -> bool:
    words = RELEVANCE.get(suf)
    if suf == "explicit" or not words:
        return True
    text = _page_text(res)
    return sum(text.count(w) for w in words) >= MIN_HITS


def _blocked_content(res: content.ContentResult) -> bool:
    text = _page_text(res)
    return sum(text.count(w) for w in _BLOCK_CONTENT) >= BLOCK_CONTENT_HITS


def _check(urls: list[str]) -> list[content.ContentResult]:
    return content.fetch_content_batch(urls, progress_callback=_progress)


def _ok(res: content.ContentResult, cand_url: str) -> bool:
    """HTTP < 400, HTML lido e o domínio registrável NÃO mudou após os redirecionamentos."""
    if res.idioma_conteudo == "indisponivel" or not res.final_url:
        return False
    return _reg_domain(res.final_url) == _reg_domain(cand_url)


def select_hard(target: int, existing_urls: set[str]) -> list[dict]:
    # 1) caminhos candidatos, ordenados por sufixo (intercala domínios para não martelar o mesmo servidor)
    cands: list[tuple[str, str, str]] = []  # (url, dominio_base, sufixo)
    for suf in HARD_PATHS:
        for d in HARD_DOMAINS:
            cands.append((f"https://{d}{suf}", d, suf))
    for u in HARD_EXPLICIT:
        cands.append((u, urlsplit(u).hostname or "", "explicit"))

    print(f"[hard 1/3] Teste anti soft-404 em {len(HARD_DOMAINS)} domínios...")
    canary_urls = [f"https://{d}{CANARY}" for d in HARD_DOMAINS]
    canary = _check(canary_urls)
    soft404 = {d for d, r in zip(HARD_DOMAINS, canary) if r.http_status and r.http_status < 400 and r.idioma_conteudo != "indisponivel"}
    print(f"  domínios que respondem 200 a qualquer caminho (descartados para caminhos): {len(soft404)}")

    cands = [c for c in cands if c[1] not in soft404 or c[2] == "explicit"]
    cands = [c for c in cands if writer.normalize_url(c[0]) not in existing_urls]
    print(f"[hard 2/3] Verificando {len(cands)} URLs candidatas ao vivo...")
    results = _check([c[0] for c in cands])

    verified = [(c, r) for c, r in zip(cands, results) if _ok(r, c[0])]
    print(f"  verificadas (HTTP < 400, HTML, mesmo domínio): {len(verified)}")
    verified = [(c, r) for c, r in verified if _relevant(r, c[2])]
    print(f"  e com texto realmente sobre o assunto do caminho: {len(verified)}")

    # 2) no máximo `cap` URLs por domínio, na ordem de preferência dos sufixos; amplia o limite se faltar
    chosen: list[dict] = []
    for cap in (2, 3, 4):
        chosen, per = [], Counter()
        for (url, base, suf), r in verified:
            if per[base] < cap and len(chosen) < target:
                per[base] += 1
                chosen.append({"url": url, "res": r, "suf": suf})
        if len(chosen) >= target:
            break
    print(f"[hard 3/3] Selecionadas: {len(chosen)} (alvo {target}) em {len({_reg_domain(c['url']) for c in chosen})} domínios")
    for i, c in enumerate(chosen):
        c.update(source="manual", source_id=f"BH_{i:04d}", stratum="institucional_dificil",
                 basis="dominio_oficial_com_caminho_de_golpe")
    return chosen


def select_popular(target: int, used_domains: set[str]) -> list[dict]:
    print("[popular 1/2] Baixando o ranking Tranco (.br)...")
    ranked = sources.fetch_tranco_br()
    cands, seen = [], set(used_domains)
    excluidos = Counter()
    for row in ranked:
        d = _reg_domain(row["url"])
        host = (urlsplit(row["url"]).hostname or "").lower()
        if not d or d in seen:
            continue
        if _blocked_domain(host):
            excluidos['dominio_adulto_ou_pirataria'] += 1
            seen.add(d)
            continue
        seen.add(d)
        cands.append(row)
        if len(cands) >= target * 4:  # folga: parte estará fora do ar ou fora do filtro
            break
    print(f"[popular 2/2] Verificando {len(cands)} domínios candidatos...")
    results = _check([c["url"] for c in cands])
    chosen = []
    for c, r in zip(cands, results):
        if not _ok(r, c["url"]):
            excluidos['fora_do_ar_ou_redirecionou'] += 1
        elif _blocked_content(r):
            excluidos['conteudo_adulto_ou_pirataria'] += 1
        elif len(chosen) < target:
            chosen.append({"url": c["url"], "res": r, "source": "tranco", "source_id": c["source_id"],
                           "stratum": "popular", "basis": "tranco_br_proximos_no_ranking"})
    print(f"  selecionadas: {len(chosen)} (alvo {target})")
    print('  excluídos do estrato popular:', dict(excluidos))
    return chosen


def main():
    _setup_logging()
    ap = argparse.ArgumentParser(description="Coleta benignas BR adicionais em dois estratos")
    ap.add_argument("--hard", type=int, default=75, help="Alvo do estrato institucional_dificil")
    ap.add_argument("--popular", type=int, default=75, help="Alvo do estrato popular")
    ap.add_argument("--output", default=DEFAULT_OUTPUT)
    args = ap.parse_args()

    existing_urls, existing_domains = _load_existing()
    print(f"Benignas já existentes: {len(existing_urls)} URLs em {len(existing_domains)} domínios")

    hard = select_hard(args.hard, existing_urls)
    used = set(existing_domains) | {_reg_domain(h["url"]) for h in hard}
    popular = select_popular(args.popular, used)
    rows = hard + popular

    # Captura HTTP complementar (ssl, cadeia, vivo) e features
    print(f"\nCaptura HEAD de {len(rows)} URLs...")
    caps = capture.capture_batch([r["url"] for r in rows], progress_callback=_progress)
    today = date.today().isoformat()
    out = []
    for i, (r, cp) in enumerate(zip(rows, caps), 1):
        f = features.compute_features(r["url"])
        res = r["res"]
        out.append({
            "id": f"benbr-{i:04d}", "url": r["url"], "domain": f.get("domain", ""), "tld": f.get("tld", ""),
            "url_length": f.get("url_length"), "subdomain_count": f.get("subdomain_count"),
            "has_ip_in_url": f.get("has_ip_in_url"), "encoding_obfuscation": f.get("encoding_obfuscation"),
            "ssl_valid": cp.ssl_valid, "redirect_chain_length": cp.redirect_chain_length,
            "url_alive_at_capture": True,  # verificada ao vivo na leitura do conteúdo
            "source": r["source"], "source_id": r["source_id"], "discovery_date": today, "capture_date": today,
            "benign_stratum": r["stratum"], "selection_basis": r["basis"],
            "idioma_conteudo": res.idioma_conteudo, "snapshot_sha256": res.snapshot_sha256,
        })

    with open(args.output, "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=OUT_COLUMNS)
        w.writeheader()
        w.writerows(out)

    print(f"\nGravadas {len(out)} benignas → {args.output}")
    print("  Por estrato:", dict(Counter(o["benign_stratum"] for o in out)))
    print("  idioma_conteudo:", dict(Counter(o["idioma_conteudo"] for o in out)))
    print("  Top TLDs:", Counter(o["tld"] for o in out).most_common(6))
    hard_rows = [o for o in out if o["benign_stratum"] == "institucional_dificil"]
    kw = sum(1 for o in hard_rows if any(k in o["url"].lower() for k in ("pix", "boleto", "cpf", "fgts", "golpe", "seguranca")))
    print(f"  Estrato difícil: {len(hard_rows)} URLs, {kw} com palavra de golpe no caminho")
    os._exit(0)  # threads presas em servidores lentos não devem segurar o encerramento


if __name__ == "__main__":
    main()
