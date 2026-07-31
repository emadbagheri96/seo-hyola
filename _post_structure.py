import warnings; warnings.filterwarnings("ignore")
import openpyxl, re, sys, json
PATH = sys.argv[1]
N = int(sys.argv[2]) if len(sys.argv)>2 else 5
wb = openpyxl.load_workbook(PATH, read_only=True)
ws = wb.active
rows = list(ws.iter_rows(min_row=2, values_only=True))
cols = [c.value for c in ws[1]]
# pick posts with real body + many H2
cands = []
for r in rows:
    d = dict(zip(cols, r))
    if not d.get("title"): continue
    wc = d.get("word_count") or 0
    h2 = d.get("h2_count") or 0
    if wc > 2000 and h2 >= 10:
        cands.append(d)
# sort by word count
cands.sort(key=lambda d: -(d.get("word_count") or 0))
print(f"=== {N} best-structured posts (real H2 count) ===\n")
for d in cands[:N]:
    print(f"📄 {d.get('title')}")
    print(f"   URL: {d.get('url')}")
    print(f"   words={d.get('word_count')} | h2={d.get('h2_count')} | h3={d.get('h3_count')} | img={d.get('images')} | int_links={d.get('internal_links')}")
    print(f"   schema: {d.get('schema_types')}")
    print(f"   meta: {str(d.get('meta_description'))[:130]}")
    print()
