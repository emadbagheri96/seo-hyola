"""Extract the FULL sitemap (all posts + pages) of a WordPress site.

Outputs:
  out/sitemap_<domain>.txt   - all URLs, one per line
  out/sitemap_<domain>.json  - structured: posts / pages / taxonomies / other
"""
from __future__ import annotations
import json, re, os
import warnings; warnings.filterwarnings("ignore")
from urllib.parse import urlparse
from config import get_config
from httpx_util import fetch
from crawl import find_sitemaps, parse_sitemap_urls


def classify(url: str) -> str:
    """Best-effort: guess WordPress content type from URL path."""
    p = urlparse(url).path.rstrip("/").lower()
    if p.endswith("/amp"):
        return "other"
    if re.search(r"/\d{4}/\d{2}/", p):
        return "post"  # date-based permalink => blog post
    if any(seg in p.split("/") for seg in
           ("category", "tag", "product-category", "brand", "author")):
        return "taxonomy"
    if any(p.endswith(s) for s in (".xml", ".pdf", ".jpg", ".png", ".css", ".js")):
        return "asset"
    # heuristic: deep path with many segments often a post/page
    return "page_or_post"


def main(domain: str):
    root = domain if domain.startswith("http") else "https://" + domain
    cfg = get_config()
    print(f"== یافتن sitemapهای {root} ...")
    sms = find_sitemaps(root, cfg)
    print(f"   {len(sms)} sitemap پیدا شد:")
    for s in sms:
        print("    -", s)

    all_urls = []
    for sm in sms:
        urls = parse_sitemap_urls(sm, cfg)
        print(f"   {sm}: {len(urls)} URL")
        all_urls.extend(urls)

    # dedupe preserve order
    seen, uniq = set(), []
    for u in all_urls:
        if u not in seen:
            seen.add(u); uniq.append(u)
    print(f"\n== جمعاً {len(uniq)} URL یکتا")

    # classify
    buckets = {"post": [], "page_or_post": [], "taxonomy": [], "asset": [], "other": []}
    for u in uniq:
        buckets[classify(u)].append(u)

    out_dir = cfg.output_dir
    os.makedirs(out_dir, exist_ok=True)
    safe = re.sub(r"[^a-z0-9.]", "_", root)
    txt_path = os.path.join(out_dir, f"sitemap_{safe}.txt")
    json_path = os.path.join(out_dir, f"sitemap_{safe}.json")
    with open(txt_path, "w", encoding="utf-8") as f:
        f.write("\n".join(uniq))
    with open(json_path, "w", encoding="utf-8") as f:
        json.dump({
            "root": root,
            "total": len(uniq),
            "counts": {k: len(v) for k, v in buckets.items()},
            "posts": buckets["post"] + buckets["page_or_post"],
            "taxonomies": buckets["taxonomy"],
            "assets": buckets["asset"],
            "other": buckets["other"],
            "all": uniq,
        }, f, ensure_ascii=False, indent=2)

    print(f"\n== خلاصه:")
    for k, v in buckets.items():
        print(f"   {k}: {len(v)}")
    print(f"\n✅ ذخیره شد:\n   {txt_path}\n   {json_path}")
    return uniq, buckets


if __name__ == "__main__":
    import sys
    d = sys.argv[1] if len(sys.argv) > 1 else "go2tr.com"
    main(d)
