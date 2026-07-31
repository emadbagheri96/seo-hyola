"""Read EVERY post/page of a WordPress site from its sitemap and dump a rich
Excel workbook for deep SEO analysis.

Columns per row:
  url, title, meta_description, h1, publish_date, modified_date,
  content_type, word_count, char_count, headings_h2, headings_h3,
  internal_links, external_links, images, images_no_alt, has_canonical,
  is_indexable, lang, og_type, schema_types, top_keywords,
  inbound_internal_links (filled in 2nd pass)
"""
from __future__ import annotations
import os, re, json, time
import warnings; warnings.filterwarnings("ignore")
from urllib.parse import urlparse, urljoin

from bs4 import BeautifulSoup
from config import get_config
from httpx_util import fetch
from crawl import find_sitemaps, parse_sitemap_urls, _find_date
from analyze import page_keywords

try:
    import openpyxl
    from openpyxl.styles import Font, Alignment, PatternFill
    _HAS_XLSX = True
except Exception:
    _HAS_XLSX = False


def classify(url: str) -> str:
    sm = urlparse(url)
    low = sm.path.lower()
    last = sm.path.rstrip("/").split("/")[-1]
    if "/mag/" in low:
        return "mag"
    if any(seg in low.split("/") for seg in ("category", "tag", "country", "local")):
        return "taxonomy"
    if re.search(r"/\d{4}/\d{2}/", low):
        return "post"
    if "/study/" in low or "/spain/" in low or "/uae/" in low:
        return "post"
    if last in ("", "index"):
        return "home"
    return "page_or_post"


JSBLOCK = re.compile(r"(menu|footer|header|sidebar|comment|cookie|breadcrumb|"
                     r"wp-block-navigation|wp-block-comment|wp-block-latest|"
                     r"wp-block-archives|wp-block-categories|wp-block-tag)", re.I)


def extract(url: str, cfg) -> dict:
    text, st, final = fetch(url, cfg)
    if st != 200 or not text:
        return {"url": url, "ok": False, "status": st}
    soup = BeautifulSoup(text, "lxml")
    for tag in soup(["script", "style", "noscript", "nav", "footer",
                     "header", "aside", "form", "svg", "iframe"]):
        tag.decompose()
    for cls in soup.find_all(class_=JSBLOCK):
        cls.decompose()
    for c in soup.find_all(string=lambda s: isinstance(s, str) and s.strip().startswith("<!--")):
        c.extract()

    title = soup.title.get_text(strip=True) if soup.title else ""
    meta = ""
    m = soup.find("meta", attrs={"name": "description"}) or soup.find("meta", attrs={"property": "og:description"})
    if m and m.get("content"):
        meta = m["content"].strip()
    h1 = [h.get_text(strip=True) for h in soup.find_all("h1")][:3]
    h2 = [h.get_text(strip=True) for h in soup.find_all("h2")]
    h3 = [h.get_text(strip=True) for h in soup.find_all("h3")]
    body = soup.get_text(" ", strip=True)
    wc = len(re.findall(r"\S+", body))

    # canonical + robots
    canon = ""
    c = soup.find("link", attrs={"rel": "canonical"})
    if c and c.get("href"):
        canon = c["href"]
    robots = ""
    rb = soup.find("meta", attrs={"name": "robots"})
    if rb and rb.get("content"):
        robots = rb["content"].lower()
    indexable = "noindex" not in robots

    # links
    base = urlparse(final)
    internal = external = 0
    for a in soup.find_all("a", href=True):
        href = a["href"]
        if not href or href.startswith(("#", "mailto:", "tel:", "javascript:")):
            continue
        net = urlparse(urljoin(final, href)).netloc.lower()
        net = net[4:] if net.startswith("www.") else net
        bn = base.netloc.lower()[4:] if base.netloc.lower().startswith("www.") else base.netloc.lower()
        if net == bn or net == "www." + bn:
            internal += 1
        elif net:
            external += 1

    # images
    imgs = soup.find_all("img")
    real = [i for i in imgs if not (i.get("src") or "").startswith("data:")]
    no_alt = sum(1 for i in real if not (i.get("alt") and i.get("alt").strip()))

    # OG type
    og = soup.find("meta", attrs={"property": "og:type"})
    og_type = og.get("content", "") if og else ""

    # JSON-LD schema types (all of them, not just first 5)
    schema = []
    for sc in soup.find_all("script", type="application/ld+json"):
        v = sc.get_text()
        for t in re.findall(r'"@type"\s*:\s*"?([A-Za-z]+)', v):
            schema.append(t)
    schema = list(dict.fromkeys(schema))

    # dates
    pub = _find_date(soup, text)
    mod = None
    for prop in ("article:modified_time",):
        mm = soup.find("meta", attrs={"property": prop}) or soup.find("meta", attrs={"name": prop})
        if mm and mm.get("content"):
            mod = mm["content"][:10]
    if not mod:
        m2 = re.search(r'"(dateModified)"\s*:\s*"([^"]+)', text or "")
        if m2:
            mod = m2.group(2)[:10]

    html_tag = soup.find("html")
    lang = html_tag.get("lang", "") if html_tag else ""

    # top keywords (Persian-aware, reuse SEO-Hyola extractor)
    try:
        kw = page_keywords({"title": title, "h1": h1, "h2": h2,
                            "h3": h3, "meta_desc": meta, "body": body}, top=8)
        top_kw = " | ".join(f"{k} ({int(s)})" for k, s in kw)
    except Exception:
        top_kw = ""

    # estimated reading time (Persian ~200 wpm)
    read_min = round(wc / 200, 1) if wc else 0

    return {
        "url": final, "ok": True, "status": st,
        "title": title, "meta": meta, "h1": " | ".join(h1),
        "pub": pub or "", "mod": mod or "",
        "ctype": classify(url), "wc": wc, "chars": len(body),
        "h2": len(h2), "h3": len(h3),
        "internal": internal, "external": external,
        "imgs": len(real), "no_alt": no_alt,
        "canon": canon, "indexable": indexable, "lang": lang,
        "og": og_type, "schema": ", ".join(schema[:5]),
        "top_keywords": top_kw, "read_min": read_min,
    }


# ---------------------------------------------------------------------------
# Inbound link graph (2nd pass): count how many times each URL is linked from
# the others. Cheap signal of on-site importance.
# ---------------------------------------------------------------------------
def build_inbound(urls: list[str], cfg) -> dict:
    base_host = urlparse(urls[0]).netloc.lower()
    inbound = {u: 0 for u in urls}
    for i, src in enumerate(urls):
        text, st, _ = fetch(src, cfg)
        if st != 200 or not text:
            continue
        soup = BeautifulSoup(text, "lxml")
        for a in soup.find_all("a", href=True):
            href = a["href"]
            if not href or href.startswith(("#", "mailto:", "tel:")):
                continue
            dest = urljoin(src, href)
            dest = dest.split("#")[0].rstrip("/")
            src_norm = src.split("#")[0].rstrip("/")
            if dest in inbound and dest != src_norm:
                inbound[dest] += 1
        if (i + 1) % 200 == 0:
            print(f"   inbound pass: {i+1}/{len(urls)}")
    return inbound


def run(domain: str, sample: int = 0):
    root = domain if domain.startswith("http") else "https://" + domain
    cfg = get_config()
    sms = find_sitemaps(root, cfg)
    urls = []
    for sm in sms:
        urls.extend(parse_sitemap_urls(sm, cfg))
    seen, uniq = set(), []
    for u in urls:
        if u not in seen:
            seen.add(u); uniq.append(u)
    if sample:
        uniq = uniq[:sample]
    print(f"== خزیدن {len(uniq)} صفحه از {root}")

    rows = []
    for i, u in enumerate(uniq, 1):
        r = extract(u, cfg)
        rows.append(r)
        if i % 50 == 0:
            print(f"   {i}/{len(uniq)} — {r.get('title','')[:40]}")
    return rows, uniq, cfg, root


def to_excel(rows, cfg, root, path=None):
    if not _HAS_XLSX:
        raise RuntimeError("openpyxl not installed")
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Pages"
    cols = ["url", "title", "meta_description", "h1", "publish_date",
            "modified_date", "content_type", "word_count", "char_count",
            "h2_count", "h3_count", "internal_links", "external_links",
            "images", "images_no_alt", "has_canonical", "indexable",
            "lang", "og_type", "schema_types", "top_keywords",
            "reading_time_min", "inbound_links"]
    ws.append(cols)
    hdr_fill = PatternFill("solid", fgColor="1A2A4F")
    hdr_font = Font(bold=True, color="FFFFFF")
    for c in range(1, len(cols) + 1):
        ws.cell(1, c).fill = hdr_fill
        ws.cell(1, c).font = hdr_font
        ws.cell(1, c).alignment = Alignment(vertical="center")
    for r in rows:
        ws.append([
            r.get("url", ""), r.get("title", ""), r.get("meta", ""),
            r.get("h1", ""), r.get("pub", ""), r.get("mod", ""),
            r.get("ctype", ""), r.get("wc", 0), r.get("chars", 0),
            r.get("h2", 0), r.get("h3", 0), r.get("internal", 0),
            r.get("external", 0), r.get("imgs", 0), r.get("no_alt", 0),
            bool(r.get("canon")), r.get("indexable", True),
            r.get("lang", ""), r.get("og", ""), r.get("schema", ""),
            r.get("top_keywords", ""), r.get("read_min", 0),
            r.get("inbound", 0),
        ])
    # widths
    for c in range(1, len(cols) + 1):
        letter = openpyxl.utils.get_column_letter(c)
        if c == 1:
            ws.column_dimensions[letter].width = 45
        elif c in (2, 4):
            ws.column_dimensions[letter].width = 22
        elif cols[c-1] == "top_keywords":
            ws.column_dimensions[letter].width = 40
        else:
            ws.column_dimensions[letter].width = 14
    ws.freeze_panes = "A2"
    os.makedirs(cfg.output_dir, exist_ok=True)
    safe = re.sub(r"[^a-z0-9.]", "_", root)
    path = path or os.path.join(cfg.output_dir, f"analysis_{safe}.xlsx")
    wb.save(path)
    return path


if __name__ == "__main__":
    import sys
    dom = sys.argv[1] if len(sys.argv) > 1 else "go2tr.com"
    samp = int(sys.argv[2]) if len(sys.argv) > 2 else 50
    rows, uniq, cfg, root = run(dom, sample=samp)
    path = to_excel(rows, cfg, root)
    print("✅ Excel:", path)
    print("نمونه ردیف:", json.dumps(rows[0], ensure_ascii=False)[:300])
