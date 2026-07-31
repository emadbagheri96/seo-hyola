"""Re-extract ONLY schema_types from cache using fast regex (no BS4).

Reads existing Excel, pulls JSON-LD @type values straight from cached HTML
via regex, rewrites the schema_types column in-place.
"""
from __future__ import annotations
import warnings; warnings.filterwarnings("ignore")
import openpyxl, re
from config import get_config
from httpx_util import fetch

PATH = "out/analysis_https___go2tr.com.xlsx"
LD = re.compile(r'<script[^>]+application/ld\+json[^>]*>(.*?)</script>', re.S | re.I)
TYPES = re.compile(r'"@type"\s*:\s*"?([A-Za-z]+)')


def main():
    cfg = get_config()
    wb = openpyxl.load_workbook(PATH)
    ws = wb.active
    cols = [c.value for c in ws[1]]
    si, ui = cols.index("schema_types"), cols.index("url")
    n = 0
    for row in ws.iter_rows(min_row=2):
        url = row[ui].value
        if not url:
            continue
        text, st, _ = fetch(url, cfg)
        if st != 200 or not text:
            continue
        types = []
        for blk in LD.findall(text):
            for t in TYPES.findall(blk):
                if t not in types:
                    types.append(t)
        row[si].value = ", ".join(types[:12])
        n += 1
        if n % 1000 == 0:
            print(f"  re-extracted {n}")
    wb.save(PATH)
    print(f"✅ schema_types بازنویسی شد برای {n} صفحه -> {PATH}")


if __name__ == "__main__":
    main()
