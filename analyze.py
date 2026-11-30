# -*- coding: utf-8 -*-
"""تحلیل داده‌های فروش و تولید خروجی JSON برای داشبورد مارکتینگ."""
import json
import pandas as pd

SRC = '06-07-08.xlsx'
MONTHS = ['شهریور', 'مهر', 'آبان']
RIAL_PER_TOMAN = 10  # مبالغ خام فایل به ریال است؛ برای گزارش به تومان تبدیل می‌شود

df = pd.read_excel(SRC, sheet_name='فروش')
df['gross'] = df['جمع کل مبلغ'].astype(float) / RIAL_PER_TOMAN
df['disc'] = df['جمع تخفیفات'].astype(float) / RIAL_PER_TOMAN
df['net'] = df['gross'] - df['disc']
df['units'] = df['تعداد جزء'].astype(float)
df['inv_key'] = df['کد طرف حساب'].astype(str) + '#' + df['شماره فاکتور'].astype(str)

# --- حذف ویزیتورهای غیرفروش از لیست (به درخواست کاربر) ---
EXCLUDE_VISITORS = ['مدیریت-آقای محسنی', 'محمدجان زاده', 'دفتر مرکزی', 'ابوالفضل محسنی']
df = df[~df['نام ویزیتور'].isin(EXCLUDE_VISITORS)].reset_index(drop=True)
VISITORS = (df.groupby('نام ویزیتور')['net'].sum()
              .sort_values(ascending=False).index.tolist())

midx = {m: i for i, m in enumerate(MONTHS)}
df['mi'] = df['ماه'].map(midx)
parts = df['تاریخ'].astype(str).str.split('/', expand=True)
df['dy'] = parts[2].astype(int)
df['dseq'] = df['mi'] * 30 + df['dy']          # ترتیب روز در کل دوره (هر ماه ۳۰ روز)

df = df.sort_values(['mi', 'dy']).reset_index(drop=True)
first_mi = df.groupby('کد طرف حساب')['mi'].first()
df['first_mi'] = df['کد طرف حساب'].map(first_mi)

TOTAL_CUSTOMERS = int(df['کد طرف حساب'].nunique())


def scope_frames():
    """بازه‌های ترکیبی: ماه × کارشناس (برای فیلترهای داشبورد)."""
    for vm in ['all'] + MONTHS:
        base = df if vm == 'all' else df[df['ماه'] == vm]
        for vv in ['all'] + VISITORS:
            g = base if vv == 'all' else base[base['نام ویزیتور'] == vv]
            if len(g):
                yield (vm, vv), g


def agg(g):
    net = float(g['net'].sum())
    gross = float(g['gross'].sum())
    disc = float(g['disc'].sum())
    units = float(g['units'].sum())
    invoices = int(g['inv_key'].nunique())
    customers = int(g['کد طرف حساب'].nunique())
    visitors = int(g['نام ویزیتور'].nunique())
    cities = int(g['شهرستان'].nunique())
    provinces = int(g['استان'].nunique())
    days = int(g['dseq'].nunique())

    per_cust_inv = g.groupby('کد طرف حساب')['inv_key'].nunique()
    repeat = int((per_cust_inv >= 2).sum())
    heavy = int((per_cust_inv >= 5).sum())

    cust_sales = g.groupby('کد طرف حساب')['net'].sum().sort_values(ascending=False)
    vis_sales = g.groupby('نام ویزیتور')['net'].sum().sort_values(ascending=False)
    cr5_cust = float(cust_sales.head(5).sum() / net * 100) if net else 0.0
    cr5_vis = float(vis_sales.head(5).sum() / net * 100) if net else 0.0

    out = {
        'net': net,
        'gross': gross,
        'disc': disc,
        'units': units,
        'invoices': invoices,
        'customers': customers,
        'visitors': visitors,
        'cities_covered': cities,
        'provinces_covered': provinces,
        'days': days,
        'aov': net / invoices if invoices else 0,
        'aur': net / units if units else 0,
        'units_per_inv': units / invoices if invoices else 0,
        'inv_per_cust': invoices / customers if customers else 0,
        'disc_rate': disc / gross * 100 if gross else 0,
        'repeat_customers': repeat,
        'repeat_rate': repeat / customers * 100 if customers else 0,
        'heavy_customers': heavy,
        'heavy_rate': heavy / customers * 100 if customers else 0,
        'cr5_cust': cr5_cust,
        'cr5_vis': cr5_vis,
        'penetration': customers / TOTAL_CUSTOMERS * 100 if TOTAL_CUSTOMERS else 0,
    }
    return out


def top_products(g, n=8):
    t = (g.groupby(['کد کالا', 'نام کالا'], as_index=False)
           .agg(units=('units', 'sum'), net=('net', 'sum'), invoices=('inv_key', 'nunique')))
    t = t.sort_values('units', ascending=False).head(n)
    total_units = g['units'].sum()
    return [{
        'name': str(r['نام کالا']),
        'units': float(r['units']),
        'net': float(r['net']),
        'invoices': int(r['invoices']),
        'share': float(r['units'] / total_units * 100) if total_units else 0,
    } for _, r in t.iterrows()]


def top_visitors(g, n=8):
    t = (g.groupby('نام ویزیتور', as_index=False)
           .agg(net=('net', 'sum'), units=('units', 'sum'),
                invoices=('inv_key', 'nunique'), customers=('کد طرف حساب', 'nunique')))
    t = t.sort_values('net', ascending=False)
    total = g['net'].sum()
    rows = [{
        'name': str(r['نام ویزیتور']),
        'net': float(r['net']),
        'units': float(r['units']),
        'invoices': int(r['invoices']),
        'customers': int(r['customers']),
        'share': float(r['net'] / total * 100) if total else 0,
    } for _, r in t.iterrows()]
    if len(rows) > n:
        head = rows[:n]
        tail = rows[n:]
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


def top_categories(g, n=7):
    t = (g.groupby('نام گروه اصلی', as_index=False)
           .agg(net=('net', 'sum'), units=('units', 'sum')))
    t = t.sort_values('net', ascending=False)
    total = g['net'].sum()
    rows = [{'name': str(r['نام گروه اصلی']), 'net': float(r['net']), 'units': float(r['units']),
             'share': float(r['net'] / total * 100) if total else 0} for _, r in t.iterrows()]
    if len(rows) > n:
        head = rows[:n]
        tail = rows[n:]
        head.append({'name': 'سایر گروه‌ها',
                     'net': sum(x['net'] for x in tail),
                     'units': sum(x['units'] for x in tail),
                     'share': sum(x['share'] for x in tail)})
        return head
    return rows


def geo(g, n=6):
    prov = (g.groupby('استان', as_index=False)
              .agg(net=('net', 'sum'), units=('units', 'sum'), customers=('کد طرف حساب', 'nunique'))
              .sort_values('net', ascending=False))
    total = g['net'].sum()
    provinces = [{'name': str(r['استان']), 'net': float(r['net']), 'units': float(r['units']),
                  'customers': int(r['customers']),
                  'share': float(r['net'] / total * 100) if total else 0} for _, r in prov.iterrows()]
    ct = (g.groupby('شهرستان', as_index=False)
            .agg(net=('net', 'sum'), units=('units', 'sum'), customers=('کد طرف حساب', 'nunique'))
            .sort_values('net', ascending=False).head(n))
    cities = [{'name': str(r['شهرستان']), 'net': float(r['net']), 'units': float(r['units']),
               'customers': int(r['customers']),
               'share': float(r['net'] / total * 100) if total else 0} for _, r in ct.iterrows()]
    return provinces, cities


def daily(g):
    base = int(g['dseq'].min()), int(g['dseq'].max())
    s = g.groupby('dseq').agg(net=('net', 'sum'), units=('units', 'sum'))
    rows = []
    label = g.assign(lbl=g['تاریخ'].astype(str)).groupby('dseq')['lbl'].first()
    for i in range(base[0], base[1] + 1):
        d = s.loc[i] if i in s.index else None
        rows.append({
            'd': str(label.get(i, '')),
            'net': float(d['net']) if d is not None else 0.0,
            'units': float(d['units']) if d is not None else 0.0,
        })
    return rows


def top_customers(g, n=5):
    t = (g.groupby(['کد طرف حساب', 'نام طرف حساب'], as_index=False)
           .agg(net=('net', 'sum'), units=('units', 'sum'), invoices=('inv_key', 'nunique')))
    t = t.sort_values('net', ascending=False).head(n)
    return [{'name': str(r['نام طرف حساب']), 'net': float(r['net']),
             'units': float(r['units']), 'invoices': int(r['invoices'])} for _, r in t.iterrows()]


# ---------- قیف ماندگاری مشتری (کل دوره) ----------
month_sets = {m: set(df[df['ماه'] == m]['کد طرف حساب'].unique()) for m in MONTHS}
cohort = month_sets['شهریور']
returned = cohort & (month_sets['مهر'] | month_sets['آبان'])
loyal_all = set.intersection(*month_sets.values())
funnel = [
    {'label': 'مشتریان پایگاه', 'value': TOTAL_CUSTOMERS,
     'note': 'کل مشتریانی که حداقل یک بار خرید کرده‌اند'},
    {'label': 'خریداران شهریور', 'value': len(cohort),
     'note': 'کوهورت آغاز دوره؛ مبنا اندازه‌گیری ماندگاری'},
    {'label': 'بازگشتی‌ها', 'value': len(returned),
     'note': 'از کوهورت شهریور، در مهر یا آبان دوباره خرید کرده‌اند'},
    {'label': 'وفاداران سه‌ماهه', 'value': len(loyal_all),
     'note': 'در هر سه ماه خرید کرده‌اند (زیرمجموعه مرحله قبل)'},
]

# ---------- مشتریان جدید به تفکیک ماه ----------
new_by_month = {m: int((first_mi == midx[m]).sum()) for m in MONTHS}
retained = {m: int(sum(1 for c in month_sets[m] if (first_mi[c] < midx[m]))) for m in MONTHS}

# ---------- روند ماهانه ----------
monthly = []
prev = None
for m in MONTHS:
    g = df[df['ماه'] == m]
    a = agg(g)
    row = {'month': m, 'net': a['net'], 'units': a['units'], 'invoices': a['invoices'],
           'customers': a['customers'], 'aov': a['aov'], 'new_customers': new_by_month[m],
           'retained': retained[m]}
    if prev is not None:
        row['net_growth'] = (a['net'] - prev['net']) / prev['net'] * 100 if prev['net'] else 0
        row['units_growth'] = (a['units'] - prev['units']) / prev['units'] * 100 if prev['units'] else 0
    else:
        row['net_growth'] = None
        row['units_growth'] = None
    monthly.append(row)
    prev = a

# ---------- (ساخت بازه‌ها پس از تعریف توابع بینش) ----------

# ---------- بینش‌ها ----------
def fmt_toman(v):
    if abs(v) >= 1e9:
        return f'{v / 1e9:,.1f} میلیارد تومان'
    if abs(v) >= 1e6:
        return f'{v / 1e6:,.1f} میلیون تومان'
    return f'{v / 1e3:,.0f} هزار تومان'


def insights_for(vm, vv, a):
    """بینش‌های متنی برای بازه «ماه × کارشناس»."""
    out = []
    who = 'کل تیم فروش' if vv == 'all' else f'کارشناس «{vv}»'

    def sc(m, v):
        return scopes.get(f'{m}::{v}')

    # 1) روند و رشد ماهانه
    if vm == 'all':
        ms = [sc(m, vv) for m in MONTHS]
        if all(ms):
            series = '، '.join(f'{m} {fmt_toman(x["net"])}' for m, x in zip(MONTHS, ms))
            out.append(f'روند فروش خالص {who} به تفکیک ماه: {series}.')
            g = (ms[2]['net'] - ms[1]['net']) / ms[1]['net'] * 100 if ms[1]['net'] else 0
            d = 'کاهش' if g < 0 else 'رشد'
            out.append(f'در ماه {MONTHS[2]} این بازه {d} {abs(g):.1f}٪ نسبت به {MONTHS[1]} داشته؛ '
                       f'میانگین ارزش هر فاکتور {fmt_toman(a["aov"])} و سرانه خرید '
                       f'{a["inv_per_cust"]:.1f} فاکتور برای هر مشتری است.')
        else:
            out.append(f'در دوره سه‌ماهه {fmt_toman(a["net"])} فروش خالص ثبت شده '
                       f'که میانگین ارزش هر فاکتور {fmt_toman(a["aov"])} است.')
    else:
        i = MONTHS.index(vm)
        p = sc(MONTHS[i - 1], vv) if i > 0 else None
        if p:
            g = (a['net'] - p['net']) / p['net'] * 100 if p['net'] else 0
            gu = (a['units'] - p['units']) / p['units'] * 100 if p['units'] else 0
            d = 'رشد' if g >= 0 else 'کاهش'
            out.append(f'فروش خالص {vm} {who} نسبت به {MONTHS[i - 1]} {d} {abs(g):.1f}٪ داشته '
                       f'({fmt_toman(a["net"])}).')
            out.append(f'تعداد واحد فروخته‌شده نیز {d} {abs(gu):.1f}٪ بود؛ {a["invoices"]:,} فاکتور '
                       f'با میانگین ارزش {fmt_toman(a["aov"])} ثبت شده است.')
        else:
            out.append(f'{vm} ماه پایه دوره است؛ {who} {fmt_toman(a["net"])} فروش با '
                       f'{a["invoices"]:,} فاکتور ثبت کرده است.')

    # 2) عملکرد کارشناسان
    if len(a['visitors_list']) > 1:
        v = a['visitors_list'][0]
        out.append(f'"{v["name"]}" با سهم {v["share"]:.1f}٪ از فروش، پرفروش‌ترین کارشناس است '
                   f'({v["invoices"]:,} فاکتور برای {v["customers"]:,} مشتری).')
    else:
        v = a['visitors_list'][0]
        out.append(f'کل فروش این بازه توسط "{v["name"]}" ثبت شده: {v["invoices"]:,} فاکتور برای '
                   f'{v["customers"]:,} مشتری به مبلغ {fmt_toman(v["net"])}.')

    # 3) تمرکز فروش
    lvl_c = ('بالا و ریسک‌دار' if a['cr5_cust'] >= 50 else
             'متوسط' if a['cr5_cust'] >= 30 else 'پایین؛ فروش میان مشتریان پراکنده است')
    if len(a['visitors_list']) > 1:
        lvl_v = ('بالا؛ عملکرد تیم به چند نفر وابسته است' if a['cr5_vis'] >= 70 else
                 'متوسط' if a['cr5_vis'] >= 50 else 'پایین')
        out.append(f'تمرکز فروش: ۵ مشتری برتر {a["cr5_cust"]:.1f}٪ ({lvl_c}) و ۵ کارشناس برتر '
                   f'{a["cr5_vis"]:.1f}٪ ({lvl_v}) از کل فروش را در اختیار دارند.')
    else:
        out.append(f'تمرکز مشتریان: ۵ مشتری برتر {a["cr5_cust"]:.1f}٪ ({lvl_c}) '
                   f'از فروش این بازه را در اختیار دارند.')

    # 4) محصول و گروه کالایی
    c = a['categories'][0]
    out.append(f'گروه کالایی "{c["name"]}" با {c["share"]:.1f}٪ سهم، بیشترین درآمد را دارد؛ '
               f'پرفروش‌ترین کالا "{a["products"][0]["name"]}" با {a["products"][0]["units"]:,.0f} واحد است.')

    # 5) جغرافیا
    city = a['cities'][0]
    out.append(f'بیشترین فروش در شهرستان "{city["name"]}" ({city["share"]:.1f}٪) بوده و '
               f'پوشش جغرافیایی {a["cities_covered"]} شهرستان در {a["provinces_covered"]} استان است.')

    # 6) سلامت تخفیف و تکرار خرید
    out.append(f'نرخ تخفیف مؤثر {a["disc_rate"]:.2f}٪ است؛ نرخ تکرار خرید '
               f'{a["repeat_rate"]:.1f}٪ و سرانه خرید {a["inv_per_cust"]:.1f} فاکتور برای هر مشتری است.')

    # 7) نفوذ و مشتری جدید
    out.append(f'نرخ نفوذ در پایگاه مشتریان {a["penetration"]:.1f}٪ است؛ '
               f'{a["new_customers"]:,} مشتری در این بازه نخستین خرید خود را انجام داده‌اند.')
    return out


# ---------- تحلیل ABC (منحنی پارتو) ----------
def pareto(g):
    t = g.groupby('نام کالا')['net'].sum().sort_values(ascending=False)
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
    return {
        'points': points,
        'top20_rev': round(float(t.iloc[:k20].sum()) / total * 100, 1),
        'top20_n': k20,
        'n_products': int(n),
        'p80_products': k80,
        'p80_share': round(k80 / n * 100, 1),
    }


# ---------- تحلیل تازگی خرید مشتریان (Recency) ----------
cust_last = df.groupby('کد طرف حساب')['mi'].max().to_dict()
cust_net = df.groupby('کد طرف حساب')['net'].sum().to_dict()
RECENCY_LABELS = [('تازه — آخرین خرید در آبان', 2),
                  ('فعال — آخرین خرید در مهر', 1),
                  ('در خطر — فقط شهریور خرید کرده', 0)]


def recency(codes):
    out = []
    for lbl, m in RECENCY_LABELS:
        sel = [c for c in codes if cust_last.get(c, -1) == m]
        out.append({'label': lbl, 'customers': len(sel),
                    'net': round(sum(cust_net.get(c, 0.0) for c in sel))})
    return out


# ---------- بازه‌های مختلف ----------
scopes = {}
for key, g in scope_frames():
    a = agg(g)
    a['products'] = top_products(g)
    a['visitors_list'] = top_visitors(g)
    a['categories'] = top_categories(g)
    a['provinces'], a['cities'] = geo(g)
    a['daily'] = daily(g)
    a['top_customers'] = top_customers(g)
    cs = set(g['کد طرف حساب'])
    vm, vv = key
    a['new_customers'] = (sum(1 for c in cs if first_mi[c] == 0) if vm == 'all'
                          else sum(1 for c in cs if first_mi[c] == midx[vm]))
    a['pareto'] = pareto(g)
    a['recency'] = recency(list(cs))
    scopes['::'.join(key)] = a

# پاس دوم: متن بینش‌ها (به سایر بازه‌ها برای مقایسه نیاز دارد)
for _k, _a in scopes.items():
    _vm, _vv = _k.split('::')
    _a['insights'] = insights_for(_vm, _vv, _a)


# ---------- دیتای مشتریان (برای کارت «روند خرید مشتریان») ----------
_daymap = df.groupby('dseq')['تاریخ'].first().astype(str).to_dict()
DAYS = [''] * (int(df['dseq'].max()) + 1)
for _d, _t in _daymap.items():
    DAYS[int(_d)] = _t

_inv = (df.groupby(['کد طرف حساب', 'inv_key'], as_index=False)
          .agg(day=('dseq', 'first'), date=('تاریخ', 'first'), net=('net', 'sum'),
               units=('units', 'sum'), visitor=('نام ویزیتور', 'first'),
               city=('شهرستان', 'first'), name=('نام طرف حساب', 'first'),
               lines=('نام کالا', 'nunique')))

customers = []
for _code, _g in df.groupby('کد طرف حساب'):
    _iv = _inv[_inv['کد طرف حساب'] == _code].sort_values('day')
    if not len(_iv):
        continue
    _tp = (_g.groupby('نام کالا').agg(units=('units', 'sum'), net=('net', 'sum'))
             .sort_values('units', ascending=False).head(4))
    _mn = [0.0] * 3
    _mu = [0.0] * 3
    _mi = [0] * 3
    for _m in MONTHS:
        _sub = _g[_g['ماه'] == _m]
        _mn[midx[_m]] = float(_sub['net'].sum())
        _mu[midx[_m]] = float(_sub['units'].sum())
        _mi[midx[_m]] = int(_sub['inv_key'].nunique())
    _vs = _g.groupby('نام ویزیتور')['net'].sum().sort_values(ascending=False)
    customers.append({
        'code': str(_code),
        'name': str(_iv['name'].iloc[0]),
        'visitor': str(_vs.index[0]),
        'city': str(_iv['city'].iloc[0]),
        'total': float(_g['net'].sum()),
        'units': float(_g['units'].sum()),
        'invoices': int(len(_iv)),
        'months': _mn,
        'units_months': _mu,
        'inv_months': _mi,
        'first': str(_iv['date'].min()),
        'last': str(_iv['date'].max()),
        'history': [[int(r['day']), float(r['net']), float(r['units']), int(r['lines'])]
                    for _, r in _iv.iterrows()],
        'top': [{'name': str(i), 'units': float(r['units']), 'net': float(r['net'])}
                for i, r in _tp.iterrows()],
    })
customers.sort(key=lambda x: -x['total'])


# ---------- مقایسه کارشناسان به تفکیک منطقه ----------
def visitor_summary(v, vm):
    base = df if vm == 'all' else df[df['ماه'] == vm]
    g = base[base['نام ویزیتور'] == v]
    if not len(g):
        return None
    a = agg(g)
    total = float(g['net'].sum())
    regs = (g.groupby('شهرستان').agg(net=('net', 'sum'), units=('units', 'sum'),
                                      customers=('کد طرف حساب', 'nunique'))
              .sort_values('net', ascending=False).head(12))
    regions = [{'name': str(i), 'net': float(r['net']), 'units': float(r['units']),
                'customers': int(r['customers']),
                'share': float(r['net'] / total * 100) if total else 0.0}
               for i, r in regs.iterrows()]
    return {'net': a['net'], 'units': a['units'], 'invoices': a['invoices'],
            'customers': a['customers'], 'aov': a['aov'], 'cities': a['cities_covered'],
            'regions': regions}


compare = {v: {vm: visitor_summary(v, vm) for vm in ['all'] + MONTHS} for v in VISITORS}

# ---------- روند هفتگی به تفکیک منطقه ----------
df['week'] = (df['dseq'] - 1) // 7
_wf = df.groupby(['week', 'نام ویزیتور', 'شهرستان'])['net'].sum()
week_facts = [[int(w), str(v), str(c), int(round(n))] for (w, v, c), n in _wf.items()]
WEEK_COUNT = int(df['week'].max()) + 1
week_month = [min(2, (w * 7 + 3) // 30) for w in range(WEEK_COUNT)]


# ---------- داده خام فشرده (بازمحاسبه سمت مرورگر برای حذف مشتری) ----------
prod_list = sorted(df['نام کالا'].astype(str).unique())
prod_idx = {n: i for i, n in enumerate(prod_list)}
cat_list = sorted(df['نام گروه اصلی'].astype(str).unique())
cat_idx = {n: i for i, n in enumerate(cat_list)}
_prod_cat = (df.drop_duplicates('نام کالا').set_index('نام کالا')['نام گروه اصلی'].astype(str).to_dict())
city_list = sorted(df['شهرستان'].astype(str).unique())
city_idx = {n: i for i, n in enumerate(city_list)}
_city_prov = (df.drop_duplicates('شهرستان').set_index('شهرستان')['استان'].astype(str).to_dict())
vis_idx = {v: i for i, v in enumerate(VISITORS)}
code_i = {c['code']: i for i, c in enumerate(customers)}
_inv_ids = sorted(df['inv_key'].unique())
inv_id = {k: i + 1 for i, k in enumerate(_inv_ids)}

_arr = df[['کد طرف حساب', 'نام ویزیتور', 'mi', 'dseq', 'inv_key', 'نام کالا',
           'net', 'units', 'disc', 'شهرستان']].values.tolist()
_enc = []
for _c, _v, _m, _d, _ik, _pn, _nt, _un, _dc, _ct in _arr:
    _enc.append(','.join((
        str(code_i[str(_c)]), str(vis_idx[_v]), str(int(_m)), str(int(_d)),
        str(inv_id[_ik]), str(prod_idx[str(_pn)]),
        str(int(round(float(_nt) / 1000))), str(int(round(float(_un)))),
        str(int(round(float(_dc) / 1000))), str(city_idx[str(_ct)]))))
RAW_ROWS = ';'.join(_enc)
del _arr, _enc

RAW_META = {
    'prods': prod_list,
    'cats': cat_list,
    'prodCat': [cat_idx[_prod_cat[p]] for p in prod_list],
    'cities': city_list,
    'cityProv': [ _city_prov[c] for c in city_list ],
}


guide = [
    {'name': 'فروش خالص', 'def': '(جمع «جمع کل مبلغ» − جمع تخفیفات) ÷ ۱۰؛ تبدیل ریال فایل به تومان و درآمد واقعی پس از کسر تخفیف.'},
    {'name': 'تعداد واحد فروخته‌شده', 'def': 'مجموع ستون «تعداد جزء»؛ مبنای حجم فروش.'},
    {'name': 'فاکتور فروش', 'def': 'تعداد فاکتورهای یکتا (مشتری × شماره فاکتور)؛ مبنای تعداد سفارش.'},
    {'name': 'مشتری فعال', 'def': 'تعداد مشتریان یکتایی که در بازه انتخابی خرید کرده‌اند.'},
    {'name': 'AOV — میانگین ارزش فاکتور', 'def': 'فروش خالص ÷ تعداد فاکتور؛ ارزش متوسط هر سفارش.'},
    {'name': 'AUR — میانگین درآمد هر واحد', 'def': 'فروش خالص ÷ تعداد واحد؛ قیمت متوسط هر قلم کالا.'},
    {'name': 'نرخ تخفیف مؤثر', 'def': 'مجموع تخفیفات ÷ فروش ناخالص؛ سلامت حاشیه سود.'},
    {'name': 'نرخ تکرار خرید', 'def': 'سهم مشتریانی که در بازه بیش از یک فاکتور ثبت کرده‌اند.'},
    {'name': 'نرخ نفوذ', 'def': f'مشتریان فعال بازه ÷ کل مشتریان پایگاه ({TOTAL_CUSTOMERS} نفر).'},
    {'name': 'CR5 — تمرکز فروش', 'def': 'سهم ۵ مشتری/ویزیتور برتر از کل فروش؛ هرچه بزرگ‌تر، ریسک تمرکز بیشتر.'},
    {'name': 'رشد ماهانه (MoM)', 'def': 'درصد تغییر یک شاخص نسبت به ماه قبل.'},
    {'name': 'قیف ماندگاری', 'def': 'مسیر مشتری از پایگاه تا وفاداری سه‌ماهه؛ معیار سلامت ارتباط با مشتری.'},
]

out = {
    'meta': {
        'source': SRC,
        'sheet': 'فروش',
        'title': 'داشبورد فروش و بازاریابی — شهریور تا آبان ۱۴۰۵',
        'note': ('منبع داده: <b>06-07-08.xlsx</b> — شیت «فروش». ستون «تعداد جزء» مبنای تعداد واحد فروخته‌شده است. '
                 'مبالغ خام فایل به <b>ریال</b> ثبت شده و برای این گزارش به <b>تومان</b> تبدیل شده است؛ '
                 'فروش خالص = (جمع کل مبلغ − جمع تخفیفات) ÷ ۱۰. '
                 f'ویزیتورهای «{"»، «".join(EXCLUDE_VISITORS)}» از داده‌ها حذف شده‌اند. '
                 'شیت «برگشت از فروش» مربوط به دوره مرداد ۱۴۰۵ است و با این بازه هم‌پوشانی ندارد؛ بنابراین در شاخص‌ها لحاظ نشده است.'),
        'currency': 'تومان',
        'source_currency': 'ریال',
        'excluded_visitors': EXCLUDE_VISITORS,
        'visitors': VISITORS,
        'rows': int(len(df)),
        'period': f"{df['تاریخ'].min()} تا {df['تاریخ'].max()}",
        'months': MONTHS,
        'total_customers': TOTAL_CUSTOMERS,
        'products_count': int(df['کد کالا'].nunique()),
        'invoices_total': int(df['inv_key'].nunique()),
    },
    'monthly': monthly,
    'funnel': funnel,
    'guide': guide,
    'days': DAYS,
    'customers': customers,
    'compare': compare,
    'weekFacts': week_facts,
    'weekMonth': week_month,
    'weekCount': WEEK_COUNT,
    'raw': RAW_ROWS,
    'rawMeta': RAW_META,
    'scopes': {k: v for k, v in scopes.items()},
}

with open('dashboard_data.json', 'w', encoding='utf-8') as f:
    json.dump(out, f, ensure_ascii=False, separators=(',', ':'))

print('OK -> dashboard_data.json')
for k, a in scopes.items():
    print(f"{k:8s} net={a['net']:,.0f} units={a['units']:,.0f} inv={a['invoices']} "
          f"cust={a['customers']} aov={a['aov']:,.0f} disc={a['disc_rate']:.2f}%")
print('funnel:', [(f['label'], f['value']) for f in funnel])
print('new by month:', new_by_month)
