"""Step 5 — compact Markdown report (chat-friendly + saved to disk)."""
from __future__ import annotations
import os
from config import Config


def render(syntheses: list[dict], cfg: Config) -> str:
    L = []
    L.append(f"# 🔍 گزارش تحلیل سئو — {cfg.label}\n")
    L.append(f"**تعداد سایت تحلیل‌شده:** {len(syntheses)}  ·  "
             f"**زبان:** {cfg.lang}  ·  **منطقه جستجو:** {cfg.region}\n")

    # ranked by number of pages / keyword strength
    L.append("## 🏆 رتبه‌بندی رقبا (بر اساس قدرت درخت کلیدواژه)\n")
    ranked = sorted(syntheses, key=lambda s: len(s["keywords"]), reverse=True)
    for i, s in enumerate(ranked, 1):
        kwcount = len(s["keywords"])
        sig = s["signals"]
        L.append(f"{i}. **{s['root']}** — {kwcount} کلیدواژه برتر، "
                 f"{sig['n_pages']} صفحه، پوشش عنوان {sig['title_coverage']}%\n")

    for s in ranked:
        root = s["root"]
        sig = s["signals"]
        tree = s["tree"]
        L.append(f"\n---\n\n## 🌐 {root}\n")
        L.append(f"- **صفحات خزیده‌شده:** {sig['n_pages']}")
        L.append(f"- **پوشش عنوان (۲۰-۷۰ کاراکتر):** {sig['title_coverage']}%")
        L.append(f"- **پوشش متا-توضیح (۷۰-۱۶۰):** {sig['desc_coverage']}%")
        L.append(f"- **پوشش H1:** {sig['h1_coverage']}%")
        L.append(f"- **تاریخ‌دار بودن:** {sig['dated_coverage']}%")
        L.append(f"- **میانگین کلمات/صفحه:** {sig['avg_words']}")
        L.append(f"- **میانگین لینک داخلی:** {sig['avg_internal_links']} · "
                 f"خارجی: {sig['avg_external_links']}")
        L.append(f"- **تصاویر بدون alt:** {sig['img_no_alt']}")
        if sig.get("thin_content"):
            L.append(f"- ⚠️ **محتوای نازک (میانگین {sig['avg_words']} کلمه)** — "
                     f"احتمالاً SPA/JS-rendered؛ برای تحلیل دقیق‌تر نیاز به رندر مرورگر (headless)")

        L.append("\n### 🌳 درخت کلیدواژه (Pillar → Cluster)\n")
        if tree["pillars"]:
            for p in tree["pillars"]:
                L.append(f"- **📌 {p['pillar']}**")
                for cl, cs in p["clusters"][:6]:
                    L.append(f"    - {cl}")
        else:
            L.append("_(درخت پیدا نشد — سایت خیلی کوچیک یا کم‌محتوا)_")
        if tree.get("orphan_seeds"):
            L.append(f"\n- **🔹 بذرهای جدا:** " + " · ".join(tree["orphan_seeds"]))

        L.append("\n### 📊 ۱۵ کلیدواژه برتر\n")
        for kw, sc in s["keywords"][:15]:
            L.append(f"- {kw}  _({sc:.0f})_")

    L.append("\n\n---\n")
    L.append("_تولید شده توسط SEO-Hyola · تحلیل واقعی از sitemap + محتوای زنده_\n")
    return "\n".join(L)


def save(syntheses: list[dict], cfg: Config) -> str:
    os.makedirs(cfg.output_dir, exist_ok=True)
    text = render(syntheses, cfg)
    path = os.path.join(cfg.output_dir, f"report_{cfg.key}.md")
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)
    return path


def render_html(syntheses: list[dict], cfg: Config) -> str:
    """Pretty RTL HTML dashboard (single file, no external deps)."""
    ranked = sorted(syntheses, key=lambda s: len(s["keywords"]), reverse=True)
    cards = []
    for s in ranked:
        sig = s["signals"]; tree = s["tree"]
        # signal rows
        def bar(pct, color):
            return (f'<div class="bar"><div class="fill" style="width:{pct}%;'
                    f'background:{color}"></div></div>')
        signals_html = f"""
        <div class="metrics">
          <div class="m"><span>پوشش عنوان</span>{sig['title_coverage']}%{bar(sig['title_coverage'],'#2ecc71')}</div>
          <div class="m"><span>متا-توضیح</span>{sig['desc_coverage']}%{bar(sig['desc_coverage'],'#3498db')}</div>
          <div class="m"><span>پوشش H1</span>{sig['h1_coverage']}%{bar(sig['h1_coverage'],'#9b59b6')}</div>
          <div class="m"><span>تاریخ‌دار</span>{sig['dated_coverage']}%{bar(sig['dated_coverage'],'#e67e22')}</div>
        </div>
        <div class="facts">
          <span>📄 {sig['n_pages']} صفحه</span>
          <span>🔤 میانگین {sig['avg_words']} کلمه</span>
          <span>🔗 لینک داخلی {sig['avg_internal_links']}</span>
          <span>🖼️ بدون alt: {sig['img_no_alt']}</span>
        </div>"""
        if sig.get("thin_content"):
            signals_html += (f'<div class="warn">⚠️ محتوای نازک (میانگین {sig["avg_words"]} کلمه) — '
                             f'احتمالاً SPA؛ نیاز به رندر headless</div>')
        # tree
        tree_html = '<ul class="tree">'
        for p in tree["pillars"]:
            tree_html += f'<li><span class="pillar">📌 {p["pillar"]}</span><ul>'
            for cl, cs in p["clusters"][:6]:
                tree_html += f'<li>{cl}</li>'
            tree_html += '</ul></li>'
        tree_html += '</ul>'
        if tree.get("orphan_seeds"):
            tree_html += ('<div class="orphan">🔹 بذرها: ' +
                          " · ".join(tree["orphan_seeds"]) + '</div>')
        # top keywords
        kw_html = '<div class="kws">'
        for kw, sc in s["keywords"][:15]:
            kw_html += f'<span class="kw">{kw} <i>{sc:.0f}</i></span>'
        kw_html += '</div>'
        cards.append(f"""
        <div class="card">
          <h2>🌐 {s['root']}</h2>
          {signals_html}
          <h3>🌳 درخت کلیدواژه</h3>
          {tree_html}
          <h3>📊 ۱۵ کلیدواژه برتر</h3>
          {kw_html}
        </div>""")

    leaderboard = '<ol class="lb">'
    for i, s in enumerate(ranked, 1):
        leaderboard += (f'<li><b>{s["root"]}</b> — {len(s["keywords"])} کلیدواژه، '
                        f'{s["signals"]["n_pages"]} صفحه</li>')
    leaderboard += '</ol>'

    cards_joined = "\n".join(cards)

    return f"""<!DOCTYPE html>
<html lang="fa" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>گزارش سئو — {cfg.label}</title>
<style>
 *{{box-sizing:border-box;font-family:'Vazir','Tahoma',sans-serif}}
 body{{margin:0;background:#0f1420;color:#e6e9ef}}
 header{{padding:24px;background:linear-gradient(90deg,#1a2a4f,#0f1420);border-bottom:1px solid #243049}}
 header h1{{margin:0;font-size:22px}}
 header p{{margin:6px 0 0;color:#8b97b0;font-size:13px}}
 .lb{{background:#161d2e;margin:16px;padding:14px 28px;border-radius:10px}}
 .lb li{{margin:4px 0}}
 .grid{{display:grid;grid-template-columns:repeat(auto-fill,minmax(420px,1fr));gap:16px;padding:16px}}
 .card{{background:#161d2e;border:1px solid #243049;border-radius:14px;padding:18px}}
 .card h2{{margin:0 0 12px;font-size:17px;color:#5db0ff;word-break:break-all}}
 .metrics .m{{display:grid;grid-template-columns:90px 1fr 70px;align-items:center;gap:8px;margin:5px 0;font-size:12px}}
 .bar{{background:#0c1322;border-radius:6px;overflow:hidden;height:8px}}
 .fill{{height:100%}}
 .facts{{display:flex;flex-wrap:wrap;gap:8px;margin:10px 0;font-size:12px;color:#9fb0cc}}
 .facts span{{background:#0c1322;padding:4px 8px;border-radius:6px}}
 .warn{{background:#3a2a10;color:#ffcf7a;padding:8px;border-radius:8px;font-size:12px;margin:8px 0}}
 .card h3{{font-size:14px;margin:14px 0 8px;color:#c9d4e8;border-bottom:1px solid #243049;padding-bottom:4px}}
 ul.tree{{list-style:none;padding-right:0;margin:0;font-size:13px}}
 ul.tree ul{{list-style:none;padding-right:18px;border-right:2px solid #2c3a57;margin:4px 0}}
 ul.tree li{{margin:3px 0}}
 .pillar{{color:#ffd76a;font-weight:bold}}
 .orphan{{font-size:12px;color:#8b97b0;margin-top:6px}}
 .kws{{display:flex;flex-wrap:wrap;gap:6px}}
 .kw{{background:#0c1322;border:1px solid #243049;padding:4px 9px;border-radius:20px;font-size:12px}}
 .kw i{{color:#5db0ff;font-style:normal}}
 footer{{padding:16px;text-align:center;font-size:12px;color:#5a6680;border-top:1px solid #243049}}
</style>
</head>
<body>
<header>
  <h1>🔍 گزارش تحلیل سئو — {cfg.label}</h1>
  <p>تعداد سایت: {len(syntheses)} · زبان: {cfg.lang} · منطقه: {cfg.region} · تولید شده توسط SEO-Hyola</p>
</header>
{leaderboard}
<div class="grid">
{cards_joined}
</div>
<footer>تحلیل واقعی از sitemap + محتوای زندهٔ رقبا</footer>
</body>
</html>"""


def save_html(syntheses: list[dict], cfg: Config) -> str:
    os.makedirs(cfg.output_dir, exist_ok=True)
    html = render_html(syntheses, cfg)
    path = os.path.join(cfg.output_dir, f"report_{cfg.key}.html")
    with open(path, "w", encoding="utf-8") as f:
        f.write(html)
    return path
