"""Windows 11-inspired dark/light QSS themes for the launcher and its dialogs."""

from __future__ import annotations

import sys
from pathlib import Path


def _asset_url(filename: str) -> str:
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
    path = (base / "assets" / filename).resolve()
    return path.as_posix()


_CHECK_URL = _asset_url("check_white.png")

DARK_STYLE = """
QWidget {
    font-family: "Segoe UI Variable Text", "Segoe UI", sans-serif;
}

QWidget#ViewPage, QStackedWidget, QScrollArea#AppScroll, QScrollArea#CompactScroll,
QScrollArea#AppScroll > QWidget, QScrollArea#CompactScroll > QWidget,
QScrollArea#AppScroll > QWidget > QWidget, QScrollArea#CompactScroll > QWidget > QWidget {
    background: transparent;
    border: none;
}

QFrame#RootContainer {
    background-color: rgba(20, 25, 32, 242);
    border: 1px solid rgba(255, 255, 255, 22);
    border-radius: 16px;
}

QFrame#RootContainer[view="compact"] {
    background-color: rgba(21, 26, 33, 244);
}

QFrame#VSeparator {
    background-color: rgba(255, 255, 255, 20);
    border: none;
}

QFrame#HSeparator {
    background-color: rgba(255, 255, 255, 18);
    border: none;
}

QLabel {
    color: #dbe2ec;
    background: transparent;
    font-size: 13px;
}

QPushButton#FolderTab {
    background-color: transparent;
    border: none;
    border-bottom: 2px solid transparent;
    border-radius: 0px;
    color: #98a4b5;
    font-size: 12px;
    font-weight: 500;
    padding: 0px 10px;
    text-align: left;
}

QPushButton#FolderTab:hover {
    color: #f1f5fb;
    background-color: rgba(255, 255, 255, 10);
}

QPushButton#FolderTab:checked {
    color: #ffffff;
    border-bottom: 2px solid #4c94ff;
    font-weight: 600;
}

QPushButton#AddFolderBtn {
    background-color: rgba(255, 255, 255, 13);
    border: 1px solid rgba(255, 255, 255, 16);
    border-radius: 8px;
    color: #dbe2ec;
    font-size: 12px;
    padding: 0px 12px;
}

QPushButton#AddFolderBtn:hover {
    background-color: rgba(255, 255, 255, 24);
    border-color: rgba(255, 255, 255, 34);
    color: #ffffff;
}

QPushButton#AddFolderBtn:pressed {
    background-color: rgba(255, 255, 255, 32);
}

QPushButton#CompactToggleBtn, QPushButton#FullViewBtn {
    background-color: rgba(255, 255, 255, 15);
    border: 1px solid rgba(255, 255, 255, 20);
    border-radius: 8px;
    color: #f1f5fb;
    font-size: 12px;
    padding: 0px 12px;
}

QPushButton#CompactToggleBtn:hover, QPushButton#FullViewBtn:hover {
    background-color: rgba(255, 255, 255, 28);
    border-color: rgba(255, 255, 255, 40);
    color: #ffffff;
}

QPushButton#FullViewBtn {
    background-color: #232d3b;
    border: 1px solid #334156;
}

QPushButton#FullViewBtn:hover {
    background-color: #2d3a4d;
}

QLineEdit#SearchInput {
    background-color: rgba(255, 255, 255, 13);
    border: 1px solid rgba(255, 255, 255, 17);
    border-radius: 9px;
    color: #f3f6fb;
    font-size: 12px;
    padding: 0px 10px 0px 6px;
    selection-background-color: #3b82f6;
    selection-color: #ffffff;
}

QLineEdit#SearchInput:hover {
    background-color: rgba(255, 255, 255, 18);
}

QLineEdit#SearchInput:focus {
    border: 1px solid #4c94ff;
    background-color: rgba(255, 255, 255, 20);
}

QLabel#PathChip {
    background-color: rgba(255, 255, 255, 10);
    border: 1px solid rgba(255, 255, 255, 14);
    border-radius: 7px;
    color: #b7c2d1;
    font-size: 11px;
    padding: 0px 9px;
}

QPushButton#PathChip {
    background-color: rgba(255, 255, 255, 10);
    border: 1px solid rgba(255, 255, 255, 14);
    border-radius: 7px;
    color: #b7c2d1;
    font-size: 11px;
    padding: 0px 10px;
    text-align: left;
}

QPushButton#PathChip:hover {
    background-color: rgba(255, 255, 255, 18);
    border-color: rgba(255, 255, 255, 26);
    color: #eef3fa;
}

QPushButton#IconBtn, QPushButton#CompactCloseBtn {
    background-color: transparent;
    border: 1px solid transparent;
    border-radius: 8px;
    color: #d5dde8;
    padding: 0px;
}

QPushButton#IconBtn:hover, QPushButton#CompactCloseBtn:hover {
    background-color: rgba(255, 255, 255, 20);
    border-color: rgba(255, 255, 255, 16);
}

QPushButton#IconBtn:pressed, QPushButton#CompactCloseBtn:pressed {
    background-color: rgba(255, 255, 255, 30);
}

QPushButton#CompactCloseBtn:hover {
    background-color: rgba(239, 83, 80, 52);
    border-color: rgba(239, 83, 80, 70);
}

QFrame#AppTile {
    background-color: rgba(255, 255, 255, 7);
    border: 1px solid transparent;
    border-radius: 10px;
}

QFrame#AppTile:hover {
    background-color: rgba(255, 255, 255, 22);
    border: 1px solid rgba(255, 255, 255, 28);
}

QFrame#AppTile[compact="true"] {
    background-color: rgba(255, 255, 255, 13);
    border: 1px solid rgba(255, 255, 255, 13);
}

QFrame#AppTile[compact="true"]:hover {
    background-color: rgba(255, 255, 255, 27);
    border: 1px solid rgba(255, 255, 255, 36);
}

QFrame#AppTile[broken="true"] {
    border: 1px solid rgba(239, 120, 120, 96);
    background-color: rgba(120, 40, 45, 46);
}

QLabel#TileName {
    color: #d6dee9;
    font-size: 11px;
    font-weight: 500;
    background: transparent;
}

QLabel#EmptyStateLabel {
    color: #8f9cad;
    font-size: 12px;
    padding: 0px 16px;
}

QLabel#CompactTitle {
    color: #d9e1ec;
    font-size: 12px;
    font-weight: 500;
}

QLabel#CompactHint {
    color: #8f9cad;
    font-size: 12px;
}

QScrollBar:horizontal {
    background: transparent;
    height: 5px;
    margin: 0px;
}

QScrollBar::handle:horizontal {
    background: rgba(255, 255, 255, 36);
    border-radius: 2px;
    min-width: 28px;
}

QScrollBar::handle:horizontal:hover {
    background: rgba(255, 255, 255, 64);
}

QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
    width: 0px;
}

QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal {
    background: transparent;
}

QScrollBar:vertical {
    background: transparent;
    width: 6px;
    margin: 2px 1px 2px 1px;
}

QScrollBar::handle:vertical {
    background: rgba(255, 255, 255, 36);
    border-radius: 2px;
    min-height: 24px;
}

QScrollBar::handle:vertical:hover {
    background: rgba(255, 255, 255, 64);
}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0px;
}

QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {
    background: transparent;
}

/* ----------------------------- Settings dialog ---------------------------- */

QDialog {
    background: transparent;
}

QFrame#DialogContainer {
    background-color: #1b2027;
    border: 1px solid #343c48;
    border-radius: 14px;
}

QFrame#TitleBar {
    background: transparent;
    border: none;
}

QLabel#DialogTitle {
    color: #aeb9c8;
    font-size: 12px;
    font-weight: 500;
}

QLabel#DialogHeading {
    color: #f6f8fb;
    font-size: 20px;
    font-weight: 600;
}

QLabel#FormLabel {
    color: #dce3ed;
    font-size: 12px;
}

QLabel#DialogStatus, QLabel#FolderFeedback {
    color: #8b97a8;
    font-size: 11px;
}

QLabel#StartupStatusOk {
    color: #56d68b;
    font-size: 11px;
}

QLabel#StartupStatusWarn {
    color: #f0bb5c;
    font-size: 11px;
}

QLabel#StartupStatusMuted {
    color: #8b97a8;
    font-size: 11px;
}

QFrame#FolderPanel {
    background-color: rgba(255, 255, 255, 9);
    border: 1px solid rgba(255, 255, 255, 18);
    border-radius: 10px;
}

QScrollArea#FolderScroll {
    background: transparent;
    border: none;
}

QWidget#FolderScrollBody {
    background: transparent;
}

QFrame#FolderRow {
    background: transparent;
    border: none;
}

QLabel#FolderPath {
    color: #e4eaf2;
    font-size: 12px;
}

QFrame#RowSeparator {
    background-color: rgba(255, 255, 255, 15);
    border: none;
}

QPushButton#StarBtn, QPushButton#TrashBtn, QPushButton#DialogCloseBtn {
    background-color: transparent;
    border: 1px solid transparent;
    border-radius: 7px;
    padding: 0px;
}

QPushButton#StarBtn:hover, QPushButton#TrashBtn:hover, QPushButton#DialogCloseBtn:hover {
    background-color: rgba(255, 255, 255, 20);
    border-color: rgba(255, 255, 255, 16);
}

QPushButton#TrashBtn:hover {
    background-color: rgba(239, 83, 80, 46);
    border-color: rgba(239, 83, 80, 62);
}

QDialog QPushButton {
    background-color: #272e38;
    border: 1px solid #3b4554;
    border-radius: 8px;
    color: #e8eef6;
    font-size: 12px;
    padding: 7px 16px;
}

QDialog QPushButton:hover {
    background-color: #313a47;
    border-color: #4a5669;
}

QDialog QPushButton:pressed {
    background-color: #3a4454;
}

QDialog QPushButton:disabled {
    color: #667181;
    background-color: #20262e;
    border-color: #2b323c;
}

QDialog QPushButton#PrimaryBtn {
    background-color: #2f7df6;
    border: 1px solid #4b8cff;
    color: #ffffff;
    font-weight: 600;
}

QDialog QPushButton#PrimaryBtn:hover {
    background-color: #438bfa;
    border-color: #6aa2ff;
}

QDialog QPushButton#PrimaryBtn:pressed {
    background-color: #2469d8;
}

QDialog QComboBox {
    background-color: rgba(255, 255, 255, 13);
    border: 1px solid #3a4352;
    border-radius: 8px;
    color: #e8eef6;
    font-size: 12px;
    padding: 0px 32px 0px 12px;
    min-height: 34px;
    combobox-popup: 0;
}

QDialog QComboBox:hover {
    background-color: rgba(255, 255, 255, 20);
    border-color: #4b5668;
}

QDialog QComboBox:focus {
    border-color: #4c94ff;
}

QDialog QComboBox::drop-down {
    border: none;
    width: 0px;
}

QDialog QComboBox::down-arrow {
    image: none;
    width: 0px;
    height: 0px;
}

QComboBox QAbstractItemView {
    background-color: #222831;
    border: 1px solid #3d4757;
    border-radius: 8px;
    color: #e8eef6;
    outline: 0px;
    padding: 4px;
    selection-background-color: #2f7df6;
    selection-color: #ffffff;
}

QDialog QCheckBox {
    color: #dce3ed;
    font-size: 12px;
    spacing: 10px;
    padding: 2px 0px;
}

QDialog QCheckBox::indicator {
    width: 18px;
    height: 18px;
    border-radius: 5px;
    border: 1px solid #586477;
    background-color: rgba(255, 255, 255, 8);
}

QDialog QCheckBox::indicator:hover {
    border-color: #6da5ff;
}

QDialog QCheckBox::indicator:checked {
    background-color: #2f7df6;
    border: 1px solid #4b8cff;
    image: url("__CHECK_ICON__");
}

QMenu {
    background-color: #222831;
    border: 1px solid #3a4453;
    border-radius: 9px;
    padding: 5px;
    color: #edf2f8;
    font-size: 12px;
}

QMenu::item {
    padding: 7px 22px 7px 12px;
    border-radius: 6px;
}

QMenu::item:selected {
    background-color: #2f7df6;
    color: #ffffff;
}

QMenu::item:disabled {
    color: #6f7a8a;
}

QMenu::separator {
    height: 1px;
    background: #394250;
    margin: 4px 6px;
}
"""

LIGHT_STYLE = """
QWidget {
    font-family: "Segoe UI Variable Text", "Segoe UI", sans-serif;
}

QWidget#ViewPage, QStackedWidget, QScrollArea#AppScroll, QScrollArea#CompactScroll,
QScrollArea#AppScroll > QWidget, QScrollArea#CompactScroll > QWidget,
QScrollArea#AppScroll > QWidget > QWidget, QScrollArea#CompactScroll > QWidget > QWidget {
    background: transparent;
    border: none;
}

QFrame#RootContainer {
    background-color: rgba(249, 250, 252, 247);
    border: 1px solid #d3dae4;
    border-radius: 16px;
}

QFrame#RootContainer[view="compact"] {
    background-color: rgba(249, 250, 252, 248);
}

QFrame#VSeparator {
    background-color: #dbe1ea;
    border: none;
}

QFrame#HSeparator {
    background-color: #dde3ec;
    border: none;
}

QLabel {
    color: #253041;
    background: transparent;
    font-size: 13px;
}

QPushButton#FolderTab {
    background-color: transparent;
    border: none;
    border-bottom: 2px solid transparent;
    border-radius: 0px;
    color: #5a6678;
    font-size: 12px;
    font-weight: 500;
    padding: 0px 10px;
    text-align: left;
}

QPushButton#FolderTab:hover {
    color: #111827;
    background-color: rgba(15, 23, 42, 8);
}

QPushButton#FolderTab:checked {
    color: #0f172a;
    border-bottom: 2px solid #2563eb;
    font-weight: 600;
}

QPushButton#AddFolderBtn {
    background-color: #ffffff;
    border: 1px solid #d7dee8;
    border-radius: 8px;
    color: #2b3748;
    font-size: 12px;
    padding: 0px 12px;
}

QPushButton#AddFolderBtn:hover {
    background-color: #eef3f9;
    border-color: #bcc8d8;
    color: #0f172a;
}

QPushButton#CompactToggleBtn, QPushButton#FullViewBtn {
    background-color: #ffffff;
    border: 1px solid #d4dce7;
    border-radius: 8px;
    color: #1d2838;
    font-size: 12px;
    padding: 0px 12px;
}

QPushButton#CompactToggleBtn:hover, QPushButton#FullViewBtn:hover {
    background-color: #eaf0f8;
    border-color: #bdc9d9;
}

QPushButton#FullViewBtn {
    background-color: #eef3f9;
    border: 1px solid #d4deeb;
}

QPushButton#FullViewBtn:hover {
    background-color: #e2eaf4;
}

QLineEdit#SearchInput {
    background-color: #ffffff;
    border: 1px solid #d4dce7;
    border-radius: 9px;
    color: #172132;
    font-size: 12px;
    padding: 0px 10px 0px 6px;
    selection-background-color: #2563eb;
    selection-color: #ffffff;
}

QLineEdit#SearchInput:hover {
    background-color: #f8fafd;
    border-color: #c2cddb;
}

QLineEdit#SearchInput:focus {
    border: 1px solid #2563eb;
    background-color: #ffffff;
}

QLabel#PathChip {
    background-color: #f1f4f9;
    border: 1px solid #dbe2ec;
    border-radius: 7px;
    color: #536073;
    font-size: 11px;
    padding: 0px 9px;
}

QPushButton#PathChip {
    background-color: #f1f4f9;
    border: 1px solid #dbe2ec;
    border-radius: 7px;
    color: #536073;
    font-size: 11px;
    padding: 0px 10px;
    text-align: left;
}

QPushButton#PathChip:hover {
    background-color: #e7edf6;
    border-color: #cbd6e4;
    color: #1a2434;
}

QPushButton#IconBtn, QPushButton#CompactCloseBtn {
    background-color: transparent;
    border: 1px solid transparent;
    border-radius: 8px;
    color: #3c4757;
    padding: 0px;
}

QPushButton#IconBtn:hover, QPushButton#CompactCloseBtn:hover {
    background-color: #e9eef6;
    border-color: #d7dfeb;
}

QPushButton#IconBtn:pressed, QPushButton#CompactCloseBtn:pressed {
    background-color: #dde5f0;
}

QPushButton#CompactCloseBtn:hover {
    background-color: #fde8e7;
    border-color: #f6c9c6;
}

QFrame#AppTile {
    background-color: rgba(15, 23, 42, 5);
    border: 1px solid transparent;
    border-radius: 10px;
}

QFrame#AppTile:hover {
    background-color: rgba(15, 23, 42, 16);
    border: 1px solid rgba(15, 23, 42, 20);
}

QFrame#AppTile[compact="true"] {
    background-color: #ffffff;
    border: 1px solid #dbe2ec;
}

QFrame#AppTile[compact="true"]:hover {
    background-color: #f3f7fc;
    border: 1px solid #b9c8dc;
}

QFrame#AppTile[broken="true"] {
    border: 1px solid #e7a6a6;
    background-color: #fff5f5;
}

QLabel#TileName {
    color: #2a3546;
    font-size: 11px;
    font-weight: 500;
    background: transparent;
}

QLabel#EmptyStateLabel {
    color: #6b7789;
    font-size: 12px;
    padding: 0px 16px;
}

QLabel#CompactTitle {
    color: #2a3546;
    font-size: 12px;
    font-weight: 500;
}

QLabel#CompactHint {
    color: #6b7789;
    font-size: 12px;
}

QScrollBar:horizontal {
    background: transparent;
    height: 5px;
    margin: 0px;
}

QScrollBar::handle:horizontal {
    background: #c4cedc;
    border-radius: 2px;
    min-width: 28px;
}

QScrollBar::handle:horizontal:hover {
    background: #a9b7ca;
}

QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {
    width: 0px;
}

QScrollBar::add-page:horizontal, QScrollBar::sub-page:horizontal {
    background: transparent;
}

QScrollBar:vertical {
    background: transparent;
    width: 6px;
    margin: 2px 1px 2px 1px;
}

QScrollBar::handle:vertical {
    background: #c4cedc;
    border-radius: 2px;
    min-height: 24px;
}

QScrollBar::handle:vertical:hover {
    background: #a9b7ca;
}

QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {
    height: 0px;
}

QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {
    background: transparent;
}

/* ----------------------------- Settings dialog ---------------------------- */

QDialog {
    background: transparent;
}

QFrame#DialogContainer {
    background-color: #f8fafc;
    border: 1px solid #d3dae4;
    border-radius: 14px;
}

QFrame#TitleBar {
    background: transparent;
    border: none;
}

QLabel#DialogTitle {
    color: #526073;
    font-size: 12px;
    font-weight: 500;
}

QLabel#DialogHeading {
    color: #0f172a;
    font-size: 20px;
    font-weight: 600;
}

QLabel#FormLabel {
    color: #253041;
    font-size: 12px;
}

QLabel#DialogStatus, QLabel#FolderFeedback {
    color: #687588;
    font-size: 11px;
}

QLabel#StartupStatusOk {
    color: #15803d;
    font-size: 11px;
}

QLabel#StartupStatusWarn {
    color: #b45309;
    font-size: 11px;
}

QLabel#StartupStatusMuted {
    color: #687588;
    font-size: 11px;
}

QFrame#FolderPanel {
    background-color: #ffffff;
    border: 1px solid #dbe2ec;
    border-radius: 10px;
}

QScrollArea#FolderScroll {
    background: transparent;
    border: none;
}

QWidget#FolderScrollBody {
    background: transparent;
}

QFrame#FolderRow {
    background: transparent;
    border: none;
}

QLabel#FolderPath {
    color: #1b2535;
    font-size: 12px;
}

QFrame#RowSeparator {
    background-color: #e6ebf2;
    border: none;
}

QPushButton#StarBtn, QPushButton#TrashBtn, QPushButton#DialogCloseBtn {
    background-color: transparent;
    border: 1px solid transparent;
    border-radius: 7px;
    padding: 0px;
}

QPushButton#StarBtn:hover, QPushButton#TrashBtn:hover, QPushButton#DialogCloseBtn:hover {
    background-color: #e9eef6;
    border-color: #d7dfeb;
}

QPushButton#TrashBtn:hover {
    background-color: #fde8e7;
    border-color: #f6c9c6;
}

QDialog QPushButton {
    background-color: #ffffff;
    border: 1px solid #d0d8e3;
    border-radius: 8px;
    color: #1e293a;
    font-size: 12px;
    padding: 7px 16px;
}

QDialog QPushButton:hover {
    background-color: #eef3f9;
    border-color: #b9c7d9;
}

QDialog QPushButton:pressed {
    background-color: #e2eaf4;
}

QDialog QPushButton:disabled {
    color: #9aa5b5;
    background-color: #f3f5f8;
    border-color: #e0e5ed;
}

QDialog QPushButton#PrimaryBtn {
    background-color: #2563eb;
    border: 1px solid #2563eb;
    color: #ffffff;
    font-weight: 600;
}

QDialog QPushButton#PrimaryBtn:hover {
    background-color: #1d58db;
    border-color: #1d58db;
}

QDialog QPushButton#PrimaryBtn:pressed {
    background-color: #1949b8;
}

QDialog QComboBox {
    background-color: #ffffff;
    border: 1px solid #d0d8e3;
    border-radius: 8px;
    color: #1e293a;
    font-size: 12px;
    padding: 0px 32px 0px 12px;
    min-height: 34px;
    combobox-popup: 0;
}

QDialog QComboBox:hover {
    background-color: #f8fafd;
    border-color: #b9c7d9;
}

QDialog QComboBox:focus {
    border-color: #2563eb;
}

QDialog QComboBox::drop-down {
    border: none;
    width: 0px;
}

QDialog QComboBox::down-arrow {
    image: none;
    width: 0px;
    height: 0px;
}

QComboBox QAbstractItemView {
    background-color: #ffffff;
    border: 1px solid #cbd5e2;
    border-radius: 8px;
    color: #1e293a;
    outline: 0px;
    padding: 4px;
    selection-background-color: #2563eb;
    selection-color: #ffffff;
}

QDialog QCheckBox {
    color: #253041;
    font-size: 12px;
    spacing: 10px;
    padding: 2px 0px;
}

QDialog QCheckBox::indicator {
    width: 18px;
    height: 18px;
    border-radius: 5px;
    border: 1px solid #a9b6c8;
    background-color: #ffffff;
}

QDialog QCheckBox::indicator:hover {
    border-color: #2563eb;
}

QDialog QCheckBox::indicator:checked {
    background-color: #2563eb;
    border: 1px solid #2563eb;
    image: url("__CHECK_ICON__");
}

QMenu {
    background-color: #ffffff;
    border: 1px solid #d2dae5;
    border-radius: 9px;
    padding: 5px;
    color: #1d2838;
    font-size: 12px;
}

QMenu::item {
    padding: 7px 22px 7px 12px;
    border-radius: 6px;
}

QMenu::item:selected {
    background-color: #2563eb;
    color: #ffffff;
}

QMenu::item:disabled {
    color: #9aa5b5;
}

QMenu::separator {
    height: 1px;
    background: #e0e6ee;
    margin: 4px 6px;
}
"""


def get_stylesheet(theme: str) -> str:
    template = LIGHT_STYLE if theme == "light" else DARK_STYLE
    return template.replace("__CHECK_ICON__", _CHECK_URL)
