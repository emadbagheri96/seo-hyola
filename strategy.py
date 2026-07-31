"""Step 4 — synthesize a keyword tree (Pillar -> Cluster -> Page) + SEO strategy.

Heuristics (Pillar/Cluster) tuned for Persian content:
- A 2-gram whose words both appear as high-frequency 1-grams is a PILLAR
  (broad hub, e.g. "مهاجرت کانادا").
- A 2-gram mixing a pillar word + a modifier (country/intent) is a CLUSTER.
- A 1-gram with high frequency but no strong pair is a CLUSTER seed too.
- Strategy: derive per-site signals from on-page metrics (depth, internal
  linking, freshness, title/desc coverage).
"""
from __future__ import annotations
from collections import defaultdict, Counter
from config import Config
from analyze import site_keywords, page_keywords


def build_tree(site_analysis: dict) -> dict:
    kws = site_analysis["keywords"]  # list[(kw, score)]
    unigram = {k: s for k, s in kws if " " not in k}
    bigrams = [(k, s) for k, s in kws if " " in k]

    # rank by score
    ranked_uni = sorted(unigram.items(), key=lambda kv: kv[1], reverse=True)
    # pillars = top broad 2-grams whose both words are strong unigrams
    pillars = []
    for k, s in bigrams:
        w1, w2 = k.split()
        if unigram.get(w1, 0) >= 8 and unigram.get(w2, 0) >= 8:
            pillars.append((k, s))
    pillars = sorted(pillars, key=lambda kv: kv[1], reverse=True)[:6]

    # map clusters under each pillar
    tree = {"pillars": []}
    pillar_words = set()
    for p, ps in pillars:
        pillar_words.update(p.split())

    for p, ps in pillars:
        pwords = set(p.split())
        clusters = []
        for k, s in bigrams:
            if k == p:
                continue
            kwords = set(k.split())
            # belongs to this pillar if shares a pillar word
            if kwords & pwords:
                clusters.append((k, s))
        clusters = sorted(clusters, key=lambda kv: kv[1], reverse=True)[:8]
        tree["pillars"].append({
            "pillar": p, "score": ps, "clusters": clusters,
        })

    # orphan top unigrams not under any pillar
    orphans = [w for w, s in ranked_uni
               if w not in pillar_words and s >= 6][:10]
    tree["orphan_seeds"] = orphans
    tree["top_unigrams"] = [w for w, s in ranked_uni[:15]]
    return tree


def strategy_signals(crawled: dict) -> dict:
    pages = crawled.get("pages", [])
    n = len(pages) or 1
    title_ok = sum(1 for p in pages if 20 <= p.get("title_len", 0) <= 70)
    desc_ok = sum(1 for p in pages if 70 <= p.get("meta_desc_len", 0) <= 160)
    h1_ok = sum(1 for p in pages if p.get("h1"))
    with_date = sum(1 for p in pages if p.get("date"))
    avg_words = sum(p.get("word_count", 0) for p in pages) / n
    avg_internal = sum(p.get("internal_links", 0) for p in pages) / n
    avg_ext = sum(p.get("external_links", 0) for p in pages) / n
    img_no_alt = sum(p.get("images_no_alt", 0) for p in pages)
    depths = crawled.get("path_depth_hist", {})
    thin = avg_words < 200  # likely JS-rendered / SPA
    return {
        "n_pages": len(pages),
        "title_coverage": round(100 * title_ok / n),
        "desc_coverage": round(100 * desc_ok / n),
        "h1_coverage": round(100 * h1_ok / n),
        "dated_coverage": round(100 * with_date / n),
        "avg_words": round(avg_words),
        "avg_internal_links": round(avg_internal, 1),
        "avg_external_links": round(avg_ext, 1),
        "img_no_alt": img_no_alt,
        "path_depth_hist": depths,
        "thin_content": thin,
    }


def synthesize(site_analysis: dict, crawled: dict) -> dict:
    return {
        "root": crawled["root"],
        "tree": build_tree(site_analysis),
        "signals": strategy_signals(crawled),
        "keywords": site_analysis["keywords"][:30],
    }


if __name__ == "__main__":
    import warnings; warnings.filterwarnings("ignore")
    from config import get_config
    from crawl import crawl_domain
    from analyze import analyze_site
    cfg = get_config(max_pages_per_site=5)
    c = crawl_domain("https://go2tr.co", cfg)
    a = analyze_site(c, cfg)
    s = synthesize(a, c)
    print("PILLARS:")
    for p in s["tree"]["pillars"]:
        print(f"  {p['pillar']}  ({p['score']:.0f})")
        for cl, cs in p["clusters"][:5]:
            print(f"     - {cl} ({cs:.0f})")
    print("SIGNALS:", s["signals"])
