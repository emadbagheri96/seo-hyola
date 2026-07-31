import openpyxl, os, sys
base="/root/seo-hyola/out"
targets=[("arianaabroad.com","analysis_arianaabroad.com.xlsx"),
         ("binastudy.com","analysis_binastudy.com.xlsx"),
         ("vanrosh.com","analysis_vanrosh.com.xlsx"),
         ("miejobs.com","analysis_miejobs.com.xlsx")]
for site,fn in targets:
    p=os.path.join(base,fn)
    if not os.path.exists(p):
        print(site,"NO XLSX"); continue
    wb=openpyxl.load_workbook(p, read_only=True)
    ws=wb.active
    headers=[c.value for c in ws[1]]
    urlcol=None
    for i,h in enumerate(headers):
        if h and 'url' in str(h).lower(): urlcol=i; break
    urls=[]; n=0
    for row in ws.iter_rows(min_row=2, values_only=True):
        if urlcol is not None and row[urlcol]:
            urls.append(row[urlcol]); n+=1
    print(f"{site}: urlcol={urlcol} total_urls={n}")
    if urls: print("   e.g.:", urls[0])
    wb.close()
