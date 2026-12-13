# -*- coding: utf-8 -*-
"""
موتور تحلیل فروش برای «داشبوردساز فروش».

ورودی: یک DataFrame خام از اکسل + نگاشت ستون‌ها + تنظیمات.
خروجی: همان ساختار داده‌ای که template.html انتظار دارد.

این ماژول مستقل از رابط گرافیکی است تا بتوان آن را جداگانه تست کرد.
"""
from __future__ import annotations

import html
import math
import re
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from typing import Any

import pandas as pd

try:
    import jdatetime
except Exception:  # pragma: no cover - jdatetime در نصب برنامه هست
    jdatetime = None

# ---------------------------------------------------------------------------
# ثابت‌ها
# ---------------------------------------------------------------------------
FA_DIGITS = str.maketrans('۰۱۲۳۴۵۶۷۸۹٠١٢٣٤٥٦٧٨٩', '01234567890123456789')
MONTH_NAMES = ['فروردین', 'اردیبهشت', 'خرداد', 'تیر', 'مرداد', 'شهریور',
               'مهر', 'آبان', 'آذر', 'دی', 'بهمن', 'اسفند']
MONTH_INDEX = {m: i + 1 for i, m in enumerate(MONTH_NAMES)}
RIAL_PER_TOMAN = 10

# Screening thresholds, not universal industry benchmarks. Findings are
# descriptive prompts for review and must not be read as proof of causality.
INSIGHT_THRESHOLDS = {
    'min_customers_for_concentration': 10,
    'min_customers_for_rate': 30,
    'customer_top5_watch_pct': 45,
    'customer_top5_high_pct': 60,
    'customer_top1_high_pct': 30,
    'discount_watch_pct': 8,
    'discount_high_pct': 12,
    'top_city_watch_pct': 45,
    'top_category_watch_pct': 60,
    'top_product_watch_pct': 35,
    'growth_drop_pct': -15,
    'growth_good_pct': 20,
    'monthly_cv_watch': 0.5,
}

FIELD_DEFS = [
    ('visitor', 'نام کارشناس / ویزیتور', True,
     'فروشنده یا کارشناس مسئول هر ردیف فاکتور'),
    ('customer', 'نام مشتری', True,
     'نام طرف حساب یا مشتری'),
    ('invoice', 'شماره فاکتور', True,
     'برای شمارش فاکتورهای یکتا؛ اگر خالی باشد از مشتری + تاریخ استفاده می‌شود'),
    ('product', 'نام کالا', True,
     'نام قلم کالای فروخته‌شده'),
    ('amount', 'مبلغ / قیمت', True,
     'مبلغ کل ردیف یا قیمت واحد؛ نوع آن را در تنظیمات مشخص کنید'),
    ('units', 'تعداد', True,
     'تعداد واحد فروخته‌شده در هر ردیف'),
    ('month', 'ماه (اختیاری با وجود تاریخ)', False,
     'بدون ستون ماه، نام و ترتیب ماه‌های شمسی از تاریخ فاکتور استخراج می‌شود'),
    ('date', 'تاریخ (اختیاری)', False,
     'بدون ستون ماه الزامی است؛ برای گزارش هفتگی و ۱۰روزه تاریخ کامل لازم است'),
    ('discount', 'تخفیف (اختیاری)', False,
     'مبلغ تخفیف هر ردیف؛ اگر نباشد صفر در نظر گرفته می‌شود'),
    ('city', 'شهرستان (اختیاری)', False,
     'برای تحلیل منطقه‌ای و مقایسه کارشناسان'),
    ('province', 'استان (اختیاری)', False,
     'برای نمودار پوشش استانی'),
    ('category', 'گروه کالا (اختیاری)', False,
     'برای نمودار ترکیب گروه‌های کالایی'),
    ('customer_code', 'کد مشتری (اختیاری)', False,
     'اگر نباشد از نام مشتری به عنوان کد استفاده می‌شود'),
    ('product_code', 'کد کالا (اختیاری)', False,
     'اگر نباشد از نام کالا استفاده می‌شود'),
]
FIELD_KEYS = [f[0] for f in FIELD_DEFS]
REQUIRED = {f[0] for f in FIELD_DEFS if f[2]}

SYNONYMS = {
    'visitor': ['نام ویزیتور', 'ویزیتور', 'نام کارشناس', 'کارشناس', 'فروشنده', 'نام فروشنده',
                'visitor', 'salesperson', 'sales_rep', 'seller'],
    'customer': ['نام طرف حساب', 'نام مشتری', 'مشتری', 'طرف حساب', 'customer', 'customer_name',
                 'client', 'buyer'],
    'customer_code': ['کد طرف حساب', 'کد مشتری', 'شناسه مشتری', 'customer_code', 'customer_id',
                      'client_code'],
    'invoice': ['شماره فاکتور', 'شماره سند', 'شماره فاکتور فروش', 'فاکتور', 'invoice', 'invoice_no',
                'invoice_number', 'bill_no'],
    'product': ['نام کالا', 'کالا', 'نام محصول', 'محصول', 'شرح کالا', 'product', 'product_name',
                'item', 'description'],
    'product_code': ['کد کالا', 'شناسه کالا', 'product_code', 'product_id', 'item_code', 'sku'],
    'category': ['نام گروه اصلی', 'گروه کالا', 'گروه اصلی', 'دسته بندی', 'دسته', 'category',
                 'product_group', 'group'],
    'amount': ['جمع کل مبلغ', 'مبلغ کل', 'مبلغ', 'قیمت', 'قیمت واحد', 'فی', 'total', 'amount',
               'price', 'total_price', 'line_total'],
    'units': ['تعداد جزء', 'تعداد', 'تعداد واحد', 'مقدار', 'quantity', 'qty', 'units', 'count'],
    'discount': ['جمع تخفیفات', 'تخفیف', 'مبلغ تخفیف', 'discount', 'discount_amount'],
    'month': ['ماه', 'نام ماه', 'دوره', 'ماه فروش', 'month', 'month_name', 'period'],
    'date': ['تاریخ', 'تاریخ فاکتور', 'تاریخ فروش', 'date', 'invoice_date', 'sale_date'],
    'city': ['شهرستان', 'شهر', 'city', 'town'],
    'province': ['استان', 'province', 'state'],
}


# ---------------------------------------------------------------------------
# ابزارهای عددی و متنی
# ---------------------------------------------------------------------------
def fa_num(v: int | float, digits: int = 0) -> str:
    """عدد با جداکننده هزارگان و ارقام فارسی (برای متن‌های رابط)."""
    s = f'{v:,.{digits}f}'
    return s.translate(str.maketrans('0123456789', '۰۱۲۳۴۵۶۷۸۹'))


def to_number(v: Any) -> float:
    if v is None:
        return 0.0
    if isinstance(v, bool):
        return float(v)
    if isinstance(v, (int, float)):
        try:
            if math.isnan(float(v)):
                return 0.0
        except Exception:
            pass
        return float(v)
    s = str(v).translate(FA_DIGITS).strip()
    if not s or s.lower() in ('nan', 'none', 'null', '-'):
        return 0.0
    s = s.replace(',', '').replace('٬', '').replace(' ', '').replace('\u200c', '')
    s = s.replace('−', '-').replace('٫', '.')
    neg = s.startswith('(') and s.endswith(')')
    if neg:
        s = s[1:-1]
    try:
        x = float(s)
        return -x if neg else x
    except Exception:
        return 0.0


def to_text(v: Any, default: str = '') -> str:
    if v is None:
        return default
    if isinstance(v, float) and math.isnan(v):
        return default
    s = str(v).strip()
    if s.lower() in ('nan', 'none', 'nat'):
        return default
    return s


def normalize_month(v: Any) -> str | None:
    """تبدیل مقدار ستون ماه به نام ماه فارسی (اگر ممکن باشد)."""
    if v is None:
        return None
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        try:
            x = int(v)
            if 1 <= x <= 12:
                return MONTH_NAMES[x - 1]
        except Exception:
            pass
    s = to_text(v).translate(FA_DIGITS).strip()
    if not s:
        return None
    compact = s.replace(' ', '').replace('\u200c', '')
    for name in MONTH_NAMES:
        if name in compact:
            return name
    # 1405/06 یا 06 یا 6
    m = re.fullmatch(r'(?:\d{2,4}[/\-])?(\d{1,2})', compact)
    if m:
        x = int(m.group(1))
        if 1 <= x <= 12:
            return MONTH_NAMES[x - 1]
    return s


def _gregorian_to_jalali(d: date) -> tuple[int, int, int]:
    if jdatetime is not None:
        j = jdatetime.date.fromgregorian(date=datetime(d.year, d.month, d.day))
        return j.year, j.month, j.day
    # الگوریتم پشتیبان (میلادی → جلالی)
    gy, gm, gd = d.year, d.month, d.day
    g_d_m = [0, 31, 59, 90, 120, 151, 181, 212, 243, 273, 304, 334]
    gy2 = gy - 1600
    gm2 = gm - 1
    gd2 = gd - 1
    g_day_no = 365 * gy2 + (gy2 + 3) // 4 - (gy2 + 99) // 100 + (gy2 + 399) // 400
    g_day_no += g_d_m[gm2] + gd2
    if gm > 2 and ((gy % 4 == 0 and gy % 100 != 0) or gy % 400 == 0):
        g_day_no += 1
    j_day_no = g_day_no - 79
    j_np = j_day_no // 12053
    j_day_no %= 12053
    jy = 979 + 33 * j_np + 4 * (j_day_no // 1461)
    j_day_no %= 1461
    if j_day_no >= 366:
        jy += (j_day_no - 1) // 365
        j_day_no = (j_day_no - 1) % 365
    jm = 1
    for i in range(11):
        md = 31 if i < 6 else 30
        if j_day_no < md:
            break
        j_day_no -= md
        jm += 1
    return jy, jm, j_day_no + 1


@dataclass
class ParsedDate:
    label: str
    day: int
    month: str | None
    year: int | None


def parse_date(v: Any) -> ParsedDate | None:
    """تاریخ را به تاریخ جلالی (YYYY/MM/DD) تبدیل می‌کند."""
    if v is None:
        return None
    if isinstance(v, pd.Timestamp):
        if pd.isna(v):
            return None
        jy, jm, jd = _gregorian_to_jalali(v.date())
        return ParsedDate(f'{jy:04d}/{jm:02d}/{jd:02d}', jd, MONTH_NAMES[jm - 1], jy)
    if isinstance(v, datetime):
        jy, jm, jd = _gregorian_to_jalali(v.date())
        return ParsedDate(f'{jy:04d}/{jm:02d}/{jd:02d}', jd, MONTH_NAMES[jm - 1], jy)
    if isinstance(v, date):
        jy, jm, jd = _gregorian_to_jalali(v)
        return ParsedDate(f'{jy:04d}/{jm:02d}/{jd:02d}', jd, MONTH_NAMES[jm - 1], jy)
    if isinstance(v, (int, float)) and not isinstance(v, bool):
        try:
            if 20000 <= float(v) <= 80000:  # سریال تاریخ اکسل
                dt = pd.to_datetime(float(v), unit='D', origin='1899-12-30')
                jy, jm, jd = _gregorian_to_jalali(dt.date())
                return ParsedDate(f'{jy:04d}/{jm:02d}/{jd:02d}', jd, MONTH_NAMES[jm - 1], jy)
        except Exception:
            pass

    s = to_text(v).translate(FA_DIGITS).strip()
    if not s:
        return None
    s = s.replace('-', '/').replace('.', '/')
    m = re.search(r'(\d{4})/(\d{1,2})/(\d{1,2})', s)
    if m:
        y, mo, d = (int(x) for x in m.groups())
        if 1200 <= y <= 1600 and 1 <= mo <= 12 and 1 <= d <= 31:
            return ParsedDate(f'{y:04d}/{mo:02d}/{d:02d}', d, MONTH_NAMES[mo - 1], y)
        if 1900 <= y <= 2200:
            try:
                jy, jm, jd = _gregorian_to_jalali(date(y, mo, d))
                return ParsedDate(f'{jy:04d}/{jm:02d}/{jd:02d}', jd, MONTH_NAMES[jm - 1], jy)
            except Exception:
                pass
    m = re.search(r'(\d{1,2})/(\d{1,2})/(\d{4})', s)
    if m:
        d, mo, y = (int(x) for x in m.groups())
        if 1900 <= y <= 2200:
            try:
                jy, jm, jd = _gregorian_to_jalali(date(y, mo, d))
                return ParsedDate(f'{jy:04d}/{jm:02d}/{jd:02d}', jd, MONTH_NAMES[jm - 1], jy)
            except Exception:
                pass
    # نام ماه داخل متن
    for i, name in enumerate(MONTH_NAMES):
        if name in s:
            ym = re.search(r'(1[23-4]\d{2})', s)
            year = int(ym.group(1)) if ym else None
            remainder = s.replace(name, ' ')
            if ym:
                remainder = remainder.replace(ym.group(1), '')
            dm = re.search(r'\b(\d{1,2})\b', remainder)
            if not dm or not 1 <= int(dm.group(1)) <= 31:
                return None
            day = int(dm.group(1))
            label = f'{year:04d}/{i+1:02d}/{day:02d}' if year else f'{name} {day:02d}'
            return ParsedDate(label, day, name, year)
    # فقط ماه و روز بدون سال
    m = re.fullmatch(r'(\d{1,2})/(\d{1,2})', s)
    if m:
        mo, d = int(m.group(1)), int(m.group(2))
        if 1 <= mo <= 12 and 1 <= d <= 31:
            return ParsedDate(f'{MONTH_NAMES[mo-1]} {d:02d}', d, MONTH_NAMES[mo - 1], None)
    return None


def detect_columns(columns: list[str]) -> dict[str, str | None]:
    """حدس خودکار نگاشت ستون‌ها بر اساس نام سرستون‌ها."""
    normalized = {}
    for c in columns:
        key = str(c).strip().lower()
        key = key.replace('ي', 'ی').replace('ك', 'ک')
        key = re.sub(r'[\s_\-()]+', '', key)
        normalized[str(c)] = key
    result: dict[str, str | None] = {}
    used: set[str] = set()
    for field_key in FIELD_KEYS:
        best = None
        best_score = 0
        for col, norm in normalized.items():
            if col in used:
                continue
            for syn in SYNONYMS.get(field_key, []):
                s = syn.lower().replace('ي', 'ی').replace('ك', 'ک')
                s = re.sub(r'[\s_\-()]+', '', s)
                if norm == s:
                    score = 100
                elif norm.startswith(s) or s.startswith(norm):
                    score = 70
                elif s in norm:
                    score = 50
                else:
                    continue
                if score > best_score:
                    best, best_score = col, score
        if best:
            result[field_key] = best
            used.add(best)
        else:
            result[field_key] = None
    return result


# ---------------------------------------------------------------------------
# آماده‌سازی داده
# ---------------------------------------------------------------------------
@dataclass
class Prepared:
    df: pd.DataFrame
    months: list[str]
    month_counts: dict[str, int]
    visitors: list[str]
    has_dates: bool
    date_span: tuple[str, str] | None
    warnings: list[str] = field(default_factory=list)
    source_rows: int = 0
    mapped_fields: list[str] = field(default_factory=list)
    missing_invoice_rows: int = 0


def calendar_date(parsed: ParsedDate | None) -> date | None:
    if parsed is None or parsed.year is None or parsed.month not in MONTH_INDEX:
        return None
    if jdatetime is None:
        return None
    try:
        return jdatetime.date(parsed.year, MONTH_INDEX[parsed.month], parsed.day).togregorian()
    except ValueError:
        return None


def date_label(value: date) -> str:
    year, month, day = _gregorian_to_jalali(value)
    return f'{year:04d}/{month:02d}/{day:02d}'


def calendar_periods(df: pd.DataFrame, interval: str,
                     month_dates: list[date]) -> tuple[pd.DataFrame, list[dict], list[str]]:
    """Keep calendar buckets; clip ten-day coverage to the source date span."""
    if df['calendar_date'].isna().any():
        raise ValueError('برای بازه هفتگی یا ۱۰روزه، همه ردیف‌های انتخابی باید تاریخ معتبر شامل سال، ماه و روز داشته باشند. ستون تاریخ را نگاشت و اصلاح کنید یا بازه ماهانه را انتخاب کنید.')
    if not df['date_matches_month'].all():
        raise ValueError('ماه بعضی ردیف‌ها با تاریخ فاکتور مطابقت ندارد؛ پیش از ساخت گزارش هفتگی یا ۱۰روزه، نگاشت ماه و تاریخ را اصلاح کنید.')
    selected_months = sorted({(p.year, p.month) for p in
                              (jdatetime.date.fromgregorian(date=d) for d in month_dates)})
    coverage_start, coverage_end = min(month_dates), max(month_dates)
    ranges = []
    for year, month in selected_months:
        start = jdatetime.date(year, month, 1).togregorian()
        next_year, next_month = (year + 1, 1) if month == 12 else (year, month + 1)
        end = jdatetime.date(next_year, next_month, 1).togregorian() - timedelta(days=1)
        if interval == 'ten_day':
            start, end = max(start, coverage_start), min(end, coverage_end)
        ranges.append((start, end))
    origin = ranges[0][0]
    selected_days = {start + timedelta(days=i) for start, end in ranges
                     for i in range((end - start).days + 1)}
    bounds = set()
    if interval == 'weekly':
        for value in selected_days:
            start = value - timedelta(days=(value.weekday() - 5) % 7)
            bounds.add((start, start + timedelta(days=6)))
    else:
        for (year, month), (range_start, range_end) in zip(selected_months, ranges):
            month_start = jdatetime.date(year, month, 1).togregorian()
            for offset in (0, 10, 20):
                start = max(month_start + timedelta(days=offset), range_start)
                end = min(month_start + timedelta(days=offset + 9), range_end) if offset < 20 else range_end
                if start <= end:
                    bounds.add((start, end))
    periods, lookup = [], {}
    for index, (start, end) in enumerate(sorted(bounds)):
        label = f'{date_label(start)} تا {date_label(end)}'
        periods.append({'label': label, 'start': date_label(start), 'end': date_label(end),
                        'start_day': (start - origin).days + 1,
                        'end_day': (end - origin).days + 1,
                        'days': (end - start).days + 1,
                        'selected_days': sum(start <= d <= end for d in selected_days)})
        for offset in range((end - start).days + 1):
            lookup[start + timedelta(days=offset)] = index
    df = df.copy()
    df['mi'] = df['calendar_date'].map(lookup)
    df['month'] = df['mi'].map(lambda index: periods[index]['label'])
    df['dseq'] = df['calendar_date'].map(lambda value: (value - origin).days + 1)
    labels = [''] + [date_label(origin + timedelta(days=i))
                     for i in range((ranges[-1][1] - origin).days + 1)]
    return df, periods, labels


def prepare(df_raw: pd.DataFrame, mapping: dict[str, str | None],
            options: dict[str, Any] | None = None) -> Prepared:
    """DataFrame خام را به ستون‌های استاندارد تبدیل می‌کند (بدون تجمیع)."""
    options = options or {}
    warnings: list[str] = []
    df_raw = df_raw.reset_index(drop=True).copy()
    df_raw.columns = [str(c) for c in df_raw.columns]

    def col(key: str) -> str | None:
        v = mapping.get(key)
        return v if v in df_raw.columns else None

    n = len(df_raw)
    if n == 0:
        raise ValueError('فایل انتخابی هیچ ردیفی ندارد.')

    # --- اعداد ---
    units_s = (df_raw[col('units')] if col('units') else pd.Series([0] * n)).map(to_number)
    amount_raw = (df_raw[col('amount')] if col('amount') else pd.Series([0] * n)).map(to_number)
    amount_mode = options.get('amount_mode', 'total')
    if amount_mode == 'unit':
        gross = amount_raw * units_s
    else:
        gross = amount_raw
    disc = (df_raw[col('discount')] if col('discount') else pd.Series([0] * n)).map(to_number)

    source_currency = options.get('currency', 'rial')
    if source_currency == 'rial':
        gross = gross / RIAL_PER_TOMAN
        disc = disc / RIAL_PER_TOMAN

    # --- ابعاد ---
    visitor = (df_raw[col('visitor')] if col('visitor') else pd.Series(['نامشخص'] * n)).map(
        lambda x: to_text(x, 'نامشخص'))
    customer = (df_raw[col('customer')] if col('customer') else pd.Series(['نامشخص'] * n)).map(
        lambda x: to_text(x, 'نامشخص'))
    customer_code = (df_raw[col('customer_code')] if col('customer_code') else customer).map(
        lambda x: to_text(x, 'نامشخص'))
    # کد تکراری/خالی → نام مشتری
    customer_code = pd.Series(
        [c if c and c != 'نامشخص' else nm for c, nm in zip(customer_code, customer)],
        index=df_raw.index)

    product = (df_raw[col('product')] if col('product') else pd.Series(['نامشخص'] * n)).map(
        lambda x: to_text(x, 'نامشخص'))
    product_code = (df_raw[col('product_code')] if col('product_code') else product).map(
        lambda x: to_text(x, 'نامشخص'))
    category = (df_raw[col('category')] if col('category') else pd.Series(['نامشخص'] * n)).map(
        lambda x: to_text(x, 'نامشخص'))
    city = (df_raw[col('city')] if col('city') else pd.Series(['نامشخص'] * n)).map(
        lambda x: to_text(x, 'نامشخص'))
    province = (df_raw[col('province')] if col('province') else pd.Series(['نامشخص'] * n)).map(
        lambda x: to_text(x, 'نامشخص'))
    invoice = (df_raw[col('invoice')] if col('invoice') else pd.Series([''] * n)).map(
        lambda x: to_text(x, ''))
    missing_invoice_rows = int(invoice.eq('').sum())
    if missing_invoice_rows:
        warnings.append(f'{missing_invoice_rows:,} ردیف شماره فاکتور ندارد؛ شمارش سفارش و تحلیل تکرار خرید ممکن است دقیق نباشد.')

    # --- تاریخ و ماه ---
    has_dates = col('date') is not None
    parsed_dates: list[ParsedDate | None] = []
    if has_dates:
        parsed_dates = [parse_date(x) for x in df_raw[col('date')]]
        if sum(1 for p in parsed_dates if p) < max(1, int(n * 0.5)):
            warnings.append('بیشتر مقادیر ستون تاریخ قابل خواندن نبودند؛ از ستون ماه استفاده شد.')
            has_dates = False
    month_col = col('month')
    raw_month_labels: list[str | None] = []
    if month_col:
        raw_month_labels = [normalize_month(x) for x in df_raw[month_col]]
    elif not has_dates:
        raise ValueError('برای تشخیص دوره باید ستون «ماه» یا «تاریخ» را نگاشت کنید.')
    if not month_col and any(calendar_date(p) is None for p in parsed_dates):
        raise ValueError('بدون ستون ماه، همه ردیف‌ها باید تاریخ معتبر شامل سال، ماه و روز داشته باشند تا ماه شمسی تشخیص داده شود.')

    # اگر ستون ماه خالی است، از تاریخ استخراج کن
    derived_months = [p.month if p else None for p in parsed_dates] if has_dates else []
    month_labels: list[str] = []
    for i in range(n):
        lbl = raw_month_labels[i] if i < len(raw_month_labels) else None
        if not lbl and i < len(derived_months):
            lbl = derived_months[i]
        month_labels.append(lbl or 'نامشخص')

    # اگر چند سال داریم، سال را به برچسب اضافه کن (فقط وقتی ماه از تاریخ آمده)
    years = sorted({p.year for p in parsed_dates if p and p.year})
    if has_dates and len(years) > 1:
        month_labels = [
            (f'{lbl} {p.year}' if p and p.year else lbl)
            for lbl, p in zip(month_labels, parsed_dates)
        ]

    # --- روز و برچسب تاریخ ---
    days: list[int] = []
    date_labels: list[str] = []
    for i in range(n):
        p = parsed_dates[i] if i < len(parsed_dates) else None
        if p:
            days.append(max(1, min(p.day, 31)))
            date_labels.append(p.label)
        else:
            # بدون تاریخ: روز وسط ماه، برای اینکه روند هفتگی حداقل یک نقطه در ماه داشته باشد
            days.append(15)
            date_labels.append(f'{month_labels[i]} ۱۵')

    # --- ماه‌های موجود و ترتیب پیش‌فرض ---
    counts: dict[str, int] = {}
    first_seen: dict[str, int] = {}
    for i, lbl in enumerate(month_labels):
        counts[lbl] = counts.get(lbl, 0) + 1
        if lbl not in first_seen:
            first_seen[lbl] = i
    months = list(counts.keys())

    def month_sort_key(lbl: str) -> tuple:
        # برچسب‌هایی مثل «شهریور ۱۴۰۵»
        s = lbl.translate(FA_DIGITS)
        m = re.search(r'(1\d{3})', s)
        year = int(m.group(1)) if m else 0
        base = s.replace(str(year), '').strip() if year else s
        mi = next((i + 1 for i, nm in enumerate(MONTH_NAMES) if nm in base), 99)
        return (year, mi, first_seen.get(lbl, 0))

    if len(months) > 1:
        months.sort(key=month_sort_key)

    # --- فاکتور یکتا ---
    invoice_keys: list[str] = []
    for i in range(n):
        inv = invoice[i]
        if not inv:
            inv = f'{date_labels[i]}' if has_dates else month_labels[i]
        invoice_keys.append(f'{customer_code[i]}#{inv}')

    df = pd.DataFrame({
        'visitor': visitor.values,
        'customer': customer.values,
        'customer_code': customer_code.values,
        'invoice': invoice_keys,
        'product': product.values,
        'product_code': product_code.values,
        'category': category.values,
        'city': city.values,
        'province': province.values,
        'month': month_labels,
        'date_label': date_labels,
        'day': days,
        'calendar_date': [calendar_date(p) for p in parsed_dates] if parsed_dates else [None] * n,
        'date_matches_month': [bool(p and normalize_month(month_labels[i]) == p.month)
                               for i, p in enumerate(parsed_dates)] if parsed_dates else [False] * n,
        'gross': gross.astype(float).values,
        'disc': disc.astype(float).values,
    })
    df['net'] = df['gross'] - df['disc']
    df['units'] = units_s.astype(float).values

    visitors = (df.groupby('visitor')['net'].sum().sort_values(ascending=False).index.tolist())
    visitors = [str(v) for v in visitors]

    date_span = None
    if has_dates:
        labels = [p.label for p in parsed_dates if p]
        if labels:
            date_span = (min(labels), max(labels))

    return Prepared(
        df=df,
        months=months,
        month_counts=counts,
        visitors=visitors,
        has_dates=has_dates,
        date_span=date_span,
        warnings=warnings,
        source_rows=n,
        mapped_fields=[key for key in FIELD_KEYS if col(key)],
        missing_invoice_rows=missing_invoice_rows,
    )


# ---------------------------------------------------------------------------
# تجمیع و ساخت خروجی داشبورد
# ---------------------------------------------------------------------------
def build_dashboard(prepared: Prepared, months_order: list[str],
                    options: dict[str, Any] | None = None) -> dict[str, Any]:
    options = options or {}
    interval = options.get('report_interval', 'monthly')
    if interval not in ('monthly', 'weekly', 'ten_day'):
        raise ValueError('بازه گزارش معتبر نیست.')
    months = [m for m in months_order if m in prepared.months]
    if not months:
        months = prepared.months[:]
    if not months:
        raise ValueError('هیچ ماهی برای گزارش انتخاب نشده است.')
    midx = {m: i for i, m in enumerate(months)}

    df = prepared.df[prepared.df['month'].isin(months)].copy()
    if df.empty:
        raise ValueError('در ماه‌های انتخاب‌شده هیچ ردیفی وجود ندارد.')

    month_dates = df.loc[df['date_matches_month'], 'calendar_date'].dropna().tolist()

    excluded_visitors = [v for v in options.get('excluded_visitors', []) if v]
    if excluded_visitors:
        df = df[~df['visitor'].isin(excluded_visitors)].copy()
    if df.empty:
        raise ValueError('پس از حذف کارشناسان انتخاب‌شده، داده‌ای باقی نماند.')

    source_months = months[:]
    periods = []
    calendar_labels = None
    if interval == 'monthly':
        df['mi'] = df['month'].map(midx)
        df['dseq'] = df['mi'] * 32 + df['day']
        periods = [{'label': month, 'start_day': i * 32 + 1, 'end_day': i * 32 + 31}
                   for i, month in enumerate(months)]
    else:
        df, periods, calendar_labels = calendar_periods(df, interval, month_dates)
        months = [period['label'] for period in periods]
        midx = {month: i for i, month in enumerate(months)}
    df = df.sort_values(['mi', 'dseq']).reset_index(drop=True)

    visitors = (df.groupby('visitor')['net'].sum().sort_values(ascending=False).index.tolist())
    visitors = [str(v) for v in visitors]
    total_customers = int(df['customer_code'].nunique())
    first_mi = df.groupby('customer_code')['mi'].min()

    source = options.get('source') or 'فایل اکسل'
    sheet = options.get('sheet') or ''
    source_currency = 'ریال' if options.get('currency', 'rial') == 'rial' else 'تومان'
    price_mode = options.get('amount_mode', 'total')

    # ---------- توابع تجمیع ----------
    def concentration(values: pd.Series, names: dict[str, str] | None = None) -> dict[str, Any]:
        # منفی‌شدن فروش خالص یک مشتری نباید سهم تمرکز را معکوس کند.
        ranked = values[values > 0].sort_values(ascending=False)
        positive_total = float(ranked.sum())
        if positive_total <= 0:
            return {'entities': int(len(values)), 'positive_entities': 0, 'basis': 'positive_net', 'total': 0,
                    'top1_pct': 0, 'top3_pct': 0, 'top5_pct': 0, 'top10_pct': 0,
                    'hhi': 0, 'effective_entities': 0, 'top': []}
        shares = ranked / positive_total * 100
        hhi = float((shares ** 2).sum())
        return {
            'entities': int(len(values)), 'positive_entities': int(len(ranked)), 'basis': 'positive_net', 'total': positive_total,
            'top1_pct': float(shares.head(1).sum()),
            'top3_pct': float(shares.head(3).sum()),
            'top5_pct': float(shares.head(5).sum()),
            'top10_pct': float(shares.head(10).sum()),
            'hhi': hhi,
            'effective_entities': 10000 / hhi if hhi else 0,
            'top': [{'name': str((names or {}).get(str(key), key)),
                     'net': float(value), 'share': float(shares.loc[key])}
                    for key, value in ranked.head(5).items()],
        }

    def agg(g: pd.DataFrame) -> dict[str, Any]:
        net = float(g['net'].sum())
        gross = float(g['gross'].sum())
        disc = float(g['disc'].sum())
        positive_gross = g[g['gross'] > 0]
        discount_denominator = float(positive_gross['gross'].sum())
        discount_numerator = float(positive_gross['disc'].sum())
        units = float(g['units'].sum())
        invoices = int(g['invoice'].nunique())
        customers = int(g['customer_code'].nunique())
        visitors_n = int(g['visitor'].nunique())
        cities = int(g['city'].nunique())
        provinces = int(g['province'].nunique())
        per_cust_inv = g.groupby('customer_code')['invoice'].nunique()
        repeat = int((per_cust_inv >= 2).sum())
        heavy = int((per_cust_inv >= 5).sum())
        cust_sales = g.groupby('customer_code')['net'].sum().sort_values(ascending=False)
        vis_sales = g.groupby('visitor')['net'].sum().sort_values(ascending=False)
        cust_names = g.groupby('customer_code')['customer'].first().to_dict()
        customer_concentration = concentration(cust_sales, cust_names)
        product_concentration = concentration(g[g['product'] != 'نامشخص'].groupby('product')['net'].sum())
        category_concentration = concentration(g[g['category'] != 'نامشخص'].groupby('category')['net'].sum())
        city_concentration = concentration(g[g['city'] != 'نامشخص'].groupby('city')['net'].sum())
        visitor_concentration = concentration(vis_sales)
        cr5_cust = customer_concentration['top5_pct']
        cr5_vis = visitor_concentration['top5_pct']
        return {
            'net': net,
            'gross': gross,
            'disc': disc,
            'units': units,
            'invoices': invoices,
            'customers': customers,
            'visitors': visitors_n,
            'cities_covered': cities,
            'provinces_covered': provinces,
            'days': int(g['dseq'].nunique()),
            'aov': net / invoices if invoices else 0,
            'aur': net / units if units else 0,
            'units_per_inv': units / invoices if invoices else 0,
            'inv_per_cust': invoices / customers if customers else 0,
            'disc_rate': discount_numerator / discount_denominator * 100 if discount_denominator else 0,
            'repeat_customers': repeat,
            'repeat_rate': repeat / customers * 100 if customers else 0,
            'heavy_customers': heavy,
            'heavy_rate': heavy / customers * 100 if customers else 0,
            'cr5_cust': cr5_cust,
            'cr5_vis': cr5_vis,
            'customer_concentration': customer_concentration,
            'product_concentration': product_concentration,
            'category_concentration': category_concentration,
            'city_concentration': city_concentration,
            'visitor_concentration': visitor_concentration,
            'penetration': customers / total_customers * 100 if total_customers else 0,
        }

    def top_products(g: pd.DataFrame, k: int = 8) -> list[dict]:
        t = (g.groupby(['product_code', 'product'], as_index=False)
             .agg(units=('units', 'sum'), net=('net', 'sum'), invoices=('invoice', 'nunique')))
        t = t.sort_values('units', ascending=False).head(k)
        total_units = float(g['units'].sum())
        return [{
            'name': str(r['product']),
            'units': float(r['units']),
            'net': float(r['net']),
            'invoices': int(r['invoices']),
            'share': float(r['units'] / total_units * 100) if total_units else 0.0,
        } for _, r in t.iterrows()]

    def top_visitors(g: pd.DataFrame, k: int = 8) -> list[dict]:
        t = (g.groupby('visitor', as_index=False)
             .agg(net=('net', 'sum'), units=('units', 'sum'),
                  invoices=('invoice', 'nunique'), customers=('customer_code', 'nunique')))
        t = t.sort_values('net', ascending=False)
        total = float(g['net'].sum())
        rows = [{
            'name': str(r['visitor']),
            'net': float(r['net']),
            'units': float(r['units']),
            'invoices': int(r['invoices']),
            'customers': int(r['customers']),
            'share': float(r['net'] / total * 100) if total else 0.0,
        } for _, r in t.iterrows()]
        if len(rows) > k:
            head, tail = rows[:k], rows[k:]
            head.append({
                'name': 'سایر ویزیتورها',
                'net': sum(x['net'] for x in tail),
                'units': sum(x['units'] for x in tail),
                'invoices': sum(x['invoices'] for x in tail),
                'customers': sum(x['customers'] for x in tail),
                'share': sum(x['share'] for x in tail),
            })
            return head
        return rows

    def top_categories(g: pd.DataFrame, k: int = 7) -> list[dict]:
        t = (g.groupby('category', as_index=False)
             .agg(net=('net', 'sum'), units=('units', 'sum')).sort_values('net', ascending=False))
        total = float(g['net'].sum())
        rows = [{'name': str(r['category']), 'net': float(r['net']), 'units': float(r['units']),
                 'share': float(r['net'] / total * 100) if total else 0.0}
                for _, r in t.iterrows()]
        if len(rows) > k:
            head, tail = rows[:k], rows[k:]
            head.append({'name': 'سایر گروه‌ها',
                         'net': sum(x['net'] for x in tail),
                         'units': sum(x['units'] for x in tail),
                         'share': sum(x['share'] for x in tail)})
            return head
        return rows

    def geo(g: pd.DataFrame, k: int = 6) -> tuple[list[dict], list[dict]]:
        prov = (g.groupby('province', as_index=False)
                .agg(net=('net', 'sum'), units=('units', 'sum'),
                     customers=('customer_code', 'nunique')).sort_values('net', ascending=False))
        total = float(g['net'].sum())
        provinces = [{'name': str(r['province']), 'net': float(r['net']), 'units': float(r['units']),
                      'customers': int(r['customers']),
                      'share': float(r['net'] / total * 100) if total else 0.0}
                     for _, r in prov.iterrows()]
        ct = (g.groupby('city', as_index=False)
              .agg(net=('net', 'sum'), units=('units', 'sum'),
                   customers=('customer_code', 'nunique'))
              .sort_values('net', ascending=False).head(k))
        cities = [{'name': str(r['city']), 'net': float(r['net']), 'units': float(r['units']),
                   'customers': int(r['customers']),
                   'share': float(r['net'] / total * 100) if total else 0.0}
                  for _, r in ct.iterrows()]
        return provinces, cities

    def daily(g: pd.DataFrame) -> list[dict]:
        if g.empty:
            return []
        lo, hi = int(g['dseq'].min()), int(g['dseq'].max())
        s = g.groupby('dseq').agg(net=('net', 'sum'), units=('units', 'sum'))
        label = g.groupby('dseq')['date_label'].first()
        rows = []
        for i in range(lo, hi + 1):
            d = s.loc[i] if i in s.index else None
            rows.append({'d': str(label.get(i, '')),
                         'net': float(d['net']) if d is not None else 0.0,
                         'units': float(d['units']) if d is not None else 0.0})
        return rows

    def pareto(g: pd.DataFrame) -> dict | None:
        t = g[g['product'] != 'نامشخص'].groupby('product')['net'].sum().sort_values(ascending=False)
        t = t[t > 0]
        total = float(t.sum())
        if total <= 0 or not len(t):
            return None
        cum = t.cumsum() / total * 100
        n = len(t)
        points = []
        for p in range(10, 101, 10):
            k = max(1, int(round(n * p / 100)))
            points.append([p, round(float(cum.iloc[k - 1]), 2)])
        k20 = max(1, int(round(n * 0.2)))
        k80 = min(int((cum < 80).sum()) + 1, n)
        return {'points': points,
                'top20_rev': round(float(t.iloc[:k20].sum()) / total * 100, 1),
                'top20_n': k20, 'n_products': int(n),
                'p80_products': k80, 'p80_share': round(k80 / n * 100, 1)}

    cust_last = df.groupby('customer_code')['mi'].max().to_dict()
    cust_net_all = df.groupby('customer_code')['net'].sum().to_dict()

    def recency_defs() -> list[tuple[str, Any]]:
        n = len(months)
        last = n - 1
        active_start = n - 3 if n >= 4 else max(0, n - 2)
        if active_start >= last:
            active_label = f'فعال — آخرین خرید در {months[last]}'
        elif active_start == last - 1:
            active_label = f'فعال — آخرین خرید در {months[active_start]}'
        else:
            active_label = f'فعال — آخرین خرید در {months[active_start]} تا {months[last-1]}'
        if active_start == 1:
            risk_label = f'قدیمی‌تر — فقط {months[0]} خرید کرده'
        elif active_start > 1:
            risk_label = f'قدیمی‌تر — آخرین خرید پیش از {months[active_start]}'
        else:
            risk_label = 'قدیمی‌تر — آخرین خرید در بازه‌های قبل'
        return [
            (f'تازه — آخرین خرید در {months[last]}', lambda m: m == last),
            (active_label, lambda m: active_start <= m <= last - 1),
            (risk_label, lambda m: m < active_start),
        ]

    def recency(codes: list[str]) -> list[dict]:
        out = []
        for label, test in recency_defs():
            sel = [c for c in codes if test(cust_last.get(c, -1))]
            out.append({'label': label, 'customers': len(sel),
                        'net': round(sum(cust_net_all.get(c, 0.0) for c in sel))})
        return out

    # ---------- قیف ماندگاری ----------
    month_sets = [set(df[df['month'] == m]['customer_code'].unique()) for m in months]
    cohort = month_sets[0]
    later = set().union(*month_sets[1:]) if len(month_sets) > 1 else set()
    returned = cohort & later
    loyal = set.intersection(*month_sets) if len(month_sets) > 1 else set(cohort)
    funnel = [
        {'label': 'مشتریان پایگاه', 'value': total_customers,
         'note': 'کل مشتریانی که حداقل یک بار خرید کرده‌اند'},
        {'label': f'خریداران {months[0]}', 'value': len(cohort),
         'note': 'کوهورت آغاز دوره؛ مبنا اندازه‌گیری ماندگاری'},
        {'label': 'بازگشتی‌ها', 'value': len(returned),
         'note': f'از کوهورت {months[0]}، در بازه‌های بعد دوباره خرید کرده‌اند'},
        {'label': f'حاضر در همه {fa_num(len(months))} بازه', 'value': len(loyal),
         'note': 'در همه بازه‌های گزارش خرید کرده‌اند؛ وفاداری قطعی نیست'},
    ]

    # ---------- روند ماهانه ----------
    new_by_month = {m: int((first_mi == midx[m]).sum()) for m in months}
    retained = {m: int(sum(1 for c in month_sets[i] if first_mi[c] < i))
                for i, m in enumerate(months)}
    monthly = []
    prev = None
    for m in months:
        g = df[df['month'] == m]
        a = agg(g)
        row = {'month': m, 'net': a['net'], 'units': a['units'], 'invoices': a['invoices'],
               'customers': a['customers'], 'aov': a['aov'],
               'disc_rate': a['disc_rate'], 'repeat_rate': a['repeat_rate'],
               'new_customers': new_by_month[m], 'retained': retained[m]}
        if prev is not None:
            row['net_growth'] = (a['net'] - prev['net']) / prev['net'] * 100 if prev['net'] else 0
            row['units_growth'] = (a['units'] - prev['units']) / prev['units'] * 100 if prev['units'] else 0
        else:
            row['net_growth'] = None
            row['units_growth'] = None
        monthly.append(row)
        prev = a

    # ---------- بازه‌ها ----------
    scopes: dict[str, dict] = {}
    for vm in ['all'] + months:
        base = df if vm == 'all' else df[df['month'] == vm]
        for vv in ['all'] + visitors:
            g = base if vv == 'all' else base[base['visitor'] == vv]
            if not len(g):
                continue
            a = agg(g)
            a['products'] = top_products(g)
            a['visitors_list'] = top_visitors(g)
            a['categories'] = top_categories(g)
            a['provinces'], a['cities'] = geo(g)
            a['daily'] = daily(g)
            cs = set(g['customer_code'])
            if vm == 'all':
                a['new_customers'] = int(sum(1 for c in cs if first_mi[c] == 0))
            else:
                a['new_customers'] = int(sum(1 for c in cs if first_mi[c] == midx[vm]))
            a['pareto'] = pareto(g)
            a['recency'] = recency(list(cs))
            if vv == 'all':
                a['visitor_portfolios'] = []
                for rep, rep_df in g.groupby('visitor'):
                    rep_sales = rep_df.groupby('customer_code')['net'].sum()
                    rep_names = rep_df.groupby('customer_code')['customer'].first().to_dict()
                    a['visitor_portfolios'].append({
                        'visitor': str(rep),
                        'customer_concentration': concentration(rep_sales, rep_names),
                    })
            if vm == 'all' and len(months) > 1:
                customer_month = g.groupby(['customer_code', 'mi']).size().unstack(fill_value=0)
                month_counts = customer_month.reindex(columns=range(len(months)), fill_value=0)
                first_buyers = set(customer_month.index[month_counts.get(0, pd.Series(0, index=month_counts.index)) > 0])
                later_buyers = set(customer_month.index[month_counts.drop(columns=[0], errors='ignore').sum(axis=1) > 0])
                all_month_buyers = set(customer_month.index[month_counts.gt(0).all(axis=1)])
                returned_cohort = first_buyers & later_buyers
                loyal_cohort = first_buyers & all_month_buyers
                a['cohort'] = {
                    'first_month_customers': len(first_buyers),
                    'returned_later': len(returned_cohort),
                    'retained_all_months': len(loyal_cohort),
                    'returned_pct': len(returned_cohort) / len(first_buyers) * 100 if first_buyers else 0,
                    'retained_all_pct': len(loyal_cohort) / len(first_buyers) * 100 if first_buyers else 0,
                }
            scopes[f'{vm}::{vv}'] = a

    daymap = df.groupby('dseq')['date_label'].first().to_dict()
    max_dseq = int(df['dseq'].max())
    days_arr = calendar_labels or [''] * (max_dseq + 1)
    for day_index, label in daymap.items():
        days_arr[int(day_index)] = str(label)

    inv = (df.groupby(['customer_code', 'invoice'], as_index=False)
           .agg(day=('dseq', 'first'), date=('date_label', 'first'), net=('net', 'sum'),
                units=('units', 'sum'), visitor=('visitor', 'first'),
                city=('city', 'first'), name=('customer', 'first'),
                lines=('product', 'nunique')))

    customers = []
    for code, g in df.groupby('customer_code'):
        iv = inv[inv['customer_code'] == code].sort_values('day')
        if not len(iv):
            continue
        tp = (g.groupby('product').agg(units=('units', 'sum'), net=('net', 'sum'))
              .sort_values('units', ascending=False).head(4))
        mn = [0.0] * len(months)
        mu = [0.0] * len(months)
        mi_arr = [0] * len(months)
        for m in months:
            sub = g[g['month'] == m]
            idx = midx[m]
            mn[idx] = float(sub['net'].sum())
            mu[idx] = float(sub['units'].sum())
            mi_arr[idx] = int(sub['invoice'].nunique())
        vs = g.groupby('visitor')['net'].sum().sort_values(ascending=False)
        customers.append({
            'code': str(code),
            'name': str(iv['name'].iloc[0]),
            'visitor': str(vs.index[0]),
            'city': str(iv['city'].iloc[0]),
            'total': float(g['net'].sum()),
            'units': float(g['units'].sum()),
            'invoices': int(len(iv)),
            'months': mn,
            'units_months': mu,
            'inv_months': mi_arr,
            'first': str(iv['date'].min()),
            'last': str(iv['date'].max()),
            'history': [[int(r['day']), float(r['net']), float(r['units']), int(r['lines'])]
                        for _, r in iv.iterrows()],
            'top': [{'name': str(i), 'units': float(r['units']), 'net': float(r['net'])}
                    for i, r in tp.iterrows()],
        })
    customers.sort(key=lambda x: -x['total'])

    # ---------- مقایسه کارشناسان ----------
    def visitor_summary(v: str, vm: str) -> dict | None:
        base = df if vm == 'all' else df[df['month'] == vm]
        g = base[base['visitor'] == v]
        if not len(g):
            return None
        a = agg(g)
        total = float(g['net'].sum())
        regs = (g.groupby('city').agg(net=('net', 'sum'), units=('units', 'sum'),
                                      customers=('customer_code', 'nunique'))
                .sort_values('net', ascending=False).head(12))
        regions = [{'name': str(i), 'net': float(r['net']), 'units': float(r['units']),
                    'customers': int(r['customers']),
                    'share': float(r['net'] / total * 100) if total else 0.0}
                   for i, r in regs.iterrows()]
        return {'net': a['net'], 'units': a['units'], 'invoices': a['invoices'],
                'customers': a['customers'], 'aov': a['aov'],
                'cities': a['cities_covered'], 'regions': regions}

    compare = {v: {vm: visitor_summary(v, vm) for vm in ['all'] + months} for v in visitors}

    # ---------- روند هفتگی منطقه‌ای ----------
    df['week'] = (df['dseq'] - 1) // 7
    wf = df.groupby(['week', 'visitor', 'city'])['net'].sum()
    week_facts = [[int(w), str(v), str(c), int(round(n))] for (w, v, c), n in wf.items()]
    week_count = int(df['week'].max()) + 1
    week_month = [min(len(months) - 1, (w * 7 + 3) // 30) for w in range(week_count)]
    period_facts = [[int(index), str(visitor), str(city), float(net)]
                    for (index, visitor, city), net in
                    df.groupby(['mi', 'visitor', 'city'])['net'].sum().items()]

    # ---------- داده خام فشرده ----------
    prod_list = sorted(df['product'].astype(str).unique())
    prod_idx = {n: i for i, n in enumerate(prod_list)}
    cat_list = sorted(df['category'].astype(str).unique())
    cat_idx = {n: i for i, n in enumerate(cat_list)}
    prod_cat = df.drop_duplicates('product').set_index('product')['category'].astype(str).to_dict()
    city_list = sorted(df['city'].astype(str).unique())
    city_idx = {n: i for i, n in enumerate(city_list)}
    city_prov = df.drop_duplicates('city').set_index('city')['province'].astype(str).to_dict()
    vis_idx = {v: i for i, v in enumerate(visitors)}
    customer_codes = [c['code'] for c in customers]
    code_i = {c: i for i, c in enumerate(customer_codes)}
    inv_ids = sorted(df['invoice'].unique())
    inv_id = {k: i + 1 for i, k in enumerate(inv_ids)}

    enc = []
    for r in df[['customer_code', 'visitor', 'mi', 'dseq', 'invoice', 'product',
                 'net', 'units', 'disc', 'city']].itertuples(index=False):
        enc.append(','.join((
            str(code_i[str(r[0])]), str(vis_idx[str(r[1])]), str(int(r[2])), str(int(r[3])),
            str(inv_id[r[4]]), str(prod_idx[str(r[5])]),
            format(float(r[6]), '.15g'), format(float(r[7]), '.15g'),
            format(float(r[8]), '.15g'), str(city_idx[str(r[9])]))))
    raw_rows = ';'.join(enc)

    raw_meta = {
        'moneyScale': 1,
        'prods': prod_list,
        'cats': cat_list,
        'prodCat': [cat_idx[prod_cat[p]] for p in prod_list],
        'cities': city_list,
        'cityProv': [city_prov[c] for c in city_list],
    }

    # ---------- راهنما ----------
    guide = [
        {'name': 'فروش خالص', 'def': 'مبلغ کل منهای تخفیف؛ درآمد واقعی پس از کسر تخفیف.'},
        {'name': 'تعداد واحد فروخته‌شده', 'def': 'مجموع ستون «تعداد»؛ مبنای حجم فروش.'},
        {'name': 'فاکتور فروش', 'def': 'تعداد فاکتورهای یکتا (مشتری × شماره فاکتور)؛ مبنای تعداد سفارش.'},
        {'name': 'مشتری فعال', 'def': 'تعداد مشتریان یکتایی که در بازه انتخابی خرید کرده‌اند.'},
        {'name': 'AOV — میانگین ارزش فاکتور', 'def': 'فروش خالص ÷ تعداد فاکتور؛ ارزش متوسط هر سفارش.'},
        {'name': 'AUR — درآمد خالص به‌ازای واحد ثبت‌شده', 'def': 'فروش خالص ÷ تعداد واحد ثبت‌شده؛ فقط وقتی واحدها هم‌جنس و قابل جمع‌اند تفسیر قیمتی دارد.'},
        {'name': 'نسبت تخفیف به مبلغ ناخالص', 'def': 'تخفیف ردیف‌های با مبلغ ناخالص مثبت ÷ مبلغ ناخالص همان ردیف‌ها؛ سود و حاشیه سود بدون بهای تمام‌شده معلوم نیست.'},
        {'name': 'مشتریان چندفاکتوری', 'def': 'سهم مشتریان با دست‌کم دو فاکتور در پنجره فایل؛ شاخص توصیفی، نه وفاداری/ریزش بدون چرخه خرید.'},
        {'name': 'فعالیت در پایگاه فایل', 'def': f'مشتریان فعال بازه ÷ کل مشتریان دیده‌شده در همین پایگاه ({total_customers} نفر)؛ سهم بازار نیست.'},
        {'name': 'CR5 — تمرکز فروش', 'def': 'سهم ۵ مشتری/ویزیتور برتر از کل فروش؛ هرچه بزرگ‌تر، ریسک تمرکز بیشتر.'},
        {'name': 'تمرکز سبد مشتری', 'def': 'سهم پنج مشتری اول از فروش خالص مثبت؛ همراه با تعداد مشتری و HHI برای سنجش وابستگی سبد.'},
        {'name': 'HHI و تعداد مؤثر', 'def': 'HHI مجموع مربع سهم‌های درصدی است؛ HHI کمتر یعنی تمرکز کمتر. تعداد مؤثر = ۱۰٬۰۰۰ ÷ HHI؛ تعداد مؤثر بیشتر یعنی توزیع متوازن‌تر.'},
        {'name': 'رشد ماهانه (MoM)', 'def': 'درصد تغییر یک شاخص نسبت به ماه قبل.'},
        {'name': 'قیف مشاهده مشتری', 'def': 'تعداد مشتریان دیده‌شده، خریدار دوره اول، بازگشته در فایل و حاضر در همه دوره‌ها؛ توصیف پنجره فعلی است و وفاداری قطعی نیست.'},
        {'name': 'قواعد تشخیصی', 'def': 'هشدارها آستانه‌های غربالگری‌اند، نه استاندارد قطعی همه صنایع؛ هم‌زمانی دو شاخص اثبات رابطه علت‌ومعلولی نیست.'},
        {'name': 'پل تغییر فروش', 'def': 'تغییر فروش = فروش مشتریان تازه‌مشاهده‌شده + بازگشتی − فروش قبلی مشتریان بدون خرید بعدی + تغییر فروش مشتریان مشترک؛ تازگی فقط در تاریخچه همین فایل است.'},
        {'name': 'تجزیه فروش', 'def': 'فروش = مشتری فعال × فاکتور به ازای مشتری × مبلغ متوسط فاکتور. سهم هر عامل با میانگین شش ترتیب جایگزینی (Shapley) محاسبه می‌شود؛ جمع سهم‌ها دقیقاً تغییر فروش است، نه اثبات علت.'},
        {'name': 'کوهورت با فرصت برابر', 'def': 'بازگشت مشتریان نخستین‌بار مشاهده‌شده در هر ماه، در پنجره ثابت چرخه خرید؛ کوهورت‌های فاقد فرصت کامل از مخرج کنار گذاشته می‌شوند.'},
        {'name': 'هم‌خریدی', 'def': 'Support سهم فاکتورهای شامل هر دو کالا؛ Confidence سهم خریداران A که B هم خریده‌اند؛ Lift = Support(A,B) ÷ [Support(A) × Support(B)]. همبستگی است و فروش افزایشی را اثبات نمی‌کند.'},
        {'name': 'RFM نسبی', 'def': 'تازگی بر حسب ماه، تعداد سفارش مثبت و مبلغ خرید در همین تاریخچه؛ گروه‌بندی بر اساس چارک‌های همین مشتریان است و معادل ارزش طول عمر یا ریزش قطعی نیست.'},
    ]

    # ---------- متادیتا ----------
    if prepared.has_dates:
        labels = df['date_label']
        period = f'{labels.min()} تا {labels.max()}'
    elif len(months) == 1:
        period = months[0]
    else:
        period = f'{months[0]} تا {months[-1]}'

    year_suffix = ''
    if prepared.date_span:
        y = prepared.date_span[0][:4]
        if y.isdigit() and not any(y in str(m) for m in months):
            year_suffix = ' ' + y.translate(str.maketrans('0123456789', '۰۱۲۳۴۵۶۷۸۹'))
    default_title = (f'داشبورد فروش و بازاریابی — {source_months[0]} تا {source_months[-1]}{year_suffix}'
                     if len(source_months) > 1 else
                     f'داشبورد فروش و بازاریابی — {source_months[0]}{year_suffix}')
    title = options.get('title') or default_title

    src_name = html.escape(str(source))
    sheet_name = html.escape(str(sheet)) if sheet else ''
    excl_txt = ''
    if excluded_visitors:
        excl_txt = ' ویزیتورهای «' + '»، «'.join(html.escape(v) for v in excluded_visitors) + '» از داده‌ها حذف شده‌اند.'
    rial = source_currency == 'ریال'
    note = (
        f'منبع داده: <b>{src_name}</b>' + (f' — شیت «{sheet_name}»' if sheet_name else '') +
        '. ستون «تعداد» مبنای واحد فروخته‌شده است. ' +
        ('مبالغ خام فایل به <b>ریال</b> ثبت شده و برای این گزارش به <b>تومان</b> تبدیل شده است؛ ' if rial else '') +
        'فروش خالص = (مبلغ کل − تخفیف)' + (' ÷ ۱۰' if rial else '') + '. ' +
        ('مبلغ هر ردیف از حاصل‌ضرب «قیمت واحد × تعداد» محاسبه شده است. ' if price_mode == 'unit' else '') +
        excl_txt
    )

    interval_label = {'monthly': 'ماهانه', 'weekly': 'هفتگی', 'ten_day': '۱۰روزه'}[interval]
    note += f' بازه گزارش: {interval_label}.'
    if interval != 'monthly':
        note += (' هفته از شنبه تا جمعه است؛ بازه‌های ۱۰روزه، روزهای ۱–۱۰، ۱۱–۲۰ و ۲۱ تا پایان ماه‌اند.'
                 ' در گزارش ۱۰روزه فقط فاصله اولین تا آخرین تاریخ داده ماه‌های انتخاب‌شده پوشش داده می‌شود؛ بازه ابتدا و انتها ممکن است ناقص باشند.'
                 ' فقط داده ماه‌های انتخاب‌شده محاسبه می‌شود؛ هفته‌های مرزی ممکن است پوشش ناقص داشته باشند.'
                 ' صفر در یک بازه یعنی تراکنشی در فایل دیده نشده است، نه اثبات نبود تقاضا.'
                 ' مقایسه درصدی خام، تفاوت طول بازه و تعداد روزهای کاری را تعدیل نمی‌کند.'
                 ' تحلیل‌های وابسته به چرخه ماهانه فقط در گزارش ماهانه فعال می‌شوند.')

    business_model = options.get('business_model', 'general')
    if business_model not in ('general', 'recurring', 'project'):
        raise ValueError('مدل کسب‌وکار معتبر نیست.')
    cycle_months = int(options.get('purchase_cycle_months', 1))
    if not 1 <= cycle_months <= 24:
        raise ValueError('چرخه خرید باید بین ۱ تا ۲۴ ماه باشد.')
    month_ordinals = []
    for month in months:
        base = normalize_month(month)
        number = MONTH_INDEX.get(base)
        match = re.search(r'(1\d{3})', month.translate(FA_DIGITS))
        year = int(match.group(1)) if match else 0
        if not year and prepared.date_span:
            year = int(prepared.date_span[0][:4])
        month_ordinals.append(year * 12 + number - 1 if number else None)
    consecutive_months = interval == 'monthly' and all(
        left is not None and right is not None and right - left == 1
        for left, right in zip(month_ordinals, month_ordinals[1:]))

    meta = {
        'source': str(source),
        'sheet': str(sheet),
        'title': title,
        'note': note,
        'currency': 'تومان',
        'source_currency': source_currency,
        'price_mode': price_mode,
        'excluded_visitors': excluded_visitors,
        'visitors': visitors,
        'rows': int(len(df)),
        'period': period,
        'months': months,
        'source_months': source_months,
        'report_interval': interval,
        'interval_label': interval_label,
        'periods': periods,
        'day_stride': 32,
        'total_customers': total_customers,
        'products_count': int(df['product_code'].nunique()),
        'invoices_total': int(df['invoice'].nunique()),
        'has_dates': bool(prepared.has_dates),
        'warnings': prepared.warnings,
        'insight_thresholds': INSIGHT_THRESHOLDS,
        'insight_method': 'تحلیل توصیفی بر اساس فاکتورها؛ هشدارها برای بررسی بیشترند و علت، سودآوری یا سهم بازار را بدون داده مربوط اثبات نمی‌کنند.',
        'business_model': business_model,
        'purchase_cycle_months': cycle_months,
        'consecutive_months': consecutive_months,
        'mapped_fields': prepared.mapped_fields,
        'invoice_ids_complete': prepared.missing_invoice_rows == 0,
    }

    return {
        'meta': meta,
        'monthly': monthly,
        'funnel': funnel,
        'guide': guide,
        'days': days_arr,
        'customers': customers,
        'compare': compare,
        'weekFacts': week_facts,
        'periodFacts': period_facts,
        'weekMonth': week_month,
        'weekCount': week_count,
        'raw': raw_rows,
        'rawMeta': raw_meta,
        'scopes': scopes,
    }


def analyze_file(path: str, sheet: str, mapping: dict[str, str | None],
                 months_order: list[str] | None = None,
                 options: dict[str, Any] | None = None) -> tuple[dict[str, Any], Prepared]:
    """خواندن یک شیت اکسل و ساخت داده داشبورد."""
    options = options or {}
    df_raw = pd.read_excel(path, sheet_name=sheet)
    prep = prepare(df_raw, mapping, options)
    data = build_dashboard(prep, months_order or prep.months, {**options, 'sheet': sheet})
    return data, prep
