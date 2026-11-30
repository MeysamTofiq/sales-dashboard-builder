# داشبوردساز فروش

برنامه دسکتاپ فارسی و راست‌به‌چپ با PyQt5 برای تبدیل اکسل فروش به داشبورد HTML مستقل.

## اجرای نسخه آماده

فایل `dist/SalesDashboard.exe` را اجرا کنید. نصب Python لازم نیست. قالب گزارش، فونت فارسی و آیکون در خود فایل اجرایی قرار دارند.

1. فایل اکسل (`xlsx`، `xls` یا `xlsm`) و شیت فروش را انتخاب کنید.
2. ستون‌های کارشناس، مشتری، شماره فاکتور، کالا، مبلغ، تعداد و ماه را نگاشت کنید. اگر تاریخ دارید، ماه می‌تواند از تاریخ استخراج شود.
3. معنی ستون مبلغ را مشخص کنید: **مبلغ کل ردیف** یا **قیمت واحد × تعداد**. واحد پول ریال یا تومان قابل انتخاب است؛ گزارش به تومان نمایش داده می‌شود.
4. در صورت نیاز کارشناسانی را از گزارش کنار بگذارید. برای بازتولید گزارش قبلی، این چهار نفر را در بخش «کارشناسان حذف‌شده» انتخاب کنید: مدیریت-آقای محسنی، محمدجان زاده، دفتر مرکزی و ابوالفضل محسنی.
5. ماه‌ها را انتخاب و مرتب کنید. تعداد ماه‌ها محدود به سه ماه نیست.
6. مسیر مقصد را تعیین کرده و **ساخت داشبورد** را بزنید.

### مدل خرید و ستون‌های تکمیلی

در تنظیمات، الگو را روی «عمومی» بگذارید مگر اینکه سفارش مجدد واقعاً بخشی از مدل کسب‌وکار باشد. برای فروش تکرارشونده، چرخه متعارف خرید را تعیین کنید تا پنجره‌های بازگشت مشتری هم‌اندازه مقایسه شوند. گزینهٔ پروژه‌ای/موردی، هشدارهای وابسته به تکرار را فعال نمی‌کند. این انتخاب فرض تحلیلی است و باید با دانش کسب‌وکار شما تطبیق داشته باشد.

تاریخ، مبلغ تخفیف، استان، شهرستان، گروه کالا، کد مشتری و کد کالا اختیاری‌اند. تخفیف باید مبلغ باشد، نه درصد. اگر ستون مبلغ از قبل خالص است، ستون تخفیف را نگاشت نکنید تا دوباره کم نشود.

هر ردیف اکسل باید یک قلم فاکتور باشد و سطر اول سرستون‌ها باشد. فاکتور یکتا با ترکیب مشتری و شماره فاکتور شناسایی می‌شود. بدون کد مشتری، نام مشتری شناسه اوست.

بدون تاریخ، زمان دقیق خرید قابل استنتاج نیست؛ نقاط زمانی در میانه ماه قرار می‌گیرند. در این حالت روند ماهانه قابل استفاده است، اما روند هفتگی جزئیات واقعی روز خرید را نشان نمی‌دهد.

## خروجی

HTML شامل شاخص‌های فروش، فیلتر کارشناس، روند مشتریان و چک‌باکس کنار گذاشتن مشتری از کل داشبورد، روند هفتگی و منطقه‌ای، مقایسه کارشناسان، پارتو و تازگی خرید است. بخش تحلیل بازاریابی نیز پل تغییر فروش مشتریان، تجزیه مبلغ/دفعات سفارش/تعداد مشتری، تغییر ترکیب محصول و منطقه، کوهورت‌های دارای فرصت مشاهده برابر، اولویت‌بندی نسبی RFM، ترکیب سبد و قواعد هم‌خریدی (Support/Confidence/Lift) را در صورت کفایت داده نمایش می‌دهد.

یافته‌ها توصیفی و قاعده‌محورند؛ آستانه‌ها غربالگری داخلی‌اند، نه معیارهای جهانی یا آزمون آماری. نرخ تکرار به‌تنهایی وفاداری یا ریزش را ثابت نمی‌کند، و هم‌خریدی به‌تنهایی اثر فروش افزایشی ندارد. گزارش فروش به‌تنهایی سودآوری، سهم بازار، بازده کمپین یا رابطه علّی را اندازه نمی‌گیرد؛ برای آن‌ها بهای تمام‌شده، داده کمپین/کنترل و اندازه بازار لازم است. هشدارهای محدودیت ورودی کنار توضیح گزارش نمایش داده می‌شوند.

فایل HTML را می‌توان بدون نصب برنامه، پایتون، سرور یا اینترنت با مرورگر باز کرد. برای PDF از چاپ مرورگر (`Ctrl+P` → Save as PDF) استفاده کنید. فونت آنلاین اختیاری است و در نبود اینترنت فونت جایگزین استفاده می‌شود.

هیچ داده‌ای به سرویس بیرونی ارسال نمی‌شود و فایل اکسل تغییر نمی‌کند. داشبورد حاوی داده‌های فروش است؛ فقط با افراد مجاز به اشتراک بگذارید. فایل مقصد موجود فقط پس از تأیید بازنویسی می‌شود.

## توسعه و ساخت

Python 3.13 روی ویندوز:

```powershell
python -m pip install -r requirements.txt
python app.py
python -m unittest discover -s tests -v
python -m PyInstaller --noconfirm SalesDashboard.spec
```

فونت Vazirmatn با مجوز SIL Open Font License در `assets/fonts/OFL.txt` همراه برنامه است. فایل اجرایی امضای دیجیتال ندارد و ممکن است Windows SmartScreen درباره ناشر ناشناخته هشدار دهد.

---

# Sales Dashboard Builder (Hubridy)

## Overview (English)

A Persian, right-to-left **desktop app (PyQt5)** that turns a raw **Excel sales file** into a **standalone HTML dashboard** with charts, trends and deep sales analysis. Built for **distribution companies** — a ready `dist/SalesDashboard.exe` is included, no Python installation required.

### Workflow

1. Pick your Excel file (`xlsx` / `xls` / `xlsm`) and the sales sheet
2. Map columns: expert, customer, invoice no., product, amount, quantity, month (or extract from date)
3. Choose amount semantics (row total vs unit price × qty), currency (Rial/Toman)
4. Optionally exclude specific experts, order months, set destination — then **Build Dashboard**

### Output

A self-contained HTML report (works offline in any browser, PDF via `Ctrl+P`) including:

- 📊 Sales KPIs, expert filters, customer & weekly/regional trends
- 🏆 Expert comparison, Pareto analysis, purchase recency
- 🧠 Marketing analysis: customer sales-change bridge, amount/frequency/customer decomposition, product & region mix, fair-window cohorts, RFM prioritization, basket composition and co-purchase rules (Support / Confidence / Lift)

Privacy: nothing is sent to any external service; the source Excel file is never modified.

### Build & Run (Python 3.13, Windows)

```powershell
python -m pip install -r requirements.txt
python app.py
python -m unittest discover -s tests -v
python -m PyInstaller --noconfirm SalesDashboard.spec
```

> ⚠️ Confidential sales data (Excel/PDF/generated dashboards) is **not** included in this repository.

---

## ⬇️ دانلود نسخه اجرایی ویندوز (بدون نصب)

فایل EXE آماده را از [بخش Releases](https://github.com/MeysamTofiq/sales-dashboard-builder/releases/latest) دانلود کنید — بدون نیاز به نصب پایتون یا هیچ پیش‌نیازی.

## ⬇️ Download the ready-to-run EXE

Grab the standalone Windows executable from [Releases](https://github.com/MeysamTofiq/sales-dashboard-builder/releases/latest) — no Python installation required.
