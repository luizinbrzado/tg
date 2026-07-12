"""
config.py — Constantes e configuração do pipeline Lupa-BR.

Edite este arquivo para ajustar:
- Caminho da planilha mestra
- Quantidades-alvo por classe
- Timeouts e User-Agent
- Vocabulário de marcas BR e keywords PT-BR
"""

import os
import re

# ── Carrega variáveis do backend/.env (se não estiverem já no ambiente) ────────
def _load_backend_env():
    env_path = os.path.join(os.path.dirname(__file__), "..", "backend", ".env")
    env_path = os.path.normpath(env_path)
    if not os.path.exists(env_path):
        return
    with open(env_path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            m = re.match(r'^([A-Za-z_][A-Za-z0-9_]*)=(.*)$', line)
            if m:
                key, val = m.group(1), m.group(2).strip('"').strip("'")
                if key not in os.environ:
                    os.environ[key] = val

_load_backend_env()

# ── Caminhos ───────────────────────────────────────────────────────────────────
# Ajuste se a mestra v2 estiver em local diferente
BASE_DIR = os.path.dirname(__file__)
MASTER_XLSX = os.path.join(BASE_DIR, "Lupa-BR_Anotacao_v2_mestra.xlsx")

# CSV manual do SaferNet (opcional — se existir, é lido automaticamente)
SAFERNET_MANUAL_CSV = os.path.join(BASE_DIR, "safernet_manual.csv")

# ── Targets ────────────────────────────────────────────────────────────────────
# Reduzidos para refletir a taxa real de qualidade (~5-10% das maliciosas).
# Rodar o pipeline em dias diferentes acumula URLs novas (feeds rodam diariamente).
TARGET_MALICIOUS = 2000  # acumulado em ~10-14 rodadas (~150/dia via URLScan)
TARGET_BENIGN    = 150   # Tranco .br preenche em 1-2 rodadas
TOTAL_TARGET     = TARGET_MALICIOUS + TARGET_BENIGN  # 2150

# ── Captura HTTP ───────────────────────────────────────────────────────────────
HTTP_TIMEOUT   = 10   # segundos por request
HTTP_USER_AGENT = "Lupa-BR-Research/1.0 (TG academic research; +https://github.com/lupa-br)"
MAX_WORKERS    = 8    # paralelismo para HEAD requests

# ── Fontes ─────────────────────────────────────────────────────────────────────
OPENPHISH_FEED  = "https://openphish.com/feed.txt"
URLHAUS_CSV     = "https://urlhaus.abuse.ch/downloads/csv/"
PHISHTANK_CSV   = "http://data.phishtank.com/data/online-valid.csv"
TRANCO_CSV_ZIP  = "https://tranco-list.eu/top-1m.csv.zip"
SAFERNET_PORTAL = "https://www.safernet.org.br/site/indicadores"

# URLhaus é banco de malware/botnet, não phishing — desabilitado por padrão.
# Taxa de qualidade para o TG: 0%. Habilitar apenas para pesquisa de malware.
URLHAUS_ENABLED = False

# Limites de fetch por fonte (over-fetch para compensar filtro de qualidade ~5-10%)
OPENPHISH_FETCH_LIMIT  = 10_000  # aumentado: ~10x mais raw para compensar filtro
URLHAUS_FETCH_LIMIT    =  5_000  # mantido (desabilitado por padrão)
PHISHTANK_FETCH_LIMIT  = 10_000  # aumentado (quebrado em 2025 — requer registro)
TRANCO_FETCH_LIMIT     = 50_000
SAFERNET_FETCH_LIMIT   =    200
URLSCAN_FETCH_LIMIT    =    500  # por query; aumentado para capturar scans de dias anteriores

# ── URLScan.io Search API ──────────────────────────────────────────────────────
# API key opcional — sem ela funciona com rate limit menor (free public tier).
# Obter em: https://urlscan.io/user/signup (gratuito)
URLSCAN_SEARCH_URL = "https://urlscan.io/api/v1/search/"
URLSCAN_API_KEY    = os.environ.get("URLSCAN_API_KEY", "")

# Queries para phishing brasileiro — cada uma retorna até URLSCAN_FETCH_LIMIT URLs.
# Resultados são deduplicados por scan ID antes de entrar no pipeline.
URLSCAN_QUERIES = [
    # Phishing tagueado com TLD .br
    "task.tags:phishing AND page.domain:*.br",
    # Phishing impersonando bancos/fintechs nacionais (domínio contém nome)
    "task.tags:phishing AND (page.domain:*itau* OR page.domain:*bradesco* OR page.domain:*nubank* OR page.domain:*caixa*)",
    # Phishing com keywords financeiras BR no domínio
    "task.tags:phishing AND (page.domain:*pix* OR page.domain:*boleto* OR page.domain:*receita* OR page.domain:*inss* OR page.domain:*cpf*)",
    # Phishing tagueado + país BR (hospedagem ou TLD)
    "task.tags:phishing AND (page.country:BR OR page.domain:*.br)",
]

# ── Capacidade da mestra ────────────────────────────────────────────────────────
MAX_MASTER_ROWS = 2200  # suficiente para 2000 mal + 150 ben com margem

# ── Marcas brasileiras (vocabulário canônico + aliases para detecção) ──────────
BRANDS_BR = [
    # Bancos
    ("Itaú",            ["itau", "itauu", "itau-", "itau_"]),
    ("Bradesco",        ["bradesco", "bradeesco", "bradesco-", "bradescoprime"]),
    ("Santander",       ["santander", "santtander"]),
    ("Banco do Brasil", ["bancodobrasil", "bancodobrasil-", "banco-do-brasil", "bbbrasil"]),
    ("Caixa Econômica", ["caixa", "caixaeconomica", "caixa-", "caixaatm"]),
    ("Nubank",          ["nubank", "nu-bank", "nubank-"]),
    ("Inter",           ["bancointer", "inter-", "bancointer-"]),
    ("C6 Bank",         ["c6bank", "c6-bank", "c6bank-"]),
    ("PicPay",          ["picpay", "pic-pay"]),
    ("Mercado Pago",    ["mercadopago", "mercado-pago", "mpago"]),
    # E-commerce
    ("Magazine Luiza",  ["magazineluiza", "magalu", "magazine-luiza", "magazene"]),
    ("Mercado Livre",   ["mercadolivre", "mercado-livre", "mercadolee"]),
    ("Americanas",      ["americanas", "americanas.com", "lojasamericanas"]),
    ("Casas Bahia",     ["casasbahia", "casas-bahia"]),
    ("Amazon Brasil",   ["amazon", "amazoncombr", "amazon.com.br"]),
    ("Shopee",          ["shopee", "shopee-br"]),
    ("AliExpress",      ["aliexpress", "aliexpress-"]),
    # Governo
    ("Receita Federal", ["receita", "receitafederal", "receita-federal"]),
    ("INSS",            ["inss", "inss-", "previdencia"]),
    ("gov.br",          ["gov.br", "govbr"]),
    ("Detran",          ["detran", "detran-", "detran.br"]),
    ("Bolsa Família",   ["bolsafamilia", "bolsa-familia", "auxilio"]),
    ("Correios",        ["correios", "correios-"]),
    # Telecom
    ("Vivo",            ["vivo", "vivo-", "vivo.com"]),
    ("Claro",           ["claro", "claro-", "claro.com"]),
    ("TIM",             ["tim-", "tim.com", "timbrasil"]),
    ("Oi",              ["oi.com", "oi-", "oibrasil"]),
    # Mensageria
    ("WhatsApp",        ["whatsapp", "whats-app"]),
    ("Instagram",       ["instagram", "insta-", "instagran"]),
    ("Facebook",        ["facebook", "face-book", "faceboook"]),
]

# Lista de domínios legítimos conhecidos (curados) para complementar benignos
BENIGN_CURATED = [
    "https://www.itau.com.br",
    "https://www.bradesco.com.br",
    "https://www.santander.com.br",
    "https://www.bb.com.br",
    "https://www.caixa.gov.br",
    "https://www.nubank.com.br",
    "https://www.bancointer.com.br",
    "https://www.c6bank.com.br",
    "https://www.picpay.com",
    "https://www.mercadopago.com.br",
    "https://www.magazineluiza.com.br",
    "https://www.mercadolivre.com.br",
    "https://www.americanas.com.br",
    "https://www.casasbahia.com.br",
    "https://www.amazon.com.br",
    "https://www.shopee.com.br",
    "https://www.aliexpress.com",
    "https://www.gov.br",
    "https://www.gov.br/receitafederal",
    "https://www.gov.br/inss",
    "https://www.gov.br/mds",
    "https://www.correios.com.br",
    "https://www.vivo.com.br",
    "https://www.claro.com.br",
    "https://www.tim.com.br",
    "https://www.oi.com.br",
    "https://www.whatsapp.com",
    "https://www.instagram.com",
    "https://www.facebook.com",
    "https://www.google.com.br",
    "https://www.youtube.com",
    "https://www.wikipedia.org",
    "https://br.wikipedia.org",
]

# ── Keywords PT-BR ────────────────────────────────────────────────────────────
BR_KEYWORDS = [
    "pix", "cpf", "cnpj", "boleto", "receita", "inss", "detran",
    "correios", "brazil", "brasil", "bolsa", "auxilio", "saque",
    "seguranca", "verificacao", "consulta", "restituicao", "irpf",
    "urgent", "imediato",
]

# ── TLDs brasileiros ──────────────────────────────────────────────────────────
BR_TLDS = {".br"}

# ── Encoding obfuscation patterns ─────────────────────────────────────────────
PATTERN_PERCENT_ENCODING = r"%[0-9a-fA-F]{2}"
PATTERN_HOMOGLYPH_CHARS  = "ааегорсѕіјӏԁԡһҽӏаӀ"
PATTERN_BASE64_VISIBLE   = r"[A-Za-z0-9+/]{40,}={0,2}"

# ── IPv4 em host ──────────────────────────────────────────────────────────────
PATTERN_IPV4 = r"^(?:\d{1,3}\.){3}\d{1,3}$"