"""Step 2 — crawl a domain: locate sitemaps, fetch pages, extract on-page metrics."""
from __future__ import annotations
import re
import xml.etree.ElementTree as ET
from collections import defaultdict
from urllib.parse import urlparse, urljoin
from bs4 import BeautifulSoup
from config import Config
from httpx_util import fetch

COMMON_SITEMAPS = [
    "/sitemap.xml", "/sitemap_index.xml", "/sitemap-index.xml",
    "/sitemap.php", "/sitemap/sitemap.xml", "/wp-sitemap.xml",
]


def find_sitemaps(root: str, cfg: Config) -> list[str]:
    """Return list of sitemap URLs (handles sitemap index nesting)."""
    found = set()
    robots_url = root.rstrip("/") + "/robots.txt"
    text, _, _ = fetch(robots_url, cfg)
    if text:
        for m in re.findall(r"(?i)Sitemap:\s*(\S+)", text):
            found.add(m.strip())
    for cand in COMMON_SITEMAPS:
        url = root.rstrip("/") + cand
        text, st, _ = fetch(url, cfg)
        if st == 200 and ("<urlset" in text or "<sitemapindex" in text or "<url" in text):
            found.add(url)
    # expand any sitemap-index entries
    expanded = set(found)
    for sm in list(found):
        _expand_index(sm, expanded, cfg)
    return sorted(expanded)


def _expand_index(sm_url: str, sink: set, cfg: Config):
    text, _, _ = fetch(sm_url, cfg)
    if not text:
        return
    if "<sitemapindex" in text:
        for loc in re.findall(r"<loc>(.*?)</loc>", text, re.S):
            loc = loc.strip()
            if loc and loc not in sink:
                sink.add(loc)
                _expand_index(loc, sink, cfg)


def parse_sitemap_urls(sm_url: str, cfg: Config) -> list[str]:
    """Return page URLs listed in a (non-index) sitemap."""
    text, _, _ = fetch(sm_url, cfg)
    if not text:
        return []
    urls = re.findall(r"<loc>(.*?)</loc>", text, re.S)
    return [u.strip() for u in urls if u.strip()]


def extract_metrics(url: str, cfg: Config) -> dict:
    """Fetch a page and pull on-page SEO metrics."""
    text, st, final = fetch(url, cfg)
    if st != 200 or not text:
        return {"url": url, "ok": False, "status": st}
    soup = BeautifulSoup(text, "lxml")
    # strip boilerplate + non-content tags
    for tag in soup(["script", "style", "noscript", "nav", "footer",
                     "header", "aside", "form", "svg", "iframe"]):
        tag.decompose()
    # remove elements that are clearly chrome (menus/comments/cookies)
    for cls in soup.find_all(class_=re.compile(
            r"(menu|footer|header|sidebar|comment|cookie|nav|widget|crumbs|breadcrumb)",
            re.I)):
        cls.decompose()
    # strip Gutenberg / HTML comments left in body text
    for c in soup.find_all(string=lambda s: isinstance(s, str) and s.strip().startswith("<!--")):
        c.extract()
    # title
    title = soup.title.get_text(strip=True) if soup.title else ""
    # meta description
    meta_desc = ""
    m = soup.find("meta", attrs={"name": "description"}) or soup.find(
        "meta", attrs={"property": "og:description"}
    )
    if m and m.get("content"):
        meta_desc = m["content"].strip()
    # headings
    h1 = [h.get_text(strip=True) for h in soup.find_all("h1")][:3]
    h2 = [h.get_text(strip=True) for h in soup.find_all("h2")][:10]
    h3 = [h.get_text(strip=True) for h in soup.find_all("h3")][:10]
    # body text + word count
    body = soup.get_text(" ", strip=True)
    word_count = len(re.findall(r"\S+", body))
    # canonical + hreflang
    canon = ""
    c = soup.find("link", attrs={"rel": "canonical"})
    if c and c.get("href"):
        canon = c["href"]
    # links
    base = urlparse(final)
    internal, external = 0, 0
    for a in soup.find_all("a", href=True):
        href = a["href"]
        if not href or href.startswith("#") or href.startswith("mailto:") or href.startswith("tel:"):
            continue
        net = urlparse(urljoin(final, href)).netloc.lower()
        if net == base.netloc or net == "www." + base.netloc or ("www." + net) == base.netloc:
            internal += 1
        else:
            external += 1
    # images — only count real <img> with an actual src (skip data: URIs / svg icons
    # which inflate the "missing alt" count and aren't meaningful SEO content)
    imgs = soup.find_all("img")
    real_imgs = []
    for i in imgs:
        src = i.get("src") or ""
        if src.startswith("data:") or src.endswith(".svg"):
            continue
        real_imgs.append(i)
    imgs_no_alt = sum(1 for i in real_imgs
                      if not (i.get("alt") and i.get("alt").strip()))
    n_imgs = len(real_imgs)
    # publish date
    date = _find_date(soup, text)
    # lang
    html_tag = soup.find("html")
    lang = (html_tag.get("lang") if html_tag else "") or ""
    return {
        "url": final, "ok": True, "status": st,
        "title": title, "title_len": len(title),
        "meta_desc": meta_desc, "meta_desc_len": len(meta_desc),
        "h1": h1, "h2": h2, "h3": h3,
        "word_count": word_count, "canonical": canon,
        "internal_links": internal, "external_links": external,
        "images": n_imgs, "images_no_alt": imgs_no_alt,
        "date": date, "lang": lang, "body": body,
    }


def _find_date(soup, text: str):
    # JSON-LD datePublished
    for script in soup.find_all("script", type="application/ld+json"):
        v = script.get_text()
        m = re.search(r'"(datePublished|dateCreated|dateModified)"\s*:\s*"([^"]+)', v)
        if m:
            return m.group(2)[:10]
    # common meta
    for prop in ("article:published_time", "date", "publishdate", "pubdate"):
        m = soup.find("meta", attrs={"property": prop}) or soup.find("meta", attrs={"name": prop})
        if m and m.get("content"):
            return m["content"][:10]
    # fallback: first YYYY-MM-DD / YYYY/MM/DD in text
    m = re.search(r"(20\d{2}[-/]\d{2}[-/]\d{2})", text or "")
    return m.group(1).replace("/", "-") if m else None


def crawl_domain(root: str, cfg: Config) -> dict:
    """Full crawl of one domain. Returns structured dict."""
    sitemaps = find_sitemaps(root, cfg)
    urls: list[str] = []
    for sm in sitemaps:
        urls.extend(parse_sitemap_urls(sm, cfg))
    # dedupe, keep order
    seen, uniq = set(), []
    for u in urls:
        if u not in seen:
            seen.add(u); uniq.append(u)
    urls = uniq[: cfg.max_pages_per_site]
    pages = []
    for u in urls:
        pages.append(extract_metrics(u, cfg))
    ok = [p for p in pages if p.get("ok")]
    # path tree
    paths = defaultdict(int)
    for p in ok:
        path = urlparse(p["url"]).path.rstrip("/") or "/"
        depth = len([x for x in path.split("/") if x])
        paths[depth] += 1
    return {
        "root": root, "sitemaps": sitemaps, "n_sitemap_urls": len(urls),
        "n_ok": len(ok), "pages": ok, "path_depth_hist": dict(paths),
    }
