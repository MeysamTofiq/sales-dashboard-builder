# -*- coding: utf-8 -*-
"""ویجت‌های اختصاصی رابط کاربری."""
from __future__ import annotations

import os

from PyQt5.QtCore import QSize, Qt, pyqtSignal
from PyQt5.QtGui import QCursor
from PyQt5.QtWidgets import (
    QCheckBox, QComboBox, QFrame, QHBoxLayout, QLabel, QProgressBar, QPushButton,
    QSizePolicy, QToolButton, QVBoxLayout, QWidget,
)

from app_theme import (
    GOLD, GREEN, MUT, MUT2, ORANGE, RED, TEAL, icon, icon_badge, pixmap,
)


# ---------------------------------------------------------------------------
class DropZone(QFrame):
    fileDropped = pyqtSignal(str)
    clicked = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName('dropZone')
        self.setAcceptDrops(True)
        self.setCursor(QCursor(Qt.PointingHandCursor))
        self.setMinimumHeight(190)
        self.setStyleSheet(f"""
            QFrame#dropZone {{
                background: rgba(46,196,182,0.035);
                border: 2px dashed rgba(46,196,182,0.32);
                border-radius: 22px;
            }}
            QFrame#dropZone[drag="true"] {{
                background: rgba(255,138,61,0.09);
                border: 2px dashed rgba(255,138,61,0.8);
            }}
        """)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(24, 22, 24, 22)
        lay.setSpacing(6)
        lay.setAlignment(Qt.AlignCenter)

        ic = QLabel()
        ic.setFixedSize(64, 64)
        ic.setAlignment(Qt.AlignCenter)
        ic.setPixmap(pixmap('excel', TEAL, 40))
        ic.setStyleSheet('background: rgba(46,196,182,0.10); border: 1px solid rgba(46,196,182,0.25); border-radius: 20px;')
        lay.addWidget(ic, 0, Qt.AlignHCenter)

        t = QLabel('فایل اکسل را اینجا رها کنید')
        t.setStyleSheet('font-size: 17px; font-weight: 800; margin-top: 6px;')
        t.setAlignment(Qt.AlignCenter)
        lay.addWidget(t)

        s = QLabel('یا کلیک کنید تا فایل را انتخاب کنید  ·  xlsx / xls / xlsm')
        s.setStyleSheet(f'color: {MUT}; font-size: 12px;')
        s.setAlignment(Qt.AlignCenter)
        lay.addWidget(s)

        self._drag = False

    def _set_drag(self, value: bool):
        self._drag = value
        self.setProperty('drag', 'true' if value else 'false')
        self.style().unpolish(self)
        self.style().polish(self)
        self.update()

    def dragEnterEvent(self, e):
        if e.mimeData().hasUrls():
            for u in e.mimeData().urls():
                if u.toLocalFile().lower().endswith(('.xlsx', '.xls', '.xlsm')):
                    e.acceptProposedAction()
                    self._set_drag(True)
                    return
        e.ignore()

    def dragLeaveEvent(self, e):
        self._set_drag(False)
        super().dragLeaveEvent(e)

    def dropEvent(self, e):
        self._set_drag(False)
        for u in e.mimeData().urls():
            p = u.toLocalFile()
            if p.lower().endswith(('.xlsx', '.xls', '.xlsm')):
                self.fileDropped.emit(p)
                e.acceptProposedAction()
                return
        e.ignore()

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.LeftButton:
            self.clicked.emit()
        super().mouseReleaseEvent(e)


# ---------------------------------------------------------------------------
class StepItem(QFrame):
    clicked = pyqtSignal(int)

    def __init__(self, index: int, title: str, subtitle: str, icon_name: str, parent=None):
        super().__init__(parent)
        self.index = index
        self.icon_name = icon_name
        self.setCursor(QCursor(Qt.PointingHandCursor))
        self.setFixedHeight(66)
        self.setStyleSheet("""
            QFrame { border-radius: 13px; background: transparent; }
            QFrame[state="active"] {
                background: rgba(255,138,61,0.10);
                border: 1px solid rgba(255,138,61,0.28);
            }
            QFrame[state="done"] { background: rgba(46,196,182,0.05); }
        """)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(10, 8, 10, 8)
        lay.setSpacing(10)

        self.badge = QLabel()
        self.badge.setFixedSize(38, 38)
        self.badge.setAlignment(Qt.AlignCenter)
        lay.addWidget(self.badge)

        col = QVBoxLayout()
        col.setSpacing(1)
        self.t = QLabel(title)
        self.t.setStyleSheet('font-size: 12.8px; font-weight: 800;')
        self.s = QLabel(subtitle)
        self.s.setStyleSheet(f'color: {MUT2}; font-size: 10.8px;')
        col.addWidget(self.t)
        col.addWidget(self.s)
        lay.addLayout(col, 1)

        self.state_dot = QLabel('•')
        self.state_dot.setStyleSheet(f'color: {MUT2}; font-size: 18px;')
        lay.addWidget(self.state_dot)

        self.set_state('pending')

    def set_state(self, state: str):
        self._state = state
        self.setProperty('state', state)
        self.style().unpolish(self)
        self.style().polish(self)
        if state == 'done':
            self.badge.setPixmap(pixmap('check', GREEN, 20))
            self.badge.setStyleSheet('background: rgba(61,220,151,0.12); border: 1px solid rgba(61,220,151,0.35); border-radius: 12px;')
            self.state_dot.setStyleSheet(f'color: {GREEN}; font-size: 18px;')
        elif state == 'active':
            self.badge.setPixmap(pixmap(self.icon_name, ORANGE, 20))
            self.badge.setStyleSheet('background: rgba(255,138,61,0.14); border: 1px solid rgba(255,138,61,0.4); border-radius: 12px;')
            self.state_dot.setStyleSheet(f'color: {ORANGE}; font-size: 18px;')
        else:
            self.badge.setPixmap(pixmap(self.icon_name, MUT2, 19))
            self.badge.setStyleSheet('background: rgba(255,255,255,0.035); border: 1px solid rgba(255,255,255,0.07); border-radius: 12px;')
            self.state_dot.setStyleSheet(f'color: {MUT2}; font-size: 18px;')

    def mouseReleaseEvent(self, e):
        if e.button() == Qt.LeftButton:
            self.clicked.emit(self.index)
        super().mouseReleaseEvent(e)


# ---------------------------------------------------------------------------
class MappingRow(QFrame):
    def __init__(self, field: tuple, columns: list[str], current: str | None,
                 sample_fn, parent=None):
        super().__init__(parent)
        self.key, self.title, self.required, self.desc = field
        self._sample_fn = sample_fn
        self.setProperty('role', 'soft')
        self.setStyleSheet("""
            QFrame[role="soft"] {
                background: rgba(255,255,255,0.022);
                border: 1px solid rgba(255,255,255,0.07);
                border-radius: 13px;
            }
            QFrame[role="soft"]:hover { border-color: rgba(46,196,182,0.28); }
        """)
        lay = QVBoxLayout(self)
        lay.setContentsMargins(12, 10, 12, 10)
        lay.setSpacing(8)
        top = QHBoxLayout()
        top.setSpacing(10)
        top.addWidget(icon_badge('table' if self.required else 'plus',
                                 TEAL if self.required else MUT2, 36, 17))

        col = QVBoxLayout()
        col.setSpacing(1)
        head = QHBoxLayout()
        head.setSpacing(7)
        t = QLabel(self.title)
        t.setStyleSheet('font-size: 12.5px; font-weight: 800;')
        head.addWidget(t)
        if self.required:
            b = QLabel('ضروری')
            b.setStyleSheet('color:#ffd2b3; background: rgba(255,138,61,0.16); border:1px solid rgba(255,138,61,0.3);'
                            'border-radius:7px; padding:1px 7px; font-size:9.5px; font-weight:800;')
            head.addWidget(b)
        else:
            b = QLabel('اختیاری')
            b.setStyleSheet('color:#9fc4d4; background: rgba(143,178,198,0.12); border:1px solid rgba(143,178,198,0.22);'
                            'border-radius:7px; padding:1px 7px; font-size:9.5px; font-weight:700;')
            head.addWidget(b)
        head.addStretch(1)
        col.addLayout(head)
        d = QLabel(self.desc)
        d.setStyleSheet(f'color: {MUT2}; font-size: 10.6px;')
        d.setWordWrap(True)
        col.addWidget(d)
        self.sample = QLabel('')
        self.sample.setStyleSheet(f'color: {MUT}; font-size: 10.4px;')
        self.sample.setWordWrap(True)
        self.sample.setTextFormat(Qt.PlainText)
        col.addWidget(self.sample)
        top.addLayout(col, 1)
        lay.addLayout(top)

        self.combo = QComboBox()
        self.combo.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        self.combo.setMinimumContentsLength(12)
        empty_label = '— انتخاب کنید —' if self.required else '— ندارد —'
        self.combo.addItem(empty_label, None)
        for c in columns:
            self.combo.addItem(str(c), str(c))
        if current:
            idx = self.combo.findData(current)
            if idx >= 0:
                self.combo.setCurrentIndex(idx)
        self.combo.currentIndexChanged.connect(self._changed)
        lay.addWidget(self.combo)
        self._changed()

    def _changed(self):
        col = self.combo.currentData()
        if col and self._sample_fn:
            s = self._sample_fn(col)
            self.sample.setText('نمونه: ' + s if s else 'نمونه: —')
        else:
            self.sample.setText('')

    def value(self) -> str | None:
        return self.combo.currentData()


# ---------------------------------------------------------------------------
class MonthRow(QFrame):
    toggled = pyqtSignal()
    moved = pyqtSignal(int, int)

    def __init__(self, index: int, name: str, count: int, total: int, color: str, parent=None):
        super().__init__(parent)
        self.index = index
        self.name = name
        self.setProperty('role', 'soft')
        self.setStyleSheet("""
            QFrame[role="soft"] {
                background: rgba(255,255,255,0.022);
                border: 1px solid rgba(255,255,255,0.07);
                border-radius: 12px;
            }
            QFrame[role="soft"]:hover { border-color: rgba(46,196,182,0.3); }
        """)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(12, 8, 12, 8)
        lay.setSpacing(10)

        self.cb = QCheckBox()
        self.cb.setChecked(True)
        self.cb.toggled.connect(lambda _: self.toggled.emit())
        lay.addWidget(self.cb)

        dot = QLabel()
        dot.setFixedSize(10, 10)
        dot.setStyleSheet(f'background: {color}; border-radius: 5px;')
        lay.addWidget(dot)

        t = QLabel(name)
        t.setStyleSheet('font-size: 13px; font-weight: 800;')
        t.setMinimumWidth(85)
        lay.addWidget(t)

        self.cnt = QLabel(f'{count:,} ردیف')
        self.cnt.setStyleSheet(f'color: {MUT2}; font-size: 10.8px;')
        lay.addWidget(self.cnt)

        bar = QProgressBar()
        bar.setRange(0, max(1, total))
        bar.setValue(count)
        bar.setFixedHeight(7)
        bar.setTextVisible(False)
        bar.setStyleSheet(f"""
            QProgressBar {{ background: rgba(255,255,255,0.06); border:none; border-radius:3px; }}
            QProgressBar::chunk {{ background: {color}; border-radius:3px; }}
        """)
        lay.addWidget(bar, 1)

        self.up = QToolButton()
        self.up.setIcon(icon('arrow-right', MUT, 15))
        self.up.setIconSize(QSize(15, 15))
        self.up.setToolTip('جابه‌جایی به بالا')
        self.up.clicked.connect(lambda: self.moved.emit(self.index, -1))
        lay.addWidget(self.up)

        self.down = QToolButton()
        self.down.setIcon(icon('arrow-left', MUT, 15))
        self.down.setIconSize(QSize(15, 15))
        self.down.setToolTip('جابه‌جایی به پایین')
        self.down.clicked.connect(lambda: self.moved.emit(self.index, 1))
        lay.addWidget(self.down)


# ---------------------------------------------------------------------------
class BusyOverlay(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setStyleSheet('background: rgba(3,15,22,0.74);')
        lay = QVBoxLayout(self)
        lay.setAlignment(Qt.AlignCenter)
        card = QFrame()
        card.setFixedWidth(380)
        card.setStyleSheet('background: #0d2b3a; border: 1px solid rgba(46,196,182,0.35); border-radius: 18px;')
        cl = QVBoxLayout(card)
        cl.setContentsMargins(26, 24, 26, 24)
        cl.setSpacing(12)
        self.icon = QLabel()
        self.icon.setAlignment(Qt.AlignCenter)
        self.icon.setPixmap(pixmap('sparkles', ORANGE, 34))
        cl.addWidget(self.icon)
        self.title = QLabel('در حال پردازش…')
        self.title.setAlignment(Qt.AlignCenter)
        self.title.setStyleSheet('font-size: 15px; font-weight: 800;')
        cl.addWidget(self.title)
        self.msg = QLabel('لطفاً کمی صبر کنید')
        self.msg.setAlignment(Qt.AlignCenter)
        self.msg.setStyleSheet(f'color: {MUT}; font-size: 11.5px;')
        self.msg.setWordWrap(True)
        cl.addWidget(self.msg)
        bar = QProgressBar()
        bar.setRange(0, 0)
        bar.setFixedHeight(6)
        bar.setTextVisible(False)
        cl.addWidget(bar)
        lay.addWidget(card)
        self.hide()

    def start(self, title: str, msg: str = ''):
        self.title.setText(title)
        self.msg.setText(msg or 'لطفاً کمی صبر کنید')
        if self.parent():
            self.setGeometry(self.parent().rect())
        self.raise_()
        self.show()

    def stop(self):
        self.hide()


# ---------------------------------------------------------------------------
def hline() -> QFrame:
    f = QFrame()
    f.setFixedHeight(1)
    f.setStyleSheet('background: rgba(255,255,255,0.07); border: none;')
    return f


def badge(text: str, color: str = TEAL, bg: str = 'rgba(46,196,182,0.12)') -> QLabel:
    l = QLabel(text)
    l.setStyleSheet(f'color: {color}; background: {bg}; border: 1px solid {color}55;'
                    f'border-radius: 8px; padding: 2px 8px; font-size: 10px; font-weight: 800;')
    return l
