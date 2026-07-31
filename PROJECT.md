# 🦁 SEO-Hyola — مستند پروژه (Project Memory)

> این فایل برای **انتقال پروژه به یک Agent/توسعه‌دهندهٔ دیگر** نوشته شده.
> بعد از خواندن این فایل، هر کسی (یا هر LLM دیگر) باید بتواند پروژه را
> بدون نیاز به چت قبلی ادامه دهد.

---

## ۱. هدف پروژه

ابزار تحلیل سئو رقبا (SEO competitive intelligence) که:
1. بهترین سایت‌های یک صنعت را از جستجو پیدا می‌کند (DuckDuckGo)
2. نقشه سایت (sitemap) را باز می‌کند
3. همه پست‌ها را می‌خزد و متریک‌های on-page استخراج می‌کند
4. کلمه‌کلیدی فارسی‌آگاه استخراج می‌کند
5. درخت کلیدواژه (Pillar → Cluster) و سیگنال‌های استراتژی می‌سازد
6. خروجی Markdown / Excel / HTML دارد

**زبان‌آزاد (multilingual-ready)** است: هر صنعت + زبان را با تنظیم
`industry` و `lang` پشتیبانی می‌کند (تاکنون `migration__fa` پیاده‌سازی و
تست شده).

---

## ۲. محیط اجرا

- **سیستم:** Linux (سرور headless، بدون نمایشگر)
- **Python:** 3.11 (درون venv به نام `.venv`)
- **فعال‌سازی:** `cd /root/seo-hyola && . .venv/bin/activate`
- **پکیج‌ها:** requests, beautifulsoup4, lxml, ddgs, hazm, openpyxl,
  playwright (نصب شده)
- **کش HTTP:** همه درخواست‌ها روی دیسک کش می‌شوند (`archive/cache_*/`)
  → اجرای مجدد رایگان و سریع است.

---

## ۳. ساختار فایل‌ها

| فایل | نقش |
|------|-----|
| `config.py` | تنظیمات مرکزی + seed query های هر صنعت/زبان (`SEED_QUERIES`) |
| `httpx_util.py` | کلاینت HTTP محترمانه با کش روی دیسک |
| `discover.py` | پیدا کردن بهترین دامنه‌ها از DuckDuckGo (امتیازدهی رتبه) |
| `crawl.py` | باز کردن sitemap (حتی index تودرتو) + استخراج متریک on-page |
| `analyze.py` | استخراج کلمه‌کلیدی فارسی‌آگاه (hazm) با وزن‌دهی جایگاه |
| `strategy.py` | ساخت درخت کلیدواژه + سیگنال‌های استراتژی |
| `report.py` | رندر گزارش Markdown + HTML dashboard |
| `main.py` | اورکستریتور CLI (پرچم‌ها: `--industry --lang --max-sites --max-pages --sites --html`) |
| `sitemap_dump.py` | استخراج کامل همه URLهای sitemap → txt/json |
| `dump_excel.py` | خزش همه صفحات → فایل Excel ۲۳ ستونه |
| `linkgraph.py` | ساخت گراف لینک‌داخلی کامل (regex سریع از کش) |
| `deep_analysis.py` | تحلیل عمیق (طول/نوع/pillar/سیلو/یتیم/مشکلات/تازگی) |
| `gap_analysis.py` | خوشه‌بندی کلمه‌کلیدی + شناسایی شکاف محتوا |
| `analyze_xlsx.py` | پیش‌نمایش تحلیل روی نمونه |
| `fix_schema.py` | بازاستخراج ستون schema_types از کش (بدون خزش مجدد) |
| `crawl_full.py` | خزش کامل بک‌گراند → Excel |
| `visual_check.py` | تست رندر خودکار HTML با Playwright |
| `shot.py` | اسکرین‌شات HTML با Playwright |

## ۳.۵. انتخاب روش استخراج محتوا (API vs HTTP)

کاربر می‌تواند یکی از دو روش را انتخاب کند:

### روش الف: HTTP / sitemap (پیش‌فرض، استفاده‌شده تاکنون)
- باز کردن `sitemap_index.xml` → استخراج همه URLها → دانلود تک‌تک صفحات
  با GET معمولی → پارس HTML با BeautifulSoup.
- **مزایا:** همه سایت‌ها (غیروردپرس هم)، متا-توضیح/canonical/og/alt/لینک‌گراف
  کامل از HTML قابل استخراج است.
- **عیب:** کندتر (هر صفحه جدا دانلود میشود).

### روش ب: REST API وردپرس (`/wp-json/wp/v2/`)
- برای سایت‌های وردپرس: `GET /wp-json/wp/v2/posts?per_page=100` → دریافت
  JSON شامل `title`, `content.rendered`, `excerpt`, `date`, `modified`,
  `categories`, `tags`, `featured_media`.
- **مزایا:** خیلی سریع‌تر (۱۰۰ پست در یک درخواست)، ساختاریافته.
- **عیب:** فقط وردپرس؛ متا-توضیح/canonical/og ندارد (فقط `yoast_head`
  گاهی)؛ لینک‌گراف فقط لینک‌های درون متن (نه منو/فوتر).

### تصمیم‌گیری
- تحلیل **سئو کامل** (متادیتا + لینک‌گراف): روش الف
- استخراج **سریع متن پست‌ها** برای تحلیل محتوایی: روش ب
- نکته: روش ترکیبی پیاده‌سازی نشده (بنا به درخواست کاربر).

برای پیاده‌سازی روش ب در آینده: تابعی مشابه `extract()` در `dump_excel.py`
بنویسید که به جای BS4، فیلد `content.rendered` را از JSON پارس کند.


مسیر خروجی: `out/`

| فایل | توضیح |
|------|-------|
| `analysis_https___go2tr.com.xlsx` | خروجی اصلی go2tr: ۵,۳۶۹ ردیف، ۲۳ ستون |
| `analysis_https___malikpourmie.com.xlsx` | خروجی malikpourmie: ۶۷۰ ردیف، ۲۳ ستون |
| `deep_analysis_https___go2tr.com.md` | تحلیل عمیق go2tr |
| `deep_analysis_https___malikpourmie.com.md` | تحلیل عمیق malikpourmie |
| `gap_analysis_https___go2tr.com.md` | شکاف‌های محتوایی go2tr |
| `linkgraph_https___go2tr.com.json` | ۲,۰۹۹,۲۰۶ لینک + ۴۵ یتیم + ۲۶۶ سیلو |
| `linkgraph_https___malikpourmie.com.json` | ۱۴۷,۲۲۸ لینک + ۵ یتیم + ۶۷۲ سیلو |
| `comparison_go2tr_vs_malikpourmie.md` | مقایسه دو رقیب |
| `report_migration__fa.md` / `.html` | داشبورد صنعت مهاجرت |
| `sitemap_https___go2tr.com.txt/.json` | ۵,۴۴۳ URL |
| `sitemap_https___malikpourmie.com.txt/.json` | ۶۷۲ URL |

**آرشیو HTML خام:**
`archive/cache_go2tr_20260712.tar.zst` — ۲۹۵ مگابایت (فشرده zstd از ۵.۲ گیگ
HTML خام شامل عکس‌های base64، ۵,۶۱۷ فایل). برای خارج کردن:
`tar --zstd -xf archive/cache_go2tr_20260712.tar.zst`

**متن تمیز (بدون عکس):**
`out/text_go2tr/` — ۳۱۰ مگابایت، ۵,۶۱۶ فایل `.txt` (یکی به ازای هر صفحه،
فقط متن قابل‌خواندن بدون base64/عکس/اسکریپت). استخراج با `extract_text.py`.
این لایه برای تحلیل محتوایی/LLM سبک‌تر از آرشیو کامله.

---

## ۴.۵. خلاصه تحلیل دو رقیب (مقایسه سریع)

| متریک | go2tr | malikpourmie |
|-------|-------|--------------|
| صفحات | 5,410 | 672 |
| میانگت کلمات | 3,063 | 2,230 |
| محتوای نازک | 14 (0.3%) | 36 (5.4%) |
| لینک داخلی | 2.09M | 147K |
| یتیم | 45 | 5 |
| تصاویر بدون alt | 1 | 243 |
| Structured Data | 1078/1082 | همه دارن |

**نتیجه:** go2tr از نظر مقیاس/محتوا/لینک‌سازی خیلی قوی‌تره. malikpourmie نقاط
قوت کوچکی داره (سیلوی تمیز، تمرکز اتریش) ولی در تصاویر-alt و لینک‌داخلی ضعیفه.

---

## ۵. روش اجرا (دستورات کلیدی)

```bash
. .venv/bin/activate

# تحلیل کامل صنعت (کشف + خزش + درخت + گزارش)
python main.py --industry migration --lang fa --max-sites 6 --max-pages 20 --html

# فقط تحلیل سایت‌های دستی
python main.py --industry migration --lang fa --sites go2tr.com malikpourmie.com

# استخراج کامل sitemap
python sitemap_dump.py go2tr.com

# خزش کامل → Excel (بک‌گراند توصیه می‌شود)
python crawl_full.py go2tr.com &

# لینک‌گراف (از کش، سریع)
python linkgraph.py go2tr.com

# تحلیل‌های عمیق
python deep_analysis.py
python gap_analysis.py
```

---

## ۶. باگ‌های کشف‌شده و رفع‌شده (مهم برای ادامه)

1. **کلاس `wp-block` کل محتوا را پاک می‌کرد**: در `dump_excel.py`
   المنت‌های با کلاس `wp-block-*` (بلوک‌های گوتنبرگ وردپرس) به اشتباه
   به عنوان boilerplate حذف می‌شدند → ۹۹.۹٪ متن حذف می‌شد. اصلاح شد به
   فقط حذف المنت‌های واقعی chrome (nav/footer/comment...).

2. **لیترال `\n` در خروجی HTML**: در `report.py` وقتی لیست `cards` را
   مستقیم با `{cards}` در f-string جای‌گذاری می‌کردیم، پایتون `repr`
   چاپ می‌کرد (با کوتیشن و `\n` لیترال). اصلاح: `cards_joined = "\n".join(cards)`.

3. **schema_types محدود به ۵ @type اول**: در `dump_excel.py` فقط ۵ نوع
   اول JSON-LD خوانده می‌شد → اشتباه گزارش شد «۱۰۸۲ پست بدون schema».
   واقعاً ۱۰۷۸/۱۰۸۲ پست `BlogPosting` دارند. اصلاح: regex همه انواع.

4. **BS4 روی صفحات عظیم (۱۲۴هزار کلمه) گیر می‌کرد**: `linkgraph.py` و
   `fix_schema.py` با BS4 روی صفحات سنگین هنگ می‌کردند. اصلاح: جایگزینی
   با regex سریع (`<a href>` / `<script ld+json>`).

6. **لینک‌گراف ۰ edge برای سایت‌های www**: سایت‌هایی که sitemap با `www.`
   و لینک‌های داخلی هم با `www.` هستند ولی `base_host` از `root` بدون www
   استخراج می‌شد → هیچ لینکی match نمی‌کرد. اصلاح: `base_host` از `uniq[0]`
   گرفته شود + نرمال‌سازی encoding URL (unicode vs percent-encoded) با
   `urllib.parse.unquote` + دیکشنری `key_to_url` برای تطبیق.
7. **KeyError در outbound**: کلید `src_n` (norm شده) در دیکشنری `outbound`
   که با URL اصلی کلیدگذاری شده بود پیدا نمی‌شد. اصلاح: استفاده از
   `key_to_url[src_k]` بجای `src_n`.

---

## ۷. یافته‌های کلیدی تحلیل go2tr.com (تا الآن)

- **وردپرس** است (تأیید شده با /wp-login.php, /wp-json/wp/v2)
- ۵,۴۴۳ صفحه: ۴,۳۰۳ post + ۸۵۴ mag + ۱۹۸ country + ۲۳ category + ۱۹ page
- میانگت **۳,۰۶۳ کلمه/صفحه** (محتوای بسیار عمیق)
- **۲,۰۹۹,۲۰۶ لینک داخلی** (لینک‌سازی فوق‌العاده)
- Structured Data: **۱۰۷۸/۱۰۸۲ پست `BlogPosting` + FAQPage** (قوی)
- **۴۵ صفحه یتیم** (همه categoryها — شکست سیلو موضوعی)
- Pillarها: تحصیل (۲۶۶۶ صفحه)، مهاجرت (۲۳۶۶)، کشورها (۱۵۱۴)، زندگی (۱۴۷۶)،
  سرمایه‌گذاری (۲۴۹ = زیرپوشش)

---

## ۸. زوایای تحلیل هنوز انجام‌نشده (پیشنهاد ادامه)

- [ ] کالبدشکافی Top ۵۰ پست پرلینک (ساختار H2/H3 برنده‌ها)
- [ ] مقایسه با رقبا (malikpourmie, vismondo, wcoe) روی همین pillarها
- [ ] استخراج متن تمیز پست‌ها (حذف base64/عکس) → کاهش ۷۰٪ حجم
- [ ] رندر headless برای سایت‌های SPA (artaapplyabroad, vakiljo)
- [ ] تبدیل به داشبورد وب (FastAPI + فرانت‌اند تعاملی)
- [ ] خوشه‌بندی واقعی کلمه‌کلیدی با clustering (نه فقط تکرار)

---

## ۹. نکات انتقال به Agent دیگر

- کش HTML در `archive/` است → برای خزش مجدد، ابتدا به `.cache` برگردانید
  یا اجازه دهید از کش استفاده کند (سریع‌تر).
- همه اسکریپت‌ها `<__main__>` دارند و مستقل اجرا می‌شوند.
- خروجی‌ها همگی UTF-8 و فارسی هستند.
- برای اجرای طولانی از `background=true` استفاده کنید (خزش کامل ~۶۶ دقیقه
  طول می‌کشد).
- ابزار **بدون نیاز به کلید API** کار می‌کند (فقط DuckDuckGo + requests).
