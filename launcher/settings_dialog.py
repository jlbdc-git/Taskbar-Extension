"""Frameless, rounded Settings dialog for AI Agents Launcher."""

from __future__ import annotations

import os

from PySide6.QtCore import QPoint, QSize, Qt, Signal
from PySide6.QtGui import QColor, QIcon
from PySide6.QtWidgets import (
    QApplication,
    QCheckBox,
    QDialog,
    QFileDialog,
    QFrame,
    QGraphicsDropShadowEffect,
    QGridLayout,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QVBoxLayout,
    QWidget,
)

from launcher import APP_NAME
from launcher.glyphs import make_glyph
from launcher.settings import (
    VALID_VIEW_MODES,
    SettingsManager,
    normalize_folder_path,
    normalize_folders,
    path_key,
    path_within,
)
from launcher.startup import set_startup_enabled, verify_startup_shortcut
from launcher.styles import get_stylesheet
from launcher.widgets import ElidedLabel, StyledComboBox, glyph_color


class _TitleBar(QFrame):
    """Draggable title strip for the frameless dialog."""

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("TitleBar")
        self._drag_offset: QPoint | None = None

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self._drag_offset = event.globalPosition().toPoint() - self.window().frameGeometry().topLeft()
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:
        if self._drag_offset is not None and event.buttons() & Qt.MouseButton.LeftButton:
            self.window().move(event.globalPosition().toPoint() - self._drag_offset)
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event) -> None:
        self._drag_offset = None
        super().mouseReleaseEvent(event)


class SettingsDialog(QDialog):
    """Manages workspace folders, view/theme defaults, startup, and auto-refresh."""

    settings_changed = Signal()

    def __init__(self, settings: SettingsManager, parent=None) -> None:
        super().__init__(parent)
        self.settings = settings
        self._folders: list[str] = []
        self._dialog_theme = "dark"
        self._centered = False

        self.setWindowTitle(f"{APP_NAME} — Settings")
        self.setModal(True)
        self.setWindowFlags(Qt.WindowType.Dialog | Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setFixedWidth(640)

        self._build_ui()
        self._load_values()

    # ------------------------------------------------------------------ layout
    def _build_ui(self) -> None:
        outer = QVBoxLayout(self)
        outer.setContentsMargins(18, 18, 18, 18)
        outer.setSpacing(0)

        self.container = QFrame(self)
        self.container.setObjectName("DialogContainer")
        shadow = QGraphicsDropShadowEffect(self.container)
        shadow.setBlurRadius(40)
        shadow.setOffset(0, 10)
        shadow.setColor(QColor(0, 0, 0, 165))
        self.container.setGraphicsEffect(shadow)
        outer.addWidget(self.container)

        root = QVBoxLayout(self.container)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        # Title bar
        title_bar = _TitleBar(self.container)
        title_bar.setFixedHeight(42)
        title_layout = QHBoxLayout(title_bar)
        title_layout.setContentsMargins(24, 8, 14, 4)
        title_layout.setSpacing(8)

        self.title_icon = QLabel(title_bar)
        self.title_icon.setFixedSize(18, 18)
        self.title_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        app_icon = QApplication.windowIcon()
        if not app_icon.isNull():
            self.title_icon.setPixmap(app_icon.pixmap(QSize(16, 16)))
        title_layout.addWidget(self.title_icon)

        title_label = QLabel(f"{APP_NAME} — Settings", title_bar)
        title_label.setObjectName("DialogTitle")
        title_layout.addWidget(title_label)
        title_layout.addStretch(1)

        self.close_btn = QPushButton(title_bar)
        self.close_btn.setObjectName("DialogCloseBtn")
        self.close_btn.setFixedSize(28, 28)
        self.close_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.close_btn.setToolTip("Close settings")
        self.close_btn.clicked.connect(self.reject)
        title_layout.addWidget(self.close_btn)
        root.addWidget(title_bar)

        content = QVBoxLayout()
        content.setContentsMargins(30, 8, 30, 22)
        content.setSpacing(0)
        root.addLayout(content)

        heading = QLabel("Folders & Workspaces")
        heading.setObjectName("DialogHeading")
        content.addWidget(heading)
        content.addSpacing(14)

        # Folder management panel
        self.folder_panel = QFrame()
        self.folder_panel.setObjectName("FolderPanel")
        panel_layout = QVBoxLayout(self.folder_panel)
        panel_layout.setContentsMargins(8, 8, 8, 10)
        panel_layout.setSpacing(6)

        self.folder_scroll = QScrollArea()
        self.folder_scroll.setObjectName("FolderScroll")
        self.folder_scroll.setWidgetResizable(True)
        self.folder_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.folder_scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.folder_scroll.viewport().setAutoFillBackground(False)
        self.folder_scroll.viewport().setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.folder_body = QWidget()
        self.folder_body.setObjectName("FolderScrollBody")
        self.folder_layout = QVBoxLayout(self.folder_body)
        self.folder_layout.setContentsMargins(0, 0, 0, 0)
        self.folder_layout.setSpacing(0)
        self.folder_scroll.setWidget(self.folder_body)
        panel_layout.addWidget(self.folder_scroll)

        self.panel_separator = QFrame()
        self.panel_separator.setObjectName("RowSeparator")
        self.panel_separator.setFixedHeight(1)
        panel_layout.addWidget(self.panel_separator)

        add_row = QHBoxLayout()
        add_row.setContentsMargins(2, 2, 2, 0)
        add_row.setSpacing(8)
        self.folder_feedback = QLabel("")
        self.folder_feedback.setObjectName("FolderFeedback")
        self.folder_feedback.setVisible(False)
        add_row.addWidget(self.folder_feedback)
        add_row.addStretch(1)
        self.add_folder_btn = QPushButton(" Add Folder")
        self.add_folder_btn.setObjectName("AddFolderBtn")
        self.add_folder_btn.setFixedHeight(34)
        self.add_folder_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.add_folder_btn.setIconSize(QSize(14, 14))
        self.add_folder_btn.clicked.connect(self._add_folder)
        add_row.addWidget(self.add_folder_btn)
        panel_layout.addLayout(add_row)

        content.addWidget(self.folder_panel)
        content.addSpacing(20)

        # Preference rows
        form = QGridLayout()
        form.setContentsMargins(0, 0, 0, 0)
        form.setHorizontalSpacing(18)
        form.setVerticalSpacing(12)

        self.view_combo = StyledComboBox()
        self.view_combo.addItem("Full View", "full")
        self.view_combo.addItem("Compact Mode", "compact")
        self.view_combo.setFixedWidth(244)

        self.theme_combo = StyledComboBox()
        self.theme_combo.addItem("Dark (Windows 11)", "dark")
        self.theme_combo.addItem("Light", "light")
        self.theme_combo.setFixedWidth(244)

        self.close_combo = StyledComboBox()
        self.close_combo.addItem("Exit application", "exit")
        self.close_combo.addItem("Minimize to taskbar", "minimize")
        self.close_combo.setFixedWidth(244)

        rows = (
            ("Default View Mode", self.view_combo),
            ("Theme", self.theme_combo),
            ("Close button", self.close_combo),
        )
        for row_index, (label_text, combo) in enumerate(rows):
            label = QLabel(label_text)
            label.setObjectName("FormLabel")
            form.addWidget(label, row_index, 0, Qt.AlignmentFlag.AlignVCenter | Qt.AlignmentFlag.AlignLeft)
            form.addWidget(combo, row_index, 1, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        form.setColumnStretch(0, 1)
        form.setColumnMinimumWidth(1, 244)
        content.addLayout(form)
        content.addSpacing(18)

        self.startup_check = QCheckBox("Launch automatically when Windows starts")
        self.minimized_check = QCheckBox("Start minimized in the background")
        self.auto_refresh_check = QCheckBox("Auto-refresh when folder contents change")
        self.startup_check.toggled.connect(self._update_startup_status)
        self.minimized_check.toggled.connect(self._on_minimized_toggled)
        content.addWidget(self.startup_check)
        content.addSpacing(4)
        content.addWidget(self.minimized_check)
        content.addSpacing(4)
        content.addWidget(self.auto_refresh_check)
        content.addSpacing(10)

        self.startup_status = QLabel("")
        self.startup_status.setObjectName("StartupStatusMuted")
        self.startup_status.setWordWrap(True)
        content.addWidget(self.startup_status)
        content.addSpacing(18)

        # Footer buttons
        button_row = QHBoxLayout()
        button_row.setSpacing(10)
        self.reset_btn = QPushButton("Reset to Defaults")
        self.reset_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.reset_btn.clicked.connect(self._reset_defaults)
        button_row.addWidget(self.reset_btn)
        button_row.addStretch(1)

        self.cancel_btn = QPushButton("Cancel")
        self.cancel_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.cancel_btn.clicked.connect(self.reject)
        button_row.addWidget(self.cancel_btn)

        self.save_btn = QPushButton("Save")
        self.save_btn.setObjectName("PrimaryBtn")
        self.save_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.save_btn.setDefault(True)
        self.save_btn.clicked.connect(self._save)
        button_row.addWidget(self.save_btn)
        content.addLayout(button_row)

    # ------------------------------------------------------------------- state
    def _load_values(self) -> None:
        self._folders = self.settings.get_folders()
        self.view_combo.setCurrentIndex(max(0, self.view_combo.findData(self.settings.get("default_view_mode", "full"))))
        self.theme_combo.setCurrentIndex(max(0, self.theme_combo.findData(self.settings.get("theme", "dark"))))
        self.close_combo.setCurrentIndex(max(0, self.close_combo.findData(self.settings.get("close_behavior", "exit"))))

        # Block signals while restoring checkboxes so startup verification runs once.
        for widget, key, default in (
            (self.startup_check, "launch_at_startup", True),
            (self.minimized_check, "start_minimized", True),
            (self.auto_refresh_check, "auto_refresh", True),
        ):
            widget.blockSignals(True)
            widget.setChecked(bool(self.settings.get(key, default)))
            widget.blockSignals(False)
        self.minimized_check.setEnabled(self.startup_check.isChecked())

        self._apply_dialog_theme(str(self.settings.get("theme", "dark")))
        self._rebuild_folders()
        self._update_startup_status()
        self.adjustSize()

    def _apply_dialog_theme(self, theme: str) -> None:
        self._dialog_theme = theme if theme in ("dark", "light") else "dark"
        self.setStyleSheet(get_stylesheet(self._dialog_theme))
        icon_color = glyph_color(self._dialog_theme, "icon")
        muted_color = glyph_color(self._dialog_theme, "muted")
        self.close_btn.setIcon(make_glyph("close", icon_color, 16))
        self.close_btn.setIconSize(QSize(16, 16))
        self.add_folder_btn.setIcon(make_glyph("plus", icon_color, 14))
        self.folder_feedback.setStyleSheet(f"color: {muted_color};")
        self.view_combo.set_theme(self._dialog_theme)
        self.theme_combo.set_theme(self._dialog_theme)
        self.close_combo.set_theme(self._dialog_theme)

    # ---------------------------------------------------------------- folders UI
    def _clear_folder_rows(self) -> None:
        while self.folder_layout.count():
            item = self.folder_layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()

    def _rebuild_folders(self) -> None:
        self._clear_folder_rows()
        if not self._folders:
            empty = QLabel("No folders yet. Add a folder to get started.")
            empty.setObjectName("DialogStatus")
            empty.setAlignment(Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter)
            empty.setContentsMargins(12, 0, 12, 0)
            empty.setFixedHeight(50)
            self.folder_layout.addWidget(empty)
            self.folder_scroll.setFixedHeight(54)
            return

        icon_color = glyph_color(self._dialog_theme, "icon")
        muted_color = glyph_color(self._dialog_theme, "muted")
        gold_color = glyph_color(self._dialog_theme, "gold")

        for index, folder in enumerate(self._folders):
            row = QFrame()
            row.setObjectName("FolderRow")
            row.setFixedHeight(46)
            row_layout = QHBoxLayout(row)
            row_layout.setContentsMargins(10, 4, 6, 4)
            row_layout.setSpacing(8)

            folder_icon = QLabel()
            folder_icon.setFixedSize(20, 20)
            folder_icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
            folder_icon.setPixmap(make_glyph("folder", icon_color, 18).pixmap(QSize(18, 18)))
            row_layout.addWidget(folder_icon)

            path_label = ElidedLabel(folder, mode=Qt.TextElideMode.ElideMiddle)
            path_label.setObjectName("FolderPath")
            path_label.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
            path_label.setMinimumWidth(80)
            row_layout.addWidget(path_label, 1)

            is_default = index == 0
            star_btn = QPushButton()
            star_btn.setObjectName("StarBtn")
            star_btn.setFixedSize(30, 30)
            star_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            star_btn.setIconSize(QSize(17, 17))
            star_btn.setIcon(
                make_glyph("star", gold_color if is_default else muted_color, 17, filled=is_default)
            )
            star_btn.setToolTip("Default folder" if is_default else "Make default folder")
            star_btn.clicked.connect(lambda _checked=False, i=index: self._set_default_folder(i))
            row_layout.addWidget(star_btn)

            trash_btn = QPushButton()
            trash_btn.setObjectName("TrashBtn")
            trash_btn.setFixedSize(30, 30)
            trash_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            trash_btn.setIconSize(QSize(17, 17))
            trash_btn.setIcon(make_glyph("trash", muted_color, 17))
            trash_btn.setToolTip("Remove folder")
            trash_btn.clicked.connect(lambda _checked=False, path=folder: self._remove_folder(path))
            row_layout.addWidget(trash_btn)

            self.folder_layout.addWidget(row)
            if index < len(self._folders) - 1:
                separator = QFrame()
                separator.setObjectName("RowSeparator")
                separator.setFixedHeight(1)
                self.folder_layout.addWidget(separator)

        row_count = len(self._folders)
        content_height = row_count * 46 + max(0, row_count - 1)
        self.folder_scroll.setFixedHeight(min(152, max(96, content_height + 8)))
        self.folder_scroll.verticalScrollBar().setValue(0)

    def _set_feedback(self, text: str) -> None:
        self.folder_feedback.setText(text)
        self.folder_feedback.setVisible(bool(text))

    def _add_folder(self) -> None:
        start_dir = self._folders[-1] if self._folders and os.path.isdir(self._folders[-1]) else os.path.expanduser("~")
        selected = QFileDialog.getExistingDirectory(self, "Add Shortcut Folder", start_dir)
        if not selected:
            return
        normalized = normalize_folder_path(selected)
        if not normalized:
            return
        if any(path_key(existing) == path_key(normalized) for existing in self._folders):
            self._set_feedback("That folder is already in your workspace list.")
            return
        self._folders.append(normalized)
        self._set_feedback("")
        self._rebuild_folders()
        self.adjustSize()
        self.folder_scroll.verticalScrollBar().setValue(self.folder_scroll.verticalScrollBar().maximum())

    def _remove_folder(self, folder: str) -> None:
        target = path_key(folder)
        self._folders = [p for p in self._folders if path_key(p) != target]
        self._set_feedback("")
        self._rebuild_folders()
        self.adjustSize()

    def _set_default_folder(self, index: int) -> None:
        if index <= 0 or index >= len(self._folders):
            return
        folder = self._folders.pop(index)
        self._folders.insert(0, folder)
        self._rebuild_folders()

    # ------------------------------------------------------------- startup state
    def _on_minimized_toggled(self, _checked: bool) -> None:
        self._update_startup_status()

    def _set_startup_status(self, kind: str, text: str) -> None:
        object_name = {
            "ok": "StartupStatusOk",
            "warn": "StartupStatusWarn",
            "muted": "StartupStatusMuted",
        }.get(kind, "StartupStatusMuted")
        if self.startup_status.objectName() != object_name:
            self.startup_status.setObjectName(object_name)
            self.startup_status.style().unpolish(self.startup_status)
            self.startup_status.style().polish(self.startup_status)
        self.startup_status.setText(text)

    def _update_startup_status(self, _checked: bool | None = None) -> None:
        self.minimized_check.setEnabled(self.startup_check.isChecked())
        if not self.startup_check.isChecked():
            self._set_startup_status("muted", "Windows startup is disabled.")
            return
        ok, message = verify_startup_shortcut(minimized=self.minimized_check.isChecked())
        if ok:
            self._set_startup_status("ok", f"✓  {message}")
        else:
            self._set_startup_status("warn", f"•  {message} It will be registered when you save.")

    def showEvent(self, event) -> None:
        self.adjustSize()
        if not self._centered:
            self._center_on_parent()
            self._centered = True
        super().showEvent(event)

    def _center_on_parent(self) -> None:
        parent = self.parentWidget()
        screen = None
        if parent is not None:
            try:
                screen = parent.screen()
                center = parent.window().frameGeometry().center()
            except Exception:
                center = None
        else:
            center = None
        if center is None:
            screen = QApplication.primaryScreen()
            if screen is None:
                return
            center = screen.availableGeometry().center()
        x = center.x() - self.width() // 2
        y = center.y() - self.height() // 2
        if screen is not None:
            avail = screen.availableGeometry()
            x = min(max(x, avail.left() + 8), avail.right() - self.width() - 8)
            y = min(max(y, avail.top() + 8), avail.bottom() - self.height() - 8)
        self.move(x, y)

    # -------------------------------------------------------------------- save
    def _reset_defaults(self) -> None:
        reply = QMessageBox.question(
            self,
            "Reset Settings",
            "Reset all AI Agents Launcher settings (including folders, pinned apps, manual categories, and recent list) to defaults?",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No,
        )
        if reply != QMessageBox.StandardButton.Yes:
            return
        if not self.settings.reset(autosave=True):
            QMessageBox.warning(self, "Settings Error", self.settings.last_error or "Could not reset settings.")
            return
        if os.name == "nt":
            ok, err = set_startup_enabled(True, minimized=True)
            if not ok and err:
                QMessageBox.information(self, "Startup Configuration", err)
        self._set_feedback("")
        self._load_values()
        self.settings_changed.emit()

    def _save(self) -> None:
        new_folders = normalize_folders(self._folders)
        new_view = str(self.view_combo.currentData())
        if new_view not in VALID_VIEW_MODES:
            new_view = "full"
        new_theme = str(self.theme_combo.currentData())
        new_close = str(self.close_combo.currentData())
        new_startup = self.startup_check.isChecked()
        new_minimized = self.minimized_check.isChecked()
        new_auto_refresh = self.auto_refresh_check.isChecked()

        old_folders = self.settings.get_folders()
        old_pinned = self.settings.get_pinned()
        old_pinned_initialized = bool(self.settings.get("pinned_initialized", False))
        removed_folders = [
            old for old in old_folders
            if not any(path_key(old) == path_key(new) for new in new_folders)
        ]
        if removed_folders:
            pruned_pins = [
                pin for pin in old_pinned
                if not any(path_within(pin, removed) for removed in removed_folders)
            ]
            self.settings.set_folders(new_folders, autosave=False)
            self.settings.set_pinned(pruned_pins, autosave=False, mark_initialized=old_pinned_initialized)
            if old_pinned_initialized:
                self.settings.set("pinned_initialized", True, autosave=False)
        else:
            self.settings.set_folders(new_folders, autosave=False)

        self.settings.set("default_view_mode", new_view, autosave=False)
        self.settings.set("theme", new_theme, autosave=False)
        self.settings.set("close_behavior", new_close, autosave=False)
        self.settings.set("launch_at_startup", new_startup, autosave=False)
        self.settings.set("start_minimized", new_minimized, autosave=False)
        self.settings.set("auto_refresh", new_auto_refresh, autosave=False)

        if not self.settings.save():
            QMessageBox.warning(
                self,
                "Settings Error",
                self.settings.last_error or "Could not save settings.",
            )
            return

        if os.name == "nt":
            ok, err = set_startup_enabled(new_startup, minimized=new_minimized)
            if not ok and err:
                QMessageBox.information(self, "Startup Configuration", err)

        self.settings_changed.emit()
        self.accept()
