"""Quick analysis on the current crawled sample to preview what the FULL
report will look like. Reads from the Excel dump (or re-crawls a small sample).
"""
from __future__ import annotations
import warnings; warnings.filterwarnings("ignore")
from collections import Counter, defaultdict
import re

import openpyxl


def load(path: str):
    wb = openpyxl.load_workbook(path)
    ws = wb.active
    cols = [c.value for c in ws[1]]
    rows = []
    for r in ws.iter_rows(min_row=2, values_only=True):
        rows.append(dict(zip(cols, r)))
    return rows


def analyze(rows):
    valid = [r for r in rows if r.get("url") and r.get("title")]
    print(f"=== تحلیل روی {len(valid)} صفحه معتبر ===\n")

    # 1. content length distribution
    wcs = [r.get("word_count") or 0 for r in valid]
    thin = [r for r in valid if (r.get("word_count") or 0) < 300]
    print(f"📏 طول محتوا:")
    print(f"   میانگین کلمات: {sum(wcs)//max(1,len(wcs))}")
    print(f"   بیشترین: {max(wcs)} | کمترین: {min(wcs)}")
    print(f"   ⚠️ محتوای نازک (<300 کلمه): {len(thin)} ({100*len(thin)/max(1,len(valid)):.0f}%)")
    print()

    # 2. by content type
    ct = Counter(r.get("content_type") for r in valid)
    print("🗂️ توزیع نوع محتوا:")
    for k, v in ct.most_common():
        avg = sum(r.get("word_count") or 0 for r in valid if r.get("content_type")==k)//max(1,v)
        print(f"   {k:14s}: {v:3d} صفحه | میانگین {avg} کلمه")
    print()

    # 3. top keywords frequency across all (pillar detection)
    kw_counter = Counter()
    for r in valid:
        tk = r.get("top_keywords") or ""
        for part in tk.split("|"):
            part = part.strip()
            m = re.match(r"^(.+?)\s*\((\d+)\)$", part)
            if m:
                kw_counter[m.group(1).strip()] += 1
    print("🔑 کلمه‌کلیدی‌های تکرارشونده (نشانهٔ pillar های سایت):")
    for kw, n in kw_counter.most_common(12):
        print(f"   {kw:18s}: در {n} صفحه")
    print()

    # 4. internal linking strength
    linked = sorted(valid, key=lambda r: -(r.get("internal_links") or 0))[:8]
    print("🔗 قوی‌ترین صفحات از نظر لینک‌داخلی خروجی:")
    for r in linked:
        print(f"   {r.get('internal_links'):4d} لینک | {r.get('title','')[:40]}")
    print()

    # 5. freshness
    dated = [r for r in valid if r.get("publish_date")]
    fresh = [r for r in dated if str(r.get("publish_date","")).startswith("2024")]
    print(f"🕓 تازگی: {len(dated)} صفحه تاریخ‌دار | {len(fresh)} تا سال ۲۰۲۴+")
    print()

    # 6. SEO issues
    no_alt = sum(1 for r in valid if (r.get("images_no_alt") or 0) > 0)
    no_meta = sum(1 for r in valid if not r.get("meta_description"))
    no_can = sum(1 for r in valid if not r.get("has_canonical"))
    print("🚨 مشکلات سئو:")
    print(f"   تصاویر بدون alt: {no_alt} صفحه")
    print(f"   بدون متا-توضیح: {no_meta} صفحه")
    print(f"   بدون canonical: {no_can} صفحه")


if __name__ == "__main__":
    import sys
    p = sys.argv[1] if len(sys.argv) > 1 else "out/analysis_https___go2tr.com.xlsx"
    analyze(load(p))
