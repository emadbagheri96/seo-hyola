import warnings; warnings.filterwarnings("ignore")
import openpyxl, sys, json
PATH = sys.argv[1]
wb = openpyxl.load_workbook(PATH, read_only=True)
ws = wb.active
rows = list(ws.iter_rows(min_row=2, values_only=True))
cols = [c.value for c in ws[1]]
print("TOTAL:", len(rows))
# distribution of content_type
from collections import Counter
ct = Counter(dict(zip(cols, r)).get("content_type") for r in rows)
print("content_type dist:", dict(ct))
# avg words by type
for t in ct:
    wcs = [dict(zip(cols,r)).get("word_count") or 0 for r in rows if dict(zip(cols,r)).get("content_type")==t]
    print(f"  {t}: n={len(wcs)} avg={sum(wcs)//max(1,len(wcs))} max={max(wcs) if wcs else 0}")
# schema coverage
schema_ct = Counter()
for r in rows:
    d = dict(zip(cols, r))
    sch = d.get("schema_types") or ""
    if "BlogPosting" in sch: schema_ct["BlogPosting"]+=1
    if "FAQPage" in sch: schema_ct["FAQPage"]+=1
    if "BreadcrumbList" in sch: schema_ct["BreadcrumbList"]+=1
    if not sch: schema_ct["NONE"]+=1
print("schema:", dict(schema_ct))
# meta desc coverage
meta_ok = sum(1 for r in rows if 70 <= (len(d.get("meta_description") or "") if (d:=dict(zip(cols,r))).get("meta_description") else 0) <= 160)
print(f"meta 70-160: {meta_ok}/{len(rows)}")
# H2 coverage
h2_ok = sum(1 for r in rows if (dict(zip(cols,r)).get("h2_count") or 0) >= 5)
print(f"h2>=5: {h2_ok}/{len(rows)}")
# images alt
no_alt = sum(1 for r in rows if (dict(zip(cols,r)).get("images_no_alt") or 0) > 0)
print(f"pages w/ img missing alt: {no_alt}")
# canonical
can = sum(1 for r in rows if dict(zip(cols,r)).get("has_canonical"))
print(f"has canonical: {can}/{len(rows)}")
# avg internal / external
inb = [dict(zip(cols,r)).get("internal_links") or 0 for r in rows]
ext = [dict(zip(cols,r)).get("external_links") or 0 for r in rows]
print(f"avg internal: {sum(inb)//max(1,len(inb))} | avg external: {sum(ext)//max(1,len(ext))}")
