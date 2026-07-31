"""Polite HTTP client with on-disk caching (so re-runs are free & fast)."""
from __future__ import annotations
import os, time, hashlib, json
import requests
from config import Config

CACHE_DIR = os.path.join(os.path.dirname(__file__), ".cache")


def _cache_path(url: str) -> str:
    os.makedirs(CACHE_DIR, exist_ok=True)
    h = hashlib.sha1(url.encode("utf-8")).hexdigest()[:16]
    return os.path.join(CACHE_DIR, h + ".html")


def _read_cache(url: str):
    p = _cache_path(url)
    if os.path.exists(p):
        with open(p, "r", encoding="utf-8", errors="replace") as f:
            return f.read()
    return None


def _write_cache(url: str, text: str):
    try:
        with open(_cache_path(url), "w", encoding="utf-8") as f:
            f.write(text)
    except Exception:
        pass


_last_req = 0.0


def fetch(url: str, cfg: Config, force: bool = False, timeout: int = 20):
    """Return (text, status, final_url). Cached; polite rate-limited."""
    global _last_req
    cached = None if force else _read_cache(url)
    if cached is not None:
        return cached, 200, url
    # rate limit
    wait = (1.0 / cfg.requests_per_second) - (time.time() - _last_req)
    if wait > 0:
        time.sleep(wait)
    _last_req = time.time()
    try:
        r = requests.get(url, headers={"User-Agent": cfg.user_agent}, timeout=timeout)
        text = r.text
        if r.status_code == 200 and len(text) > 200:
            _write_cache(url, text)
        return text, r.status_code, r.url
    except Exception as e:
        return "", 0, url
