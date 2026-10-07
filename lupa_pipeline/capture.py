"""
capture.py — Captura HTTP leve (HEAD) para ssl_valid + url_alive + redirect_chain.
"""

import logging
from concurrent.futures import ThreadPoolExecutor, as_completed
from dataclasses import dataclass

import requests
from requests.adapters import HTTPAdapter
from urllib3.util.retry import Retry

from . import config

log = logging.getLogger(__name__)


@dataclass
class CaptureResult:
    ssl_valid: bool | None
    url_alive_at_capture: bool
    redirect_chain_length: int | None


def _make_session() -> requests.Session:
    s = requests.Session()
    retry = Retry(total=1, backoff_factor=0.3, status_forcelist=[500, 502, 503, 504])
    adapter = HTTPAdapter(max_retries=retry, pool_connections=10, pool_maxsize=20)
    s.mount("http://", adapter)
    s.mount("https://", adapter)
    s.headers.update({"User-Agent": config.HTTP_USER_AGENT})
    return s


_SESSION = _make_session()


def capture_single(url: str) -> CaptureResult:
    is_https = url.startswith("https://")
    try:
        resp = _SESSION.head(url, timeout=config.HTTP_TIMEOUT,
                             allow_redirects=True, verify=True)
        if resp.status_code == 405:
            resp = _SESSION.get(url, timeout=config.HTTP_TIMEOUT,
                                allow_redirects=True, stream=True, verify=True)
            resp.close()
        redirect_count = len(resp.history)
        ssl_valid = True if is_https else None
        alive = 200 <= resp.status_code < 400
        return CaptureResult(ssl_valid=ssl_valid, url_alive_at_capture=alive,
                             redirect_chain_length=redirect_count)
    except requests.exceptions.SSLError:
        return CaptureResult(ssl_valid=False, url_alive_at_capture=False,
                             redirect_chain_length=None)
    except requests.exceptions.ConnectionError as e:
        if "SSL" in str(e) and is_https:
            return CaptureResult(ssl_valid=False, url_alive_at_capture=False,
                                 redirect_chain_length=None)
        return CaptureResult(ssl_valid=None if not is_https else False,
                             url_alive_at_capture=False, redirect_chain_length=None)
    except requests.exceptions.Timeout:
        return CaptureResult(ssl_valid=None, url_alive_at_capture=False,
                             redirect_chain_length=None)
    except Exception as e:
        log.debug("capture_single erro %s: %s", url, e)
        return CaptureResult(ssl_valid=None if not is_https else False,
                             url_alive_at_capture=False, redirect_chain_length=None)


def capture_batch(urls: list[str], progress_callback=None) -> list[CaptureResult]:
    results: list[CaptureResult] = [None] * len(urls)  # type: ignore
    done_count = 0
    # O timeout do requests vale por leitura, não no total: servidor que "pinga"
    # dados devagar pode prender uma thread para sempre. Limite global do lote.
    # ~3s por URL por worker (medido: 1386 URLs em ~150s), com folga de 3x sobre o normal.
    batch_deadline = max(120, (len(urls) / config.MAX_WORKERS) * 3)
    dead = CaptureResult(ssl_valid=None, url_alive_at_capture=False, redirect_chain_length=None)
    ex = ThreadPoolExecutor(max_workers=config.MAX_WORKERS)
    future_to_idx = {ex.submit(capture_single, u): i for i, u in enumerate(urls)}
    try:
        for future in as_completed(future_to_idx, timeout=batch_deadline):
            idx = future_to_idx[future]
            try:
                results[idx] = future.result()
            except Exception as e:
                log.debug("capture_batch erro idx %d: %s", idx, e)
                results[idx] = dead
            done_count += 1
            if progress_callback and done_count % 10 == 0:
                progress_callback(done_count, len(urls))
    except TimeoutError:
        log.warning("capture_batch: limite global de %.0fs — %d URLs pendentes marcadas como mortas",
                    batch_deadline, len(urls) - done_count)
    finally:
        ex.shutdown(wait=False, cancel_futures=True)
    for i, r in enumerate(results):
        if r is None:
            results[i] = dead
            done_count += 1
    if progress_callback:
        progress_callback(done_count, len(urls))
    return results