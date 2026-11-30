# -*- coding: utf-8 -*-
"""تم، آیکون‌ها و ابزارهای ظاهری برنامه دسکتاپ."""
from __future__ import annotations

import ctypes
import os
import sys

from PyQt5.QtCore import QByteArray, QSize, Qt
from PyQt5.QtGui import QIcon, QPainter, QPixmap
from PyQt5.QtSvg import QSvgRenderer
from PyQt5.QtWidgets import QLabel, QWidget

# ---------------------------------------------------------------------------
# رنگ‌ها
# ---------------------------------------------------------------------------
BG = '#06161f'
PANEL = '#0a2330'
CARD = '#0d2b3a'
CARD2 = '#103344'
LINE = 'rgba(255,255,255,0.09)'
TEXT = '#eaf6fb'
MUT = '#8fb2c6'
MUT2 = '#6d93a8'
ORANGE = '#ff8a3d'
ORANGE2 = '#ffab5c'
TEAL = '#2ec4b6'
GOLD = '#ffd166'
GREEN = '#3ddc97'
RED = '#ff6b6b'
CYAN = '#4cc9f0'


def resource_path(rel: str) -> str:
    """مسیر فایل، چه در حالت اجرای اسکریپت و چه در EXE یک‌فایلی."""
    base = getattr(sys, '_MEIPASS', os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, rel)


# ---------------------------------------------------------------------------
# آیکون‌های SVG
# ---------------------------------------------------------------------------
_ICONS = {
    'excel': '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><path d="M14 2v6h6"/><path d="M8 13h8M8 17h5"/><path d="M8 9h3"/>',
    'columns': '<rect x="3" y="4" width="18" height="16" rx="3"/><path d="M9 4v16M15 4v16"/>',
    'calendar': '<rect x="3" y="5" width="18" height="16" rx="3"/><path d="M8 3v4M16 3v4M3 10h18"/><path d="M8 14h2M14 14h2M8 18h2"/>',
    'wand': '<path d="M15 4V2M15 10V8M11 6H9M21 6h-2M18 3l-1.5 1.5M12 9l-1.5 1.5"/><path d="M3 21l9-9 3 3-9 9H3z"/>',
    'chart': '<path d="M4 20V11M10 20V4M16 20v-6M22 20H2"/>',
    'users': '<path d="M17 21v-2a4 4 0 0 0-4-4H5a4 4 0 0 0-4 4v2"/><circle cx="9" cy="7" r="4"/><path d="M23 21v-2a4 4 0 0 0-3-3.87M16 3.13a4 4 0 0 1 0 7.75"/>',
    'folder': '<path d="M3 7a2 2 0 0 1 2-2h4l2 2h8a2 2 0 0 1 2 2v9a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2z"/>',
    'check': '<circle cx="12" cy="12" r="9"/><path d="M8 12.5l2.5 2.5L16 9.5"/>',
    'arrow-left': '<path d="M19 12H5"/><path d="M11 18l-6-6 6-6"/>',
    'arrow-right': '<path d="M5 12h14"/><path d="M13 6l6 6-6 6"/>',
    'refresh': '<path d="M21 12a9 9 0 1 1-2.64-6.36"/><path d="M21 3v6h-6"/>',
    'search': '<circle cx="11" cy="11" r="7"/><path d="M21 21l-4.3-4.3"/>',
    'info': '<circle cx="12" cy="12" r="9"/><path d="M12 11v5M12 8h.01"/>',
    'warning': '<path d="M10.3 3.6 1.8 18a2 2 0 0 0 1.7 3h17a2 2 0 0 0 1.7-3L13.7 3.6a2 2 0 0 0-3.4 0z"/><path d="M12 9v4M12 17h.01"/>',
    'eye': '<path d="M1 12s4-7 11-7 11 7 11 7-4 7-11 7S1 12 1 12z"/><circle cx="12" cy="12" r="3"/>',
    'external': '<path d="M18 13v6a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V8a2 2 0 0 1 2-2h6"/><path d="M15 3h6v6M10 14 21 3"/>',
    'download': '<path d="M12 3v12"/><path d="M7 10l5 5 5-5"/><path d="M4 21h16"/>',
    'trash': '<path d="M3 6h18M8 6V4h8v2M19 6l-1 14H6L5 6"/><path d="M10 11v5M14 11v5"/>',
    'plus': '<path d="M12 5v14M5 12h14"/>',
    'settings': '<path d="M4 6h10M18 6h2M4 12h4M12 12h8M4 18h12M20 18h0"/><circle cx="16" cy="6" r="2"/><circle cx="10" cy="12" r="2"/><circle cx="18" cy="18" r="2"/>',
    'shield': '<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z"/><path d="M9 12l2 2 4-4"/>',
    'table': '<rect x="3" y="4" width="18" height="16" rx="2"/><path d="M3 10h18M3 15h18M9 4v16M15 4v16"/>',
    'sparkles': '<path d="M12 3l1.6 4.4L18 9l-4.4 1.6L12 15l-1.6-4.4L6 9l4.4-1.6z"/><path d="M19 15l.8 2.2L22 18l-2.2.8L19 21l-.8-2.2L16 18l2.2-.8z"/><path d="M5 14l.6 1.4L7 16l-1.4.6L5 18l-.6-1.4L3 16l1.4-.6z"/>',
    'pie': '<path d="M21 12A9 9 0 1 1 12 3v9z"/><path d="M12 3a9 9 0 0 1 9 9h-9z"/>',
    'trend': '<path d="M3 17l6-6 4 4 8-9"/><path d="M15 6h6v6"/>',
    'file': '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/><path d="M14 2v6h6"/>',
    'close': '<path d="M18 6 6 18M6 6l12 12"/>',
    'minimize': '<path d="M5 12h14"/>',
    'maximize': '<rect x="5" y="5" width="14" height="14" rx="2"/>',
    'clock': '<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3 2"/>',
    'palette': '<path d="M12 3a9 9 0 1 0 0 18h1.5a2.5 2.5 0 0 0 0-5H12a2 2 0 0 1 0-4h6.5A2.5 2.5 0 0 0 21 9.5 6.5 6.5 0 0 0 12 3z"/><circle cx="7.5" cy="10.5" r="1"/><circle cx="9.5" cy="6.8" r="1"/><circle cx="14" cy="6.8" r="1"/>',
}


def icon(name: str, color: str = TEAL, size: int = 20) -> QIcon:
    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
           f'stroke="{color}" stroke-width="1.7" stroke-linecap="round" stroke-linejoin="round">'
           f'{_ICONS.get(name, _ICONS["file"])}</svg>')
    renderer = QSvgRenderer(QByteArray(svg.encode('utf-8')))
    dpr = 2
    pm = QPixmap(size * dpr, size * dpr)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    renderer.render(p)
    p.end()
    pm.setDevicePixelRatio(dpr)
    return QIcon(pm)


def pixmap(name: str, color: str = TEAL, size: int = 20) -> QPixmap:
    return icon(name, color, size).pixmap(QSize(size, size))


def icon_badge(name: str, color: str = TEAL, size: int = 36, icon_size: int = 18) -> QLabel:
    lbl = QLabel()
    lbl.setFixedSize(size, size)
    lbl.setAlignment(Qt.AlignCenter)
    lbl.setPixmap(pixmap(name, color, icon_size))
    lbl.setStyleSheet(
        f'background: rgba(46,196,182,0.10);'
        f'border: 1px solid rgba(46,196,182,0.22);'
        f'border-radius: {max(8, size // 3)}px;'
    )
    return lbl


def set_dark_title_bar(widget: QWidget) -> None:
    """نوار عنوان تیره در ویندوز ۱۰/۱۱ (بدون شکستن قاب پنجره)."""
    if sys.platform != 'win32':
        return
    try:
        hwnd = int(widget.winId())
        dwm = ctypes.windll.dwmapi
        value = ctypes.c_int(1)
        # 20 = DWMWA_USE_IMMERSIVE_DARK_MODE
        dwm.DwmSetWindowAttribute(hwnd, 20, ctypes.byref(value), ctypes.sizeof(value))
        # 35 = DWMWA_CAPTION_COLOR (ویندوز ۱۱)
        color = ctypes.c_int(0x00231B06)  # BGR
        dwm.DwmSetWindowAttribute(hwnd, 35, ctypes.byref(color), ctypes.sizeof(color))
    except Exception:
        pass


# ---------------------------------------------------------------------------
# استایل کلی
# ---------------------------------------------------------------------------
QSS = f"""
* {{
    font-family: 'Vazirmatn';
    font-size: 13px;
    color: {TEXT};
}}
QMainWindow, QDialog {{
    background: {BG};
}}
QWidget#root {{
    background: qlineargradient(x1:0,y1:0,x2:1,y2:1,
        stop:0 #06161f, stop:0.55 #08202b, stop:1 #06151d);
}}
QFrame#sidebar {{
    background: qlineargradient(x1:0,y1:0,x2:0,y2:1,
        stop:0 #0a2431, stop:0.6 #091f2b, stop:1 #071a24);
    border-left: 1px solid {LINE};
}}
QFrame[role="card"] {{
    background: {CARD};
    border: 1px solid {LINE};
    border-radius: 18px;
}}
QFrame[role="soft"] {{
    background: rgba(255,255,255,0.025);
    border: 1px solid {LINE};
    border-radius: 14px;
}}
QFrame[role="hero"] {{
    background: qlineargradient(x1:0,y1:0,x2:1,y2:1,
        stop:0 rgba(255,138,61,0.13), stop:0.45 rgba(46,196,182,0.10), stop:1 rgba(76,201,240,0.06));
    border: 1px solid rgba(255,138,61,0.28);
    border-radius: 22px;
}}
QLabel[role="h1"] {{ font-size: 25px; font-weight: 800; }}
QLabel[role="h2"] {{ font-size: 17px; font-weight: 800; }}
QLabel[role="h3"] {{ font-size: 14px; font-weight: 800; }}
QLabel[role="muted"] {{ color: {MUT}; }}
QLabel[role="mut2"] {{ color: {MUT2}; font-size: 11.5px; }}
QLabel[role="accent"] {{ color: {ORANGE}; font-weight: 800; }}
QLabel[role="gold"] {{ color: {GOLD}; font-weight: 800; }}
QLabel[role="pill"] {{
    background: rgba(46,196,182,0.10);
    border: 1px solid rgba(46,196,182,0.25);
    border-radius: 999px;
    padding: 4px 12px;
    color: #9ff0e6;
    font-size: 11.5px;
    font-weight: 700;
}}
QLineEdit, QComboBox, QSpinBox {{
    background: rgba(3,17,25,0.72);
    border: 1px solid {LINE};
    border-radius: 10px;
    padding: 8px 12px;
    selection-background-color: {TEAL};
    selection-color: #04222b;
    min-height: 20px;
}}
QLineEdit:focus, QComboBox:focus {{
    border: 1px solid rgba(46,196,182,0.65);
    background: rgba(3,17,25,0.9);
}}
QLineEdit[invalid="true"] {{
    border: 1px solid rgba(255,107,107,0.8);
}}
QComboBox::drop-down {{
    border: none;
    width: 26px;
}}
QComboBox QAbstractItemView {{
    background: #0b2531;
    border: 1px solid {LINE};
    border-radius: 10px;
    padding: 6px;
    selection-background-color: rgba(46,196,182,0.22);
    selection-color: #ffffff;
    outline: none;
}}
QPushButton {{
    border-radius: 11px;
    padding: 9px 16px;
    font-weight: 700;
    border: 1px solid {LINE};
    background: rgba(255,255,255,0.04);
    color: {TEXT};
}}
QPushButton:hover {{
    background: rgba(255,255,255,0.08);
    border-color: rgba(255,255,255,0.18);
}}
QPushButton:pressed {{ background: rgba(255,255,255,0.03); }}
QPushButton:disabled {{
    color: #567080;
    background: rgba(255,255,255,0.02);
    border-color: rgba(255,255,255,0.05);
}}
QPushButton[role="primary"] {{
    background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 {ORANGE}, stop:1 {ORANGE2});
    color: #25150a;
    border: none;
    padding: 11px 22px;
    font-size: 13.5px;
    font-weight: 800;
}}
QPushButton[role="primary"]:hover {{
    background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 #ff9a55, stop:1 #ffbb75);
}}
QPushButton[role="primary"]:disabled {{
    background: rgba(255,138,61,0.25);
    color: rgba(37,21,10,0.6);
}}
QPushButton[role="teal"] {{
    background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 #22a89c, stop:1 {TEAL});
    color: #04222b;
    border: none;
    font-weight: 800;
}}
QPushButton[role="teal"]:hover {{
    background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 #2ec4b6, stop:1 #7fe3d8);
}}
QPushButton[role="ghost"] {{
    background: transparent;
    border: 1px solid {LINE};
    color: {MUT};
}}
QPushButton[role="ghost"]:hover {{
    color: {TEXT};
    border-color: rgba(46,196,182,0.5);
}}
QPushButton[role="icon"] {{
    padding: 6px;
    border-radius: 9px;
    background: rgba(255,255,255,0.04);
}}
QPushButton[role="icon"]:hover {{
    background: rgba(46,196,182,0.14);
    border-color: rgba(46,196,182,0.35);
}}
QToolButton {{
    border: none;
    background: transparent;
    border-radius: 9px;
    padding: 5px;
}}
QToolButton:hover {{ background: rgba(255,255,255,0.08); }}
QScrollArea {{ border: none; background: transparent; }}
QScrollBar:vertical {{
    background: transparent; width: 10px; margin: 4px 2px;
}}
QScrollBar::handle:vertical {{
    background: rgba(143,178,198,0.32); border-radius: 5px; min-height: 30px;
}}
QScrollBar::handle:vertical:hover {{ background: rgba(46,196,182,0.55); }}
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{ background: transparent; }}
QScrollBar:horizontal {{ background: transparent; height: 10px; }}
QScrollBar::handle:horizontal {{
    background: rgba(143,178,198,0.32); border-radius: 5px; min-width: 30px;
}}
QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{ width: 0; }}
QProgressBar {{
    background: rgba(255,255,255,0.06);
    border: none;
    border-radius: 5px;
    height: 8px;
    text-align: center;
    color: transparent;
}}
QProgressBar::chunk {{
    border-radius: 5px;
    background: qlineargradient(x1:0,y1:0,x2:1,y2:0, stop:0 {TEAL}, stop:1 {ORANGE});
}}
QCheckBox {{ spacing: 8px; }}
QCheckBox::indicator {{
    width: 18px; height: 18px;
    border-radius: 5px;
    border: 1px solid rgba(143,178,198,0.5);
    background: rgba(3,17,25,0.7);
}}
QCheckBox::indicator:checked {{
    background: {TEAL};
    border-color: {TEAL};
}}
QCheckBox::indicator:hover {{ border-color: {TEAL}; }}
QDialog {{ background: {PANEL}; }}
QListWidget {{
    background: rgba(3,17,25,0.5);
    border: 1px solid {LINE};
    border-radius: 12px;
    padding: 6px;
    outline: none;
}}
QListWidget::item {{
    padding: 7px 9px;
    border-radius: 8px;
}}
QListWidget::item:selected {{
    background: rgba(46,196,182,0.18);
    color: #ffffff;
}}
QListWidget::item:hover {{ background: rgba(255,255,255,0.04); }}
QTextEdit {{
    background: rgba(3,17,25,0.55);
    border: 1px solid {LINE};
    border-radius: 12px;
    padding: 8px;
    color: {MUT};
}}
QToolTip {{
    background: #0b2531;
    color: {TEXT};
    border: 1px solid rgba(46,196,182,0.4);
    border-radius: 8px;
    padding: 6px 9px;
}}
"""
