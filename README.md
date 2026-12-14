# داشبوردساز فروش

**[دموی تعاملی فروش | Try the live dashboard](https://meysamtofiq.github.io/MeysamTofiq/sales.html)**

در فهرست «کارشناس» یک نفر را انتخاب کنید تا سهم او از فروش شش ماه را ببینید. هر ۴۷۲ فاکتور این نمونه ساختگی است.

Choose a sales representative to filter six months of sales. The demo uses 472 synthetic invoices and runs in your browser.

![فیلتر گزارش بر اساس کارشناس | Filter by sales representative](https://meysamtofiq.github.io/MeysamTofiq/filters.gif)

## نسخهٔ ۲٫۱ | Sales Dashboard Builder v2.1

[دانلود نسخهٔ ویندوز | Download for Windows](https://github.com/MeysamTofiq/sales-dashboard-builder/releases/download/v2.1/SalesDashboard-v2.1.exe) · [سورس ۲٫۰ | v2.0 source](https://github.com/MeysamTofiq/sales-dashboard-builder/tree/v2.0) · [نسخهٔ ۱٫۰ | v1.0 release](https://github.com/MeysamTofiq/sales-dashboard-builder/releases/tag/v1.0)

گزارش ۱۰روزه اکنون فقط فاصلهٔ اولین تا آخرین تاریخ داده‌های انتخابی را پوشش می‌دهد. مثلاً برای فروش ۱ تا ۲۰ مهر، دو بازه نمایش داده می‌شود. بازه‌های بدون فروش در میانهٔ گزارش با صفر باقی می‌مانند. با تاریخ معتبر فاکتور، نیازی به ستون جداگانهٔ ماه نیست.

Ten-day reports now follow the actual date range of the selected data. Each Persian month is split into days 1–10, 11–20 and 21 through month-end. The first and last periods are trimmed to the data, while gaps within the range remain visible as zero sales. Valid invoice dates can replace the month column.

## تصاویر محیط برنامه | Screenshots

پنجرهٔ واقعی نسخهٔ به‌روز برنامه، پیش از بارگذاری فایل فروش؛ اطلاعات مشتریان و فروش واقعی در تصویر نیست.

Actual updated application window before loading a sales workbook; no real sales or customer records are shown.

![محیط داشبوردساز فروش — Sales Dashboard Builder interface](docs/screenshots/main.png)

### نمونهٔ گزارش خروجی | Sample dashboard report

نمای گزارش با فیلترهای ۱۰روزه، شاخص‌های فروش، سهم کارشناسان و قیف ماندگاری مشتری. نام‌ها، مبالغ و سایر اعداد تجاری پیش از ثبت تصویر جایگزین و محو شده‌اند.

The report shows ten-day filters, sales KPIs, sales by representative and the customer retention funnel. Names, amounts and other business figures were replaced and blurred before capture.

![نمونهٔ گزارش فروش با اطلاعات محوشده | Anonymized sales dashboard](docs/screenshots/report.png)

#### روند فروش ۱۰روزه و محصولات پرفروش | Ten-day sales trends and top products

![مقایسهٔ فروش و تعداد واحدها در هر بازه | Sales and units by period](docs/screenshots/report-trends.png)

#### روند منطقه‌ای و مقایسهٔ کارشناسان | Regional trends and sales rep comparison

![نمودار فروش مناطق و مقایسهٔ دو کارشناس | Regional sales and two representatives compared](docs/screenshots/report-regions.png)

#### روند خرید مشتریان | Customer purchase trends

![نمونهٔ نمودارهای خرید مشتریان در بازه‌های ۱۰روزه | Sample customer purchase charts by ten-day period](docs/screenshots/report-customers.png)

#### ترکیب فروش، پوشش جغرافیایی و تحلیل پارتو | Sales mix, geographic coverage and Pareto analysis

![گروه‌های کالا، استان‌ها، شهرستان‌ها، منحنی پارتو و تازگی خرید | Product groups, provinces, cities, Pareto curve and purchase recency](docs/screenshots/report-mix.png)

#### تحلیل و بینش‌های بازاریابی | Marketing insights

![یافته‌های بازاریابی و اقدامات پیشنهادی | Marketing findings and suggested actions](docs/screenshots/report-insights.png)

#### راهنمای شاخص‌ها | KPI guide

![تعریف شاخص‌ها و روش محاسبه | Metric definitions and calculations](docs/screenshots/report-guide.png)

## معرفی برنامه | About the app

برنامه دسکتاپ فارسی و راست‌به‌چپ با PyQt5 برای تبدیل اکسل فروش به داشبورد HTML مستقل.

## اجرای نسخه آماده

فایل `SalesDashboard-v2.1.exe` را از لینک بالا دانلود و اجرا کنید. نصب Python لازم نیست. قالب گزارش، فونت فارسی و آیکون در خود فایل اجرایی قرار دارند.

1. فایل اکسل (`xlsx`، `xls` یا `xlsm`) و شیت فروش را انتخاب کنید.
2. ستون‌های کارشناس، مشتری، شماره فاکتور، کالا، مبلغ و تعداد را نگاشت کنید. ستون «ماه» الزامی نیست: با نگاشت تاریخ معتبر فاکتور، نام و ترتیب ماه‌های شمسی خودکار استخراج می‌شود. فایل‌های قدیمی با ستون ماه و بدون تاریخ همچنان گزارش ماهانه می‌سازند.
3. معنی ستون مبلغ را مشخص کنید: **مبلغ کل ردیف** یا **قیمت واحد × تعداد**. واحد پول ریال یا تومان قابل انتخاب است؛ گزارش به تومان نمایش داده می‌شود.
4. در صورت نیاز، افرادی را که نباید در گزارش باشند در بخش «کارشناسان حذف‌شده» انتخاب کنید.
5. ماه‌ها را انتخاب و مرتب کنید. تعداد ماه‌ها محدود به سه ماه نیست.
6. در صفحهٔ ساخت، بازهٔ **ماهانه، هفتگی یا ۱۰روزه** را انتخاب کنید، مسیر مقصد را تعیین کرده و **ساخت داشبورد** را بزنید. نام پیش‌فرض خروجی نسخهٔ ۲ به `-dashboard-v2.html` ختم می‌شود.

بازهٔ انتخابی در فیلترهای بالای گزارش، روند فروش و مناطق و نمودار و جزئیات خرید مشتریان اعمال می‌شود. هفته از شنبه تا جمعه است و می‌تواند از مرز ماه عبور کند. دهه‌های شمسی روزهای ۱–۱۰، ۱۱–۲۰ و ۲۱ تا پایان ماه هستند، اما در گزارش ۱۰روزه فقط قسمت داخل محدودهٔ اولین تا آخرین تاریخ دادهٔ ماه‌های انتخابی ساخته می‌شود. مثلاً فایل ۱ تا ۲۰ مهر دو بازه دارد؛ فایل ۱۰ مهر تا ۲۰ آبان شامل ۱۰ مهر، ۱۱–۲۰ مهر، ۲۱–۳۰ مهر، ۱–۱۰ آبان و ۱۱–۲۰ آبان است. هیچ دهه‌ای قبل یا بعد از محدودهٔ داده اضافه نمی‌شود. بازه‌های بدون تراکنش داخل محدوده با صفر باقی می‌مانند؛ کنارگذاشتن یک کارشناس محدودهٔ تاریخ اولیه را کوچک نمی‌کند. فقط دادهٔ ماه‌های انتخاب‌شده محاسبه می‌شود؛ هفته‌های مرزی می‌توانند پوشش ناقص داشته باشند. درصد تغییر خام، تفاوت روزهای کاری یا طول بازه را تعدیل نمی‌کند.

برای هفتگی و ۱۰روزه، تمام ردیف‌های انتخابی باید تاریخ معتبر شامل سال، ماه و روز و سازگار با ستون ماه داشته باشند. تاریخ شمسی، میلادی و تاریخ واقعی اکسل پشتیبانی می‌شود. تحلیل‌های مبتنی بر چرخهٔ خرید ماهانه فقط در حالت ماهانه فعال‌اند تا تعداد هفته یا دهه به‌عنوان تعداد ماه تفسیر نشود. انتخاب ماه‌ها در مرحلهٔ قبل، دامنهٔ ورودی گزارش را تعیین می‌کند.

### مدل خرید و ستون‌های تکمیلی

در تنظیمات، الگو را روی «عمومی» بگذارید مگر اینکه سفارش مجدد واقعاً بخشی از مدل کسب‌وکار باشد. برای فروش تکرارشونده، چرخه متعارف خرید را تعیین کنید تا پنجره‌های بازگشت مشتری هم‌اندازه مقایسه شوند. گزینهٔ پروژه‌ای/موردی، هشدارهای وابسته به تکرار را فعال نمی‌کند. این انتخاب فرض تحلیلی است و باید با دانش کسب‌وکار شما تطبیق داشته باشد.

تاریخ، مبلغ تخفیف، استان، شهرستان، گروه کالا، کد مشتری و کد کالا اختیاری‌اند. تخفیف باید مبلغ باشد، نه درصد. اگر ستون مبلغ از قبل خالص است، ستون تخفیف را نگاشت نکنید تا دوباره کم نشود.

هر ردیف اکسل باید یک قلم فاکتور باشد و سطر اول سرستون‌ها باشد. فاکتور یکتا با ترکیب مشتری و شماره فاکتور شناسایی می‌شود. بدون کد مشتری، نام مشتری شناسه اوست.

بدون تاریخ، فقط گزارش ماهانه قابل ساخت است؛ نقاط تاریخچهٔ روزانه در میانهٔ ماه قرار می‌گیرند و تاریخ دقیق خرید نیستند. برنامه برای ساخت گزارش هفتگی یا ۱۰روزه با تاریخ ناقص یا نامعتبر پیام خطا نمایش می‌دهد.

## خروجی

HTML شامل شاخص‌های فروش، فیلتر کارشناس، روند مشتریان و چک‌باکس کنار گذاشتن مشتری از کل داشبورد، روند هفتگی و منطقه‌ای، مقایسه کارشناسان، پارتو و تازگی خرید است. بخش تحلیل بازاریابی نیز پل تغییر فروش مشتریان، تجزیه مبلغ/دفعات سفارش/تعداد مشتری، تغییر ترکیب محصول و منطقه، کوهورت‌های دارای فرصت مشاهده برابر، اولویت‌بندی نسبی RFM، ترکیب سبد و قواعد هم‌خریدی (Support/Confidence/Lift) را در صورت کفایت داده نمایش می‌دهد.

یافته‌ها توصیفی و قاعده‌محورند؛ آستانه‌ها غربالگری داخلی‌اند، نه معیارهای جهانی یا آزمون آماری. نرخ تکرار به‌تنهایی وفاداری یا ریزش را ثابت نمی‌کند، و هم‌خریدی به‌تنهایی اثر فروش افزایشی ندارد. گزارش فروش به‌تنهایی سودآوری، سهم بازار، بازده کمپین یا رابطه علّی را اندازه نمی‌گیرد؛ برای آن‌ها بهای تمام‌شده، داده کمپین/کنترل و اندازه بازار لازم است. هشدارهای محدودیت ورودی کنار توضیح گزارش نمایش داده می‌شوند.

فایل HTML را می‌توان بدون نصب برنامه، پایتون، سرور یا اینترنت با مرورگر باز کرد. برای PDF از چاپ مرورگر (`Ctrl+P` → Save as PDF) استفاده کنید. فونت آنلاین اختیاری است و در نبود اینترنت فونت جایگزین استفاده می‌شود.

هیچ داده‌ای به سرویس بیرونی ارسال نمی‌شود و فایل اکسل تغییر نمی‌کند. داشبورد حاوی داده‌های فروش است؛ فقط با افراد مجاز به اشتراک بگذارید. فایل مقصد موجود فقط پس از تأیید بازنویسی می‌شود.

## توسعه و ساخت

Python 3.13 روی ویندوز:

برای ساخت EXE از محیط مجازی تمیز و وابستگی‌های همین فایل استفاده کنید تا بسته‌های اختیاری و نامرتبط محیط اصلی وارد خروجی نشوند.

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

A Persian, right-to-left **desktop app (PyQt5)** that turns a raw **Excel sales file** into a **standalone HTML dashboard** with charts, trends and sales analysis. Download `SalesDashboard-v2.1.exe` above and run it without installing Python.

### Workflow

1. Pick your Excel file (`xlsx` / `xls` / `xlsm`) and the sales sheet
2. Map columns: expert, customer, invoice no., product, amount, quantity, month (or extract from date)
3. Choose amount semantics (row total vs unit price × qty), currency (Rial/Toman)
4. Optionally exclude specific experts, order months, choose monthly / calendar weekly / ten-day periods on the build page, set destination — then **Build Dashboard**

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
