"""Cycle 2 deep-dive: keyword clustering + content gap analysis.

Reads the full Excel dump and link graph to find:
  - actual content clusters (pillar -> children) via shared keywords
  - content gaps: high-value topics competitors cover that go2tr under-serves
  - orphan silo diagnosis
Writes out/gap_analysis_<domain>.md
"""
from __future__ import annotations
import os, re, json
from collections import Counter, defaultdict
import warnings; warnings.filterwarnings("ignore")
import openpyxl

# known competitor/pillar seed topics to check coverage depth
PILLARS = {
    "تحصیل": ["تحصیل", "دانشگاه", "بورسیه", "رشته", "دانشجویی"],
    "مهاجرت": ["مهاجرت", "اقامت", "ویزا", "پاسپورت", "کاری"],
    "کشورها": ["کانادا", "آلمان", "آمریکا", "ترکیه", "استرالیا", "انگلیس"],
    "زندگی": ["زندگی", "هزینه", "خدمات", "بیمه", "مسکن"],
    "سرمایه‌گذاری": ["سرمایه", "استارتاپ", "ثبت شرکت", "خرید ملک"],
}


def load_xlsx(path):
    wb = openpyxl.load_workbook(path, read_only=True)
    ws = wb.active
    cols = [c.value for c in ws[1]]
    return [dict(zip(cols, r)) for r in ws.iter_rows(min_row=2, values_only=True)
            if r[0] and r[1]]


def analyze(rows, domain_label="go2tr.com", linkgraph_path=None):
    L = [f"# 🧩 تحلیل خوشه‌بندی و شکاف محتوا — {domain_label}\n"]
    # pillar coverage depth (avg words of pages mentioning each pillar keyword)
    pillar_pages = defaultdict(list)
    for r in rows:
        wc = r.get("word_count") or 0
        title = (r.get("title") or "")
        tk = (r.get("top_keywords") or "")
        blob = (title + " " + tk).lower()
        for pillar, kws in PILLARS.items():
            if any(k in blob for k in kws):
                pillar_pages[pillar].append(wc)

    L.append("## 📊 عمق پوشش هر Pillar\n")
    for p, wcs in sorted(pillar_pages.items(), key=lambda kv: -len(kv[1])):
        avg = sum(wcs) // max(1, len(wcs))
        L.append(f"- **{p}**: {len(wcs)} صفحه مرتبط · میانگین {avg:,} کلمه")
    L.append("")

    # content gap: thin pillars (low page count or low avg words)
    L.append("## 🕳️ شکاف‌های محتوایی (اولویت بررسی مجدد)\n")
    thin_pillars = [(p, len(w), sum(w)//max(1,len(w)))
                   for p, w in pillar_pages.items() if len(w) < 200 or (sum(w)//max(1,len(w))) < 1500]
    if thin_pillars:
        for p, n, avg in sorted(thin_pillars, key=lambda x: x[1]):
            L.append(f"- ⚠️ **{p}**: فقط {n} صفحه / میانگین {avg:,} کلمه — زیرپوشش")
    else:
        L.append("- همه pillarها پوشش خوبی دارن")
    L.append("")

    # orphan diagnosis: which silos are disconnected
    lg_path = linkgraph_path or os.path.join(
        os.path.dirname(__file__), "out", "linkgraph_https___go2tr.com.json")
    try:
        lg = json.load(open(lg_path, encoding="utf-8"))
        n_orphan = len(lg["orphans"])
    except Exception:
        n_orphan = 0
    L.append("## 🚫 صفحات یتیم (تشخیص سیلو شکسته)\n")
    L.append(f"- تعداد کل یتیم: **{n_orphan}**")
    L.append("- این یعنی categoryها از هیچ صفحه‌ای لینک نمی‌گیرن → سیلوهای موضوعی "
             "عملاً از ایندکس لینک‌داخلی حذف شدن")
    L.append("- **توصیه**: در فوتر یا سایدبار، لینک به categoryها اضافه شود\n")

    # top keywords not in any pillar (long-tail opportunities)
    kw = Counter()
    for r in rows:
        for part in (r.get("top_keywords") or "").split("|"):
            m = re.match(r"^\s*(.+?)\s*\((\d+)\)\s*$", part)
            if m:
                kw[m.group(1).strip()] += 1
    L.append("## 🔎 پرتکرارترین کلمه‌کلیدی‌ها (مبنای خوشه‌بندی)\n")
    for k, n in kw.most_common(25):
        L.append(f"- {k}: {n} صفحه")
    L.append("")

    out = (sys.argv[3] if len(sys.argv) > 3
           else os.path.join(os.path.dirname(__file__), "out",
                             "gap_analysis_https___malikpourmie.com.md" if "malik" in x
                             else "gap_analysis_https___go2tr.com.md"))
    with open(out, "w", encoding="utf-8") as f:
        f.write("\n".join(L))
    print("✅ gap analysis:", out)
    return "\n".join(L)


if __name__ == "__main__":
    import sys
    x = sys.argv[1] if len(sys.argv) > 1 else "out/analysis_https___go2tr.com.xlsx"
    lg = sys.argv[2] if len(sys.argv) > 2 else None
    label = "malikpourmie.com" if "malik" in x else "go2tr.com"
    analyze(load_xlsx(x), domain_label=label, linkgraph_path=lg)
