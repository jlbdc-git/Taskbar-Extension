"""Frameless horizontal taskbar launcher with Full View and Compact Mode."""

from __future__ import annotations

import os
from pathlib import Path

from PySide6.QtCore import QEasingCurve, QEvent, QFileSystemWatcher, QPoint, QPropertyAnimation, QSize, Qt, QTimer, Signal
from PySide6.QtGui import QAction, QColor, QGuiApplication, QIcon
from PySide6.QtWidgets import (
    QApplication,
    QFileDialog,
    QFrame,
    QGraphicsDropShadowEffect,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMenu,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

from launcher import APP_NAME
from launcher.glyphs import make_glyph
from launcher.icons import clear_icon_cache
from launcher.settings import SettingsManager, normalize_folder_path, path_key
from launcher.settings_dialog import SettingsDialog
from launcher.shortcuts import (
    ShortcutEntry,
    launch_shortcut,
    open_folder_in_explorer,
    reveal_in_explorer,
    scan_workspaces,
    workspace_labels,
)
from launcher.styles import get_stylesheet
from launcher.widgets import AppTile, glyph_color

OUTER_MARGIN = 12
FULL_ROOT_SIDE = 14
FULL_LEFT_WIDTH = 272
FULL_UTILITY_WIDTH = 126
FULL_BODY_HEIGHT = 96
FULL_BODY_SPACING = 10
FULL_TABS_HEIGHT = 38
FULL_ADD_WIDTH = 108
FULL_TOGGLE_WIDTH = 136
FULL_TABS_SPACING = 6
FULL_TOP = 8
FULL_BOTTOM = 10
FULL_BODY_GAP = 8

COMPACT_ROOT_SIDE = 14
COMPACT_MIN_OUTER_WIDTH = 400
COMPACT_MAX_OUTER_WIDTH = 780
COMPACT_EMPTY_OUTER_WIDTH = 440
COMPACT_HEADER_HEIGHT = 36
COMPACT_TILE_HEIGHT = 78
COMPACT_TOP = 8
COMPACT_BOTTOM = 10
COMPACT_BODY_GAP = 8
COMPACT_TILE_WIDTH = 74
COMPACT_TILE_SPACING = 4

INITIAL_PIN_LIMIT = 8


class _StripScrollArea(QScrollArea):
    """Horizontal icon strip that supports mouse-wheel scrolling without a visible bar."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setFrameShape(QFrame.Shape.NoFrame)
        self.setWidgetResizable(False)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.setFocusPolicy(Qt.FocusPolicy.NoFocus)
        self.viewport().setAutoFillBackground(False)
        self.viewport().setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setStyleSheet(
            "QScrollArea { background: transparent; border: none; }"
            "QScrollArea > QWidget > QWidget { background: transparent; }"
        )

    def wheelEvent(self, event) -> None:
        delta = event.angleDelta().y() or event.angleDelta().x()
        if delta:
            bar = self.horizontalScrollBar()
            bar.setValue(bar.value() - int(delta / 2))
            event.accept()
            return
        super().wheelEvent(event)


class LauncherWindow(QWidget):
    """Anchored horizontal launcher supporting Full View and Compact Mode."""

    def __init__(self, settings: SettingsManager, app_icon: QIcon) -> None:
        super().__init__(None)
        self.settings = settings
        self.app_icon = app_icon
        self._theme = "dark"
        self._folders: list[str] = []
        self._active_folder = ""
        self._scan_results: dict[str, list[ShortcutEntry]] = {}
        self._warnings: list[str] = []
        self._view_mode = "full"
        self._modal_open = False
        self._force_quit = False
        self._fade_anim: QPropertyAnimation | None = None

        self._full_outer_w = self._compute_full_outer_width()
        self._full_outer_h = (
            OUTER_MARGIN * 2
            + FULL_TOP
            + FULL_TABS_HEIGHT
            + 1
            + FULL_BODY_GAP
            + FULL_BODY_HEIGHT
            + FULL_BOTTOM
        )
        self._compact_outer_h = (
            OUTER_MARGIN * 2
            + COMPACT_TOP
            + COMPACT_HEADER_HEIGHT
            + 1
            + COMPACT_BODY_GAP
            + COMPACT_TILE_HEIGHT
            + COMPACT_BOTTOM
        )
        self._compact_outer_w = COMPACT_EMPTY_OUTER_WIDTH

        # Normal top-level window => one persistent Windows taskbar button (no Qt.Tool).
        self.setWindowTitle(APP_NAME)
        self.setWindowIcon(app_icon)
        self.setWindowFlags(
            Qt.WindowType.Window
            | Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowMinimizeButtonHint
            | Qt.WindowType.WindowStaysOnTopHint
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)

        self._watcher = QFileSystemWatcher(self)
        self._watcher.directoryChanged.connect(self._schedule_refresh)
        self._refresh_timer = QTimer(self)
        self._refresh_timer.setSingleShot(True)
        self._refresh_timer.setInterval(350)
        self._refresh_timer.timeout.connect(self.refresh_shortcuts)

        self._build_ui()
        self._apply_theme()
        self.refresh_shortcuts()
        self._configure_watcher()

        default_mode = str(self.settings.get("default_view_mode", "full"))
        self._view_mode = default_mode if default_mode in ("full", "compact") else "full"
        self._render_compact_strip()
        self._apply_view_mode_layout(reposition=False)

    # ------------------------------------------------------------- dimensions
    def _compute_full_outer_width(self) -> int:
        screen = QGuiApplication.primaryScreen()
        available = screen.availableGeometry().width() if screen is not None else 1366
        return min(1200, max(680, available - 48))

    def _full_inner_width(self) -> int:
        return self._full_outer_w - 2 * OUTER_MARGIN - 2 * FULL_ROOT_SIDE

    def _full_strip_width(self) -> int:
        return self._full_inner_width() - FULL_LEFT_WIDTH - 1 - FULL_UTILITY_WIDTH - 3 * FULL_BODY_SPACING

    def _tabs_viewport_width(self) -> int:
        return self._full_inner_width() - FULL_ADD_WIDTH - FULL_TOGGLE_WIDTH - 2 * FULL_TABS_SPACING

    # ------------------------------------------------------------------ build
    def _build_ui(self) -> None:
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        self.stack = QStackedWidget(self)
        outer.addWidget(self.stack)

        self.full_page = self._build_full_page()
        self.compact_page = self._build_compact_page()
        self.stack.addWidget(self.full_page)
        self.stack.addWidget(self.compact_page)

    def _new_root_container(self, parent: QWidget, view: str) -> tuple[QFrame, QVBoxLayout]:
        container = QFrame(parent)
        container.setObjectName("RootContainer")
        container.setProperty("view", view)
        shadow = QGraphicsDropShadowEffect(container)
        shadow.setBlurRadius(34)
        shadow.setOffset(0, 8)
        shadow.setColor(QColor(0, 0, 0, 130))
        container.setGraphicsEffect(shadow)
        root = QVBoxLayout(container)
        root.setContentsMargins(FULL_ROOT_SIDE, FULL_TOP, FULL_ROOT_SIDE, FULL_BOTTOM)
        root.setSpacing(0)
        return container, root

    def _icon_button(self, kind: str, tooltip: str, handler, object_name: str = "IconBtn") -> QPushButton:
        btn = QPushButton()
        btn.setObjectName(object_name)
        btn.setFixedSize(30, 30)
        btn.setIconSize(QSize(17, 17))
        btn.setCursor(Qt.CursorShape.PointingHandCursor)
        btn.setToolTip(tooltip)
        btn.setProperty("glyphKind", kind)
        btn.clicked.connect(handler)
        return btn

    def _build_full_page(self) -> QWidget:
        page = QWidget()
        page.setObjectName("ViewPage")
        outer = QVBoxLayout(page)
        outer.setContentsMargins(OUTER_MARGIN, OUTER_MARGIN, OUTER_MARGIN, OUTER_MARGIN)
        outer.setSpacing(0)

        container, root = self._new_root_container(page, "full")
        outer.addWidget(container)

        # ---- Top row: workspace tabs + Add Folder + Compact Mode toggle
        tabs_row = QHBoxLayout()
        tabs_row.setContentsMargins(0, 0, 0, 0)
        tabs_row.setSpacing(FULL_TABS_SPACING)

        self.tabs_scroll = _StripScrollArea()
        self.tabs_scroll.setObjectName("AppScroll")
        self.tabs_scroll.setFixedHeight(FULL_TABS_HEIGHT)
        self.tabs_scroll.setVerticalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.tabs_inner = QWidget()
        self.tabs_inner.setObjectName("TabsInner")
        self.tabs_layout = QHBoxLayout(self.tabs_inner)
        self.tabs_layout.setContentsMargins(0, 0, 0, 0)
        self.tabs_layout.setSpacing(2)
        self.tabs_inner.setFixedHeight(FULL_TABS_HEIGHT)
        self.tabs_scroll.setWidget(self.tabs_inner)
        tabs_row.addWidget(self.tabs_scroll, 1)

        self.add_folder_btn = QPushButton("Add Folder")
        self.add_folder_btn.setObjectName("AddFolderBtn")
        self.add_folder_btn.setFixedSize(FULL_ADD_WIDTH, 32)
        self.add_folder_btn.setIconSize(QSize(14, 14))
        self.add_folder_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.add_folder_btn.setToolTip("Add a shortcut folder as a new workspace tab")
        self.add_folder_btn.clicked.connect(self._add_folder_from_launcher)
        tabs_row.addWidget(self.add_folder_btn, 0, Qt.AlignmentFlag.AlignVCenter)

        self.compact_toggle_btn = QPushButton("Compact Mode")
        self.compact_toggle_btn.setObjectName("CompactToggleBtn")
        self.compact_toggle_btn.setFixedSize(FULL_TOGGLE_WIDTH, 32)
        self.compact_toggle_btn.setIconSize(QSize(16, 16))
        self.compact_toggle_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.compact_toggle_btn.setToolTip("Collapse to the pinned icon strip")
        self.compact_toggle_btn.clicked.connect(lambda: self._switch_view("compact"))
        tabs_row.addWidget(self.compact_toggle_btn, 0, Qt.AlignmentFlag.AlignVCenter)
        root.addLayout(tabs_row)

        hsep = QFrame()
        hsep.setObjectName("HSeparator")
        hsep.setFixedHeight(1)
        root.addWidget(hsep)
        root.addSpacing(FULL_BODY_GAP)

        # ---- Body row: search/path, app strip, utility buttons
        body = QHBoxLayout()
        body.setContentsMargins(0, 0, 0, 0)
        body.setSpacing(FULL_BODY_SPACING)

        left_panel = QWidget()
        left_panel.setFixedWidth(FULL_LEFT_WIDTH)
        left_layout = QVBoxLayout(left_panel)
        left_layout.setContentsMargins(0, 4, 0, 0)
        left_layout.setSpacing(12)

        self.search_input = QLineEdit()
        self.search_input.setObjectName("SearchInput")
        self.search_input.setPlaceholderText("Search AI tools...")
        self.search_input.setClearButtonEnabled(True)
        self.search_input.setFixedHeight(34)
        self.search_action = QAction(self.search_input)
        self.search_input.addAction(self.search_action, QLineEdit.ActionPosition.LeadingPosition)
        self.search_input.textChanged.connect(self._render_full_strip)
        self.search_input.returnPressed.connect(self._launch_first_filtered)
        left_layout.addWidget(self.search_input)

        self.path_chip = QPushButton()
        self.path_chip.setObjectName("PathChip")
        self.path_chip.setFixedHeight(28)
        self.path_chip.setIconSize(QSize(14, 14))
        self.path_chip.setCursor(Qt.CursorShape.PointingHandCursor)
        self.path_chip.clicked.connect(self._open_active_folder)
        left_layout.addWidget(self.path_chip)
        left_layout.addStretch(1)
        body.addWidget(left_panel)

        self.app_scroll = _StripScrollArea()
        self.app_scroll.setObjectName("AppScroll")
        self.app_scroll.setFixedSize(self._full_strip_width(), FULL_BODY_HEIGHT)
        self.app_inner = QWidget()
        self.app_inner.setObjectName("AppStripInner")
        self.app_layout = QHBoxLayout(self.app_inner)
        self.app_layout.setContentsMargins(0, 3, 2, 9)
        self.app_layout.setSpacing(4)
        self.app_scroll.setWidget(self.app_inner)
        body.addWidget(self.app_scroll, 0, Qt.AlignmentFlag.AlignVCenter)

        vsep = QFrame()
        vsep.setObjectName("VSeparator")
        vsep.setFixedSize(1, 58)
        body.addWidget(vsep, 0, Qt.AlignmentFlag.AlignVCenter)

        utility = QWidget()
        utility.setFixedSize(FULL_UTILITY_WIDTH, 32)
        utility_layout = QHBoxLayout(utility)
        utility_layout.setContentsMargins(0, 0, 0, 0)
        utility_layout.setSpacing(2)

        self.settings_btn = self._icon_button("gear", "Settings", self._open_settings)
        self.folder_btn = self._icon_button("folder", "Open current folder in File Explorer", self._open_active_folder)
        self.more_btn = self._icon_button("chevron-down", "More options", self._show_more_menu)
        self.close_btn = self._icon_button("close", "Close", self._handle_close_button)
        self.full_icon_buttons = {
            "gear": self.settings_btn,
            "folder": self.folder_btn,
            "chevron-down": self.more_btn,
            "close": self.close_btn,
        }
        for btn in (self.settings_btn, self.folder_btn, self.more_btn, self.close_btn):
            utility_layout.addWidget(btn)
        body.addWidget(utility, 0, Qt.AlignmentFlag.AlignVCenter)

        root.addLayout(body)
        return page

    def _build_compact_page(self) -> QWidget:
        page = QWidget()
        page.setObjectName("ViewPage")
        outer = QVBoxLayout(page)
        outer.setContentsMargins(OUTER_MARGIN, OUTER_MARGIN, OUTER_MARGIN, OUTER_MARGIN)
        outer.setSpacing(0)

        container, root = self._new_root_container(page, "compact")
        root.setContentsMargins(COMPACT_ROOT_SIDE, COMPACT_TOP, COMPACT_ROOT_SIDE, COMPACT_BOTTOM)
        outer.addWidget(container)

        header = QHBoxLayout()
        header.setContentsMargins(2, 0, 2, 0)
        header.setSpacing(4)

        self.compact_title_icon = QLabel()
        self.compact_title_icon.setFixedSize(18, 18)
        self.compact_title_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        header.addWidget(self.compact_title_icon)
        header.addSpacing(2)

        self.compact_title = QLabel("Pinned · Compact Mode")
        self.compact_title.setObjectName("CompactTitle")
        header.addWidget(self.compact_title)
        header.addStretch(1)

        self.full_view_btn = QPushButton("Full View")
        self.full_view_btn.setObjectName("FullViewBtn")
        self.full_view_btn.setFixedHeight(30)
        self.full_view_btn.setMinimumWidth(104)
        self.full_view_btn.setIconSize(QSize(15, 15))
        self.full_view_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.full_view_btn.setToolTip("Expand to Full View")
        self.full_view_btn.clicked.connect(lambda: self._switch_view("full"))
        header.addWidget(self.full_view_btn, 0, Qt.AlignmentFlag.AlignVCenter)

        self.compact_settings_btn = self._icon_button("gear", "Settings", self._open_settings)
        self.compact_close_btn = self._icon_button("close", "Close", self._handle_close_button, "CompactCloseBtn")
        header.addWidget(self.compact_settings_btn, 0, Qt.AlignmentFlag.AlignVCenter)
        header.addWidget(self.compact_close_btn, 0, Qt.AlignmentFlag.AlignVCenter)

        header_widget = QWidget()
        header_widget.setFixedHeight(COMPACT_HEADER_HEIGHT)
        header_widget.setLayout(header)
        root.addWidget(header_widget)

        hsep = QFrame()
        hsep.setObjectName("HSeparator")
        hsep.setFixedHeight(1)
        root.addWidget(hsep)
        root.addSpacing(COMPACT_BODY_GAP)

        self.compact_scroll = _StripScrollArea()
        self.compact_scroll.setObjectName("CompactScroll")
        self.compact_scroll.setFixedHeight(COMPACT_TILE_HEIGHT)
        self.compact_inner = QWidget()
        self.compact_inner.setObjectName("CompactStripInner")
        self.compact_layout = QHBoxLayout(self.compact_inner)
        self.compact_layout.setContentsMargins(0, 0, 0, 0)
        self.compact_layout.setSpacing(COMPACT_TILE_SPACING)
        self.compact_inner.setFixedHeight(COMPACT_TILE_HEIGHT)
        self.compact_scroll.setWidget(self.compact_inner)
        root.addWidget(self.compact_scroll)
        return page

    # ------------------------------------------------------------------ theme
    def _apply_theme(self) -> None:
        theme = str(self.settings.get("theme", "dark"))
        self._theme = theme if theme in ("dark", "light") else "dark"
        self.setStyleSheet(get_stylesheet(self._theme))

        icon = glyph_color(self._theme, "icon")
        muted = glyph_color(self._theme, "muted")
        accent = glyph_color(self._theme, "accent")

        self.search_action.setIcon(make_glyph("search", muted, 16))
        self.add_folder_btn.setIcon(make_glyph("plus", icon, 14))
        self.compact_toggle_btn.setIcon(make_glyph("compact", icon, 16))
        self.path_chip.setIcon(make_glyph("folder", accent, 14))
        for kind, btn in self.full_icon_buttons.items():
            btn.setIcon(make_glyph(kind, icon, 18 if kind != "close" else 16))
        self.full_view_btn.setIcon(make_glyph("full", icon, 15))
        self.compact_settings_btn.setIcon(make_glyph("gear", icon, 17))
        self.compact_close_btn.setIcon(make_glyph("close", icon, 16))
        self.compact_title_icon.setPixmap(make_glyph("pin", accent, 16).pixmap(QSize(16, 16)))

        # Placeholder text colour follows the active theme.
        palette = self.search_input.palette()
        palette.setColor(palette.ColorRole.PlaceholderText, QColor(muted))
        self.search_input.setPalette(palette)

    # ---------------------------------------------------------------- watcher
    def _configure_watcher(self) -> None:
        existing = self._watcher.directories()
        if existing:
            self._watcher.removePaths(existing)
        if not self.settings.get("auto_refresh", True):
            return
        for folder in self._folders:
            if Path(folder).is_dir():
                self._watcher.addPath(folder)

    def _schedule_refresh(self, _path: str = "") -> None:
        if self.settings.get("auto_refresh", True):
            self._refresh_timer.start()

    # --------------------------------------------------------------- scanning
    def refresh_shortcuts(self) -> None:
        self._folders = self.settings.get_folders()
        self._active_folder = self._matching_folder(self._active_folder)
        if not self._active_folder and self._folders:
            self._active_folder = self._folders[0]

        clear_icon_cache()
        results, warnings = scan_workspaces(self._folders, self.settings.get("manual_categories", {}))
        self._scan_results = results
        self._warnings = warnings

        # First run: seed Compact Mode with up to eight shortcuts from the default folder.
        if not self.settings.get("pinned_initialized", False):
            default_entries = results.get(self._folders[0], []) if self._folders else []
            initial = [e.shortcut_path for e in default_entries if not e.is_broken][:INITIAL_PIN_LIMIT]
            if initial:
                self.settings.set_pinned(initial, autosave=True)

        self._render_tabs()
        self._render_full_strip()
        self._render_compact_strip()
        self._update_path_chip()
        if self._view_mode == "compact":
            self._apply_view_mode_layout(reposition=self.isVisible() and not self.isMinimized())

    def _matching_folder(self, folder: str) -> str:
        if not folder:
            return ""
        target = path_key(folder)
        for existing in self._folders:
            if path_key(existing) == target:
                return existing
        return ""

    def _active_entries(self) -> list[ShortcutEntry]:
        return list(self._scan_results.get(self._active_folder, []))

    def _filtered_entries(self) -> list[ShortcutEntry]:
        entries = self._active_entries()
        query = self.search_input.text().strip().casefold()
        if not query:
            return entries
        return [
            entry
            for entry in entries
            if query in entry.name.casefold()
            or query in entry.target_path.casefold()
            or query in entry.shortcut_path.casefold()
            or query in entry.description.casefold()
        ]

    def _pinned_entries(self) -> list[ShortcutEntry]:
        lookup: dict[str, ShortcutEntry] = {}
        for folder in self._folders:
            for entry in self._scan_results.get(folder, []):
                lookup.setdefault(entry.shortcut_path.casefold(), entry)
        result: list[ShortcutEntry] = []
        seen: set[str] = set()
        for pinned_path in self.settings.get_pinned():
            key = pinned_path.casefold()
            if key in seen:
                continue
            seen.add(key)
            entry = lookup.get(key)
            if entry is not None:
                result.append(entry)
        return result

    # -------------------------------------------------------------- rendering
    def _clear_layout(self, layout: QHBoxLayout) -> None:
        while layout.count():
            item = layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.setParent(None)
                widget.deleteLater()

    def _render_tabs(self) -> None:
        self._clear_layout(self.tabs_layout)
        accent = glyph_color(self._theme, "accent")
        muted = glyph_color(self._theme, "muted")
        icon = glyph_color(self._theme, "icon")

        labels = workspace_labels(self._folders)
        content_width = 0
        for index, (folder, label) in enumerate(labels):
            active = bool(self._active_folder) and path_key(folder) == path_key(self._active_folder)
            btn = QPushButton(label)
            btn.setObjectName("FolderTab")
            btn.setCheckable(True)
            btn.setAutoExclusive(True)
            btn.setChecked(active)
            btn.setFixedHeight(FULL_TABS_HEIGHT)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setToolTip(folder)
            btn.ensurePolished()
            btn.setIcon(make_glyph("folder", accent if active else muted, 16))
            btn.setIconSize(QSize(16, 16))
            width = max(92, btn.fontMetrics().horizontalAdvance(label) + 58)
            width = min(width, 200)
            btn.setFixedWidth(width)
            btn.clicked.connect(lambda _checked=False, f=folder: self._select_folder(f))
            self.tabs_layout.addWidget(btn)
            content_width += width + (2 if index else 0)

        self.tabs_layout.addStretch(1)
        self.tabs_inner.setFixedWidth(max(content_width, self._tabs_viewport_width()))
        self.tabs_inner.setFixedHeight(FULL_TABS_HEIGHT)
        # Keep the active tab visible when there are many workspaces.
        QTimer.singleShot(0, self._ensure_active_tab_visible)

    def _ensure_active_tab_visible(self) -> None:
        if not hasattr(self, "tabs_scroll"):
            return
        for i in range(self.tabs_layout.count()):
            widget = self.tabs_layout.itemAt(i).widget()
            if isinstance(widget, QPushButton) and widget.isChecked():
                self.tabs_scroll.ensureWidgetVisible(widget, 0, 0)
                break

    def _empty_state_text(self) -> str:
        if not self._folders:
            return "No folders yet.\nClick + Add Folder to create your first workspace."
        if not Path(self._active_folder).is_dir():
            return f"Folder not found:\n{self._active_folder}"
        if self.search_input.text().strip():
            return f"No tools match “{self.search_input.text().strip()}”."
        return "No .lnk or .url shortcuts in this folder yet.\nAdd shortcuts to it and they will appear here automatically."

    def _render_full_strip(self, _text: str = "") -> None:
        self._clear_layout(self.app_layout)
        strip_width = self._full_strip_width()
        entries = self._filtered_entries()

        if not entries:
            empty = QLabel(self._empty_state_text())
            empty.setObjectName("EmptyStateLabel")
            empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
            empty.setWordWrap(True)
            empty.setFixedSize(strip_width, 84)
            self.app_layout.addWidget(empty)
            content_width = strip_width
        else:
            pinned_paths = {pin.casefold() for pin in self.settings.get_pinned()}
            for entry in entries:
                tile = AppTile(entry, compact=False, pinned=entry.shortcut_path.casefold() in pinned_paths)
                tile.clicked.connect(self._on_launch)
                tile.contextRequested.connect(self._show_tile_menu)
                self.app_layout.addWidget(tile)
            content_width = 2 + len(entries) * 88 + max(0, len(entries) - 1) * 4

        self.app_inner.setFixedSize(max(content_width, strip_width), FULL_BODY_HEIGHT)
        self.app_scroll.horizontalScrollBar().setValue(0)

    def _render_compact_strip(self) -> None:
        self._clear_layout(self.compact_layout)
        pinned = self._pinned_entries()

        if not pinned:
            inner_width = COMPACT_EMPTY_OUTER_WIDTH - OUTER_MARGIN * 2 - COMPACT_ROOT_SIDE * 2
            hint = QLabel("No pinned apps yet.\nRight-click any app in Full View and choose “Pin to Compact Mode”.")
            hint.setObjectName("CompactHint")
            hint.setAlignment(Qt.AlignmentFlag.AlignCenter)
            hint.setWordWrap(True)
            hint.setFixedHeight(COMPACT_TILE_HEIGHT)
            self.compact_layout.addWidget(hint)
            content_width = inner_width
            self._compact_inner_width = inner_width
            self.compact_inner.setFixedSize(inner_width, COMPACT_TILE_HEIGHT)
            return

        self.compact_layout.addStretch(1)
        for entry in pinned:
            tile = AppTile(entry, compact=True, pinned=True)
            tile.clicked.connect(self._on_launch)
            tile.contextRequested.connect(self._show_tile_menu)
            self.compact_layout.addWidget(tile)
        self.compact_layout.addStretch(1)
        content_width = len(pinned) * COMPACT_TILE_WIDTH + max(0, len(pinned) - 1) * COMPACT_TILE_SPACING
        self._compact_content_width = content_width
        self._compact_inner_width = 0

    def _update_path_chip(self) -> None:
        folder = self._active_folder
        if folder:
            self.path_chip.setEnabled(True)
            self.path_chip.setToolTip(f"{folder}\nClick to open in File Explorer")
            self.path_chip.ensurePolished()
            max_text_width = FULL_LEFT_WIDTH - 62
            text = self.path_chip.fontMetrics().elidedText(folder, Qt.TextElideMode.ElideMiddle, max_text_width)
            self.path_chip.setText(text)
        else:
            self.path_chip.setEnabled(False)
            self.path_chip.setText("No folder selected")
            self.path_chip.setToolTip("Add a folder to get started")

    # --------------------------------------------------------------- view mode
    def _compact_widths(self) -> tuple[int, int, int]:
        """Return (outer_width, inner_width, content_width) for Compact Mode."""
        pinned = self._pinned_entries()
        if not pinned:
            outer = COMPACT_EMPTY_OUTER_WIDTH
            inner = outer - OUTER_MARGIN * 2 - COMPACT_ROOT_SIDE * 2
            return outer, inner, inner
        content = len(pinned) * COMPACT_TILE_WIDTH + max(0, len(pinned) - 1) * COMPACT_TILE_SPACING
        outer = min(
            COMPACT_MAX_OUTER_WIDTH,
            max(COMPACT_MIN_OUTER_WIDTH, OUTER_MARGIN * 2 + COMPACT_ROOT_SIDE * 2 + content),
        )
        inner = outer - OUTER_MARGIN * 2 - COMPACT_ROOT_SIDE * 2
        return outer, inner, content

    def _apply_view_mode_layout(self, reposition: bool = True) -> None:
        if self._view_mode == "compact":
            outer_w, inner_w, content_w = self._compact_widths()
            self._compact_outer_w = outer_w
            self.compact_inner.setFixedSize(max(inner_w, content_w), COMPACT_TILE_HEIGHT)
            self.compact_scroll.setFixedSize(inner_w, COMPACT_TILE_HEIGHT)
            self.stack.setCurrentWidget(self.compact_page)
            self.setFixedSize(outer_w, self._compact_outer_h)
        else:
            self.stack.setCurrentWidget(self.full_page)
            self.setFixedSize(self._full_outer_w, self._full_outer_h)
        if reposition and self.isVisible() and not self.isMinimized():
            self.position_near_taskbar()

    def _switch_view(self, mode: str) -> None:
        mode = "compact" if mode == "compact" else "full"
        self._view_mode = mode
        if mode == "compact":
            self._render_compact_strip()
        else:
            self._render_tabs()
            self._render_full_strip()
        self._apply_view_mode_layout(reposition=True)
        if mode == "full":
            self.raise_()
            self.activateWindow()
            self.search_input.setFocus()

    # ---------------------------------------------------------------- actions
    def _select_folder(self, folder: str) -> None:
        matched = self._matching_folder(folder)
        if not matched:
            return
        self._active_folder = matched
        self.search_input.clear()
        self._render_tabs()
        self._render_full_strip()
        self._update_path_chip()
        self.app_scroll.horizontalScrollBar().setValue(0)

    def _add_folder_from_launcher(self) -> None:
        start_dir = ""
        if self._folders:
            for folder in reversed(self._folders):
                if Path(folder).is_dir():
                    start_dir = folder
                    break
        if not start_dir:
            start_dir = os.path.expanduser("~")
        self._modal_open = True
        try:
            selected = QFileDialog.getExistingDirectory(self, "Add Shortcut Folder", start_dir)
        finally:
            self._modal_open = False
        if not selected:
            self.activateWindow()
            self.raise_()
            return
        normalized = normalize_folder_path(selected)
        if not normalized:
            self.activateWindow()
            self.raise_()
            return
        existing = self._matching_folder(normalized)
        if existing:
            self._select_folder(existing)
            self.activateWindow()
            self.raise_()
            return
        if not self.settings.add_folder(normalized, autosave=True):
            self._modal_open = True
            QMessageBox.warning(self, "Folder Error", self.settings.last_error or "Could not add that folder.")
            self._modal_open = False
            self.activateWindow()
            self.raise_()
            return
        self._active_folder = normalized
        self._apply_theme()
        self.refresh_shortcuts()
        self._configure_watcher()
        self.activateWindow()
        self.raise_()

    def _launch_first_filtered(self) -> None:
        entries = self._filtered_entries()
        if entries:
            self._on_launch(entries[0])

    def _on_launch(self, entry: ShortcutEntry) -> None:
        ok, err = launch_shortcut(entry)
        if not ok:
            self._modal_open = True
            QMessageBox.warning(self, "Launch Failed", err or f"Could not launch {entry.name}.")
            self._modal_open = False
            self.activateWindow()
            self.raise_()
            return
        self.minimize_to_taskbar()

    def _open_active_folder(self) -> None:
        if not self._active_folder:
            return
        ok, err = open_folder_in_explorer(self._active_folder)
        if not ok:
            self._modal_open = True
            QMessageBox.warning(self, "Folder Error", err or "Could not open folder.")
            self._modal_open = False
            self.activateWindow()
            self.raise_()

    def _show_tile_menu(self, entry: ShortcutEntry, global_pos: QPoint) -> None:
        icon_color = glyph_color(self._theme, "icon")
        menu = QMenu(self)
        launch_act = QAction(make_glyph("full", icon_color, 15), f"Launch {entry.name}", menu)
        launch_act.triggered.connect(lambda: self._on_launch(entry))
        menu.addAction(launch_act)

        is_pinned = self.settings.is_pinned(entry.shortcut_path)
        pin_act = QAction(
            make_glyph("pin", icon_color, 15),
            "Unpin from Compact Mode" if is_pinned else "Pin to Compact Mode",
            menu,
        )
        pin_act.triggered.connect(lambda: self._toggle_pin(entry))
        menu.addAction(pin_act)
        menu.addSeparator()

        reveal_act = QAction(make_glyph("folder", icon_color, 15), "Open File Location", menu)
        reveal_act.triggered.connect(lambda: self._reveal_shortcut(entry))
        menu.addAction(reveal_act)
        menu.exec(global_pos)

    def _toggle_pin(self, entry: ShortcutEntry) -> None:
        _now_pinned, ok = self.settings.toggle_pin(entry.shortcut_path, autosave=True)
        if not ok:
            self._modal_open = True
            QMessageBox.warning(self, "Settings Error", self.settings.last_error or "Could not save pinned apps.")
            self._modal_open = False
            return
        if self._view_mode == "compact":
            self._render_compact_strip()
            self._apply_view_mode_layout(reposition=True)
        else:
            self._render_full_strip()

    def _reveal_shortcut(self, entry: ShortcutEntry) -> None:
        ok, err = reveal_in_explorer(entry.shortcut_path)
        if not ok:
            self._modal_open = True
            QMessageBox.warning(self, "Folder Error", err or "Could not open file location.")
            self._modal_open = False
            self.activateWindow()
            self.raise_()

    def _show_more_menu(self, _checked: bool = False) -> None:
        icon_color = glyph_color(self._theme, "icon")
        menu = QMenu(self)
        refresh_act = QAction(make_glyph("refresh", icon_color, 15), "Refresh shortcuts", menu)
        refresh_act.triggered.connect(self.refresh_shortcuts)
        menu.addAction(refresh_act)

        open_act = QAction(make_glyph("folder", icon_color, 15), "Open current folder", menu)
        open_act.triggered.connect(self._open_active_folder)
        menu.addAction(open_act)

        add_act = QAction(make_glyph("plus", icon_color, 15), "Add folder…", menu)
        add_act.triggered.connect(self._add_folder_from_launcher)
        menu.addAction(add_act)

        settings_act = QAction(make_glyph("gear", icon_color, 15), "Settings…", menu)
        settings_act.triggered.connect(self._open_settings)
        menu.addAction(settings_act)

        menu.addSeparator()
        compact_act = QAction(make_glyph("compact", icon_color, 15), "Switch to Compact Mode", menu)
        compact_act.triggered.connect(lambda: self._switch_view("compact"))
        menu.addAction(compact_act)

        anchor = self.more_btn.mapToGlobal(QPoint(0, self.more_btn.height() + 4))
        menu.exec(anchor)

    def _open_settings(self) -> None:
        self._modal_open = True
        old_default = str(self.settings.get("default_view_mode", "full"))
        dlg = SettingsDialog(self.settings, parent=self)
        dlg.settings_changed.connect(self._on_settings_changed)
        try:
            dlg.exec()
        finally:
            self._modal_open = False
        new_default = str(self.settings.get("default_view_mode", "full"))
        if new_default != old_default and new_default in ("full", "compact"):
            self._switch_view(new_default)
        else:
            self._apply_view_mode_layout(reposition=True)
        self.activateWindow()
        self.raise_()

    def _on_settings_changed(self) -> None:
        self._apply_theme()
        self.refresh_shortcuts()
        self._configure_watcher()
        self._apply_view_mode_layout(reposition=self.isVisible() and not self.isMinimized())

    def _handle_close_button(self) -> None:
        if self.settings.get("close_behavior", "exit") == "minimize":
            self.minimize_to_taskbar()
        else:
            self._force_quit = True
            self.close()

    # -------------------------------------------------------------- geometry
    def position_near_taskbar(self) -> None:
        """Anchor Full View bottom-centre and Compact Mode bottom-right near the tray."""
        screen = QGuiApplication.primaryScreen()
        if screen is None:
            return
        avail = screen.availableGeometry()
        w, h = self.width(), self.height()
        if self._view_mode == "compact":
            x = avail.x() + avail.width() - w - 10
            gap = 8
        else:
            x = avail.x() + (avail.width() - w) // 2
            gap = 6
        y = avail.y() + avail.height() - h - gap
        x = max(avail.x(), x)
        y = max(avail.y(), y)
        self.move(QPoint(x, y))

    def show_popup(self) -> None:
        """Restore from minimized state, anchor above the taskbar, and fade in."""
        self.position_near_taskbar()
        self.setWindowOpacity(0.0)
        self.showNormal()
        self.position_near_taskbar()
        self.raise_()
        self.activateWindow()
        if self._view_mode == "full":
            self.search_input.setFocus()

        anim = QPropertyAnimation(self, b"windowOpacity", self)
        anim.setDuration(150)
        anim.setStartValue(0.0)
        anim.setEndValue(1.0)
        anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        anim.start()
        self._fade_anim = anim

    def toggle_popup(self) -> None:
        """Show the launcher, or hide it if it is already on screen (single-instance request)."""
        if self.isVisible() and not self.isMinimized():
            self.minimize_to_taskbar()
        else:
            self.show_popup()

    def minimize_to_taskbar(self) -> None:
        self.showMinimized()

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        if self.isVisible() and not self.isMinimized():
            self.position_near_taskbar()

    # ----------------------------------------------------------------- events
    def changeEvent(self, event) -> None:
        if event.type() == QEvent.Type.ActivationChange:
            if not self.isActiveWindow() and not self._modal_open and self.isVisible() and not self.isMinimized():
                QTimer.singleShot(80, self._dismiss_if_inactive)
        super().changeEvent(event)

    def _dismiss_if_inactive(self) -> None:
        if QApplication.activePopupWidget() is not None:
            return
        if self._modal_open or self.isMinimized() or not self.isVisible():
            return
        if not self.isActiveWindow():
            self.minimize_to_taskbar()

    def keyPressEvent(self, event) -> None:
        if event.key() == Qt.Key.Key_Escape:
            self.minimize_to_taskbar()
            event.accept()
            return
        if event.key() == Qt.Key.Key_F5:
            self.refresh_shortcuts()
            event.accept()
            return
        super().keyPressEvent(event)

    def closeEvent(self, event) -> None:
        if not self._force_quit and self.settings.get("close_behavior", "exit") == "minimize":
            event.ignore()
            self.minimize_to_taskbar()
            return
        super().closeEvent(event)
