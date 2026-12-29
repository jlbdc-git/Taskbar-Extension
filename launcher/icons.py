"""Icon extraction helper for Windows shortcuts (.lnk, .url) with clean fallbacks."""

from __future__ import annotations

import os
from pathlib import Path

from PySide6.QtCore import QFileInfo, QSize
from PySide6.QtGui import QColor, QFont, QIcon, QPainter, QPixmap
from PySide6.QtWidgets import QFileIconProvider

from launcher.shortcuts import ShortcutEntry

_ICON_PROVIDER: QFileIconProvider | None = None
_ICON_CACHE: dict[str, QIcon] = {}


def _get_provider() -> QFileIconProvider:
    global _ICON_PROVIDER
    if _ICON_PROVIDER is None:
        _ICON_PROVIDER = QFileIconProvider()
    return _ICON_PROVIDER


def _make_monogram_icon(name: str, broken: bool = False) -> QIcon:
    """Create a crisp fallback monogram icon when a shortcut has no usable icon."""
    size = 64
    pix = QPixmap(size, size)
    pix.fill(QColor(0, 0, 0, 0))
    painter = QPainter(pix)
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)

    bg = QColor("#5c2b2f") if broken else QColor("#2f4a7d")
    painter.setBrush(bg)
    painter.setPen(QColor("#a84a52") if broken else QColor("#4f8cff"))
    painter.drawRoundedRect(4, 4, size - 8, size - 8, 14, 14)

    letter = (name.strip()[:1] or "?").upper()
    font = QFont("Segoe UI", 24, QFont.Weight.DemiBold)
    painter.setFont(font)
    painter.setPen(QColor("#ffffff"))
    painter.drawText(pix.rect(), 0x0084, letter)  # AlignCenter
    painter.end()
    return QIcon(pix)


def _parse_icon_location(icon_location: str) -> tuple[str, int]:
    """Parse 'C:\\path\\to\\file.exe,0' into (path, index)."""
    raw = icon_location.strip().strip('"')
    if not raw:
        return "", 0
    if "," in raw:
        path_part, idx_part = raw.rsplit(",", 1)
        try:
            return path_part.strip().strip('"'), int(idx_part.strip())
        except ValueError:
            return raw, 0
    return raw, 0


def _extract_windows_icon(path: str, index: int = 0) -> QIcon | None:
    """Try extracting a high-resolution icon from an executable/ICO/DLL on Windows."""
    if os.name != "nt" or not path:
        return None
    expanded = os.path.expandvars(path)
    if not os.path.exists(expanded):
        return None

    lower = expanded.lower()
    if lower.endswith((".ico", ".png", ".jpg", ".bmp")):
        icon = QIcon(expanded)
        if not icon.isNull():
            return icon

    try:
        import ctypes
        from ctypes import wintypes

        from PySide6.QtGui import QImage

        shell32 = ctypes.windll.shell32
        user32 = ctypes.windll.user32
        large = (wintypes.HICON * 1)()
        count = shell32.ExtractIconExW(expanded, index, large, None, 1)
        if count > 0 and large[0]:
            hicon = large[0]
            try:
                if hasattr(QImage, "fromHICON"):
                    img = QImage.fromHICON(hicon)
                    if not img.isNull():
                        return QIcon(QPixmap.fromImage(img))
            finally:
                user32.DestroyIcon(hicon)
    except Exception:
        return None
    return None


def clear_icon_cache() -> None:
    _ICON_CACHE.clear()


def get_shortcut_icon(entry: ShortcutEntry, size: int = 36) -> QIcon:
    """Return the best available QIcon for a shortcut entry."""
    cache_key = f"{entry.shortcut_path}|{entry.icon_location}|{entry.target_path}|{entry.is_broken}"
    if cache_key in _ICON_CACHE:
        return _ICON_CACHE[cache_key]

    icon: QIcon | None = None

    # 1. Explicit IconLocation stored in .lnk / .url (avoids shortcut arrow overlay)
    if entry.icon_location:
        loc_path, loc_idx = _parse_icon_location(entry.icon_location)
        icon = _extract_windows_icon(loc_path, loc_idx)

    # 2. Target executable icon (expand env vars first)
    if (icon is None or icon.isNull()) and entry.target_path and not entry.is_web_shortcut:
        expanded_target = os.path.expandvars(entry.target_path)
        icon = _extract_windows_icon(expanded_target, 0)
        if (icon is None or icon.isNull()) and os.path.exists(expanded_target):
            prov_icon = _get_provider().icon(QFileInfo(expanded_target))
            if not prov_icon.isNull():
                icon = prov_icon

    # 3. Ask OS icon provider for the .lnk / .url file itself
    if (icon is None or icon.isNull()) and Path(entry.shortcut_path).exists():
        prov_icon = _get_provider().icon(QFileInfo(entry.shortcut_path))
        if not prov_icon.isNull() and not prov_icon.pixmap(QSize(size, size)).isNull():
            icon = prov_icon

    # 4. Crisp monogram fallback
    if icon is None or icon.isNull():
        icon = _make_monogram_icon(entry.name, broken=entry.is_broken)

    _ICON_CACHE[cache_key] = icon
    return icon
