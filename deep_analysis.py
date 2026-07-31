"""Comprehensive analysis of the crawled site.

Combines the Excel dump + link graph into one deep report:
  - content length distribution + thin-content list
  - pillar/cluster keyword map
  - link silos + orphan pages
  - SEO issue audit
  - content gaps (pillars with weak coverage)
Writes out/deep_analysis_<domain>.md
"""
from __future__ import annotations
import os, re, json
from collections import Counter, defaultdict
import warnings; warnings.filterwarnings("ignore")

import openpyxl

THIN = 300  # words


def load_xlsx(path):
    wb = openpyxl.load_workbook(path)
    ws = wb.active
    cols = [c.value for c in ws[1]]
    return [dict(zip(cols, r)) for r in ws.iter_rows(min_row=2, values_only=True)]


def main(xlsx_path, linkgraph_path, out_path):
    rows = [r for r in load_xlsx(xlsx_path) if r.get("url") and r.get("title")]
    lg = json.load(open(linkgraph_path, encoding="utf-8"))
    L = []

    def h(t): L.append("\n## " + t)
    def p(t): L.append(t)

    p(f"# 🔬 تحلیل عمیق سئو — {lg['root']}\n")
    p(f"**صفحات تحلیل‌شده:** {len(rows)} | **لینک‌های داخلی:** {lg['n_edges']:,} | "
      f"**صفحات یتیم:** {len(lg['orphans'])}\n")

    # --- content length ---
    h("📏 توزیع طول محتوا")
    wcs = [r.get("word_count") or 0 for r in rows]
    avg = sum(wcs) // max(1, len(wcs))
    mx, mn = max(wcs), min(wcs)
    thin = [r for r in rows if (r.get("word_count") or 0) < THIN]
    p(f"- میانگین: **{avg:,}** کلمه | بیشترین: {mx:,} | کمترین: {mn:,}")
    p(f"- ⚠️ محتوای نازک (<{THIN}): **{len(thin)} صفحه** ({100*len(thin)/len(rows):.0f}%)")
    # thin list (top by inbound so we know which matter)
    thin_sorted = sorted(thin, key=lambda r: -lg["inbound"].get(r["url"], 0))[:15]
    if thin_sorted:
        p("\n**مهم‌ترین صفحات نازک (بر اساس لینک ورودی):**")
        for r in thin_sorted:
            p(f"  - {r.get('title','')[:45]} — {r.get('word_count')} کلمه · "
              f"inbound {lg['inbound'].get(r['url'],0)}")

    # --- content types ---
    h("🗂️ نوع محتوا")
    ct = Counter(r.get("content_type") for r in rows)
    for k, v in ct.most_common():
        a = sum(r.get("word_count") or 0 for r in rows if r.get("content_type")==k)//max(1,v)
        p(f"- {k}: {v} صفحه · میانگین {a:,} کلمه")

    # --- pillar map ---
    h("🔑 نقشه Pillar (کلمه‌کلیدی تکرارشونده)")
    kw = Counter()
    for r in rows:
        for part in (r.get("top_keywords") or "").split("|"):
            m = re.match(r"^\s*(.+?)\s*\((\d+)\)\s*$", part)
            if m:
                kw[m.group(1).strip()] += 1
    for k, n in kw.most_common(20):
        p(f"- {k}: در {n} صفحه")

    # --- silos ---
    h("🧱 سیلوهای لینک‌داخلی (بر اساس مسیر URL)")
    for seg, n in list(lg["silo_sizes"].items())[:12]:
        p(f"- `/{seg}` : {n} صفحه")

    # --- top hubs ---
    h("🔗 صفحات ستون فقرات (بیشترین لینک ورودی)")
    for u, n in lg["top_hubs"][:12]:
        title = next((r.get("title","") for r in rows if r["url"]==u), "")
        p(f"- {n} لینک — {title[:45] or u}")

    # --- orphans ---
    h("🚫 صفحات یتیم (بدون لینک ورودی)")
    if lg["orphans"]:
        for u in lg["orphans"][:15]:
            p(f"  - {u}")
        if len(lg["orphans"]) > 15:
            p(f"  - ... و {len(lg['orphans'])-15} صفحه دیگر")
    else:
        p("- هیچ صفحه یتیمی یافت نشد ✅")

    # --- SEO issues ---
    h("🚨 حسابرسی مشکلات سئو")
    no_meta = [r for r in rows if not r.get("meta_description")]
    no_can = [r for r in rows if not r.get("has_canonical")]
    no_alt_pages = [r for r in rows if (r.get("images_no_alt") or 0) > 0]
    no_schema = [r for r in rows if r.get("content_type")=="post" and not r.get("schema_types")]
    p(f"- بدون متا-توضیح: {len(no_meta)} صفحه")
    p(f"- بدون canonical: {len(no_can)} صفحه")
    p(f"- تصاویر بدون alt: {len(no_alt_pages)} صفحه")
    p(f"- پست بدون structured data (Article): {len(no_schema)} صفحه ⚠️")

    # --- freshness ---
    h("🕓 تازگی محتوا")
    yrs = Counter((r.get("publish_date") or "")[:4] for r in rows if r.get("publish_date"))
    for y, n in sorted(yrs.items()):
        p(f"- {y or 'نامشخص'}: {n} صفحه")

    os.makedirs(os.path.dirname(out_path), exist_ok=True)
    with open(out_path, "w", encoding="utf-8") as f:
        f.write("\n".join(L) + "\n")
    print("✅ تحلیل عمیق:", out_path)
    return "\n".join(L)


if __name__ == "__main__":
    import sys
    x = sys.argv[1] if len(sys.argv) > 1 else "out/analysis_https___go2tr.com.xlsx"
    l = sys.argv[2] if len(sys.argv) > 2 else "out/linkgraph_https___go2tr.com.json"
    o = sys.argv[3] if len(sys.argv) > 3 else "out/deep_analysis_https___go2tr.com.md"
    main(x, l, o)
