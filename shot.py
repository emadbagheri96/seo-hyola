"""Render an HTML report to a PNG screenshot using the local Playwright chromium."""
from __future__ import annotations
import sys
from playwright.sync_api import sync_playwright


def shot(html_path: str, png_path: str, width: int = 1400, height: int = 2000):
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": width, "height": height})
        page.goto("file://" + html_path, wait_until="networkidle")
        page.wait_for_timeout(400)
        page.screenshot(path=png_path, full_page=True)
        browser.close()
    print(png_path)


if __name__ == "__main__":
    src = sys.argv[1] if len(sys.argv) > 1 else "out/report_migration__fa.html"
    out = sys.argv[2] if len(sys.argv) > 2 else "out/preview.png"
    shot(src, out)
