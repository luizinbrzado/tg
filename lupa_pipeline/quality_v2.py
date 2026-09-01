"""
quality_v2.py — Versão experimental do filtro de qualidade para TESTE.

Diferenças em relação a quality.py:

  1. CDN + URLScan bypass:
     URLs hospedadas em CDN/PaaS genérico (EdgeOne, Vercel, etc.) que vieram
     do URLScan são ACEITAS mesmo sem marca BR no subdomínio. O URLScan já
     verificou que são phishing com contexto BR (via country=BR ou domain=*.br
     nas queries). Em quality.py essas são rejeitadas como generic_hosting:*.

  2. Content check (opcional):
     Para CDN URLs de outras fontes (OpenPhish, PhishDB) sem marca no
     subdomínio, faz GET e conta sinais BR no HTML (PIX, CPF, R$, marcas,
     +55, gov.br). Se score >= threshold → aceita com "content_br" reason.

  3. Tudo mais idêntico a quality.py.

Uso:
  from lupa_pipeline.quality_v2 import quality_filter_v2, content_check_br
"""

import re
from urllib.parse import urlsplit

# Importa tudo de quality.py para não duplicar constantes
from .quality import (
    _FILE_EXTS, _IP_RE, _GAMBLING_TLDS, _GENERIC_HOSTING, _OBJECT_STORAGE,
    _SA_EAST, _BR_EXCLUSIVE_BRANDS, _ES_PATTERNS, _BR_DOMAIN_KW,
    _host, _path, _brand_in, _kw_in_domain, _kw_in_prefix, _platform_prefix,
)

# ── Sinais de conteúdo BR para o content check ───────────────────────────────

_CONTENT_KEYWORDS_STRONG = [
    "pix", "cpf", "cnpj", "boleto", "fgts", "auxílio", "auxilio",
    "habilitação", "habilitacao", "pedagio", "pedágio",
]

_CONTENT_BRANDS = [
    "itaú", "itau", "bradesco", "nubank", "caixa econômica", "caixaeconomica",
    "banco do brasil", "bancodobrasil", "magazine luiza", "magalu",
    "americanas", "casas bahia", "picpay", "serasa", "inss", "receita federal",
    "detran", "correios", "sicoob", "sicredi", "c6bank", "banco inter",
]

_CONTENT_MEDIUM = ["r$", "gov.br", "+55", "(55)", "cep ", " cpf ", " cnpj "]


def content_check_br(url: str, timeout: int = 8) -> tuple[int, list[str]]:
    """
    Faz GET na URL e conta sinais BR no HTML.
    Retorna (score, sinais_encontrados).

    Scoring:
      +3 por keyword financeira forte (pix, cpf, boleto…)
      +3 por marca BR no conteúdo
      +1 por sinal médio (R$, gov.br, +55…)

    Score >= 3 sugere phishing BR com alta probabilidade.
    """
    try:
        import requests
        resp = requests.get(
            url, timeout=timeout, allow_redirects=True,
            headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"},
        )
        text = resp.text.lower()
    except Exception:
        return 0, []

    signals = []
    score = 0

    for kw in _CONTENT_KEYWORDS_STRONG:
        if kw in text and kw not in signals:
            signals.append(kw)
            score += 3

    for brand in _CONTENT_BRANDS:
        if brand in text and brand not in signals:
            signals.append(brand)
            score += 3

    for sig in _CONTENT_MEDIUM:
        if sig in text and sig.strip() not in signals:
            signals.append(sig.strip())
            score += 1

    return score, signals


# ── Filtro principal v2 ───────────────────────────────────────────────────────

def quality_filter_v2(
    row: dict,
    content_check: bool = False,
    content_threshold: int = 3,
) -> tuple[bool, str]:
    """
    Versão experimental de quality_filter com:
      - URLScan bypass para CDN (nova regra)
      - Content check opcional para CDN sem marca

    Retorna (aceito, motivo).
    content_check=True faz GET nas CDN sem marca (mais lento).
    """
    url = row.get("url", "")
    source = (row.get("source") or "").lower()
    domain = (row.get("domain") or "").lower()
    tld = (row.get("tld") or "").lower()
    host = _host(url)
    path = _path(url)
    urlscan_verified = (source == "urlscan")

    # ── R1: IP puro ──────────────────────────────────────────────────────────
    if _IP_RE.match(host):
        return False, "ip_host"

    # ── R1b: TLD de cassino/apostas ───────────────────────────────────────────
    if tld in _GAMBLING_TLDS:
        return False, "gambling_tld"

    # ── R2: arquivo executável ────────────────────────────────────────────────
    if any(path.endswith(ext) or f"{ext}?" in path for ext in _FILE_EXTS):
        return False, "file_download"

    # ── R3: raw.githubusercontent.com ────────────────────────────────────────
    if host == "raw.githubusercontent.com":
        return False, "github_raw"

    # ── R4/A4: *.github.io ───────────────────────────────────────────────────
    if host.endswith(".github.io"):
        prefix = host[: -len(".github.io")]
        if _brand_in(prefix):
            return True, f"github_io_brand:{prefix}"
        return False, "github_io_no_brand"

    # ── R5/A5: plataformas genéricas ─────────────────────────────────────────
    for platform in _GENERIC_HOSTING:
        if host.endswith("." + platform) or host == platform:
            prefix = _platform_prefix(host, platform)

            # Marca/keyword no subdomínio → aceita (igual quality.py)
            if _brand_in(prefix) or _kw_in_prefix(prefix):
                return True, f"hosting_br_subdomain:{host}"

            # NOVO: URLScan verificou como phishing BR → bypass do CDN filter
            if urlscan_verified:
                return True, f"cdn_urlscan_bypass:{platform}"

            # NOVO: content check para outras fontes (opcional, mais lento)
            if content_check:
                score, signals = content_check_br(url)
                if score >= content_threshold:
                    return True, f"cdn_content_br:{','.join(signals[:3])}"

            return False, f"generic_hosting:{platform}"

    # ── R6/A6: object storage ─────────────────────────────────────────────────
    for storage in _OBJECT_STORAGE:
        if host.endswith("." + storage) or host == storage:
            if _SA_EAST in host:
                return True, "s3_sa_east_1"
            bucket = host.split(".")[0]
            if _brand_in(bucket) or any(kw in bucket for kw in _BR_DOMAIN_KW):
                return True, f"storage_br_bucket:{bucket}"
            return False, f"storage_no_br:{storage}"

    # ── Rejeição preemptiva: padrões de banco espanhol ────────────────────────
    if bool(_ES_PATTERNS.search(host)):
        return False, "spanish_bank_pattern"

    # ── A1: TLD .br ───────────────────────────────────────────────────────────
    if ".br" in tld:
        return True, "tld_br"

    # ── A2: marca BR exclusiva no hostname ───────────────────────────────────
    if _brand_in(host):
        return True, f"brand_in_host:{host}"

    # ── A3: keyword financeira/gov no domínio registrado ─────────────────────
    if _kw_in_domain(domain):
        return True, f"domain_kw:{domain}"

    # ── A4: URLScan confirmou phishing BR ────────────────────────────────────
    if urlscan_verified:
        return True, "urlscan_verified_br"

    return False, "no_br_domain_signal"
