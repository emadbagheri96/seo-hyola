#!/usr/bin/env python3
"""SEO-Hyola — main orchestrator.

Usage:
    python main.py --industry migration --lang fa --max-sites 6
    python main.py --industry migration --lang fa --sites go2tr.co visamondial.com
"""
from __future__ import annotations
import argparse, json, sys
import warnings; warnings.filterwarnings("ignore")

from config import get_config, Config
from discover import discover
from crawl import crawl_domain
from analyze import analyze_site
from strategy import synthesize
from report import save, render, save_html


def run(cfg: Config, explicit_sites: list[str] | None = None) -> list[dict]:
    syntheses = []
    if explicit_sites:
        sites = [(s, 0, []) for s in explicit_sites]
        print(f"== تحلیل {len(sites)} سایت دستی: {', '.join(explicit_sites)}")
    else:
        print(f"== کشف بهترین سایت‌های صنعت «{cfg.label}» از DuckDuckGo ...")
        sites = discover(cfg)
        print(f"== {len(sites)} دامنه برتر پیدا شد:")
        for d, sc, _ in sites:
            print(f"   {sc:3d}  {d}")

    for root, score, _ in sites:
        if not root.startswith("http"):
            root = "https://" + root
        print(f"\n== خزیدن {root} ...")
        try:
            crawled = crawl_domain(root, cfg)
        except Exception as e:
            print(f"   ! خطا در خزیدن: {e}")
            continue
        print(f"   sitemap ها: {len(crawled['sitemaps'])} · "
              f"URL در sitemap: {crawled['n_sitemap_urls']} · "
              f"صفحات موفق: {crawled['n_ok']}")
        a = analyze_site(crawled, cfg)
        syn = synthesize(a, crawled)
        syntheses.append(syn)
        top = ", ".join(k for k, _ in syn["keywords"][:6])
        print(f"   کلیدواژه‌های برتر: {top}")
    return syntheses


def main():
    ap = argparse.ArgumentParser(description="SEO Hyola analyzer")
    ap.add_argument("--industry", default="migration")
    ap.add_argument("--lang", default="fa")
    ap.add_argument("--region", default="ir")
    ap.add_argument("--max-sites", type=int, default=6)
    ap.add_argument("--max-pages", type=int, default=40)
    ap.add_argument("--sites", nargs="*", default=None,
                    help="override discovery with explicit domains")
    ap.add_argument("--no-save", action="store_true")
    ap.add_argument("--html", action="store_true",
                    help="also render a pretty HTML dashboard")
    args = ap.parse_args()

    cfg = get_config(industry=args.industry, lang=args.lang,
                     region=args.region, max_sites=args.max_sites,
                     max_pages_per_site=args.max_pages)

    syntheses = run(cfg, explicit_sites=args.sites)
    if not syntheses:
        print("هیچ سایتی تحلیل نشد.", file=sys.stderr)
        return
    report_text = render(syntheses, cfg)
    if not args.no_save:
        path = save(syntheses, cfg)
        print(f"\n✅ گزارش Markdown ذخیره شد: {path}")
        if args.html:
            hpath = save_html(syntheses, cfg)
            print(f"✅ داشبورد HTML ذخیره شد: {hpath}")
    print("\n" + "=" * 60)
    print(report_text)


if __name__ == "__main__":
    main()
