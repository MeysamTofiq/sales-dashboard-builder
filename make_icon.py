# -*- coding: utf-8 -*-
"""ساخت آیکون برنامه (assets/app.ico) بدون وابستگی به فایل بیرونی."""
from __future__ import annotations

import os

from PyQt5.QtCore import QPointF, QRectF, Qt
from PyQt5.QtGui import (
    QColor, QGuiApplication, QImage, QLinearGradient, QPainter, QPainterPath,
    QPen,
)

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT_DIR = os.path.join(ROOT, 'assets')
SIZES = [16, 24, 32, 48, 64, 128, 256]


def rounded(path: QPainterPath, x, y, w, h, r):
    path.addRoundedRect(QRectF(x, y, w, h), r, r)


def render(size: int) -> QImage:
    img = QImage(size, size, QImage.Format_ARGB32)
    img.fill(Qt.transparent)
    p = QPainter(img)
    p.setRenderHint(QPainter.Antialiasing, True)
    p.setRenderHint(QPainter.SmoothPixmapTransform, True)

    s = size / 256.0
    p.scale(s, s)

    # پس‌زمینه گرد با گرادیان تیره
    bg = QPainterPath()
    rounded(bg, 8, 8, 240, 240, 58)
    grad = QLinearGradient(8, 8, 248, 248)
    grad.setColorAt(0.0, QColor('#0e3346'))
    grad.setColorAt(0.55, QColor('#092330'))
    grad.setColorAt(1.0, QColor('#061620'))
    p.fillPath(bg, grad)

    # هاله نارنجی گوشه بالا
    glow = QLinearGradient(30, 20, 200, 210)
    glow.setColorAt(0.0, QColor(255, 138, 61, 46))
    glow.setColorAt(0.55, QColor(255, 138, 61, 10))
    glow.setColorAt(1.0, QColor(46, 196, 182, 18))
    p.fillPath(bg, glow)

    # حاشیه نازک
    p.setPen(QPen(QColor(255, 255, 255, 26), 2))
    p.drawPath(bg)

    # میله‌های نمودار (فیروزه‌ای)
    bars = [(64, 150, 24, 56), (104, 128, 24, 78), (144, 106, 24, 100)]
    for i, (x, y, w, h) in enumerate(bars):
        bp = QPainterPath()
        rounded(bp, x, y, w, h, 9)
        g = QLinearGradient(x, y, x, y + h)
        g.setColorAt(0.0, QColor(46, 196, 182, 210 - i * 34))
        g.setColorAt(1.0, QColor(76, 201, 240, 46))
        p.fillPath(bp, g)

    # خط روند نارنجی با ناحیه زیرین
    pts = [QPointF(56, 168), QPointF(96, 142), QPointF(132, 150), QPointF(176, 96), QPointF(204, 74)]
    line = QPainterPath(pts[0])
    for q in pts[1:]:
        line.lineTo(q)

    area = QPainterPath(line)
    area.lineTo(204, 196)
    area.lineTo(56, 196)
    area.closeSubpath()
    ag = QLinearGradient(56, 74, 56, 196)
    ag.setColorAt(0.0, QColor(255, 138, 61, 90))
    ag.setColorAt(1.0, QColor(255, 138, 61, 0))
    p.fillPath(area, ag)

    pen = QPen(QColor('#ff8a3d'), 13, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin)
    p.setPen(pen)
    p.drawPath(line)

    # نقطه‌های خط
    for i, q in enumerate(pts):
        r = 8 if i in (0, len(pts) - 1) else 6
        p.setPen(Qt.NoPen)
        p.setBrush(QColor('#ffd166') if i == len(pts) - 1 else QColor('#ff8a3d'))
        p.drawEllipse(q, r, r)

    # نقطه درخشان انتهایی
    p.setBrush(Qt.NoBrush)
    p.setPen(QPen(QColor(255, 209, 102, 70), 10, Qt.SolidLine, Qt.RoundCap))
    p.drawPoint(pts[-1])

    p.end()
    return img


def main():
    app = QGuiApplication([])  # noqa: F841
    os.makedirs(OUT_DIR, exist_ok=True)
    pngs = []
    for size in SIZES:
        img = render(size)
        path = os.path.join(OUT_DIR, f'icon-{size}.png')
        img.save(path, 'PNG')
        pngs.append(path)

    from PIL import Image
    base = Image.open(os.path.join(OUT_DIR, 'icon-256.png')).convert('RGBA')
    base.save(os.path.join(OUT_DIR, 'app.ico'),
              sizes=[(s, s) for s in SIZES])
    print('OK -> assets/app.ico')
    for p in pngs:
        os.remove(p)


if __name__ == '__main__':
    main()
