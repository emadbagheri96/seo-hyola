"""Step 3 — Persian-aware keyword extraction (hazm) with position weighting."""
from __future__ import annotations
import re
from collections import Counter, defaultdict
from config import Config
from crawl import crawl_domain

try:
    from hazm import Normalizer, WordTokenizer, stopwords_list
    _NORMALIZER = Normalizer()
    _TOKENIZER = WordTokenizer()
    _STOPS = set(stopwords_list())
    _HAS_HAZM = True
except Exception:
    _HAS_HAZM = False
    _STOPS = set()

# a few extra Persian stopwords hazm may miss
_EXTRA_STOPS = {
    "از","به","در","که","با","برای","این","آن","یک","تا","و","یا","نیز","هر","بر","بین",
    "را","آنها","ما","شما","او","آنان","خود","هم","چه","چون","اگر","اما","ولی","زیرا",
    "پس","بعد","قبل","نزدیک","دور","بالا","پایین","همه","بعضی","هیچ","چیزی","کسی",
}


def _norm(t: str) -> str:
    if _HAS_HAZM:
        return _NORMALIZER.normalize(t)
    return t


def _tokens(text: str) -> list[str]:
    text = _norm(text)
    if _HAS_HAZM:
        toks = _TOKENIZER.tokenize(text)
    else:
        toks = re.findall(r"[\w\u0600-\u06FF]+", text)
    out = []
    for t in toks:
        t = t.strip(".,؛:؟!()[]{}«»\"' \t\n")
        if not t:
            continue
        if t in _STOPS or t in _EXTRA_STOPS:
            continue
        if len(t) < 2:
            continue
        if re.fullmatch(r"[\d۰-۹]+", t):
            continue
        # drop url-ish tokens and pure-latin single letters
        if re.search(r"(https?|www|\.com|\.co|\.ir|\.net|go2tr|wp|plugins|src|href|%|٪)", t, re.I):
            continue
        # lowercase latin so brand blocklist matches ("GO" == "go")
        t = t.lower() if re.search(r"[a-zA-Z]", t) else t
        # drop too-short latin tokens (mp, tv, go, api, ...)
        if re.search(r"[a-zA-Z]", t) and len(t) < 3:
            continue
        out.append(t)
    return out


# tokens that should never survive as a keyword (boilerplate / theme names)
_TOKEN_BLOCK = {
    "go", "tr", "com", "https", "www", "src", "href", "wp", "plugins", "cookie",
    "سایت", "صفحه", "ورود", "خروج", "ثبت", "نام", "ایمیل", "کاربر", "نام‌کاربری",
    "رمز", "عبور", "عضویت", "درباره", "تماس", "با", "ما", "منو", "فوتر", "هدر",
    "کپی", "رایت", "نسخه", "نسخهٔ", "نمایش", "مشاهده", "بیشتر", "ادامه", "لینک", "blocks", "block", "build",
    "sources", "images", "png", "qouts", "call", "action", "widget", "theme",
    "font", "css", "js", "assets", "uploads", "tr-blocks",
    # Persian low-value / brand-noise tokens
    "سال", "خاطره", "شادی", "ادیسه", "go", "tr", "go2tr", "موسسه", "مشاور",
    "همراه", "اینجا", "همین", "اکنون", "امروز", "دیروز",
    # latin brand / technical noise
    "webp", "cloud", "tv", "videos", "malekpour", "malikpour", "video",
    "png", "jpg", "jpeg", "gif", "pdf", "php", "html", "json", "api",
    "yes", "no", "ok", "mr", "dr", "com", "org", "net", "ir", "co",
}


def _is_junk(kw: str) -> bool:
    parts = kw.split()
    if all(p in _TOKEN_BLOCK for p in parts):
        return True
    if any(p in _TOKEN_BLOCK for p in parts):
        return True
    # time stamps like ۰۰:۰۰ / 12:30
    if re.fullmatch(r"[۰-۹\d]+:[۰-۹\d]+", kw):
        return True
    # digit+latin mixes like "۰۰:۰۰ malikpourmie"
    if re.search(r"[۰-۹\d]", kw) and re.search(r"[a-zA-Z]", kw) and " " in kw:
        return True
    # hyphenated latin theme junk (call-to-action, tr-blocks, wp-xxx)
    if re.search(r"-", kw) and re.search(r"[a-zA-Z]", kw):
        return True
    # a 2-gram that mixes persian + bare latin is noise (e.g. "مصنوعی chatgpt")
    if " " in kw:
        has_fa = any(re.search(r"[\u0600-\u06FF]", p) for p in parts)
        has_la = any(re.search(r"[a-zA-Z]", p) for p in parts)
        if has_fa and has_la:
            return True
        # both-fa bigrams that contain any block word already handled above
    return False


def _ngrams(toks: list[str], n: int) -> list[str]:
    grams = []
    for i in range(len(toks) - n + 1):
        grams.append(" ".join(toks[i:i + n]))
    return grams


def page_keywords(page: dict, top: int = 12) -> list[tuple[str, float]]:
    """Weighted keyword scores for a single page."""
    scores: Counter = Counter()
    # weights: title 5, h1 4, h2 3, h3 2, body 1
    def add(text, w):
        for n in (1, 2):
            for g in _ngrams(_tokens(text), n):
                # only keep 2-grams where both words are content words
                if n == 2 and " " in g:
                    scores[g] += w
                elif n == 1:
                    scores[g] += w
    add(page.get("title", ""), 5)
    for h in page.get("h1", []) + page.get("h2", []) + page.get("h3", []):
        add(h, 3)
    add(page.get("meta_desc", ""), 2)
    add(page.get("body", "")[:4000], 1)  # cap body for speed
    # prefer multi-word (more specific) — small bonus
    for k in list(scores):
        if " " in k:
            scores[k] += 0.5
    # drop junk/boilerplate keywords
    cleaned = [(k, v) for k, v in scores.items() if not _is_junk(k)]
    return sorted(cleaned, key=lambda kv: kv[1], reverse=True)[:top]


def site_keywords(crawled: dict, top: int = 40) -> list[tuple[str, float]]:
    """Aggregate keyword scores across all pages of a site."""
    total: Counter = Counter()
    for p in crawled.get("pages", []):
        for kw, sc in page_keywords(p, 40):
            total[kw] += sc
    return total.most_common(top)


def analyze_site(crawled: dict, cfg: Config) -> dict:
    """Return per-site analysis bundle."""
    keywords = site_keywords(crawled, top=40)
    per_page = []
    for p in crawled.get("pages", []):
        per_page.append({
            "url": p["url"], "title": p.get("title", ""),
            "kw": page_keywords(p, 8),
        })
    return {"root": crawled["root"], "keywords": keywords, "per_page": per_page}


if __name__ == "__main__":
    from config import get_config
    cfg = get_config()
    crawled = crawl_domain("https://go2tr.co", cfg)
    res = analyze_site(crawled, cfg)
    for kw, sc in res["keywords"][:20]:
        print(f"{sc:6.1f}  {kw}")
