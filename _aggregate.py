"""Aggregate all 12 deep_analysis files into a single comparison table + SWOT.
Reads deep_analysis_*.md and the xlsx files for structured metrics.
"""
from __future__ import annotations
import os, re, glob, json, warnings
warnings.filterwarnings("ignore")
import openpyxl

OUT = "/root/seo-hyola/out"

def parse_deep(path):
    txt = open(path, encoding="utf-8").read()
    d = {}
    m = re.search(r"صفحات تحلیل‌شده:\*\*\s*(\d+)", txt); d["pages"] = int(m.group(1)) if m else 0
    m = re.search(r"لینک‌های داخلی:\*\*\s*([\d,]+)", txt); d["internal_links"] = int(m.group(1).replace(",","")) if m else 0
    m = re.search(r"صفحات یتیم:\*\*\s*(\d+)", txt); d["orphans"] = int(m.group(1)) if m else 0
    m = re.search(r"میانگین:\s*\*\*([\d,]+)\*\*", txt); d["avg_words"] = int(m.group(1).replace(",","")) if m else 0
    m = re.search(r"محتوای نازک \(<300\):\s*\*\*(\d+) صفحه\*\* \(([\d.]+)%\)", txt)
    if m: d["thin_n"], d["thin_pct"] = int(m.group(1)), float(m.group(2))
    # pillar keywords
    pillars = re.findall(r"- (.+?): در (\d+) صفحه", txt)
    d["pillars"] = pillars[:8]
    return d

def xlsx_stats(path):
    if not os.path.exists(path): return {}
    try:
        wb = openpyxl.load_workbook(path, read_only=True)
        ws = wb.active
        rows = list(ws.iter_rows(min_row=2, values_only=True))
        cols = [c.value for c in ws[1]]
        n = len(rows)
        if n == 0: return {"n":0}
        meta_ok = sum(1 for r in rows if 70 <= len(dict(zip(cols,r)).get("meta_description") or "") <= 160)
        h2_ok = sum(1 for r in rows if (dict(zip(cols,r)).get("h2_count") or 0) >= 5)
        no_alt = sum(1 for r in rows if (dict(zip(cols,r)).get("images_no_alt") or 0) > 0)
        can = sum(1 for r in rows if dict(zip(cols,r)).get("has_canonical"))
        # schema
        bp = sum(1 for r in rows if "BlogPosting" in (dict(zip(cols,r)).get("schema_types") or ""))
        faq = sum(1 for r in rows if "FAQPage" in (dict(zip(cols,r)).get("schema_types") or ""))
        bc = sum(1 for r in rows if "BreadcrumbList" in (dict(zip(cols,r)).get("schema_types") or ""))
        dated = sum(1 for r in rows if dict(zip(cols,r)).get("publish_date"))
        inb = [dict(zip(cols,r)).get("internal_links") or 0 for r in rows]
        ext = [dict(zip(cols,r)).get("external_links") or 0 for r in rows]
        return {
            "n": n, "meta_ok_pct": round(100*meta_ok/n), "h2_ok_pct": round(100*h2_ok/n),
            "no_alt": no_alt, "can_pct": round(100*can/n),
            "blogposting": bp, "faq": faq, "breadcrumb": bc,
            "dated_pct": round(100*dated/n),
            "avg_internal": round(sum(inb)/n, 1), "avg_external": round(sum(ext)/n, 1),
        }
    except Exception as e:
        return {"error": str(e)}

files = sorted(glob.glob(os.path.join(OUT, "deep_analysis_*.md")))
report = []
for f in files:
    name = os.path.basename(f).replace("deep_analysis_","").replace(".md","").replace("https___","")
    # map go2tr/malikpourmie to their full xlsx
    xmap = {
        "go2tr.com": "analysis_https___go2tr.com.xlsx",
        "malikpourmie.com": "analysis_https___malikpourmie.com.xlsx",
    }
    d = parse_deep(f)
    xlsx = os.path.join(OUT, xmap.get(name, f"analysis_{name}.xlsx"))
    xs = xlsx_stats(xlsx)
    report.append((name, d, xs))

# print table
print(f"{'Site':22} {'Pages':>6} {'AvgW':>6} {'Thin%':>6} {'Meta%':>6} {'H2%':>5} {'NoAlt':>6} {'BP':>5} {'FAQ':>5} {'Bread':>6} {'Can%':>5} {'Date%':>6}")
print("-"*100)
for name, d, xs in report:
    print(f"{name:22} {d.get('pages',0):>6} {d.get('avg_words',0):>6} {d.get('thin_pct',0):>6} "
          f"{xs.get('meta_ok_pct','?'):>6} {xs.get('h2_ok_pct','?'):>5} {xs.get('no_alt','?'):>6} "
          f"{xs.get('blogposting','?'):>5} {xs.get('faq','?'):>5} {xs.get('breadcrumb','?'):>6} "
          f"{xs.get('can_pct','?'):>5} {xs.get('dated_pct','?'):>6}")

# save json
out = []
for name, d, xs in report:
    out.append({"site": name, "deep": d, "xlsx": xs})
json.dump(out, open(os.path.join(OUT, "all_sites_metrics.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=2)
print("\n✅ saved all_sites_metrics.json")
