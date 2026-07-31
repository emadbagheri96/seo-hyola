"""Batch crawl top 12 Persian migration sites (FAST mode).

- go2tr & malikpourmie: reuse existing full crawl (xlsx + linkgraph + deep).
- Other 10 sites: dump_excel (150-page sample) + deep_analysis WITHOUT the
  heavy full-site linkgraph (we only need on-page metrics + pillar map).
"""
from __future__ import annotations
import os, re, json, warnings
warnings.filterwarnings("ignore")

from config import get_config
from dump_excel import run as dump_run, to_excel
from deep_analysis import main as deep_analysis_main

REUSE = {
    "go2tr.com": ("analysis_https___go2tr.com.xlsx", "linkgraph_https___go2tr.com.json"),
    "malikpourmie.com": ("analysis_https___malikpourmie.com.xlsx", "linkgraph_https___malikpourmie.com.json"),
}
SITES = [
    "go2tr.com",
    "malikpourmie.com",
    "tehranvisa.com",
    "nilgam.com",
    "vismondo.org",
    "binastudy.com",
    "bahadoranian.com",
    "arianaabroad.com",
    "yaldaghani.com",
    "turkeyhelper.com",
    "vanrosh.com",
    "miejobs.com",
]

OUT = os.path.join(os.path.dirname(__file__), "out")
os.makedirs(OUT, exist_ok=True)
cfg = get_config(max_discover_queries=10, max_sites=12)
cfg.requests_per_second = 12.0

def safe(d):
    return re.sub(r"[^a-z0-9.]", "_", d)

summary = {}
for s in SITES:
    root = "https://" + s
    print(f"\n{'='*70}\n>>> {root}\n{'='*70}")

    if s in REUSE:
        xlsx_name, lg_name = REUSE[s]
        xlsx_path = os.path.join(OUT, xlsx_name)
        lg_path = os.path.join(OUT, lg_name)
        print(f"  >> REUSING cached crawl ({xlsx_name})")
        lg = json.load(open(lg_path, encoding="utf-8"))
        deep_path = os.path.join(OUT, f"deep_analysis_{safe(root)}.md")
        deep_analysis_main(xlsx_path, lg_path, deep_path)
        import openpyxl as _ox
        _wb = _ox.load_workbook(xlsx_path, read_only=True)
        _rows = list(_wb.active.iter_rows(min_row=2, values_only=True))
        _cols = [c.value for c in _wb.active[1]]
        wcs = [dict(zip(_cols, r)).get("word_count") or 0 for r in _rows]
        summary[s] = {
            "root": root, "n_pages": len(_rows), "avg_words": sum(wcs)//max(1,len(wcs)),
            "n_edges": lg.get("n_edges", 0), "n_orphans": len(lg.get("orphans", [])),
            "top_hubs": lg.get("top_hubs", [])[:5],
        }
        print(f"  >> pages={len(_rows)} avg_words={summary[s]['avg_words']} edges={lg.get('n_edges',0)} orphans={len(lg.get('orphans',[]))}")
        continue

    # fresh: dump 150 pages + deep_analysis (no heavy linkgraph)
    try:
        rows, uniq, cfg2, root2 = dump_run(s, sample=150)
    except Exception as e:
        print(f"  ! dump_run error: {e}")
        summary[s] = {"error": str(e)}
        continue
    xlsx_path = os.path.join(OUT, f"analysis_{safe(s)}.xlsx")
    to_excel(rows, cfg, root, path=xlsx_path)
    # fake minimal linkgraph so deep_analysis runs (no orphan/edge data)
    lg = {"root": root, "n_pages": len(uniq), "n_edges": 0,
          "inbound": {}, "orphans": [], "silo_sizes": {}, "top_hubs": []}
    lg_path = os.path.join(OUT, f"linkgraph_{safe(root)}.json")
    with open(lg_path, "w", encoding="utf-8") as f:
        json.dump(lg, f, ensure_ascii=False, indent=2)
    deep_path = os.path.join(OUT, f"deep_analysis_{safe(root)}.md")
    try:
        deep_analysis_main(xlsx_path, lg_path, deep_path)
    except Exception as e:
        print(f"  ! deep_analysis error: {e}")
    wcs = [r.get("wc", 0) for r in rows]
    summary[s] = {
        "root": root, "n_pages": len(rows), "avg_words": sum(wcs)//max(1,len(wcs)),
        "max_words": max(wcs) if wcs else 0, "n_edges": 0, "n_orphans": 0,
    }
    print(f"  >> pages={len(rows)} avg_words={summary[s]['avg_words']} (linkgraph skipped for speed)")

with open(os.path.join(OUT, "batch12_summary.json"), "w", encoding="utf-8") as f:
    json.dump(summary, f, ensure_ascii=False, indent=2)
print("\n\n✅ DONE. Summary ->", os.path.join(OUT, "batch12_summary.json"))
