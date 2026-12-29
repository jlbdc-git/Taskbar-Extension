"""Small, dependency-free vector line icons drawn with QPainter.

The launcher deliberately avoids emoji/icon-font glyphs so the interface looks
identical on every Windows 11 installation and stays crisp at high DPI.
"""

from __future__ import annotations

import math

from PySide6.QtCore import QPointF, QRectF, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPainterPath, QPen, QPixmap

_GLYPH_CACHE: dict[tuple[str, str, int, bool], QIcon] = {}


def _star_path(cx: float = 12.0, cy: float = 12.3, outer: float = 8.6, inner: float = 3.9) -> QPainterPath:
    path = QPainterPath()
    for i in range(10):
        radius = outer if i % 2 == 0 else inner
        angle = -math.pi / 2 + i * math.pi / 5
        point = QPointF(cx + radius * math.cos(angle), cy + radius * math.sin(angle))
        if i == 0:
            path.moveTo(point)
        else:
            path.lineTo(point)
    path.closeSubpath()
    return path


def _draw_glyph(painter: QPainter, kind: str, color: QColor, filled: bool = False) -> None:
    pen = QPen(color)
    pen.setWidthF(1.85)
    pen.setCapStyle(Qt.PenCapStyle.RoundCap)
    pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
    painter.setPen(pen)
    painter.setBrush(Qt.BrushStyle.NoBrush)

    if kind == "folder":
        path = QPainterPath()
        path.moveTo(3.2, 7.4)
        path.lineTo(3.2, 6.0)
        path.cubicTo(3.2, 5.1, 3.9, 4.4, 4.8, 4.4)
        path.lineTo(9.0, 4.4)
        path.lineTo(11.1, 6.6)
        path.lineTo(19.2, 6.6)
        path.cubicTo(20.1, 6.6, 20.8, 7.3, 20.8, 8.2)
        path.lineTo(20.8, 17.7)
        path.cubicTo(20.8, 18.6, 20.1, 19.3, 19.2, 19.3)
        path.lineTo(4.8, 19.3)
        path.cubicTo(3.9, 19.3, 3.2, 18.6, 3.2, 17.7)
        path.closeSubpath()
        painter.drawPath(path)
    elif kind == "search":
        painter.drawEllipse(QPointF(10.7, 10.7), 5.6, 5.6)
        painter.drawLine(QPointF(15.0, 15.0), QPointF(20.0, 20.0))
    elif kind == "gear":
        # Eight stubby teeth plus a hollow hub read clearly as a settings gear.
        for i in range(8):
            angle = i * math.pi / 4
            x1 = 12 + 7.2 * math.cos(angle)
            y1 = 12 + 7.2 * math.sin(angle)
            x2 = 12 + 9.7 * math.cos(angle)
            y2 = 12 + 9.7 * math.sin(angle)
            painter.drawLine(QPointF(x1, y1), QPointF(x2, y2))
        ring = QPainterPath()
        ring.setFillRule(Qt.FillRule.OddEvenFill)
        ring.addEllipse(QPointF(12, 12), 6.7, 6.7)
        ring.addEllipse(QPointF(12, 12), 2.8, 2.8)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(color)
        painter.drawPath(ring)
    elif kind == "close":
        painter.drawLine(QPointF(6.2, 6.2), QPointF(17.8, 17.8))
        painter.drawLine(QPointF(17.8, 6.2), QPointF(6.2, 17.8))
    elif kind == "chevron-down":
        painter.drawPolyline([QPointF(6.2, 9.2), QPointF(12, 15.0), QPointF(17.8, 9.2)])
    elif kind == "chevron-up":
        painter.drawPolyline([QPointF(6.2, 14.8), QPointF(12, 9.0), QPointF(17.8, 14.8)])
    elif kind == "compact":
        painter.drawLine(QPointF(4.0, 12.0), QPointF(9.2, 12.0))
        painter.drawPolyline([QPointF(6.8, 9.4), QPointF(4.0, 12.0), QPointF(6.8, 14.6)])
        painter.drawLine(QPointF(20.0, 12.0), QPointF(14.8, 12.0))
        painter.drawPolyline([QPointF(17.2, 9.4), QPointF(20.0, 12.0), QPointF(17.2, 14.6)])
    elif kind == "full":
        painter.drawPolyline([QPointF(9.0, 4.2), QPointF(4.2, 4.2), QPointF(4.2, 9.0)])
        painter.drawPolyline([QPointF(15.0, 4.2), QPointF(19.8, 4.2), QPointF(19.8, 9.0)])
        painter.drawPolyline([QPointF(9.0, 19.8), QPointF(4.2, 19.8), QPointF(4.2, 15.0)])
        painter.drawPolyline([QPointF(15.0, 19.8), QPointF(19.8, 19.8), QPointF(19.8, 15.0)])
    elif kind == "pin":
        path = QPainterPath()
        path.moveTo(8.4, 3.8)
        path.lineTo(15.6, 3.8)
        path.moveTo(9.6, 3.8)
        path.lineTo(10.4, 9.4)
        path.lineTo(6.7, 12.9)
        path.lineTo(17.3, 12.9)
        path.lineTo(13.6, 9.4)
        path.lineTo(14.4, 3.8)
        path.moveTo(12.0, 12.9)
        path.lineTo(12.0, 20.4)
        painter.drawPath(path)
    elif kind == "plus":
        painter.drawLine(QPointF(12.0, 5.0), QPointF(12.0, 19.0))
        painter.drawLine(QPointF(5.0, 12.0), QPointF(19.0, 12.0))
    elif kind == "trash":
        painter.drawLine(QPointF(4.5, 7.0), QPointF(19.5, 7.0))
        painter.drawPolyline([QPointF(9.2, 7.0), QPointF(9.6, 4.4), QPointF(14.4, 4.4), QPointF(14.8, 7.0)])
        body = QPainterPath()
        body.moveTo(6.6, 7.0)
        body.lineTo(7.4, 19.2)
        body.cubicTo(7.45, 19.9, 8.0, 20.4, 8.7, 20.4)
        body.lineTo(15.3, 20.4)
        body.cubicTo(16.0, 20.4, 16.55, 19.9, 16.6, 19.2)
        body.lineTo(17.4, 7.0)
        painter.drawPath(body)
        painter.drawLine(QPointF(10.2, 10.4), QPointF(10.5, 17.0))
        painter.drawLine(QPointF(13.8, 10.4), QPointF(13.5, 17.0))
    elif kind == "star":
        path = _star_path()
        if filled:
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(color)
            painter.drawPath(path)
        else:
            painter.drawPath(path)
    elif kind == "check":
        painter.drawPolyline([QPointF(4.8, 12.6), QPointF(9.5, 17.2), QPointF(19.2, 6.8)])
    elif kind == "refresh":
        rect = QRectF(4.6, 4.6, 14.8, 14.8)
        painter.drawArc(rect, 40 * 16, 285 * 16)
        painter.drawPolyline([QPointF(17.7, 3.9), QPointF(18.2, 8.1), QPointF(14.0, 8.3)])
    else:
        painter.drawEllipse(QPointF(12, 12), 3.0, 3.0)


def make_glyph(kind: str, color: str = "#e6edf5", size: int = 18, filled: bool = False) -> QIcon:
    """Return a cached, high-DPI-safe QIcon for a named line glyph."""
    key = (kind, color.lower(), size, filled)
    cached = _GLYPH_CACHE.get(key)
    if cached is not None:
        return cached

    icon = QIcon()
    for scale in (1, 2):
        px = size * scale
        pix = QPixmap(px, px)
        pix.fill(QColor(0, 0, 0, 0))
        painter = QPainter(pix)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.scale(px / 24.0, px / 24.0)
        _draw_glyph(painter, kind, QColor(color), filled=filled)
        painter.end()
        pix.setDevicePixelRatio(scale)
        icon.addPixmap(pix)
    _GLYPH_CACHE[key] = icon
    return icon
