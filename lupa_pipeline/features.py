"""
features.py — Features léxicas, detecção de marca e filtro BR.
"""

import re
import unicodedata
from urllib.parse import urlsplit, unquote

import tldextract

from . import config


_BRAND_LOOKUP = {}
for _canonical, _aliases in config.BRANDS_BR:
    for alias in _aliases:
        _BRAND_LOOKUP[alias.lower()] = _canonical


def _strip_accents(s: str) -> str:
    return unicodedata.normalize("NFKD", s).encode("ascii", "ignore").decode("ascii")


def extract_domain_tld(url: str):
    if not url or not isinstance(url, str):
        return None, None
    url = url.strip()
    if not url:
        return None, None
    if not url.startswith(("http://", "https://")):
        url = "http://" + url
    try:
        parts = urlsplit(url)
        host = parts.hostname or ""
    except Exception:
        return None, None
    if not host:
        return None, None
    if re.match(config.PATTERN_IPV4, host):
        return host, "(ip)"
    ext = tldextract.extract(host)
    if not ext.suffix:
        return host, None
    domain = ext.registered_domain or f"{ext.domain}.{ext.suffix}"
    tld = "." + ext.suffix if not ext.suffix.startswith(".") else ext.suffix
    return domain, tld


def has_ip_in_url(url: str) -> bool:
    try:
        parts = urlsplit(url if url.startswith(("http://", "https://")) else "http://" + url)
        host = parts.hostname or ""
        return bool(re.match(config.PATTERN_IPV4, host))
    except Exception:
        return False


def encoding_obfuscation(url: str) -> bool:
    if not url:
        return False
    try:
        decoded = unquote(url)
    except Exception:
        decoded = url
    if re.search(config.PATTERN_PERCENT_ENCODING, url):
        return True
    for ch in url:
        try:
            name = unicodedata.name(ch, "")
            if "CYRILLIC" in name:
                return True
        except Exception:
            pass
    parts = urlsplit(url if url.startswith(("http://", "https://")) else "http://" + url)
    if parts.query and re.search(config.PATTERN_BASE64_VISIBLE, parts.query):
        return True
    return False


def url_length(url: str) -> int:
    return len(url) if url else 0


def subdomain_count(url: str) -> int:
    try:
        if not url.startswith(("http://", "https://")):
            url = "http://" + url
        parts = urlsplit(url)
        host = parts.hostname or ""
        if re.match(config.PATTERN_IPV4, host):
            return 0
        ext = tldextract.extract(host)
        if not ext.subdomain:
            return 0
        return len([s for s in ext.subdomain.split(".") if s])
    except Exception:
        return 0


def detect_brand(url: str) -> str | None:
    if not url:
        return None
    normalized = _strip_accents(url).lower()
    # "amazonaws.com" é infraestrutura AWS legítima (frequentemente abusada para
    # hospedar phishing/malware) e não deve disparar falso positivo do alias "amazon".
    normalized_for_match = normalized.replace("amazonaws", "")
    for alias, canonical in _BRAND_LOOKUP.items():
        if alias in normalized_for_match:
            return canonical
    return None


def is_brazilian(url: str, domain: str, tld: str, brand: str | None) -> tuple[bool, str]:
    if brand is not None:
        return True, f"brand:{brand}"
    if tld and tld in config.BR_TLDS:
        return True, "tld:.br"
    if url:
        normalized = _strip_accents(url).lower()
        for kw in config.BR_KEYWORDS:
            if kw in normalized:
                return True, f"keyword:{kw}"
    return False, ""


def compute_features(url: str) -> dict:
    domain, tld = extract_domain_tld(url)
    brand = detect_brand(url)
    is_br, br_reason = is_brazilian(url, domain, tld, brand) if domain else (False, "")
    return {
        "url": url,
        "domain": domain,
        "tld": tld,
        "url_length": url_length(url),
        "subdomain_count": subdomain_count(url),
        "has_ip_in_url": has_ip_in_url(url),
        "encoding_obfuscation": encoding_obfuscation(url),
        "impersonated_brand": brand,
        "is_br": is_br,
        "br_reason": br_reason,
    }