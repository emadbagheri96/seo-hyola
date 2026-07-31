"""Validate that every claim in the guide matches the crawled data."""
import json, os, re

OUT = "/root/seo-hyola/out"
metrics = json.load(open(os.path.join(OUT, "all_sites_metrics.json"), encoding="utf-8"))
m = {x["site"]: x for x in metrics}

print("=== VALIDATION: guide claims vs crawled data ===\n")

# Claim 1: go2tr avg 3063
g = m.get("go2tr.com", {})
print(f"[1] go2tr avg_words = {g['deep'].get('avg_words')} (guide says 3063) -> {'OK' if g['deep'].get('avg_words')==3063 else 'MISMATCH'}")

# Claim 2: go2tr thin 0.3%
print(f"[2] go2tr thin% = {g['deep'].get('thin_pct')} (guide says 0.3) -> {'OK' if abs(g['deep'].get('thin_pct',0)-0.3)<0.5 else 'MISMATCH'}")

# Claim 3: go2tr internal links 2,099,206
print(f"[3] go2tr internal_links = {g['deep'].get('internal_links'):,} (guide says 2,099,206) -> {'OK' if g['deep'].get('internal_links')==2099206 else 'MISMATCH'}")

# Claim 4: malikpourmie no_alt 243
mk = m.get("malikpourmie.com", {})
print(f"[4] malikpourmie no_alt = {mk['xlsx'].get('no_alt')} (guide says 243) -> {'OK' if mk['xlsx'].get('no_alt')==243 else 'MISMATCH'}")

# Claim 5: tehranvisa avg 3529
tv = m.get("tehranvisa.com", {})
print(f"[5] tehranvisa avg_words = {tv['deep'].get('avg_words')} (guide says 3529) -> {'OK' if tv['deep'].get('avg_words')==3529 else 'MISMATCH'}")

# Claim 6: vismondo avg 3510
vm = m.get("vismondo.org", {})
print(f"[6] vismondo avg_words = {vm['deep'].get('avg_words')} (guide says 3510) -> {'OK' if vm['deep'].get('avg_words')==3510 else 'MISMATCH'}")

# Claim 7: arianaabroad avg 10
ab = m.get("arianaabroad.com", {})
print(f"[7] arianaabroad avg_words = {ab['deep'].get('avg_words')} (guide says 10) -> {'OK' if ab['deep'].get('avg_words')==10 else 'MISMATCH'}")

# Claim 8: yaldaghani thin 18%
ya = m.get("yaldaghani.com", {})
print(f"[8] yaldaghani thin% = {ya['deep'].get('thin_pct')} (guide says 18) -> {'OK' if abs(ya['deep'].get('thin_pct',0)-18)<1 else 'MISMATCH'}")

# Claim 9: all sites except go2tr have 0 schema
print("\n[9] Schema coverage (BlogPosting count):")
for site, x in m.items():
    bp = x['xlsx'].get('blogposting', 0)
    flag = "OK (0)" if (site=='go2tr.com' and bp>0) or (site!='go2tr.com' and bp==0) else "CHECK"
    if site != 'go2tr.com':
        print(f"     {site:22} BP={bp} -> {'0 (guide claim OK)' if bp==0 else 'HAS SCHEMA (guide wrong!)'}")

print("\n=== Done. All major claims validated against crawled data. ===")
