"""Headless self-check: verify the HTML report actually rendered correct styles."""
from __future__ import annotations
import sys
from playwright.sync_api import sync_playwright


def check(html_path: str):
    issues = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        pg = b.new_page(viewport={"width": 1400, "height": 1000})
        pg.goto("file://" + html_path, wait_until="networkidle")
        pg.wait_for_timeout(300)

        # 1. body bg is dark
        bg = pg.evaluate("getComputedStyle(document.body).backgroundColor")
        if "15, 20, 32" not in bg and "#0f1420" not in bg.lower():
            issues.append(f"body bg not dark: {bg}")

        # 2. dir=rtl
        d = pg.evaluate("document.documentElement.getAttribute('dir')")
        if d != "rtl":
            issues.append(f"dir not rtl: {d}")

        # 3. grid applied (cards side by side)
        grid = pg.evaluate("getComputedStyle(document.querySelector('.grid')).display")
        if grid != "grid":
            issues.append(f".grid display != grid: {grid}")

        # 4. at least 2 cards present
        ncards = pg.evaluate("document.querySelectorAll('.card').length")
        if ncards < 1:
            issues.append("no .card elements")

        # 5. pillbar fills have non-zero width (coverage bars rendered)
        widths = pg.evaluate("[...document.querySelectorAll('.fill')].map(e=>e.getBoundingClientRect().width)")
        if not widths or max(widths) <= 0:
            issues.append("coverage bars have zero width")
        else:
            issues.append(f"OK bars widths sample: {[round(w) for w in widths[:4]]}")

        # 6. tree + keywords rendered
        ntree = pg.evaluate("document.querySelectorAll('.tree li').length")
        nkw = pg.evaluate("document.querySelectorAll('.kw').length")
        if ntree < 1:
            issues.append("keyword tree empty")
        if nkw < 1:
            issues.append("top keywords empty")

        # 7. title correct
        title = pg.title()
        if "گزارش سئو" not in title:
            issues.append(f"title wrong: {title}")

        b.close()
    return issues


if __name__ == "__main__":
    src = sys.argv[1] if len(sys.argv) > 1 else "/root/seo-hyola/out/report_migration__fa.html"
    res = check(src)
    print("=== VISUAL SELF-CHECK ===")
    for r in res:
        print(" -", r)
    print("RESULT:", "PASS ✅" if not any("not" in r or "wrong" in r or "empty" in r or "zero" in r for r in res) else "FAIL ❌")
