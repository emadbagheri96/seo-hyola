"""Extract CLEAN TEXT from the go2tr HTML archive (no images/base64/JS/CSS).

Reads the .tar.zst archive entry-by-entry, strips all <script>, <style>,
<svg>, and base64 data: URIs, keeps only the visible Persian/English text.
Writes one .txt per page into out/text_go2tr/ preserving URL in filename.

This reduces ~5.2GB of full HTML to a few hundred MB of pure text.
"""
from __future__ import annotations
import warnings; warnings.filterwarnings("ignore")
import tarfile, re, os, sys
from bs4 import BeautifulSoup
import zstandard as zstd

ARC = "archive/cache_go2tr_20260712.tar.zst"
OUT = "out/text_go2tr"
os.makedirs(OUT, exist_ok=True)

# remove heavy non-content blocks
BAD = re.compile(r"(<script[\s\S]*?</script>|<style[\s\S]*?</style>"
                 r"|<svg[\s\S]*?</svg>|<noscript[\s\S]*?</noscript>"
                 r"|<head[\s\S]*?</head>)", re.I)
DATAURI = re.compile(r'data:[^"]+', re.I)

URL_RE = re.compile(r"cache/[^/]+/(.+?)\.html$")


def clean(html: str) -> str:
    html = BAD.sub(" ", html)
    html = DATAURI.sub("", html)          # drop base64 images completely
    soup = BeautifulSoup(html, "lxml")
    for t in soup(["script", "style", "noscript", "svg", "head", "meta",
                   "link", "iframe"]):
        t.extract()
    text = soup.get_text("\n")
    # collapse blanks
    lines = [ln.strip() for ln in text.splitlines() if ln.strip()]
    return "\n".join(lines)


def main():
    n = 0
    dctx = zstd.ZstdDecompressor()
    with open(ARC, "rb") as fh:
        with dctx.stream_reader(fh) as reader, tarfile.open(
                fileobj=reader, mode="r|") as tf:
            for m in tf:
                if not m.isfile() or not m.name.endswith(".html"):
                    continue
                f = tf.extractfile(m)
                if not f:
                    continue
                html = f.read().decode("utf-8", "replace")
                txt = clean(html)
                fn = os.path.basename(m.name).replace(".html", ".txt")
                with open(os.path.join(OUT, fn), "w", encoding="utf-8") as o:
                    o.write(txt)
                n += 1
                if n % 500 == 0:
                    print(f"  extracted {n}")
    print(f"✅ {n} صفحه متن تمیز -> {OUT}")


if __name__ == "__main__":
    main()
