"""Build a full internal link graph from the cached pages (FAST regex version).

Reads HTML from on-disk cache (no network). Uses a lightweight regex to pull
<a href> links instead of full BS4 parse, so even 100k-word pages finish fast.
Writes out/linkgraph_<domain>.json
"""
from __future__ import annotations
import os, re, json
from urllib.parse import urlparse, urljoin
import warnings; warnings.filterwarnings("ignore")

from config import get_config
from httpx_util import fetch
from crawl import find_sitemaps, parse_sitemap_urls

A_TAG = re.compile(r'<a\b[^>]*\shref=["\']([^"\']+)["\'][^>]*>', re.I)
NET = re.compile(r"https?://([^/]+)", re.I)


def build(root: str, force: bool = False):
    cfg = get_config()
    sms = find_sitemaps(root, cfg)
    urls = []
    for sm in sms:
        urls.extend(parse_sitemap_urls(sm, cfg))
    seen, uniq = set(), []
    for u in urls:
        if u not in seen:
            seen.add(u); uniq.append(u)

    base_host = urlparse(uniq[0] if uniq else root).netloc.lower()
    base_host = base_host[4:] if base_host.startswith("www.") else base_host
    norm = lambda x: x.split("#")[0].rstrip("/")
    # normalize url encoding so unicode vs percent-encoded match
    import urllib.parse as UP
    normkey = lambda x: norm(UP.unquote(x)).lower()

    inbound = {u: 0 for u in uniq}
    key_to_url = {normkey(u): u for u in uniq}  # encoded->original
    outbound = {u: 0 for u in uniq}
    edges = []
    home = norm(root)

    print(f"== ساخت لینک‌گراف سریع از {len(uniq)} صفحه")
    for i, src in enumerate(uniq, 1):
        text, st, _ = fetch(src, cfg, force=force)
        if st != 200 or not text:
            continue
        src_n = norm(src)
        src_k = normkey(src)
        seen_dest = set()
        for m in A_TAG.finditer(text):
            href = m.group(1).strip()
            if not href or href.startswith(("#", "mailto:", "tel:", "javascript:", "data:")):
                continue
            dest = norm(urljoin(src, href))
            net = NET.match(dest)
            host = net.group(1).lower() if net else ""
            host = host[4:] if host.startswith("www.") else host
            if host != base_host:
                continue
            dk = normkey(dest)
            if dk in seen_dest or dk == src_k:
                continue
            seen_dest.add(dk)
            if dk in key_to_url:
                orig = key_to_url[dk]
                inbound[orig] += 1
                outbound[key_to_url[src_k]] += 1
                edges.append((src_n, orig))
        if i % 1000 == 0:
            print(f"   {i}/{len(uniq)} edges={len(edges):,}")
    # orphans
    orphans = [u for u in uniq if inbound[u] == 0 and norm(u) != home]
    # silo
    silo = {}
    for u in uniq:
        seg = urlparse(u).path.strip("/").split("/")[0] or "(root)"
        silo.setdefault(seg, []).append(u)

    out = {
        "root": root, "n_pages": len(uniq), "n_edges": len(edges),
        "inbound": inbound, "outbound": outbound,
        "orphans": orphans,
        "silo_sizes": {k: len(v) for k, v in sorted(silo.items(), key=lambda kv: -len(kv[1]))},
        "top_hubs": sorted(inbound.items(), key=lambda kv: -kv[1])[:30],
    }
    os.makedirs(cfg.output_dir, exist_ok=True)
    safe = re.sub(r"[^a-z0-9.]", "_", root)
    path = os.path.join(cfg.output_dir, f"linkgraph_{safe}.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(f"✅ لینک‌گراف ذخیره شد: {path}")
    print(f"   edges={len(edges):,} | orphans={len(orphans)} | silos={len(silo)}")
    return out


if __name__ == "__main__":
    import sys
    d = sys.argv[1] if len(sys.argv) > 1 else "go2tr.com"
    build("https://" + d if not d.startswith("http") else d)
