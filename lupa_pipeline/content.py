"""
content.py — Lê o conteúdo da página de destino e registra o idioma (campo `idioma_conteudo`
do Quadro 5 do PTG) e um snapshot do HTML (preservação, pois o tempo de vida das páginas
maliciosas é curto).

Segurança: só baixa HTML como texto. NUNCA executa JavaScript nem carrega subrecursos;
limita o tamanho lido e o tempo total do lote. O snapshot é gravado comprimido e fica
FORA do git (contém HTML de páginas de phishing).

Valores de `idioma_conteudo`:
  pt-BR | pt | en | misto          — os do PTG
  es | outro                       — acrescentados (phishing em espanhol é comum nos feeds)
  desconhecido                     — página viva, mas sem texto suficiente (ex.: só JavaScript)
  indisponivel                     — URL fora do ar / sem resposta HTML
"""

import gzip
import hashlib
import logging
import os
import re
import unicodedata
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass

import requests
import urllib3

from . import config

log = logging.getLogger(__name__)
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

SNAPSHOT_DIR = os.path.join(os.path.dirname(__file__), "snapshots")
MAX_BYTES = 300_000
MIN_TOKENS = 15          # abaixo disso o texto não sustenta uma decisão
MISTO_RATIO = 0.6        # 2º idioma com ≥ 60% da força do 1º → "misto"

# Palavras funcionais frequentes (sem acento). Listas curtas e disjuntas o bastante para decidir.
_STOP = {
    "pt": set("de da do das dos para com nao uma um que em os as por mais seu sua ao voce seus suas "
              "esta sao como mas ou foi ser tem ja ate sobre entre quando muito pela pelo nos nosso nossa nossos nossas".split()),
    "en": set("the and of to in is for with that this you your are on be as it by or from at an "
              "have not will can all more was has our their but if what".split()),
    "es": set("el la los las de y en un una que es por con para su sus se del al lo como mas pero "
              "este esta son usted sus ha muy sin sobre entre cuando".split()),
}
# "de", "que", "a" etc. são ambíguos entre pt/es; o que decide é o conjunto como um todo.

# Marcadores de português do Brasil (distinguem pt-BR de pt-PT)
_BR_MARKERS = ("r$", "cpf", "cnpj", "pix", "+55", "(55)", "voce", "cep ", "boleto", "gov.br", "inss", "fgts")

_TOKEN_RE = re.compile(r"[a-zà-ÿ]+", re.IGNORECASE)


@dataclass
class ContentResult:
    idioma_conteudo: str
    metodo: str = ""             # "atributo_lang" | "texto" | ""
    snapshot_sha256: str = ""
    http_status: int | None = None
    final_url: str = ""          # URL após os redirecionamentos (para conferir se o domínio mudou)


def _strip_accents(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")


def _visible_text(html: str) -> tuple[str, str]:
    """Retorna (texto visível, atributo lang normalizado) usando BeautifulSoup se disponível."""
    from bs4 import BeautifulSoup

    soup = BeautifulSoup(html, "html.parser")
    lang = ""
    root = soup.find("html")
    if root is not None and root.get("lang"):
        lang = str(root.get("lang")).strip().lower()
    if not lang:
        meta = soup.find("meta", attrs={"http-equiv": re.compile("content-language", re.I)})
        if meta is not None and meta.get("content"):
            lang = str(meta.get("content")).strip().lower()
    for tag in soup(["script", "style", "noscript", "template"]):
        tag.decompose()
    text = soup.get_text(" ", strip=True)
    return text[:20_000], lang


def _lang_from_attr(lang: str) -> str | None:
    if not lang:
        return None
    base = lang.replace("_", "-")
    if base in ("pt-br", "pt_br"):
        return "pt-BR"
    if base.startswith("pt"):
        return "pt"
    if base.startswith("en"):
        return "en"
    if base.startswith("es"):
        return "es"
    return None


def detect_language(html: str) -> tuple[str, str]:
    """(idioma_conteudo, metodo). Prioriza o TEXTO (o atributo lang costuma estar errado em kits
    de phishing copiados); o atributo só desempata ou cobre páginas com pouco texto."""
    text, lang_attr = _visible_text(html)
    plain = _strip_accents(text.lower())
    tokens = _TOKEN_RE.findall(plain)

    attr_lang = _lang_from_attr(lang_attr)

    if len(tokens) >= MIN_TOKENS:
        counts = {k: sum(1 for t in tokens if t in words) for k, words in _STOP.items()}
        total = sum(counts.values())
        if total >= 3:
            ranked = sorted(counts.items(), key=lambda kv: kv[1], reverse=True)
            (top, n1), (second, n2) = ranked[0], ranked[1]
            has_br = any(m in plain for m in _BR_MARKERS) or attr_lang == "pt-BR"
            if n2 >= MISTO_RATIO * n1:
                if {top, second} == {"pt", "es"}:
                    # pt e es compartilham muitas palavras funcionais: desempata por marcadores BR / atributo lang
                    if has_br:
                        return "pt-BR", "texto"
                    return (attr_lang if attr_lang in ("pt", "es") else top), "texto"
                return "misto", "texto"
            if top == "pt":
                return ("pt-BR" if has_br else "pt"), "texto"
            return top, "texto"
        # texto longo mas sem palavras funcionais conhecidas → outro idioma
        return "outro", "texto"

    if attr_lang:
        return attr_lang, "atributo_lang"
    return "desconhecido", ""


def _save_snapshot(raw: bytes, snapshot_dir: str) -> str:
    sha = hashlib.sha256(raw).hexdigest()
    os.makedirs(snapshot_dir, exist_ok=True)
    path = os.path.join(snapshot_dir, f"{sha[:16]}.html.gz")
    if not os.path.exists(path):
        with gzip.open(path, "wb") as f:
            f.write(raw)
    return sha


def fetch_content(url: str, snapshot_dir: str | None = SNAPSHOT_DIR, timeout: int = 10) -> ContentResult:
    """GET limitado (sem JS). Sem resposta HTML → `indisponivel`."""
    try:
        resp = requests.get(
            url,
            timeout=timeout,
            allow_redirects=True,
            stream=True,
            verify=False,  # só lê texto para pesquisa; kits de phishing costumam ter certificado inválido
            headers={"User-Agent": config.HTTP_USER_AGENT, "Accept": "text/html,*/*;q=0.5"},
        )
    except Exception:
        return ContentResult("indisponivel")

    try:
        ctype = (resp.headers.get("Content-Type") or "").lower()
        if resp.status_code >= 400 or ("html" not in ctype and "text" not in ctype and ctype):
            return ContentResult("indisponivel", http_status=resp.status_code)
        raw = b""
        for chunk in resp.iter_content(chunk_size=16_384):
            raw += chunk
            if len(raw) >= MAX_BYTES:
                break
        raw = raw[:MAX_BYTES]
        encoding = resp.encoding or resp.apparent_encoding or "utf-8"
        html = raw.decode(encoding, errors="replace")
    except Exception:
        return ContentResult("indisponivel", http_status=getattr(resp, "status_code", None))
    finally:
        resp.close()

    idioma, metodo = detect_language(html)
    sha = _save_snapshot(raw, snapshot_dir) if snapshot_dir and raw else ""
    final = getattr(resp, "url", "")
    return ContentResult(idioma, metodo, sha, resp.status_code, final if isinstance(final, str) else "")


def fetch_content_batch(urls: list[str], snapshot_dir: str | None = SNAPSHOT_DIR,
                        progress_callback=None) -> list[ContentResult]:
    """Em paralelo, com prazo global (o timeout do requests vale por leitura, não no total)."""
    results: list[ContentResult] = [None] * len(urls)  # type: ignore
    dead = ContentResult("indisponivel")
    deadline = max(120, (len(urls) / config.MAX_WORKERS) * 6)
    ex = ThreadPoolExecutor(max_workers=config.MAX_WORKERS)
    futures = {ex.submit(fetch_content, u, snapshot_dir): i for i, u in enumerate(urls)}
    done = 0
    try:
        for fut in as_completed(futures, timeout=deadline):
            i = futures[fut]
            try:
                results[i] = fut.result()
            except Exception:
                results[i] = dead
            done += 1
            if progress_callback and done % 10 == 0:
                progress_callback(done, len(urls))
    except TimeoutError:
        log.warning("fetch_content_batch: limite global de %.0fs — %d pendentes marcadas indisponivel",
                    deadline, len(urls) - done)
    finally:
        ex.shutdown(wait=False, cancel_futures=True)
    for i, r in enumerate(results):
        if r is None:
            results[i] = dead
            done += 1
    if progress_callback:
        progress_callback(done, len(urls))
    return results
