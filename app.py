# -*- coding: utf-8 -*-
"""داشبوردساز فروش — برنامه دسکتاپ PyQt5.

یک فایل اکسل انتخاب کنید، ستون‌های مهم را نگاشت کنید و یک داشبورد HTML
تک‌فایلی و مستقل بسازید.
"""
from __future__ import annotations

import json
import os
import sys
import traceback
from pathlib import Path

import pandas as pd
from PyQt5.QtCore import QSettings, QSize, Qt, QThread, QUrl, pyqtSignal
from PyQt5.QtGui import QDesktopServices, QFont, QFontDatabase, QIcon, QPixmap
from PyQt5.QtWidgets import (
    QApplication, QCheckBox, QComboBox, QDialog, QFileDialog, QFrame,
    QGridLayout, QHBoxLayout, QLabel, QLineEdit, QListWidget,
    QListWidgetItem, QMainWindow, QMessageBox, QPushButton, QScrollArea,
    QShortcut, QSizePolicy, QStackedWidget, QToolButton, QVBoxLayout, QWidget,
)

import sales_engine as se
from app_theme import (
    CARD, GOLD, GREEN, LINE, MUT, MUT2, ORANGE, RED, TEAL, TEXT,
    icon, icon_badge, pixmap, resource_path, set_dark_title_bar,
)
from app_widgets import BusyOverlay, DropZone, MappingRow, MonthRow, StepItem, badge

APP_NAME = 'داشبوردساز فروش — نسخه ۲'
APP_VERSION = '۲.۱'
M_COL = ['#2ec4b6', '#4cc9f0', '#ff8a3d', '#ffd166', '#9d8cff', '#3ddc97',
         '#ff6b9d', '#8fb2c6', '#f4a261', '#90be6d', '#b388eb', '#48cae4']


# ---------------------------------------------------------------------------
class Worker(QThread):
    done = pyqtSignal(object)
    failed = pyqtSignal(str)

    def __init__(self, fn, parent=None):
        super().__init__(parent)
        self.fn = fn

    def run(self):
        try:
            self.done.emit(self.fn())
        except Exception as exc:
            detail = str(exc) or traceback.format_exc()
            self.failed.emit(detail)


class VisitorDialog(QDialog):
    def __init__(self, visitors: list[str], checked: list[str], parent=None):
        super().__init__(parent)
        self.setWindowTitle('حذف کارشناسان از گزارش')
        self.setLayoutDirection(Qt.RightToLeft)
        self.resize(470, 560)
        self.setStyleSheet(f'QDialog {{ background: {CARD}; }}')
        self._items: list[QListWidgetItem] = []

        lay = QVBoxLayout(self)
        lay.setContentsMargins(20, 18, 20, 18)
        lay.setSpacing(10)

        head = QHBoxLayout()
        head.addWidget(icon_badge('users', ORANGE, 38, 19))
        col = QVBoxLayout()
        t = QLabel('کدام کارشناسان حذف شوند؟')
        t.setStyleSheet('font-size: 16px; font-weight: 800;')
        s = QLabel('ردیف‌های این افراد از همه شاخص‌ها و نمودارها کنار گذاشته می‌شوند.')
        s.setStyleSheet(f'color: {MUT}; font-size: 11px;')
        s.setWordWrap(True)
        col.addWidget(t)
        col.addWidget(s)
        head.addLayout(col, 1)
        lay.addLayout(head)

        self.search = QLineEdit()
        self.search.setPlaceholderText('جست‌وجوی نام کارشناس…')
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(self._filter)
        lay.addWidget(self.search)

        self.list = QListWidget()
        for v in visitors:
            it = QListWidgetItem(v)
            it.setFlags(it.flags() | Qt.ItemIsUserCheckable)
            it.setCheckState(Qt.Checked if v in checked else Qt.Unchecked)
            self.list.addItem(it)
            self._items.append(it)
        lay.addWidget(self.list, 1)

        quick = QHBoxLayout()
        b1 = QPushButton('انتخاب ردیف‌های مدیریتی')
        b1.setProperty('role', 'ghost')
        b1.clicked.connect(self._quick_management)
        b2 = QPushButton('پاک کردن انتخاب‌ها')
        b2.setProperty('role', 'ghost')
        b2.clicked.connect(self._clear)
        quick.addWidget(b1)
        quick.addWidget(b2)
        quick.addStretch(1)
        lay.addLayout(quick)

        foot = QHBoxLayout()
        ok = QPushButton('تأیید')
        ok.setProperty('role', 'primary')
        ok.clicked.connect(self.accept)
        cancel = QPushButton('انصراف')
        cancel.setProperty('role', 'ghost')
        cancel.clicked.connect(self.reject)
        foot.addStretch(1)
        foot.addWidget(cancel)
        foot.addWidget(ok)
        lay.addLayout(foot)

    def _filter(self, text: str):
        text = text.strip().lower()
        for it in self._items:
            it.setHidden(bool(text) and text not in it.text().lower())

    def _quick_management(self):
        keys = ['مدیریت', 'دفتر مرکزی', 'انبار', 'حسابداری', 'مالی', 'اداری']
        for it in self._items:
            if any(k in it.text() for k in keys):
                it.setCheckState(Qt.Checked)

    def _clear(self):
        for it in self._items:
            it.setCheckState(Qt.Unchecked)

    def selected(self) -> list[str]:
        return [it.text() for it in self._items if it.checkState() == Qt.Checked]


# ---------------------------------------------------------------------------
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle(APP_NAME)
        self.resize(1200, 800)
        self.setMinimumSize(1040, 700)
        self.setLayoutDirection(Qt.RightToLeft)

        self.settings = QSettings('Hubridy', 'SalesDashboardBuilderV2')
        self.path: str | None = None
        self.sheets: list[str] = []
        self.sheet: str | None = None
        self.df_raw: pd.DataFrame | None = None
        self.columns: list[str] = []
        self.mapping: dict[str, str | None] = {}
        self.prepared: se.Prepared | None = None
        self.months_order: list[str] = []
        self.mapping_rows: dict[str, MappingRow] = {}
        self.month_rows: list[MonthRow] = []
        self.excluded_visitors: list[str] = []
        self.last_report: str | None = None
        self._worker: Worker | None = None
        self._busy = False

        self._build_ui()
        self._apply_icon()
        self._load_recent()
        self._go(0)

    # ------------------------------------------------------------------ UI
    def _build_ui(self):
        root = QWidget()
        root.setObjectName('root')
        self.setCentralWidget(root)
        outer = QHBoxLayout(root)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        outer.addWidget(self._sidebar())

        content = QWidget()
        cl = QVBoxLayout(content)
        cl.setContentsMargins(24, 16, 24, 16)
        cl.setSpacing(12)

        # header
        header = QWidget()
        hl = QHBoxLayout(header)
        hl.setContentsMargins(2, 0, 2, 0)
        hl.setSpacing(12)
        hcol = QVBoxLayout()
        hcol.setSpacing(1)
        self.h_title = QLabel('شروع')
        self.h_title.setProperty('role', 'h1')
        self.h_sub = QLabel('یک فایل اکسل انتخاب کنید')
        self.h_sub.setProperty('role', 'muted')
        hcol.addWidget(self.h_title)
        hcol.addWidget(self.h_sub)
        hl.addLayout(hcol, 1)
        self.file_pill = QLabel('')
        self.file_pill.setProperty('role', 'pill')
        self.file_pill.setVisible(False)
        hl.addWidget(self.file_pill, 0, Qt.AlignTop)
        cl.addWidget(header)

        # pages
        self.stack = QStackedWidget()
        self.stack.addWidget(self._page_welcome())
        self.stack.addWidget(self._page_mapping())
        self.stack.addWidget(self._page_months())
        self.stack.addWidget(self._page_generate())
        cl.addWidget(self.stack, 1)

        # footer
        foot = QWidget()
        fl = QHBoxLayout(foot)
        fl.setContentsMargins(2, 0, 2, 0)
        fl.setSpacing(10)
        self.status_lbl = QLabel('')
        self.status_lbl.setStyleSheet(f'color: {MUT2}; font-size: 11px;')
        fl.addWidget(self.status_lbl, 1)
        self.back_btn = QPushButton('مرحله قبل')
        self.back_btn.setProperty('role', 'ghost')
        self.back_btn.setIcon(icon('arrow-right', MUT, 16))
        self.back_btn.clicked.connect(self._back)
        self.next_btn = QPushButton('ادامه')
        self.next_btn.setProperty('role', 'primary')
        self.next_btn.setIcon(icon('arrow-left', '#25150a', 16))
        self.next_btn.setLayoutDirection(Qt.LeftToRight)
        self.next_btn.clicked.connect(self._next)
        fl.addWidget(self.back_btn)
        fl.addWidget(self.next_btn)
        cl.addWidget(foot)

        outer.addWidget(content, 1)

        self.overlay = BusyOverlay(self)
        self.overlay.setGeometry(self.rect())

        QShortcut('Ctrl+O', self, self.choose_file)
        QShortcut('F1', self, self.show_help)

    def _sidebar(self) -> QFrame:
        side = QFrame()
        side.setObjectName('sidebar')
        side.setFixedWidth(258)
        lay = QVBoxLayout(side)
        lay.setContentsMargins(16, 18, 16, 16)
        lay.setSpacing(8)

        brand = QHBoxLayout()
        brand.setSpacing(10)
        logo = QLabel()
        logo.setFixedSize(46, 46)
        logo.setAlignment(Qt.AlignCenter)
        logo.setPixmap(pixmap('chart', ORANGE, 28))
        logo.setStyleSheet('background: qlineargradient(x1:0,y1:0,x2:1,y2:1,'
                           'stop:0 rgba(255,138,61,0.20), stop:1 rgba(46,196,182,0.14));'
                           'border: 1px solid rgba(255,138,61,0.35); border-radius: 14px;')
        brand.addWidget(logo)
        bc = QVBoxLayout()
        bc.setSpacing(0)
        t = QLabel(APP_NAME)
        t.setStyleSheet('font-size: 15px; font-weight: 900;')
        s = QLabel('از اکسل تا داشبورد، در چند کلیک')
        s.setStyleSheet(f'color: {MUT2}; font-size: 10.2px;')
        bc.addWidget(t)
        bc.addWidget(s)
        brand.addLayout(bc, 1)
        lay.addLayout(brand)
        lay.addSpacing(12)

        self.steps: list[StepItem] = []
        defs = [
            ('انتخاب فایل', 'اکسل فروش را باز کنید', 'excel'),
            ('نگاشت ستون‌ها', 'ستون‌های مهم را مشخص کنید', 'columns'),
            ('ترتیب ماه‌ها', 'دوره و ترتیب را تعیین کنید', 'calendar'),
            ('ساخت گزارش', 'داشبورد HTML را بسازید', 'sparkles'),
        ]
        for i, (title, sub, ic) in enumerate(defs):
            item = StepItem(i, title, sub, ic)
            item.clicked.connect(self._step_clicked)
            self.steps.append(item)
            lay.addWidget(item)

        lay.addStretch(1)

        tip = QFrame()
        tip.setProperty('role', 'soft')
        tl = QVBoxLayout(tip)
        tl.setContentsMargins(12, 10, 12, 10)
        tl.setSpacing(4)
        th = QHBoxLayout()
        th.addWidget(icon_badge('shield', TEAL, 28, 14))
        tt = QLabel('کاملاً محلی')
        tt.setStyleSheet('font-size: 11.5px; font-weight: 800;')
        th.addWidget(tt)
        th.addStretch(1)
        tl.addLayout(th)
        ts = QLabel('داده‌ها از سیستم شما خارج نمی‌شوند؛ گزارش HTML بدون نیاز به اینترنت اجرا می‌شود.')
        ts.setStyleSheet(f'color: {MUT2}; font-size: 9.8px;')
        ts.setWordWrap(True)
        tl.addWidget(ts)
        lay.addWidget(tip)

        help_btn = QPushButton('راهنمای استفاده')
        help_btn.setProperty('role', 'ghost')
        help_btn.setIcon(icon('info', MUT, 15))
        help_btn.clicked.connect(self.show_help)
        lay.addWidget(help_btn)

        ver = QLabel(f'نسخه {APP_VERSION}  ·  ساخته‌شده با PyQt5')
        ver.setAlignment(Qt.AlignCenter)
        ver.setStyleSheet(f'color: {MUT2}; font-size: 9.5px;')
        lay.addWidget(ver)
        return side

    def _scroll(self, inner: QWidget) -> QScrollArea:
        sc = QScrollArea()
        sc.setWidgetResizable(True)
        sc.setFrameShape(QFrame.NoFrame)
        sc.setWidget(inner)
        sc.setStyleSheet('QScrollArea { background: transparent; } QWidget { background: transparent; }')
        return sc

    # -------------------------------------------------------------- page 0
    def _page_welcome(self) -> QWidget:
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(14)

        hero = QFrame()
        hero.setProperty('role', 'hero')
        hl = QHBoxLayout(hero)
        hl.setContentsMargins(26, 22, 26, 22)
        hl.setSpacing(18)
        col = QVBoxLayout()
        col.setSpacing(7)
        t = QLabel('هر فایل اکسل، یک داشبورد حرفه‌ای')
        t.setStyleSheet('font-size: 25px; font-weight: 900;')
        s = QLabel('ستون‌های فروش را نگاشت کنید؛ گزارش تعاملی، نمودارهای نئونی و تحلیل‌های '
                   'پارتو، ماندگاری و منطقه‌ای را در یک فایل HTML مستقل تحویل بگیرید.')
        s.setStyleSheet(f'color: {MUT}; font-size: 12.5px;')
        s.setWordWrap(True)
        col.addWidget(t)
        col.addWidget(s)
        chips = QHBoxLayout()
        chips.setSpacing(8)
        for txt in ['بدون نیاز به اینترنت', 'هر تعداد ماه', 'فیلتر کارشناس و مشتری', 'خروجی تک‌فایل']:
            chips.addWidget(badge(txt, TEAL, 'rgba(46,196,182,0.10)'))
        chips.addStretch(1)
        col.addLayout(chips)
        hl.addLayout(col, 1)
        art = QLabel()
        art.setFixedSize(150, 110)
        art.setAlignment(Qt.AlignCenter)
        art.setPixmap(pixmap('trend', ORANGE, 92))
        art.setStyleSheet('background: rgba(255,138,61,0.06); border: 1px solid rgba(255,138,61,0.18); border-radius: 20px;')
        hl.addWidget(art, 0, Qt.AlignVCenter)
        lay.addWidget(hero)

        self.drop = DropZone()
        self.drop.clicked.connect(self.choose_file)
        self.drop.fileDropped.connect(self.open_file)
        lay.addWidget(self.drop)

        feats = QHBoxLayout()
        feats.setSpacing(12)
        for ic, title, desc in [
            ('columns', 'نگاشت ستون‌ها', 'ستون‌ها به‌صورت خودکار تشخیص داده می‌شوند و قابل تغییرند.'),
            ('calendar', 'هر تعداد ماه', 'دوره‌های سه‌ماهه، شش‌ماهه یا بیشتر؛ ترتیب ماه‌ها دست شماست.'),
            ('chart', 'تحلیل کامل', 'پارتو، تازگی خرید، قیف ماندگاری، مقایسه کارشناسان و مناطق.'),
        ]:
            f = QFrame()
            f.setProperty('role', 'card')
            fl = QVBoxLayout(f)
            fl.setContentsMargins(16, 14, 16, 14)
            fl.setSpacing(6)
            fl.addWidget(icon_badge(ic, TEAL, 38, 19))
            tt = QLabel(title)
            tt.setStyleSheet('font-size: 12.5px; font-weight: 800;')
            dd = QLabel(desc)
            dd.setStyleSheet(f'color: {MUT2}; font-size: 10.6px;')
            dd.setWordWrap(True)
            fl.addWidget(tt)
            fl.addWidget(dd)
            feats.addWidget(f, 1)
        lay.addLayout(feats)

        self.recent_card = QFrame()
        self.recent_card.setProperty('role', 'card')
        rl = QVBoxLayout(self.recent_card)
        rl.setContentsMargins(16, 12, 16, 12)
        rl.setSpacing(6)
        rh = QHBoxLayout()
        rt = QLabel('فایل‌های اخیر')
        rt.setStyleSheet('font-size: 12px; font-weight: 800;')
        rh.addWidget(rt)
        rh.addStretch(1)
        rl.addLayout(rh)
        self.recent_box = QVBoxLayout()
        self.recent_box.setSpacing(4)
        rl.addLayout(self.recent_box)
        self.recent_card.setVisible(False)
        lay.addWidget(self.recent_card)

        note = QLabel('پشتیبانی از xlsx، xls و xlsm  ·  همه محاسبات روی همین سیستم انجام می‌شود')
        note.setAlignment(Qt.AlignCenter)
        note.setStyleSheet(f'color: {MUT2}; font-size: 10px;')
        lay.addWidget(note)
        lay.addStretch(1)
        return page

    # -------------------------------------------------------------- page 1
    def _page_mapping(self) -> QWidget:
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(10)

        self.file_card = QFrame()
        self.file_card.setProperty('role', 'card')
        fl = QHBoxLayout(self.file_card)
        fl.setContentsMargins(14, 10, 14, 10)
        fl.setSpacing(10)
        fl.addWidget(icon_badge('excel', GREEN, 38, 19))
        fc = QVBoxLayout()
        fc.setSpacing(1)
        self.file_name_lbl = QLabel('—')
        self.file_name_lbl.setStyleSheet('font-size: 13px; font-weight: 800;')
        self.file_meta_lbl = QLabel('—')
        self.file_meta_lbl.setStyleSheet(f'color: {MUT2}; font-size: 10.5px;')
        fc.addWidget(self.file_name_lbl)
        fc.addWidget(self.file_meta_lbl)
        fl.addLayout(fc, 1)

        shc = QVBoxLayout()
        shc.setSpacing(1)
        sl = QLabel('شیت اکسل')
        sl.setStyleSheet(f'color: {MUT2}; font-size: 10px;')
        self.sheet_combo = QComboBox()
        self.sheet_combo.setMinimumWidth(190)
        self.sheet_combo.currentIndexChanged.connect(self._sheet_changed)
        shc.addWidget(sl)
        shc.addWidget(self.sheet_combo)
        fl.addLayout(shc)
        change = QPushButton('تغییر فایل')
        change.setProperty('role', 'ghost')
        change.clicked.connect(self.choose_file)
        fl.addWidget(change)
        lay.addWidget(self.file_card)

        self.error_banner = QLabel('')
        self.error_banner.setWordWrap(True)
        self.error_banner.setStyleSheet(
            'background: rgba(255,107,107,0.10); border: 1px solid rgba(255,107,107,0.35);'
            'border-radius: 12px; padding: 9px 13px; color: #ffc9c9; font-size: 11.5px;')
        self.error_banner.setVisible(False)
        lay.addWidget(self.error_banner)

        top = QHBoxLayout()
        t = QLabel('ستون‌های مهم را به فیلدهای گزارش وصل کنید')
        t.setStyleSheet('font-size: 14px; font-weight: 800;')
        top.addWidget(t)
        top.addStretch(1)
        auto = QPushButton('تشخیص خودکار')
        auto.setProperty('role', 'ghost')
        auto.setIcon(icon('wand', MUT, 15))
        auto.clicked.connect(self._auto_detect)
        top.addWidget(auto)
        lay.addLayout(top)

        inner = QWidget()
        il = QVBoxLayout(inner)
        il.setContentsMargins(0, 0, 4, 8)
        il.setSpacing(8)

        self.req_grid = QGridLayout()
        self.req_grid.setHorizontalSpacing(9)
        self.req_grid.setVerticalSpacing(8)
        self.opt_grid = QGridLayout()
        self.opt_grid.setHorizontalSpacing(9)
        self.opt_grid.setVerticalSpacing(8)

        il.addWidget(self._section_label('ستون‌های ضروری', 'بدون این‌ها گزارش ساخته نمی‌شود', ORANGE))
        il.addLayout(self.req_grid)
        il.addSpacing(4)
        il.addWidget(self._section_label('ستون‌های تکمیلی', 'برای تحلیل دقیق‌تر؛ خالی گذاشتن‌شان مجاز است', TEAL))
        il.addLayout(self.opt_grid)
        il.addSpacing(6)
        il.addWidget(self._settings_card())
        lay.addWidget(self._scroll(inner), 1)
        return page

    def _section_label(self, title: str, sub: str, color: str) -> QWidget:
        w = QWidget()
        l = QHBoxLayout(w)
        l.setContentsMargins(2, 2, 2, 0)
        l.setSpacing(8)
        dot = QLabel()
        dot.setFixedSize(8, 8)
        dot.setStyleSheet(f'background: {color}; border-radius: 4px;')
        l.addWidget(dot)
        t = QLabel(title)
        t.setStyleSheet('font-size: 12.5px; font-weight: 800;')
        s = QLabel(sub)
        s.setStyleSheet(f'color: {MUT2}; font-size: 10.2px;')
        l.addWidget(t)
        l.addWidget(s)
        l.addStretch(1)
        return w

    def _settings_card(self) -> QFrame:
        card = QFrame()
        card.setProperty('role', 'card')
        lay = QVBoxLayout(card)
        lay.setContentsMargins(16, 13, 16, 13)
        lay.setSpacing(9)

        head = QHBoxLayout()
        head.addWidget(icon_badge('settings', ORANGE, 34, 17))
        t = QLabel('تنظیمات مبلغ و گزارش')
        t.setStyleSheet('font-size: 12.5px; font-weight: 800;')
        head.addWidget(t)
        head.addStretch(1)
        lay.addLayout(head)

        row1 = QHBoxLayout()
        row1.setSpacing(10)
        c1 = QVBoxLayout()
        l1 = QLabel('معنی ستون مبلغ')
        l1.setStyleSheet(f'color: {MUT2}; font-size: 10.2px;')
        self.amount_combo = QComboBox()
        self.amount_combo.addItem('مبلغ کل هر ردیف (جمع مبلغ)', 'total')
        self.amount_combo.addItem('قیمت واحد × تعداد', 'unit')
        self.amount_combo.currentIndexChanged.connect(self._amount_mode_changed)
        c1.addWidget(l1)
        c1.addWidget(self.amount_combo)
        row1.addLayout(c1, 1)

        c2 = QVBoxLayout()
        l2 = QLabel('واحد پول فایل')
        l2.setStyleSheet(f'color: {MUT2}; font-size: 10.2px;')
        self.currency_combo = QComboBox()
        self.currency_combo.addItem('ریال — تبدیل خودکار به تومان (÷۱۰)', 'rial')
        self.currency_combo.addItem('تومان — بدون تبدیل', 'toman')
        self.currency_combo.currentIndexChanged.connect(self._invalidate_prepared)
        self.amount_combo.currentIndexChanged.connect(self._invalidate_prepared)
        c2.addWidget(l2)
        c2.addWidget(self.currency_combo)
        row1.addLayout(c2, 1)
        lay.addLayout(row1)

        profile_row = QHBoxLayout()
        profile_col = QVBoxLayout()
        profile_col.addWidget(QLabel('الگوی خرید کسب‌وکار'))
        self.business_combo = QComboBox()
        self.business_combo.addItem('عمومی / الگوی خرید نامشخص', 'general')
        self.business_combo.addItem('خرید تکرارشونده', 'recurring')
        self.business_combo.addItem('پروژه‌ای / خرید موردی', 'project')
        profile_col.addWidget(self.business_combo)
        profile_row.addLayout(profile_col, 1)
        cycle_col = QVBoxLayout()
        cycle_col.addWidget(QLabel('چرخه مورد انتظار خرید مجدد'))
        self.cycle_combo = QComboBox()
        for count in (1, 2, 3, 6, 12, 24):
            self.cycle_combo.addItem(f'{se.fa_num(count)} ماه', count)
        self.cycle_combo.setEnabled(False)
        self.business_combo.currentIndexChanged.connect(
            lambda: self.cycle_combo.setEnabled(self.business_combo.currentData() == 'recurring'))
        cycle_col.addWidget(self.cycle_combo)
        profile_row.addLayout(cycle_col, 1)
        lay.addLayout(profile_row)
        profile_note = QLabel('هشدار تأخیر خرید فقط برای الگوی تکرارشونده و چرخه انتخابی فعال می‌شود؛ در حالت عمومی، رفتار خرید توصیف می‌شود.')
        profile_note.setWordWrap(True)
        profile_note.setStyleSheet(f'color: {MUT2}; font-size: 10.2px;')
        lay.addWidget(profile_note)

        row2 = QHBoxLayout()
        row2.setSpacing(10)
        c3 = QVBoxLayout()
        l3 = QLabel('کارشناسان حذف‌شده از گزارش')
        l3.setStyleSheet(f'color: {MUT2}; font-size: 10.2px;')
        self.exclude_btn = QPushButton('انتخاب کارشناسان…')
        self.exclude_btn.setProperty('role', 'ghost')
        self.exclude_btn.setIcon(icon('users', MUT, 15))
        self.exclude_btn.clicked.connect(self._choose_excluded)
        c3.addWidget(l3)
        c3.addWidget(self.exclude_btn)
        row2.addLayout(c3, 1)

        c4 = QVBoxLayout()
        l4 = QLabel('عنوان گزارش (اختیاری)')
        l4.setStyleSheet(f'color: {MUT2}; font-size: 10.2px;')
        self.title_edit = QLineEdit()
        self.title_edit.setPlaceholderText('خودکار: داشبورد فروش و بازاریابی — …')
        c4.addWidget(l4)
        c4.addWidget(self.title_edit)
        row2.addLayout(c4, 2)
        lay.addLayout(row2)

        self.mode_hint = QLabel('')
        self.mode_hint.setStyleSheet(f'color: {MUT2}; font-size: 10px;')
        self.mode_hint.setWordWrap(True)
        lay.addWidget(self.mode_hint)
        self._amount_mode_changed()
        return card

    def _amount_mode_changed(self):
        mode = self.amount_combo.currentData() if hasattr(self, 'amount_combo') else 'total'
        if hasattr(self, 'mode_hint'):
            if mode == 'unit':
                self.mode_hint.setText('مبلغ هر ردیف = قیمت واحد × تعداد. اگر ستون «فی» یا «قیمت واحد» دارید این گزینه مناسب است.')
            else:
                self.mode_hint.setText('اگر ستون «جمع کل مبلغ» یا «مبلغ» دارید این گزینه مناسب است.')

    # -------------------------------------------------------------- page 2
    def _page_months(self) -> QWidget:
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(12)

        head = QFrame()
        head.setProperty('role', 'card')
        hl = QHBoxLayout(head)
        hl.setContentsMargins(16, 13, 16, 13)
        hl.setSpacing(10)
        hl.addWidget(icon_badge('calendar', ORANGE, 40, 20))
        col = QVBoxLayout()
        col.setSpacing(1)
        t = QLabel('ترتیب و دوره گزارش را تعیین کنید')
        t.setStyleSheet('font-size: 14px; font-weight: 800;')
        s = QLabel('ماه‌های شمسی از تاریخ فاکتورها تشخیص داده می‌شوند؛ ستون ماه الزامی نیست. با فلش‌ها جابه‌جا کنید و ماه‌های خارج از گزارش را بردارید.')
        s.setStyleSheet(f'color: {MUT}; font-size: 11px;')
        s.setWordWrap(True)
        col.addWidget(t)
        col.addWidget(s)
        hl.addLayout(col, 1)
        reset = QPushButton('ترتیب زمانی')
        reset.setProperty('role', 'ghost')
        reset.setIcon(icon('refresh', MUT, 15))
        reset.clicked.connect(self._reset_months)
        hl.addWidget(reset)
        lay.addWidget(head)

        body = QHBoxLayout()
        body.setSpacing(12)

        list_card = QFrame()
        list_card.setProperty('role', 'card')
        ll = QVBoxLayout(list_card)
        ll.setContentsMargins(14, 12, 14, 12)
        ll.setSpacing(7)
        lh = QHBoxLayout()
        lt = QLabel('ماه‌های موجود')
        lt.setStyleSheet('font-size: 12.5px; font-weight: 800;')
        lh.addWidget(lt)
        lh.addStretch(1)
        self.month_count_lbl = QLabel('')
        self.month_count_lbl.setStyleSheet(f'color: {MUT2}; font-size: 10.5px;')
        lh.addWidget(self.month_count_lbl)
        ll.addLayout(lh)
        self.month_list_box = QVBoxLayout()
        self.month_list_box.setSpacing(6)
        month_inner = QWidget()
        month_inner_layout = QVBoxLayout(month_inner)
        month_inner_layout.setContentsMargins(0, 0, 0, 0)
        month_inner_layout.addLayout(self.month_list_box)
        month_inner_layout.addStretch(1)
        ll.addWidget(self._scroll(month_inner), 1)
        body.addWidget(list_card, 3)

        side = QFrame()
        side.setProperty('role', 'card')
        sl = QVBoxLayout(side)
        sl.setContentsMargins(16, 14, 16, 14)
        sl.setSpacing(9)
        sh = QHBoxLayout()
        sh.addWidget(icon_badge('info', TEAL, 34, 17))
        st = QLabel('خلاصه دوره')
        st.setStyleSheet('font-size: 12.5px; font-weight: 800;')
        sh.addWidget(st)
        sh.addStretch(1)
        sl.addLayout(sh)
        self.sum_rows = self._summary_row(sl, 'ردیف‌های داده')
        self.sum_months = self._summary_row(sl, 'ماه‌های انتخابی')
        self.sum_visitors = self._summary_row(sl, 'کارشناسان')
        self.sum_span = self._summary_row(sl, 'بازه تاریخی')
        self.sum_customers = self._summary_row(sl, 'مشتریان یکتا')
        sl.addStretch(1)
        note = QLabel('برای مقایسه ماهانه، حداقل دو ماه انتخاب کنید. '
                      'قیف ماندگاری و تحلیل تازگی خرید با هر تعداد ماه کار می‌کند.')
        note.setStyleSheet(f'color: {MUT2}; font-size: 10px;')
        note.setWordWrap(True)
        sl.addWidget(note)
        body.addWidget(side, 2)
        lay.addLayout(body, 1)
        return page

    def _summary_row(self, layout: QVBoxLayout, label: str) -> QLabel:
        w = QWidget()
        l = QHBoxLayout(w)
        l.setContentsMargins(0, 0, 0, 0)
        t = QLabel(label)
        t.setStyleSheet(f'color: {MUT2}; font-size: 10.8px;')
        v = QLabel('—')
        v.setStyleSheet('font-size: 11.8px; font-weight: 800;')
        v.setAlignment(Qt.AlignLeft)
        l.addWidget(t)
        l.addStretch(1)
        l.addWidget(v)
        layout.addWidget(w)
        return v

    # -------------------------------------------------------------- page 3
    def _page_generate(self) -> QWidget:
        page = QWidget()
        lay = QVBoxLayout(page)
        lay.setContentsMargins(0, 0, 0, 0)
        lay.setSpacing(12)

        self.gen_summary = QFrame()
        self.gen_summary.setProperty('role', 'card')
        gl = QVBoxLayout(self.gen_summary)
        gl.setContentsMargins(18, 15, 18, 15)
        gl.setSpacing(9)
        gh = QHBoxLayout()
        gh.addWidget(icon_badge('sparkles', ORANGE, 40, 20))
        gc = QVBoxLayout()
        gc.setSpacing(1)
        gt = QLabel('آماده ساخت گزارش')
        gt.setStyleSheet('font-size: 14px; font-weight: 800;')
        gs = QLabel('یک فایل HTML مستقل ساخته می‌شود؛ همه نمودارها و فیلترها داخل همان فایل کار می‌کنند.')
        gs.setStyleSheet(f'color: {MUT}; font-size: 10.8px;')
        gs.setWordWrap(True)
        gc.addWidget(gt)
        gc.addWidget(gs)
        gh.addLayout(gc, 1)
        gl.addLayout(gh)
        self.gen_rows = QGridLayout()
        self.gen_rows.setHorizontalSpacing(18)
        self.gen_rows.setVerticalSpacing(7)
        gl.addLayout(self.gen_rows)
        lay.addWidget(self.gen_summary)

        out_card = QFrame()
        out_card.setProperty('role', 'card')
        ol = QVBoxLayout(out_card)
        ol.setContentsMargins(18, 14, 18, 14)
        ol.setSpacing(8)
        interval_row = QHBoxLayout()
        interval_row.addWidget(QLabel('بازه نمودارها و فیلتر گزارش'))
        self.interval_combo = QComboBox()
        self.interval_combo.addItem('ماهانه', 'monthly')
        self.interval_combo.addItem('هفتگی (شنبه تا جمعه)', 'weekly')
        self.interval_combo.addItem('۱۰روزه (دهه‌های شمسی در محدوده تاریخ فایل)', 'ten_day')
        interval_row.addWidget(self.interval_combo, 1)
        ol.addLayout(interval_row)
        interval_hint = QLabel('هفتگی و ۱۰روزه به تاریخ معتبر همه فاکتورها نیاز دارند. در حالت ۱۰روزه، دهه‌ها فقط بین اولین و آخرین تاریخ ماه‌های انتخاب‌شده ساخته می‌شوند؛ بازه‌های خالی داخل این محدوده حفظ می‌شوند.')
        interval_hint.setWordWrap(True)
        interval_hint.setStyleSheet(f'color: {MUT}; font-size: 10.8px;')
        ol.addWidget(interval_hint)
        oh = QHBoxLayout()
        oh.addWidget(icon_badge('folder', TEAL, 36, 18))
        ot = QLabel('محل ذخیره گزارش')
        ot.setStyleSheet('font-size: 12.5px; font-weight: 800;')
        oh.addWidget(ot)
        oh.addStretch(1)
        ol.addLayout(oh)
        orow = QHBoxLayout()
        orow.setSpacing(8)
        self.out_edit = QLineEdit()
        self.out_edit.setPlaceholderText('مسیر فایل HTML…')
        self.out_edit.setLayoutDirection(Qt.LeftToRight)
        orow.addWidget(self.out_edit, 1)
        browse = QPushButton('انتخاب مسیر')
        browse.setProperty('role', 'ghost')
        browse.setIcon(icon('folder', MUT, 15))
        browse.clicked.connect(self._browse_output)
        orow.addWidget(browse)
        ol.addLayout(orow)
        self.open_after = QCheckBox('باز کردن داشبورد در مرورگر پس از ساخت')
        self.open_after.setChecked(True)
        ol.addWidget(self.open_after)
        lay.addWidget(out_card)

        self.result_card = QFrame()
        self.result_card.setProperty('role', 'card')
        rl = QVBoxLayout(self.result_card)
        rl.setContentsMargins(18, 15, 18, 15)
        rl.setSpacing(8)
        self.result_head = QHBoxLayout()
        self.result_icon = QLabel()
        self.result_icon.setFixedSize(40, 40)
        self.result_icon.setAlignment(Qt.AlignCenter)
        self.result_head.addWidget(self.result_icon)
        rc = QVBoxLayout()
        rc.setSpacing(1)
        self.result_title = QLabel('')
        self.result_title.setStyleSheet('font-size: 13.5px; font-weight: 800;')
        self.result_sub = QLabel('')
        self.result_sub.setStyleSheet(f'color: {MUT}; font-size: 10.8px;')
        self.result_sub.setWordWrap(True)
        rc.addWidget(self.result_title)
        rc.addWidget(self.result_sub)
        self.result_head.addLayout(rc, 1)
        rl.addLayout(self.result_head)
        self.result_actions = QHBoxLayout()
        self.open_btn = QPushButton('باز کردن داشبورد')
        self.open_btn.setProperty('role', 'primary')
        self.open_btn.setIcon(icon('external', '#25150a', 15))
        self.open_btn.clicked.connect(self._open_last_report)
        self.folder_btn = QPushButton('نمایش در پوشه')
        self.folder_btn.setProperty('role', 'ghost')
        self.folder_btn.setIcon(icon('folder', MUT, 15))
        self.folder_btn.clicked.connect(self._show_in_folder)
        self.result_actions.addStretch(1)
        self.result_actions.addWidget(self.folder_btn)
        self.result_actions.addWidget(self.open_btn)
        rl.addLayout(self.result_actions)
        self.result_card.setVisible(False)
        lay.addWidget(self.result_card)
        lay.addStretch(1)
        return page

    # ------------------------------------------------------------- actions
    def _go(self, idx: int):
        self.stack.setCurrentIndex(idx)
        titles = [
            ('شروع', 'یک فایل اکسل انتخاب کنید'),
            ('نگاشت ستون‌ها', 'ستون‌های فایل را به فیلدهای گزارش وصل کنید'),
            ('ترتیب ماه‌ها', 'دوره گزارش را دقیقاً همان‌طور که می‌خواهید بچینید'),
            ('ساخت گزارش', 'خروجی HTML را بسازید و تحویل بگیرید'),
        ]
        self.h_title.setText(titles[idx][0])
        self.h_sub.setText(titles[idx][1])
        for i, st in enumerate(self.steps):
            if i < idx:
                st.set_state('done')
            elif i == idx:
                st.set_state('active')
            else:
                st.set_state('pending')
        self.back_btn.setVisible(idx > 0)
        self.next_btn.setVisible(idx > 0)
        if idx == 1:
            self.next_btn.setText('ادامه: تنظیم ماه‌ها')
            self.next_btn.setIcon(icon('arrow-left', '#25150a', 16))
        elif idx == 2:
            self.next_btn.setText('ادامه: ساخت گزارش')
            self.next_btn.setIcon(icon('arrow-left', '#25150a', 16))
        elif idx == 3:
            self.next_btn.setText('ساخت داشبورد')
            self.next_btn.setIcon(icon('sparkles', '#25150a', 16))
        self.next_btn.setEnabled(not self._busy)
        self.status_lbl.setText('')

    def _step_clicked(self, idx: int):
        if self._busy:
            return
        if idx >= 2 and self.stack.currentIndex() == 1:
            self._mapping_next()
            return
        if idx == 0:
            self._go(0)
        elif idx == 1 and self.df_raw is not None:
            self._go(1)
        elif idx == 2 and self.prepared is not None:
            self._go(2)
        elif idx == 3 and self.prepared is not None and self.months_order:
            self._prepare_generate_page()
            self._go(3)

    def _back(self):
        idx = self.stack.currentIndex()
        if idx > 0:
            self._go(idx - 1)

    def _next(self):
        idx = self.stack.currentIndex()
        if idx == 1:
            self._mapping_next()
        elif idx == 2:
            self._months_next()
        elif idx == 3:
            self._generate()

    # --------------------------------------------------------------- files
    def choose_file(self):
        start = self.settings.value('last_dir', str(Path.home() / 'Documents'))
        path, _ = QFileDialog.getOpenFileName(
            self, 'انتخاب فایل اکسل', start,
            'فایل‌های اکسل (*.xlsx *.xls *.xlsm);;همه فایل‌ها (*.*)')
        if path:
            self.open_file(path)

    def open_file(self, path: str):
        if self._busy:
            return
        p = Path(path)
        if not p.exists():
            self._error('فایل پیدا نشد:\n' + str(p))
            return
        if p.suffix.lower() not in ('.xlsx', '.xls', '.xlsm'):
            self._error('فقط فایل‌های اکسل (xlsx / xls / xlsm) پشتیبانی می‌شوند.')
            return
        try:
            with pd.ExcelFile(str(p)) as xl:
                sheets = list(xl.sheet_names)
        except Exception as exc:
            self._error('خواندن فایل اکسل ممکن نشد:\n' + str(exc))
            return
        if not sheets:
            self._error('این فایل هیچ شیتی ندارد.')
            return
        self.path = str(p)
        self.sheets = sheets
        self.settings.setValue('last_dir', str(p.parent))
        self._remember_recent(str(p))
        self.file_pill.setText(p.name)
        self.file_pill.setVisible(True)

        default = sheets[0]
        for cand in ('فروش', 'Sales', 'sales', 'فروشات'):
            if cand in sheets:
                default = cand
                break
        self.sheet_combo.blockSignals(True)
        self.sheet_combo.clear()
        self.sheet_combo.addItems(sheets)
        self.sheet_combo.setCurrentText(default)
        self.sheet_combo.blockSignals(False)
        self.excluded_visitors = []
        self.exclude_btn.setText('انتخاب کارشناسان…')
        self.out_edit.clear()
        self._load_sheet(default)

    def _load_sheet(self, sheet: str):
        if not self.path:
            return
        self.sheet = sheet
        self.df_raw = None
        self.prepared = None
        self.months_order = []
        self._go(1)
        self._run(
            lambda: pd.read_excel(self.path, sheet_name=sheet),
            self._sheet_loaded,
            lambda m: self._error('خواندن شیت ممکن نشد:\n' + m),
            'در حال خواندن شیت اکسل…',
            f'شیت «{sheet}» در حال خواندن است',
        )

    def _sheet_loaded(self, df: pd.DataFrame):
        if df is None or len(df) == 0:
            self._error('این شیت خالی است. شیت دیگری را انتخاب کنید.')
            return
        self.df_raw = df
        self.df_raw.columns = [str(c) for c in df.columns]
        self.columns = [str(c) for c in df.columns]
        self.prepared = None
        self.months_order = []
        self.last_report = None
        self.result_card.setVisible(False)
        self.exclude_btn.setText('انتخاب کارشناسان…')
        self._build_mapping_rows(se.detect_columns(self.columns))
        self.file_name_lbl.setText(Path(self.path).name)
        self.file_meta_lbl.setText(
            f'شیت «{self.sheet}» · {len(df):,} ردیف · {len(self.columns)} ستون')
        self._go(1)

    def _sheet_changed(self):
        if self.df_raw is not None or self.sheet_combo.currentText():
            self.excluded_visitors = []
            self._load_sheet(self.sheet_combo.currentText())

    # -------------------------------------------------------------- mapping
    def _build_mapping_rows(self, detected: dict[str, str | None]):
        for grid in (self.req_grid, self.opt_grid):
            while grid.count():
                item = grid.takeAt(0)
                w = item.widget()
                if w:
                    w.deleteLater()
        self.mapping_rows = {}

        def sample(col: str) -> str:
            try:
                s = self.df_raw[col].dropna()
                if not len(s):
                    return ''
                v = str(s.iloc[0]).replace('\n', ' ')
                return v[:46] + ('…' if len(v) > 46 else '')
            except Exception:
                return ''

        req = [f for f in se.FIELD_DEFS if f[2]]
        opt = [f for f in se.FIELD_DEFS if not f[2]]
        for grid, fields in ((self.req_grid, req), (self.opt_grid, opt)):
            for i, field in enumerate(fields):
                row = MappingRow(field, self.columns, detected.get(field[0]), sample)
                self.mapping_rows[field[0]] = row
                row.combo.currentIndexChanged.connect(self._invalidate_prepared)
                grid.addWidget(row, i // 2, i % 2)
            grid.setColumnStretch(0, 1)
            grid.setColumnStretch(1, 1)
        self._auto_suggest_options(detected)

    def _invalidate_prepared(self):
        self.prepared = None
        self.months_order = []

    def _auto_suggest_options(self, detected: dict[str, str | None]):
        amt = (detected.get('amount') or '').lower()
        if any(k in amt for k in ('فی', 'قیمت واحد', 'unit', 'price')):
            self.amount_combo.setCurrentIndex(1)
        else:
            self.amount_combo.setCurrentIndex(0)

    def _auto_detect(self):
        if self.df_raw is None:
            return
        detected = se.detect_columns(self.columns)
        for key, row in self.mapping_rows.items():
            val = detected.get(key)
            idx = row.combo.findData(val) if val else 0
            row.combo.setCurrentIndex(max(0, idx))
        self._auto_suggest_options(detected)
        self._status('نگاشت پیشنهادی اعمال شد؛ در صورت نیاز تغییر دهید.')

    def _choose_excluded(self):
        if self.df_raw is None:
            return
        visitor_col = self.mapping_rows['visitor'].value() if 'visitor' in self.mapping_rows else None
        if not visitor_col:
            self._error('ابتدا ستون «نام کارشناس» را انتخاب کنید.')
            return
        try:
            vals = [str(x) for x in self.df_raw[visitor_col].dropna().unique()]
        except Exception:
            vals = []
        vals = sorted(vals)
        dlg = VisitorDialog(vals, self.excluded_visitors, self)
        if dlg.exec_() == QDialog.Accepted:
            self.excluded_visitors = dlg.selected()
            if self.excluded_visitors:
                self.exclude_btn.setText(f'{len(self.excluded_visitors)} کارشناس حذف می‌شود')
            else:
                self.exclude_btn.setText('انتخاب کارشناسان…')

    def _mapping_next(self):
        if self._busy:
            return
        self.error_banner.setVisible(False)
        mapping = {k: row.value() for k, row in self.mapping_rows.items()}
        missing = []
        for key, title, req, _ in se.FIELD_DEFS:
            if req and not mapping.get(key):
                if key == 'month' and mapping.get('date'):
                    continue
                missing.append(title)
        if missing:
            self._mapping_error('این فیلدهای ضروری انتخاب نشده‌اند: ' + '، '.join(missing))
            return
        if not mapping.get('month') and not mapping.get('date'):
            self._mapping_error('برای تشخیص دوره، ستون «ماه» یا «تاریخ» لازم است.')
            return
        used = {}
        for k, v in mapping.items():
            if not v:
                continue
            used.setdefault(v, []).append(k)
        dups = [v for v, keys in used.items() if len(keys) > 1]
        if dups:
            self._mapping_error('این ستون‌ها برای چند فیلد انتخاب شده‌اند: ' + '، '.join(dups))
            return

        opts = self._options()
        self._run(
            lambda: se.prepare(self.df_raw, mapping, opts),
            lambda prep: self._prepared(prep, mapping),
            lambda m: self._mapping_error('آماده‌سازی داده‌ها ممکن نشد:\n' + m),
            'در حال آماده‌سازی داده‌ها…',
            'تشخیص ماه‌ها و پاک‌سازی مقادیر',
        )

    def _prepared(self, prep: se.Prepared, mapping: dict):
        self.prepared = prep
        self.mapping = mapping
        self.months_order = prep.months[:]
        self.excluded_visitors = [v for v in self.excluded_visitors if v in prep.visitors]
        self._populate_months()
        self._go(2)
        if prep.warnings:
            self._status(' · '.join(prep.warnings))

    def _mapping_error(self, msg: str):
        self.error_banner.setText(msg)
        self.error_banner.setVisible(True)
        self._status('')
        self._go(1)

    # --------------------------------------------------------------- months
    def _populate_months(self, selected=None):
        if not self.prepared:
            return
        while self.month_list_box.count():
            item = self.month_list_box.takeAt(0)
            w = item.widget()
            if w:
                w.deleteLater()
        self.month_rows = []
        total = sum(self.prepared.month_counts.values()) or 1
        for i, name in enumerate(self.months_order):
            row = MonthRow(i, name, self.prepared.month_counts.get(name, 0), total,
                           M_COL[i % len(M_COL)])
            if selected is not None:
                row.cb.setChecked(name in selected)
            row.moved.connect(self._move_month)
            row.toggled.connect(self._update_month_summary)
            self.month_rows.append(row)
            self.month_list_box.addWidget(row)
        self._update_month_summary()

    def _move_month(self, index: int, delta: int):
        j = index + delta
        if 0 <= j < len(self.months_order):
            selected = set(self._selected_months())
            self.months_order[index], self.months_order[j] = self.months_order[j], self.months_order[index]
            self._populate_months(selected)

    def _reset_months(self):
        if not self.prepared:
            return
        self.months_order = self.prepared.months[:]
        self._populate_months()

    def _selected_months(self) -> list[str]:
        return [row.name for row in self.month_rows if row.cb.isChecked()]

    def _effective_df(self, sel: list[str]):
        """ردیف‌های انتخابی پس از حذف کارشناسان کنارگذاشته‌شده."""
        if not self.prepared:
            return None
        df = self.prepared.df
        df = df[df['month'].isin(sel)]
        if self.excluded_visitors:
            df = df[~df['visitor'].isin(self.excluded_visitors)]
        return df

    def _update_month_summary(self):
        if not self.prepared:
            return
        sel = self._selected_months()
        eff = self._effective_df(sel)
        rows = len(eff)
        self.month_count_lbl.setText(f'{len(sel)} از {len(self.month_rows)} ماه انتخاب شده')
        self.sum_rows.setText(f'{rows:,} ردیف')
        self.sum_months.setText(f'{len(sel)} ماه')
        self.sum_visitors.setText(f'{eff["visitor"].nunique():,} نفر')
        self.sum_customers.setText(f'{eff["customer_code"].nunique():,} نفر')
        dates = eff['calendar_date'].dropna()
        span = (se.date_label(min(dates)), se.date_label(max(dates))) if len(dates) else None
        self.sum_span.setText(f'{span[0]} تا {span[1]}' if span else 'بدون ستون تاریخ')
        # خلاصه صفحه ساخت هم به‌روز شود
        if hasattr(self, 'gen_rows'):
            self._fill_generate_summary()

    def _months_next(self):
        sel = self._selected_months()
        if not sel:
            self._error('حداقل یک ماه را برای گزارش انتخاب کنید.')
            return
        self._prepare_generate_page()
        self._go(3)

    def _prepare_generate_page(self):
        if not self.prepared:
            return
        if not self.out_edit.text().strip():
            stem = Path(self.path).stem if self.path else 'sales'
            out = Path(self.path).parent / f'{stem}-dashboard-v2.html' if self.path else \
                Path.home() / 'Documents' / 'sales-dashboard-v2.html'
            self.out_edit.setText(str(out))
        self._fill_generate_summary()
        self.result_card.setVisible(False)

    def _fill_generate_summary(self):
        while self.gen_rows.count():
            item = self.gen_rows.takeAt(0)
            w = item.widget()
            if w:
                w.deleteLater()
        if not self.prepared:
            return
        sel = self._selected_months()
        eff = self._effective_df(sel)
        items = [
            ('فایل', Path(self.path).name if self.path else '—'),
            ('شیت', self.sheet or '—'),
            ('ماه‌ها', '، '.join(sel) if sel else '—'),
            ('ردیف‌ها', f'{len(eff):,}'),
            ('کارشناسان', f'{eff["visitor"].nunique():,}'),
            ('حذف‌شده‌ها', f'{len(self.excluded_visitors):,} کارشناس'),
        ]
        for i, (k, v) in enumerate(items):
            w = QWidget()
            l = QHBoxLayout(w)
            l.setContentsMargins(0, 0, 0, 0)
            kk = QLabel(k)
            kk.setStyleSheet(f'color: {MUT2}; font-size: 10.4px;')
            vv = QLabel(v)
            vv.setStyleSheet('font-size: 11.4px; font-weight: 800;')
            vv.setWordWrap(True)
            l.addWidget(kk)
            l.addWidget(vv, 1)
            self.gen_rows.addWidget(w, i // 3, i % 3)

    def _browse_output(self):
        start = self.out_edit.text().strip() or str(Path.home() / 'Documents')
        path, _ = QFileDialog.getSaveFileName(
            self, 'ذخیره داشبورد', start, 'صفحه HTML (*.html)')
        if path:
            if not path.lower().endswith('.html'):
                path += '.html'
            self.out_edit.setText(path)

    # -------------------------------------------------------------- generate
    def _options(self) -> dict:
        return {
            'currency': self.currency_combo.currentData(),
            'amount_mode': self.amount_combo.currentData(),
            'business_model': self.business_combo.currentData(),
            'purchase_cycle_months': self.cycle_combo.currentData(),
            'report_interval': self.interval_combo.currentData(),
            'excluded_visitors': list(self.excluded_visitors),
            'title': self.title_edit.text().strip(),
            'source': Path(self.path).name if self.path else 'فایل اکسل',
            'sheet': self.sheet or '',
        }

    def _generate(self):
        if self._busy or not self.prepared:
            return
        months = self._selected_months()
        if not months:
            self._error('حداقل یک ماه انتخاب کنید.')
            return
        out = self.out_edit.text().strip()
        if not out:
            self._error('مسیر ذخیره گزارش را مشخص کنید.')
            return
        if not out.lower().endswith('.html'):
            out += '.html'
            self.out_edit.setText(out)
        if Path(out).exists():
            ans = QMessageBox.question(
                self, 'بازنویسی فایل',
                'فایل مقصد از قبل وجود دارد. بازنویسی شود؟',
                QMessageBox.Yes | QMessageBox.No, QMessageBox.No)
            if ans != QMessageBox.Yes:
                return
        opts = self._options()
        prep = self.prepared
        tpl_path = resource_path('template.html')
        self.result_card.setVisible(False)
        self._run(
            lambda: self._build_html(prep, months, opts, out, tpl_path),
            self._generated,
            lambda m: self._generate_error(m),
            'در حال ساخت داشبورد…',
            'محاسبه شاخص‌ها، نمودارها و بسته‌بندی فایل HTML',
        )

    @staticmethod
    def _build_html(prep, months, opts, out, tpl_path) -> tuple[str, int, dict]:
        data = se.build_dashboard(prep, months, opts)
        payload = json.dumps(data, ensure_ascii=False, allow_nan=False, separators=(',', ':'))
        payload = payload.replace('<', '\\u003c').replace('>', '\\u003e').replace('&', '\\u0026')
        with open(tpl_path, encoding='utf-8') as f:
            tpl = f.read()
        if '__DATA__' not in tpl:
            raise RuntimeError('قالب گزارش پیدا نشد یا معتبر نیست.')
        html = tpl.replace('__DATA__', payload)
        p = Path(out)
        p.parent.mkdir(parents=True, exist_ok=True)
        with open(p, 'w', encoding='utf-8') as f:
            f.write(html)
        return str(p), len(html.encode('utf-8')), data['meta']

    def _generated(self, result):
        path, size, meta = result
        self.last_report = path
        self.result_card.setVisible(True)
        self.result_icon.setPixmap(pixmap('check', GREEN, 26))
        self.result_icon.setStyleSheet('background: rgba(61,220,151,0.12); border: 1px solid rgba(61,220,151,0.35); border-radius: 12px;')
        self.result_title.setText('داشبورد با موفقیت ساخته شد')
        self.open_btn.setVisible(True)
        self.folder_btn.setVisible(True)
        mb = size / (1024 * 1024)
        self.result_sub.setText(
            f'{Path(path).name}  ·  {mb:,.1f} مگابایت  ·  {len(meta["months"])} بازه {meta.get("interval_label", "ماهانه")}  ·  '
            f'{meta["rows"]:,} ردیف')
        self._status('گزارش آماده است: ' + path)
        self._go(3)
        self.result_card.setVisible(True)
        if self.open_after.isChecked():
            QDesktopServices.openUrl(QUrl.fromLocalFile(path))

    def _generate_error(self, msg: str):
        self.result_card.setVisible(True)
        self.result_icon.setPixmap(pixmap('warning', RED, 26))
        self.result_icon.setStyleSheet('background: rgba(255,107,107,0.12); border: 1px solid rgba(255,107,107,0.35); border-radius: 12px;')
        self.result_title.setText('ساخت گزارش انجام نشد')
        self.result_sub.setText(msg)
        self.open_btn.setVisible(False)
        self.folder_btn.setVisible(False)
        self._status('')

    def _open_last_report(self):
        if self.last_report and Path(self.last_report).exists():
            QDesktopServices.openUrl(QUrl.fromLocalFile(self.last_report))

    def _show_in_folder(self):
        if not self.last_report:
            return
        folder = str(Path(self.last_report).parent)
        QDesktopServices.openUrl(QUrl.fromLocalFile(folder))

    # --------------------------------------------------------------- recent
    def _recent_files(self) -> list[str]:
        v = self.settings.value('recent', [])
        if isinstance(v, str):
            v = [v]
        return [x for x in (v or []) if isinstance(x, str) and Path(x).exists()]

    def _remember_recent(self, path: str):
        items = [p for p in self._recent_files() if p != path]
        items.insert(0, path)
        self.settings.setValue('recent', items[:6])
        self._load_recent()

    def _load_recent(self):
        while self.recent_box.count():
            item = self.recent_box.takeAt(0)
            w = item.widget()
            if w:
                w.deleteLater()
        items = self._recent_files()
        self.recent_card.setVisible(bool(items))
        for p in items[:4]:
            b = QPushButton(Path(p).name)
            b.setProperty('role', 'ghost')
            b.setIcon(icon('excel', MUT, 15))
            b.setToolTip(p)
            b.setStyleSheet('text-align: right;')
            b.clicked.connect(lambda _=False, path=p: self.open_file(path))
            self.recent_box.addWidget(b)

    # ---------------------------------------------------------------- utils
    def _run(self, fn, on_done, on_error, title: str, msg: str):
        if self._busy:
            return
        self._busy = True
        self.next_btn.setEnabled(False)
        self.back_btn.setEnabled(False)
        self.overlay.start(title, msg)
        self._worker = Worker(fn, self)
        self._worker.done.connect(lambda r: self._finish(r, on_done))
        self._worker.failed.connect(lambda m: self._finish_error(m, on_error))
        self._worker.finished.connect(self._worker.deleteLater)
        self._worker.start()

    def _finish(self, result, on_done):
        self._busy = False
        self.next_btn.setEnabled(True)
        self.back_btn.setEnabled(True)
        self.overlay.stop()
        try:
            on_done(result)
        except Exception as exc:
            self._error('خطا در پردازش نتیجه:\n' + str(exc))

    def _finish_error(self, msg: str, on_error):
        self._busy = False
        self.next_btn.setEnabled(True)
        self.back_btn.setEnabled(True)
        self.overlay.stop()
        on_error(msg)

    def _error(self, msg: str):
        self._status('')
        QMessageBox.critical(self, 'خطا', msg)

    def _status(self, text: str):
        self.status_lbl.setText(text)

    def show_help(self):
        QMessageBox.information(
            self, 'راهنمای استفاده',
            '<div style="line-height:1.9; text-align:right">'
            '<b>۱.</b> فایل اکسل فروش را انتخاب یا رها کنید.<br>'
            '<b>۲.</b> شیت موردنظر را انتخاب و ستون‌های ضروری را نگاشت کنید. '
            'بدون ستون ماه، ماه‌های شمسی از تاریخ معتبر فاکتورها استخراج می‌شوند. '
            'ستون‌های «تاریخ»، «تخفیف»، «شهرستان»، «استان» و «گروه کالا» دقت تحلیل را بالا می‌برند.<br>'
            '<b>۳.</b> اگر مبلغ فایل «قیمت واحد» است، گزینه «قیمت واحد × تعداد» را انتخاب کنید. '
            'اگر مبالغ ریالی‌اند، تبدیل خودکار به تومان فعال بماند.<br>'
            '<b>۴.</b> ترتیب ماه‌ها را بررسی کنید و ماه‌های خارج از گزارش را بردارید.<br>'
            '<b>۵.</b> در صفحه ساخت بازه ماهانه، هفتگی یا ۱۰روزه را انتخاب کنید. '
            'برای هفتگی و ۱۰روزه، تاریخ معتبر شامل سال، ماه و روز لازم است. '
            'بازه‌های ۱۰روزه فقط داخل محدوده تاریخ داده ساخته می‌شوند؛ ابتدا و انتهای گزارش می‌تواند بخشی از ماه باشد. '
            '«ساخت داشبورد» را بزنید. فایل HTML مستقل ساخته می‌شود و بدون اینترنت باز می‌شود.'
            '</div>')

    def _apply_icon(self):
        ico = resource_path(os.path.join('assets', 'app.ico'))
        if os.path.exists(ico):
            self.setWindowIcon(QIcon(ico))
        else:
            self.setWindowIcon(icon('chart', ORANGE, 64))

    def resizeEvent(self, e):
        super().resizeEvent(e)
        if hasattr(self, 'overlay'):
            self.overlay.setGeometry(self.rect())

    def showEvent(self, e):
        super().showEvent(e)
        set_dark_title_bar(self)

    def closeEvent(self, e):
        if self._busy:
            e.ignore()
            return
        self.settings.setValue('geometry', self.saveGeometry())
        super().closeEvent(e)


# ---------------------------------------------------------------------------
def load_fonts(app: QApplication):
    font_dir = resource_path(os.path.join('assets', 'fonts'))
    if os.path.isdir(font_dir):
        for f in os.listdir(font_dir):
            if f.lower().endswith(('.ttf', '.otf')):
                QFontDatabase.addApplicationFont(os.path.join(font_dir, f))
    families = set(QFontDatabase().families())
    family = 'Vazirmatn' if 'Vazirmatn' in families else 'Segoe UI'
    f = QFont(family, 10)
    app.setFont(f)


def main():
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setOrganizationName('Hubridy')
    app.setStyle('Fusion')
    app.setLayoutDirection(Qt.RightToLeft)
    load_fonts(app)
    from app_theme import QSS
    app.setStyleSheet(QSS)

    win = MainWindow()
    geo = win.settings.value('geometry')
    if geo:
        try:
            win.restoreGeometry(geo)
        except Exception:
            pass
    win.show()
    sys.exit(app.exec_())


if __name__ == '__main__':
    main()
