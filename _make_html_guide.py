"""Generate a beautiful RTL HTML version of the SEO post guide."""
import os, re

SRC = "/root/seo-hyola/SEO_POST_GUIDE_PERSIAN_MIGRATION.md"
OUT = "/root/seo-hyola/SEO_POST_GUIDE_PERSIAN_MIGRATION.html"

txt = open(SRC, encoding="utf-8").read()


def escape(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def inline(s):
    s = escape(s)
    s = re.sub(r"\*\*(.+?)\*\*", "<strong>\\1</strong>", s)
    s = re.sub(r"\*(.+?)\*", "<em>\\1</em>", s)
    return s


def table_to_html(rows):
    def cells(r):
        return [c.strip() for c in r.strip().strip("|").split("|")]
    head = cells(rows[0])
    body = [cells(r) for r in rows[2:]]
    th = "".join("<th>" + inline(c) + "</th>" for c in head)
    trs = ""
    for r in body:
        tds = "".join("<td>" + inline(c) + "</td>" for c in r)
        trs += "<tr>" + tds + "</tr>"
    return "<table><thead><tr>" + th + "</tr></thead><tbody>" + trs + "</tbody></table>"


def md_to_html(md):
    lines = md.split("\n")
    out = []
    i = 0
    in_code = False
    code_buf = []
    while i < len(lines):
        line = lines[i]
        if line.startswith("```"):
            if in_code:
                code_content = escape("\n".join(code_buf))
                out.append('<pre class="code">' + code_content + '</pre>')
                code_buf = []
                in_code = False
            else:
                in_code = True
            i += 1
            continue
        if in_code:
            code_buf.append(line)
            i += 1
            continue
        m = re.match(r"^(#{1,4})\s+(.*)", line)
        if m:
            lvl = len(m.group(1))
            out.append("<h" + str(lvl) + ">" + inline(m.group(2)) + "</h" + str(lvl) + ">")
            i += 1
            continue
        if line.startswith(">"):
            out.append("<blockquote>" + inline(line[1:].strip()) + "</blockquote>")
            i += 1
            continue
        if line.startswith("|") and i + 1 < len(lines) and re.match(r"^\s*\|[\s:\-|]+\|\s*$", lines[i + 1]):
            tbl = [line]
            j = i + 2
            while j < len(lines) and lines[j].startswith("|"):
                tbl.append(lines[j])
                j += 1
            out.append(table_to_html(tbl))
            i = j
            continue
        if re.match(r"^---+\s*$", line):
            out.append("<hr>")
            i += 1
            continue
        if re.match(r"^(\d+\.|[-*])\s+", line):
            items = []
            while i < len(lines) and re.match(r"^(\d+\.|[-*])\s+", lines[i]):
                content = re.sub(r'^(\d+\.|[-*])\s+', '', lines[i])
                items.append("<li>" + inline(content) + "</li>")
                i += 1
            out.append("<ul>" + "".join(items) + "</ul>")
            continue
        if not line.strip():
            i += 1
            continue
        out.append("<p>" + inline(line) + "</p>")
        i += 1
    return "\n".join(out)


body_html = md_to_html(txt)

html = """<!DOCTYPE html>
<html lang="fa" dir="rtl">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>راهنمای جامع سئو پست — بازار مهاجرت ایران</title>
<style>
 *{box-sizing:border-box;font-family:'Vazir','Tahoma','Arial',sans-serif;line-height:1.9}
 body{margin:0;background:#0f1420;color:#e6e9ef;padding:0}
 .wrap{max-width:920px;margin:0 auto;padding:32px 20px 80px}
 header{background:linear-gradient(135deg,#1a2a4f,#2e1a4f);padding:36px 28px;border-radius:16px;margin-bottom:28px;border:1px solid #2c3a57}
 header h1{margin:0 0 8px;font-size:26px;color:#fff}
 header p{margin:6px 0 0;color:#9fb0cc;font-size:14px}
 h2{font-size:21px;color:#5db0ff;margin-top:38px;border-bottom:1px solid #243049;padding-bottom:8px}
 h3{font-size:17px;color:#ffd76a;margin-top:24px}
 h4{font-size:15px;color:#c9d4e8;margin-top:18px}
 p{font-size:15px;color:#cdd6e6;margin:12px 0}
 ul{font-size:15px;color:#cdd6e6;padding-right:22px}
 li{margin:6px 0}
 strong{color:#fff}
 em{color:#9fb0cc}
 blockquote{background:#161d2e;border-right:4px solid #5db0ff;padding:14px 18px;border-radius:8px;margin:16px 0;color:#cdd6e6;font-size:15px}
 pre.code{background:#0a0f1a;border:1px solid #243049;border-radius:10px;padding:16px;overflow-x:auto;font-size:13px;color:#a8d8a0;direction:ltr;text-align:left;white-space:pre-wrap}
 table{width:100%;border-collapse:collapse;margin:18px 0;font-size:13.5px}
 th,td{border:1px solid #243049;padding:8px 10px;text-align:right}
 th{background:#1a2a4f;color:#9fd0ff}
 tbody tr:nth-child(even){background:#131a2a}
 hr{border:none;border-top:1px solid #243049;margin:30px 0}
 .tag{display:inline-block;background:#2e1a4f;color:#d9b3ff;padding:3px 10px;border-radius:20px;font-size:12px;margin:2px}
 footer{text-align:center;color:#5a6680;font-size:12px;margin-top:50px;padding-top:20px;border-top:1px solid #243049}
</style>
</head>
<body>
<div class="wrap">
<header>
  <h1>📘 راهنمای جامع سئو پست — بازار مهاجرت ایران</h1>
  <p>بر اساس تحلیل واقعی ۱۲ رقیب برتر فارسی‌زبان (داده‌های کراول‌شده ۱۴۰۴/۰۴)</p>
  <p><span class="tag">go2tr</span> <span class="tag">malikpourmie</span> <span class="tag">tehranvisa</span> <span class="tag">vismondo</span> <span class="tag">nilgam</span> <span class="tag">+۷ سایت دیگر</span></p>
</header>
""" + body_html + """
<footer>تولید شده توسط SEO-Hyola · داده‌های واقعی از کراول ۱۴۰۴/۰۴ · بدون حدس</footer>
</div>
</body>
</html>"""

open(OUT, "w", encoding="utf-8").write(html)
print("OK HTML guide written:", OUT, "size=%.1f KB" % (len(html) / 1024))
