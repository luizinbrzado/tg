"""
quality.py — Filtro de qualidade para URLs maliciosas do dataset Lupa-BR.

O TG foca em phishing direcionado ao USUÁRIO BRASILEIRO: URLs que se passam por
bancos nacionais, governo federal e e-commerce brasileiro. URLs de distribuição
de malware, projetos estudantis e phishing genérico sem sinal brasileiro no
DOMÍNIO são ruído e devem ser descartadas.

Regras aplicadas (em ordem):

  REJEITAR sempre:
    R1. Host é IPv4 puro             → infraestrutura C2/botnet
    R2. Path termina em executável   → distribuição de malware (URLhaus inteiro)
    R3. raw.githubusercontent.com    → scripts/binários em repositórios

  ACEITAR com condição (plataformas genéricas):
    R4/A4. *.github.io              → só aceitar se subdomínio tem marca BR
    R5/A5. blogspot/netlify/wix/framer → só aceitar se subdomínio tem marca BR
    R6/A6. Object storage (S3 etc.) → só aceitar se bucket tem marca BR
                                       ou região sa-east-1 (São Paulo)

  ACEITAR positivamente:
    A1. TLD .br                      → hospedagem brasileira
    A2. Marca BR exclusiva no host   → impersonação clara (ex: itau-login.net)
    A3. Keyword financeira/gov no domínio registrado (ex: pix-bradesco.com)

  REJEITAR todo o resto (phishing americano/europeu sem vínculo com Brasil)
"""

import re
from urllib.parse import urlsplit

# ── Extensões de arquivo executável/compactado ────────────────────────────────
_FILE_EXTS = frozenset([
    ".exe", ".zip", ".dll", ".ps1", ".bat", ".msi", ".jar",
    ".vbs", ".scr", ".pif", ".cab", ".iso", ".img", ".dmg",
    ".rar", ".7z", ".tar", ".gz", ".lzh", ".ace",
])

# ── IPv4 como host ────────────────────────────────────────────────────────────
_IP_RE = re.compile(r"^\d{1,3}(?:\.\d{1,3}){3}$")

# ── TLDs de cassino/apostas (não são phishing de instituição financeira) ───────
_GAMBLING_TLDS = frozenset([".casino", ".bet", ".win", ".poker", ".bingo", ".slots"])

# ── Plataformas genéricas de hospedagem ───────────────────────────────────────
# Aceitar apenas se o subdomínio/bucket contiver marca ou keyword BR.
_GENERIC_HOSTING = (
    "github.io",
    "blogspot.com",
    "framer.app", "framer.website",
    "wixstudio.com", "wixsite.com", "wix.com",
    "netlify.app", "vercel.app",
    "glitch.me", "repl.co",
    "webflow.io",
    # Cloudflare
    "pages.dev", "workers.dev", "trycloudflare.com",
    # Tencent EdgeOne
    "edgeone.dev", "edgeone.app",
    # Outras CDNs/PaaS
    "render.com", "fly.dev", "railway.app",
    "surge.sh", "tiiny.site",
)

# ── Object storage ────────────────────────────────────────────────────────────
_OBJECT_STORAGE = (
    "s3.amazonaws.com",
    "s3.us-east-1.amazonaws.com", "s3.us-east-2.amazonaws.com",
    "s3.us-west-1.amazonaws.com", "s3.us-west-2.amazonaws.com",
    "s3.eu-north-1.amazonaws.com", "s3.eu-west-1.amazonaws.com",
    "s3.sa-east-1.amazonaws.com",   # São Paulo — contexto BR
    "linodeobjects.com", "digitaloceanspaces.com",
    "storage.googleapis.com",
)
# Região SA (São Paulo) → sempre contexto BR
_SA_EAST = "s3.sa-east-1.amazonaws.com"

# ── Marcas EXCLUSIVAMENTE brasileiras ─────────────────────────────────────────
# Não existem fora do Brasil; presença no hostname indica phishing BR.
# (Marcas globais como Amazon, Facebook, Netflix foram excluídas
#  intencionalmente — elas aparecem em phishing do mundo todo.)
_BR_EXCLUSIVE_BRANDS = frozenset([
    # Bancos tradicionais — NÃO inclui "caixa" isolado (CaixaBank é espanhol)
    "itau", "itauu", "bradesco", "bancodobrasil", "caixaeconomica",
    "caixa-economica", "caixafederal",
    # Fintechs
    "nubank", "bancointer", "c6bank", "neon", "banconeon", "picpay",
    "pagseguro", "cielo", "sicoob", "sicredi",
    # E-commerce nacional
    "magazineluiza", "magalu", "americanas", "casasbahia", "ifood",
    # Governo
    "receitafederal", "inss", "previdencia", "detran", "correios", "serasa",
    # Telecom BR
    "oibrasil", "timbrasil",
])

# ── Padrões de URLs espanholas (CaixaBank ES, BBVA, Santander ES) ─────────────
# "caixa" isolado no host pode ser CaixaBank espanhol — rejeitar nesses casos.
_ES_PATTERNS = re.compile(
    r"caixabank|movil-caixa|caixa-app.*-es|es-caixa|caixa.*-es\.|"
    r"caixa.*movil|caixa.*clientes?-es|aviso-caixa|caixa-login-es|"
    r"caixa.*inicio.*es|bbva|santander-es",
    re.IGNORECASE,
)

# ── Keywords financeiras/gov BR ───────────────────────────────────────────────
# Se presentes no domínio REGISTRADO (não só no path), indicam phishing BR.
_BR_DOMAIN_KW = frozenset([
    "pix", "boleto", "cpf", "cnpj", "fgts",
    "pedagio", "auxilio", "beneficio", "govbr",
    "recadastro", "habilitacao",
])


# ── Helpers ───────────────────────────────────────────────────────────────────

def _host(url: str) -> str:
    try:
        return (urlsplit(url).hostname or "").lower()
    except Exception:
        return ""


def _path(url: str) -> str:
    try:
        return (urlsplit(url).path or "").lower()
    except Exception:
        return ""


def _brand_in(text: str) -> bool:
    t = text.lower()
    return any(b in t for b in _BR_EXCLUSIVE_BRANDS)


def _kw_in_domain(domain: str) -> bool:
    # Exige fronteira de palavra no domínio (separadores: - . ou início/fim).
    # Evita falsos positivos: "pixel" contém "pix" mas não é o PIX brasileiro.
    d = (domain or "").lower()
    for kw in _BR_DOMAIN_KW:
        pattern = r'(?:^|[.\-])' + re.escape(kw) + r'(?:$|[.\-])'
        if re.search(pattern, d):
            return True
    return False


def _kw_in_prefix(prefix: str) -> bool:
    """Igual a _kw_in_domain mas para o subdomínio de plataformas genéricas."""
    p = (prefix or "").lower()
    for kw in _BR_DOMAIN_KW:
        pattern = r'(?:^|[.\-])' + re.escape(kw) + r'(?:$|[.\-])'
        if re.search(pattern, p):
            return True
    return False


def _platform_prefix(host: str, platform: str) -> str:
    """Extrai o subdomínio/bucket antes da plataforma genérica."""
    suffix = "." + platform
    if host.endswith(suffix):
        return host[: -len(suffix)]
    return ""


# ── Filtro principal ──────────────────────────────────────────────────────────

def quality_filter(row: dict) -> tuple[bool, str]:
    """
    Retorna (aceito, motivo).

    Chamar apenas para URLs maliciosas. Benignas (tranco/manual) já são
    curadas e não precisam deste filtro.

    O dict 'row' deve ter os campos populados por features.compute_features():
    url, domain, tld.

    URLs com source='urlscan' já foram verificadas pelo URLScan como phishing
    com contexto BR (page.country:BR ou page.domain:*.br), então R4-R6
    (hospedagens genéricas) não se aplicam — o sinal de qualidade vem do
    verdict externo, não do domínio.
    """
    url = row.get("url", "")
    source = (row.get("source") or "").lower()
    domain = (row.get("domain") or "").lower()
    tld = (row.get("tld") or "").lower()
    host = _host(url)
    path = _path(url)
    urlscan_verified = (source == "urlscan")
    is_spanish_pattern = bool(_ES_PATTERNS.search(host))

    # ── R1: IP puro ──────────────────────────────────────────────────────────
    if _IP_RE.match(host):
        return False, "ip_host"

    # ── R1b: TLD de cassino/apostas ───────────────────────────────────────────
    if tld in _GAMBLING_TLDS:
        return False, "gambling_tld"

    # ── R2: arquivo executável/compactado ─────────────────────────────────────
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
    # Sem bypass urlscan_verified: plataformas de CDN/PaaS exigem sinal BR
    # no subdomínio independente do verdict externo (muitos falsos positivos).
    for platform in _GENERIC_HOSTING:
        if host.endswith("." + platform) or host == platform:
            prefix = _platform_prefix(host, platform)
            if _brand_in(prefix) or _kw_in_prefix(prefix):
                return True, f"hosting_br_subdomain:{host}"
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

    # ── Rejeição preemptiva: padrões de banco espanhol (CaixaBank ES) ─────────
    if is_spanish_pattern:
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

    # ── A4: URLScan confirmou phishing BR (country=BR ou domínio .br) ────────
    # Sem sinal de BR no domínio, mas verdict externo é suficiente.
    if urlscan_verified:
        return True, "urlscan_verified_br"

    return False, "no_br_domain_signal"


def apply_quality_filter(rows: list[dict]) -> tuple[list[dict], list[dict]]:
    """
    Separa uma lista de linhas em (aceitas, rejeitadas).
    Adiciona o campo 'quality_reason' em cada linha.
    """
    accepted, rejected = [], []
    for r in rows:
        ok, reason = quality_filter(r)
        r = dict(r)
        r["quality_reason"] = reason
        (accepted if ok else rejected).append(r)
    return accepted, rejected
