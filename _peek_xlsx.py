import warnings; warnings.filterwarnings("ignore")
import openpyxl, re, sys
PATH = sys.argv[1] if len(sys.argv) > 1 else "/root/seo-hyola/out/analysis_https___go2tr.com.xlsx"
wb = openpyxl.load_workbook(PATH, read_only=True)
ws = wb.active
rows = list(ws.iter_rows(min_row=2, values_only=True))
cols = [c.value for c in ws[1]]
print("COLS:", cols[:25])
print("TOTAL ROWS:", len(rows))
best = []
for r in rows:
    d = dict(zip(cols, r))
    wc = d.get("word_count") or 0
    ctype = d.get("content_type")
    h2 = d.get("h2_count") or 0
    if ctype in ("post","mag") and wc > 1500 and h2 >= 8:
        best.append((wc, h2, d.get("title"), d.get("url"), d.get("meta_description"), d.get("schema_types"), d.get("top_keywords")))
best.sort(reverse=True)
print("\nTop real posts (wc, h2, title):")
for wc,h2,t,u,m,s,k in best[:10]:
    print(f"  {wc:6} w | {h2:3} h2 | {str(t)[:50]}")
    print(f"        url: {u}")
    print(f"        meta: {str(m)[:90]}")
    print(f"        schema: {s}")
    print(f"        kw: {str(k)[:90]}")
