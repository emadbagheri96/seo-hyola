"""Full crawl of go2tr.com (all 5,443 sitemap URLs) -> Excel workbook.
Runs as a standalone background job. Writes progress to a log and the final
xlsx into out/.
"""
from __future__ import annotations
import sys, os, json, time
import warnings; warnings.filterwarnings("ignore")

from config import get_config
from httpx_util import fetch
from crawl import find_sitemaps, parse_sitemap_urls, _find_date
from bs4 import BeautifulSoup
import re

from dump_excel import extract, classify, to_excel

DOMAIN = sys.argv[1] if len(sys.argv) > 1 else "go2tr.com"
INBOUND = "--inbound" in sys.argv
LOG = os.path.join(os.path.dirname(__file__), "out", "crawl_full.log")


def log(msg):
    with open(LOG, "a", encoding="utf-8") as f:
        f.write(msg + "\n")
    print(msg, flush=True)


def main():
    open(LOG, "w", encoding="utf-8").close()
    root = DOMAIN if DOMAIN.startswith("http") else "https://" + DOMAIN
    cfg = get_config()
    sms = find_sitemaps(root, cfg)
    urls = []
    for sm in sms:
        urls.extend(parse_sitemap_urls(sm, cfg))
    seen, uniq = set(), []
    for u in urls:
        if u not in seen:
            seen.add(u); uniq.append(u)
    log(f"TOTAL urls: {len(uniq)}")
    t0 = time.time()
    rows = []
    for i, u in enumerate(uniq, 1):
        try:
            r = extract(u, cfg)
        except Exception as e:
            r = {"url": u, "ok": False, "status": -1, "error": str(e)[:80]}
        rows.append(r)
        if i % 100 == 0:
            el = time.time() - t0
            log(f"  {i}/{len(uniq)}  ({100*i/len(uniq):.0f}%)  elapsed {el/60:.1f}m")
    path = to_excel(rows, cfg, root)
    log(f"SAVED: {path}  rows={len(rows)}  time={ (time.time()-t0)/60:.1f}m")
    # summary
    ok = sum(1 for r in rows if r.get("ok"))
    log(f"OK rows: {ok}/{len(rows)}")
    return path


if __name__ == "__main__":
    main()
