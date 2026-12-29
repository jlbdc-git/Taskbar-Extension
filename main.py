"""Entry point for AI Agents Launcher (Windows 11 desktop application)."""

from __future__ import annotations

import os
import sys
import threading
import traceback
from pathlib import Path

from PySide6.QtGui import QIcon
from PySide6.QtNetwork import QLocalServer, QLocalSocket
from PySide6.QtWidgets import QApplication, QMessageBox

from launcher import APP_ID, APP_NAME
from launcher.settings import SettingsManager
from launcher.startup import is_startup_enabled, set_startup_enabled
from launcher.window import LauncherWindow

INSTANCE_SERVER_NAME = "Tyn_AIAgentsLauncher_SingleInstance"


def _set_windows_app_id() -> None:
    """Assign an explicit AppUserModelID so Windows pins and groups a single taskbar icon."""
    if os.name == "nt":
        try:
            import ctypes

            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_ID)
        except Exception:
            pass


def _resolve_icon_path() -> Path:
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    return base / "assets" / "app_icon.ico"


def _notify_existing_instance() -> bool:
    """Return True if an existing instance is already running (and ask it to open)."""
    socket = QLocalSocket()
    socket.connectToServer(INSTANCE_SERVER_NAME)
    if socket.waitForConnected(250):
        socket.write(b"SHOW\n")
        socket.flush()
        socket.waitForBytesWritten(250)
        socket.disconnectFromServer()
        return True
    return False


def _create_instance_server(window: LauncherWindow) -> QLocalServer:
    QLocalServer.removeServer(INSTANCE_SERVER_NAME)
    server = QLocalServer(window)
    server.listen(INSTANCE_SERVER_NAME)

    def _on_new_connection() -> None:
        conn = server.nextPendingConnection()
        if conn is None:
            return
        conn.waitForReadyRead(200)
        _ = conn.readAll()
        conn.disconnectFromServer()
        window.toggle_popup()

    server.newConnection.connect(_on_new_connection)
    return server


def _sync_windows_startup(launch_at_startup: bool, start_minimized: bool) -> None:
    """Align the per-user Startup shortcut without blocking the UI at launch."""
    if os.name != "nt":
        return
    try:
        if launch_at_startup:
            set_startup_enabled(True, minimized=start_minimized)
        elif is_startup_enabled():
            set_startup_enabled(False)
    except Exception:
        # Startup registration must never prevent the launcher from opening.
        pass


def _install_excepthook() -> None:
    def _handle_exception(exc_type, exc_value, exc_tb) -> None:
        details = "".join(traceback.format_exception(exc_type, exc_value, exc_tb))
        try:
            QMessageBox.critical(
                None,
                f"{APP_NAME} — Unexpected Error",
                f"An unexpected error occurred:\n\n{exc_value}\n\nDetails:\n{details[-800:]}",
            )
        except Exception:
            sys.stderr.write(details + "\n")

    sys.excepthook = _handle_exception


def main() -> int:
    _set_windows_app_id()
    app = QApplication(sys.argv)
    app.setApplicationName(APP_NAME)
    app.setQuitOnLastWindowClosed(True)

    _install_excepthook()

    # Enforce single running instance.
    if _notify_existing_instance():
        return 0

    icon_path = _resolve_icon_path()
    app_icon = QIcon(str(icon_path)) if icon_path.exists() else QIcon()
    app.setWindowIcon(app_icon)

    settings = SettingsManager()
    if os.name == "nt":
        # Keep the per-user startup shortcut aligned with the installed executable
        # and the user's saved startup preferences. Run off the UI thread so a slow
        # COM/PowerShell fallback never delays the taskbar window appearing.
        threading.Thread(
            target=_sync_windows_startup,
            args=(
                bool(settings.get("launch_at_startup", True)),
                bool(settings.get("start_minimized", True)),
            ),
            daemon=True,
            name="StartupSync",
        ).start()

    window = LauncherWindow(settings=settings, app_icon=app_icon)
    _server = _create_instance_server(window)  # keep reference alive

    # Pass --minimized from the Windows Startup shortcut so boot stays quiet;
    # direct launches from the taskbar or Start Menu open the popup immediately.
    if "--minimized" in sys.argv:
        window.position_near_taskbar()
        window.showMinimized()
    else:
        window.show_popup()

    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
