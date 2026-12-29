"""Reusable widgets shared by the launcher views and the settings dialog."""

from __future__ import annotations

from PySide6.QtCore import QEvent, QSize, Qt, Signal
from PySide6.QtGui import QFont, QFontMetrics
from PySide6.QtWidgets import (
    QComboBox,
    QFrame,
    QLabel,
    QSizePolicy,
    QVBoxLayout,
)

from launcher.glyphs import make_glyph
from launcher.icons import get_shortcut_icon
from launcher.shortcuts import ShortcutEntry

THEME_GLYPHS: dict[str, dict[str, str]] = {
    "dark": {
        "icon": "#d5dde8",
        "muted": "#8d99aa",
        "bright": "#f6f9fd",
        "accent": "#62a0ff",
        "gold": "#f6c453",
        "danger": "#f28b82",
        "success": "#4ade80",
    },
    "light": {
        "icon": "#3c4757",
        "muted": "#6c7787",
        "bright": "#111827",
        "accent": "#2563eb",
        "gold": "#d99a17",
        "danger": "#c0392b",
        "success": "#15803d",
    },
}


def glyph_color(theme: str, role: str = "icon") -> str:
    palette = THEME_GLYPHS.get(theme, THEME_GLYPHS["dark"])
    return palette.get(role, palette["icon"])


class AppTile(QFrame):
    """A compact clickable shortcut tile used in both Full View and Compact Mode."""

    clicked = Signal(object)
    contextRequested = Signal(object, object)

    def __init__(
        self,
        entry: ShortcutEntry,
        *,
        compact: bool = False,
        pinned: bool = False,
        parent=None,
    ) -> None:
        super().__init__(parent)
        self.entry = entry
        self.compact = compact
        self.pinned = pinned
        self.setObjectName("AppTile")
        self.setProperty("compact", "true" if compact else "false")
        self.setProperty("broken", "true" if entry.is_broken else "false")
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setSizePolicy(QSizePolicy.Policy.Fixed, QSizePolicy.Policy.Fixed)

        if compact:
            self.setFixedSize(74, 78)
            icon_px = 32
            margins = (3, 9, 3, 7)
            spacing = 5
        else:
            self.setFixedSize(88, 84)
            icon_px = 36
            margins = (3, 10, 3, 8)
            spacing = 6
        self._margins = margins
        self._icon_px = icon_px

        tooltip = [entry.name]
        if pinned:
            tooltip.append("Pinned to Compact Mode")
        if entry.target_path:
            tooltip.append(entry.target_path)
        if entry.is_broken and entry.error_reason:
            tooltip.append(f"Warning: {entry.error_reason}")
        tooltip.append("Left-click to launch • Right-click for options")
        self.setToolTip("\n".join(tooltip))

        layout = QVBoxLayout(self)
        layout.setContentsMargins(*margins)
        layout.setSpacing(spacing)

        self.icon_label = QLabel(self)
        self.icon_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.icon_label.setFixedSize(icon_px + 8, icon_px + 4)
        self.icon_label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        icon = get_shortcut_icon(entry, size=48)
        self.icon_label.setPixmap(icon.pixmap(QSize(icon_px, icon_px)))
        layout.addWidget(self.icon_label, 0, Qt.AlignmentFlag.AlignHCenter)

        self.name_label = QLabel(self)
        self.name_label.setObjectName("TileName")
        self.name_label.setAlignment(Qt.AlignmentFlag.AlignHCenter | Qt.AlignmentFlag.AlignTop)
        self.name_label.setFixedWidth(self.width() - margins[0] - margins[2])
        self.name_label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        layout.addWidget(self.name_label, 0, Qt.AlignmentFlag.AlignHCenter)

        self._full_name = entry.name
        self._update_elided_name()
        self._apply_font_size()

    def _apply_font_size(self) -> None:
        font = self.name_label.font()
        font.setPixelSize(10 if self.compact else 11)
        font.setWeight(QFont.Weight.Medium)
        self.name_label.setFont(font)
        self._update_elided_name()

    def _update_elided_name(self) -> None:
        metrics = QFontMetrics(self.name_label.font())
        available = self.name_label.width() - 2
        self.name_label.setText(metrics.elidedText(self._full_name, Qt.TextElideMode.ElideRight, available))

    def changeEvent(self, event) -> None:
        super().changeEvent(event)
        if event.type() == QEvent.Type.FontChange:
            self._update_elided_name()

    def mouseReleaseEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton and self.rect().contains(event.position().toPoint()):
            self.clicked.emit(self.entry)
            event.accept()
            return
        super().mouseReleaseEvent(event)

    def contextMenuEvent(self, event) -> None:
        self.contextRequested.emit(self.entry, event.globalPos())
        event.accept()


class ElidedLabel(QLabel):
    """A single-line label that elides its text to the available width."""

    def __init__(self, text: str = "", parent=None, mode: Qt.TextElideMode = Qt.TextElideMode.ElideMiddle) -> None:
        super().__init__(parent)
        self._full_text = text
        self._mode = mode
        self.setToolTip(text)
        self._refresh()

    def set_full_text(self, text: str) -> None:
        self._full_text = text
        self.setToolTip(text)
        self._refresh()

    def full_text(self) -> str:
        return self._full_text

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._refresh()

    def changeEvent(self, event) -> None:
        super().changeEvent(event)
        if event.type() == QEvent.Type.FontChange:
            self._refresh()

    def _refresh(self) -> None:
        width = max(0, self.width() - 2)
        metrics = QFontMetrics(self.font())
        if width <= 0:
            super().setText(self._full_text)
        else:
            super().setText(metrics.elidedText(self._full_text, self._mode, width))


class StyledComboBox(QComboBox):
    """QComboBox with a crisp, theme-aware vector chevron overlay."""

    def __init__(self, parent=None, *, theme: str = "dark") -> None:
        super().__init__(parent)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setMinimumHeight(34)
        self._arrow = QLabel(self)
        self._arrow.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents, True)
        self._arrow.setStyleSheet("background: transparent; border: none;")
        self._arrow.setFixedSize(16, 16)
        self._theme = theme
        self.set_arrow_color(glyph_color(theme, "icon"))

    def set_arrow_color(self, color: str) -> None:
        self._arrow.setPixmap(make_glyph("chevron-down", color, 14).pixmap(QSize(14, 14)))

    def set_theme(self, theme: str) -> None:
        self._theme = theme
        self.set_arrow_color(glyph_color(theme, "icon"))

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._arrow.move(self.width() - 25, (self.height() - self._arrow.height()) // 2)
