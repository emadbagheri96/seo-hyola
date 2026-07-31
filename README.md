# 🔍 SEO-Hyola

**ابزار هوشمند تحلیل سئو رقبا** — کشف خودکار بهترین سایت‌های یک صنعت، کراول نقشه سایت، استخراج متریک‌های on-page، و تولید گزارش جامع فارسی‌آگاه.

![Python](https://img.shields.io/badge/Python-3.11+-blue)
![License](https://img.shields.io/badge/License-MIT-green)
![Status](https://img.shields.io/badge/Status-Active-brightgreen)

---

## ✨ امکانات

- 🔎 **کشف خودکار رقبا** از طریق DuckDuckGo (بدون نیاز به API key)
- 🗺️ **باز کردن نقشه سایت** (sitemap) حتی index تودرتو
- 🕷️ **کراول هوشمند** با رعایت rate limit و کش روی دیسک
- 📊 **استخراج متریک‌های on-page**: عنوان، متا، OG، canonical، H1-H6، schema types
- 🌿 **تحلیل کلمه کلیدی فارسی** با پشتیبانی از hazm (نرمال‌سازی، ریشه‌یابی)
- 🌳 **درخت کلیدواژه Pillar → Cluster** با سیگنال‌های استراتژی
- 📈 **گزارش جامع** Markdown + HTML dashboard
- 📋 **خروجی Excel** با ۲۳ ستون تحلیلی
- 🔗 **لینک‌گراف داخلی** کامل
- 🧩 **چند زبانه** (فارسی و انگلیسی)

---

## 🚀 شروع سریع

### پیش‌نیازها

- Python 3.11+
- pip

### نصب

```bash
# کلون کردن مخزن
git clone https://github.com/emadbagheri96/seo-hyola.git
cd seo-hyola

# ساخت محیط مجازی
python3 -m venv .venv
source .venv/bin/activate

# نصب وابستگی‌ها
pip install -r requirements.txt
```

### اجرای اول

```bash
# تحلیل کامل صنعت مهاجرت فارسی
python main.py --industry migration --lang fa --max-sites 6 --max-pages 20

# تحلیل سایت‌های خاص
python main.py --industry migration --lang fa --sites go2tr.com malikpourmie.com

# سوییچ به بازار انگلیسی
python main.py --industry migration --lang en --region us-en
```

گزارش در `out/report_<industry>__<lang>.md` ذخیره می‌شود.

---

## 📁 ساختار پروژه

```
seo-hyola/
├── main.py                 # اورکستریتور CLI
├── config.py               # تنظیمات مرکزی + seed query ها
├── httpx_util.py           # کلاینت HTTP با کش روی دیسک
├── discover.py             # کشف رقبا از DuckDuckGo
├── crawl.py                # کراول sitemap + استخراج متریک
├── crawl_full.py           # خزش کامل بک‌گراند
├── analyze.py              # تحلیل کلمه کلیدی فارسی‌آگاه
├── strategy.py             # درخت کلیدواژه + سیگنال استراتژی
├── report.py               # رندر گزارش Markdown + HTML
├── sitemap_dump.py         # استخراج کامل URL های sitemap
├── dump_excel.py           # خروجی Excel ۲۳ ستونه
├── linkgraph.py            # گراف لینک داخلی
├── deep_analysis.py        # تحلیل عمیق (طول/نوع/pillar/سیلو)
├── gap_analysis.py         # شناسایی شکاف محتوا
├── visual_check.py         # تست رندر HTML با Playwright
├── shot.py                 # اسکرین‌شات HTML
├── recrawl_camoufox.py     # کراول مجدد با مرورگر headless
├── batch_crawl12.py        # خزش دسته‌ای ۱۲ صفحه‌ای
├── analyze_xlsx.py         # پیش‌نمایش تحلیل روی نمونه
├── fix_schema.py           # بازاستخراج schema از کش
├── PROJECT.md              # مستند کامل پروژه (Project Memory)
└── SEO_POST_GUIDE_PERSIAN_MIGRATION.md  # راهنمای تولید محتوای سئو فارسی
```

---

## 📦 پارامترهای CLI

| پارامتر | پیش‌فرض | توضیح |
|----------|----------|-------|
| `--industry` | `migration` | نام صنعت |
| `--lang` | `fa` | زبان (fa / en) |
| `--max-sites` | `6` | تعداد رقبای برتر برای کراول |
| `--max-pages` | `40` | سقف صفحه در هر سایت |
| `--region` | `ir` | منطقه DuckDuckGo |
| `--sites` | — | لیست دستی دامنه‌ها (رد کردن کشف خودکار) |
| `--html` | — | تولید گزارش HTML اضافی |

---

## 🛠️ ابزارهای جانبی

### استخراج کامل sitemap

```bash
python sitemap_dump.py go2tr.com
```

### خزش کامل → Excel

```bash
python crawl_full.py go2tr.com
```

### لینک‌گراف (از کش، سریع)

```bash
python linkgraph.py go2tr.com
```

### تحلیل‌های عمیق

```bash
python deep_analysis.py
python gap_analysis.py
```

---

## 🏗️ معماری

### روش استخراج محتوا

| روش | توضیح | مزیت |
|-----|-------|------|
| **HTTP / sitemap** | دانلود صفحات با GET + پارس BeautifulSoup | متادیتا کامل + لینک‌گراف |
| **REST API وردپرس** | `GET /wp-json/wp/v2/posts` | سریع (۱۰۰ پست در درخواست) |

### کش روی دیسک

همه درخواست‌های HTTP روی دیسک کش می‌شوند. اجرای مجدد رایگان و سریع است.

### چند زبانه

ابزار زبان‌آزاد است. هر صنعت + زبان را با تنظیم `industry` و `lang` پشتیبانی می‌کند. تاکنون `migration__fa` پیاده‌سازی و تست شده.

---

## 📊 یافته‌های نمونه

تحلیل go2tr.com (سایت مهاجرت فارسی):

| متریک | مقدار |
|-------|-------|
| تعداد صفحات | ۵,۴۴۳ |
| میانگین کلمه/صفحه | ۳,۰۶۳ |
| لینک داخلی | ۲,۰۹۹,۲۰۶ |
| Schema Coverage | ۱,۰۷۸/۱,۰۸۲ BlogPosting |
| صفحات یتیم | ۴۵ (همه category) |

---

## 🗺️ نقشه راه

- [ ] رندر headless برای سایت‌های SPA
- [ ] تبدیل خروجی به JSON ساخت‌یافته
- [ ] Backend (FastAPI) + فرانت‌اند تعاملی
- [ ] ذخیره تاریخی تحلیل‌ها برای مقایسه رقبا
- [ ] خوشه‌بندی واقعی کلمه کلیدی با clustering

---

## 🤝 مشارکت

fork کنید، branch بسازید، و pull request بزنید.

---

## 📄 لایسنس

MIT License

---

## 👨‍💻 نویسنده

**Emad Bagheri** — [GitHub](https://github.com/emadbagheri96)
