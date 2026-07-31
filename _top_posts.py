import warnings; warnings.filterwarnings("ignore")
import openpyxl, sys
PATH = sys.argv[1]
N = int(sys.argv[2]) if len(sys.argv) > 2 else 6
wb = openpyxl.load_workbook(PATH, read_only=True)
ws = wb.active
rows = list(ws.iter_rows(min_row=2, values_only=True))
cols = [c.value for c in ws[1]]
# top posts by inbound
best = []
for r in rows:
    d = dict(zip(cols, r))
    if not d.get("title"): continue
    best.append((d.get("inbound_links") or 0, d.get("word_count") or 0, d.get("title"), d.get("url"), d.get("h2_count") or 0, d.get("top_keywords")))
best.sort(reverse=True)
print(f"=== TOP {N} by inbound links ===")
for ib, wc, t, u, h2, kw in best[:N]:
    print(f"\n🔗 {ib} inbound | {wc} w | {h2} h2")
    print(f"   {t}")
    print(f"   {u}")
    print(f"   kw: {str(kw)[:120]}")
