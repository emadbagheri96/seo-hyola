#!/usr/bin/env python3
"""Re-crawl failed SEO sites with ONE persistent Camoufox browser.

Reads existing <out>/analysis_<site>.xlsx URL list, re-renders each page
with a single reused Camoufox browser, recomputes per-page metrics, and
writes a fresh xlsx + updates out/all_sites_metrics.json.

Optimized: one browser, one page, one goto per URL (HTML + inner_text from
the same render).
"""
from __future__ import annotations
import argparse, json, os, re, sys, subprocess
from urllib.parse import urlparse, urljoin
from bs4 import BeautifulSoup

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "out")
sys.path.insert(0, HERE)
import openpyxl

CAMOUFOX_PY = "/root/camoufox-env/bin/python"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("site")
    ap.add_argument("--limit", type=int, default=0, help="max pages (0=all)")
    ap.add_argument("--wait", type=int, default=1200, help="ms to wait after goto")
    a = ap.parse_args()
    site = a.site
    root = "https://" + site if not site.startswith("http") else site
    netloc = urlparse(root).netloc

    xlsx = os.path.join(OUT, f"analysis_{netloc}.xlsx")
    if not os.path.exists(xlsx):
        print("NO xlsx:", xlsx); return
    wb = openpyxl.load_workbook(xlsx)
    ws = wb.active
    ucol = 0
    urls = []
    for row in ws.iter_rows(min_row=2, values_only=True):
        if row[ucol]:
            urls.append(row[ucol])
    if a.limit:
        urls = urls[:a.limit]
    print(f"== recrawling {netloc}: {len(urls)} urls ==")

    # single browser session, reuse page
    from camoufox.sync_api import Camoufox
    results = []
    with Camoufox(headless=True, humanize=True, geoip=True) as browser:
        page = browser.new_page()
        for i, u in enumerate(urls, 1):
            try:
                page.goto(u, timeout=45000, wait_until="domcontentloaded")
                page.wait_for_timeout(a.wait)
                html = page.content()
                text = page.inner_text("body")
                word_count = len(re.findall(r"\S+", text or ""))
                soup = BeautifulSoup(html or "", "lxml")
                for t in soup(["script", "style", "noscript"]):
                    t.decompose()
                h2 = len(soup.find_all("h2"))
                base = urlparse(root)
                internal = external = 0
                for at in soup.find_all("a", href=True):
                    href = at["href"]
                    if not href or href.startswith("#") or href.startswith("mailto:"):
                        continue
                    net = urlparse(urljoin(root, href)).netloc.lower()
                    if net == base.netloc or net == "www." + base.netloc:
                        internal += 1
                    else:
                        external += 1
                no_alt = 0
                for im in soup.find_all("img"):
                    src = im.get("src") or ""
                    if src.startswith("data:") or src.endswith(".svg"):
                        continue
                    if not (im.get("alt") and im.get("alt").strip()):
                        no_alt += 1
                results.append({"url": u, "ok": True, "word_count": word_count,
                                "h2": h2, "images_no_alt": no_alt,
                                "internal": internal, "external": external})
                print(f"  [{i}/{len(urls)}] {u[:50]} -> {word_count}w h2={h2} intl={internal} noalt={no_alt}")
            except Exception as e:
                results.append({"url": u, "ok": False, "word_count": 0})
                print(f"  [{i}/{len(urls)}] {u[:50]} ERR {e}")
            sys.stdout.flush()

    ok = [r for r in results if r.get("ok")]
    avg_w = round(sum(r["word_count"] for r in ok) / len(ok), 1) if ok else 0
    thin = sum(1 for r in ok if r["word_count"] < 300)
    thin_pct = round(thin / len(ok) * 100, 1) if ok else 100
    no_alt = sum(r.get("images_no_alt", 0) for r in ok)
    avg_intl = round(sum(r.get("internal", 0) for r in ok) / len(ok), 1) if ok else 0
    print(f"== DONE {netloc}: avg_words={avg_w} thin%={thin_pct} no_alt={no_alt} avg_internal={avg_intl} ==")

    out_wb = openpyxl.Workbook()
    s = out_wb.active
    s.append(["url", "word_count", "h2", "images_no_alt", "internal_links", "external_links", "ok"])
    for r in results:
        s.append([r.get("url"), r.get("word_count", 0), r.get("h2", 0),
                  r.get("images_no_alt", 0), r.get("internal", 0),
                  r.get("external", 0), r.get("ok", False)])
    new_xlsx = os.path.join(OUT, f"recrawled_{netloc}.xlsx")
    out_wb.save(new_xlsx)
    print("saved", new_xlsx)

    mj = os.path.join(OUT, "all_sites_metrics.json")
    data = json.load(open(mj))
    for entry in data:
        if entry["site"] == netloc:
            entry["deep"].update({"pages": len(ok), "avg_words": avg_w,
                                  "thin_n": thin, "thin_pct": thin_pct,
                                  "internal_links": 0})
            entry["xlsx"].update({"n": len(ok), "meta_ok_pct": 0, "h2_ok_pct": 0,
                                  "no_alt": no_alt, "avg_internal": avg_intl,
                                  "avg_external": 0})
    json.dump(data, open(mj, "w"), ensure_ascii=False, indent=2)
    print("updated all_sites_metrics.json for", netloc)


if __name__ == "__main__":
    main()
