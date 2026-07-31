"""Step 1 — discover the top competing domains for an industry+language.

Runs the seed queries through DuckDuckGo, tallies how often each domain ranks
in the top results, and returns the leading domains to deep-crawl.
"""
from __future__ import annotations
import re
from collections import defaultdict, Counter
from urllib.parse import urlparse
from ddgs import DDGS
from config import Config


def _domain(url: str) -> str | None:
    try:
        net = urlparse(url).netloc.lower()
        net = net[4:] if net.startswith("www.") else net
        return net or None
    except Exception:
        return None


def discover(cfg: Config) -> list[tuple[str, int, list[str]]]:
    """Return list of (domain, score, sample_urls) sorted by score desc."""
    tally: dict[str, int] = defaultdict(int)
    examples: dict[str, list[str]] = defaultdict(list)
    queries = cfg.seed_queries()[: cfg.max_discover_queries]
    ddgs = DDGS()

    for q in queries:
        try:
            results = ddgs.text(q, region=cfg.region, max_results=10)
        except Exception as e:
            print(f"  ! query failed: {q!r} ({e})")
            results = []
        for i, res in enumerate(results or []):
            url = res.get("href") or res.get("url")
            d = _domain(url)
            if not d:
                continue
            # higher rank => more weight
            tally[d] += max(1, 10 - i)
            if len(examples[d]) < 5:
                examples[d].append(url)

    ranked = sorted(tally.items(), key=lambda kv: kv[1], reverse=True)
    top = ranked[: cfg.max_sites]
    return [(d, s, examples[d]) for d, s in top]


if __name__ == "__main__":
    from config import get_config
    cfg = get_config()
    for d, s, ex in discover(cfg):
        print(f"{s:3d}  {d}")
        for u in ex[:2]:
            print(f"       {u}")
