# -*- coding: utf-8 -*-
"""ساخت فایل dashboard.html از قالب template.html و خروجی تحلیل."""
import json

with open('dashboard_data.json', encoding='utf-8') as f:
    data = f.read()
with open('template.html', encoding='utf-8') as f:
    tpl = f.read()

assert '__DATA__' in tpl, 'token __DATA__ در قالب پیدا نشد'
html = tpl.replace('__DATA__', data)
with open('dashboard.html', 'w', encoding='utf-8') as f:
    f.write(html)

print(f'OK -> dashboard.html ({len(html):,} bytes)')
