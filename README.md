# AI Agents Launcher (Windows 11)

Lightweight PySide6 desktop launcher for AI development tools stored in `C:\Tyn\AI Agents ★`. It sits above the Windows taskbar as a frosted horizontal bar, keeps a **single persistent taskbar icon**, and lets you switch between a full multi-folder workspace view and a slim pinned **Compact Mode** strip.

Existing `.lnk` and `.url` files are **never moved, renamed, deleted, or executed during scanning**. The launcher only reads their metadata and launches an item when you explicitly click it.

## Highlights

- **Full View** — bottom-centre horizontal bar above the taskbar with folder tabs, `+ Add Folder`, a `Compact Mode` toggle, live search, current-folder indicator, horizontal app icon strip, and utility buttons (Settings, open folder, more options, close).
- **Compact Mode** — slim pinned strip anchored above the right side of the taskbar near the system tray. Shows the `Pinned · Compact Mode` header, `Full View` expand button, Settings gear, and close button above pinned app tiles. Width adapts to the number of pinned apps and overflows horizontally with mouse-wheel scrolling.
- **Multiple workspace folders** — each folder becomes a tab. Default folder (first in the list) is marked with a gold star in Settings; paths are de-duplicated and normalized.
- **Pinnable apps** — right-click any app tile to **Pin to Compact Mode** or **Unpin from Compact Mode**, or choose **Open File Location**. On first successful scan up to eight non-broken shortcuts from the first folder are pinned automatically; after that, pins are fully user-controlled.
- **Search & launch** — search filters by app name, target, shortcut path, and description. Press `Enter` to launch the first match, `Esc` to minimize to the taskbar, and `F5` to refresh.
- **Frosted rounded UI** — frameless translucent windows with rounded containers, soft drop shadows, theme-aware vector icons, and matching Dark/Light themes for the launcher and redesigned Settings dialog.
- **Per-user Windows startup** — optional auto-start through a Startup-folder shortcut. No administrator privileges are required.
- **Auto-refresh** — watches all existing workspace folders and refreshes after a short debounce when shortcuts change (can be disabled in Settings).

## Technology & Architecture

- **Framework:** Python 3.10+ with **PySide6** (Qt 6) for high-DPI rendering, smooth opacity fade animation, rounded corners, drop shadows, and low idle memory usage.
- **Windows integration:** `pywin32` (`WScript.Shell` COM) for non-destructive `.lnk` resolution and startup shortcut creation; `ctypes.windll.shell32` for `SetCurrentProcessExplicitAppUserModelID`, `ExtractIconExW`, and `ShellExecuteW`.
- **Single-instance guard:** `QLocalServer` / `QLocalSocket` ensures only one instance runs; launching the app again asks the running instance to toggle the window (show/anchor above the taskbar, or minimize if already on screen).
- **Taskbar presence:** The main window intentionally omits `Qt.WindowType.Tool` so Windows displays **one persistent taskbar icon**. Clicking outside the launcher or pressing `Esc` minimizes it back to the taskbar.
- **Startup registration order:**
  1. `pythoncom.CoInitialize()` on the calling thread.
  2. Normalize the shortcut path, executable, script/arguments, and working directory to absolute paths.
  3. Create the per-user Startup shortcut via `WScript.Shell` COM.
  4. If that fails, run a hidden PowerShell fallback (`-NoProfile -NonInteractive -ExecutionPolicy Bypass`, no visible window).
- **Packaging:** PyInstaller (`--onefile --windowed`) via `ai_agents_launcher.spec` produces `dist\AIAgentsLauncher.exe` with no console window and no Python dependency on the target machine.

## Build on Windows 11

Open PowerShell inside this project folder and run:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\build.ps1
```

`build.ps1` creates `.venv` if needed, installs `requirements.txt`, regenerates `assets\app_icon.ico` and `assets\check_white.png`, runs the unit tests, and builds `dist\AIAgentsLauncher.exe`.

## Install & Automatic Startup

```powershell
.\install.ps1
```

What `install.ps1` does (no administrator privileges required):
1. Copies `AIAgentsLauncher.exe` to `%LOCALAPPDATA%\Programs\AIAgentsLauncher\`.
2. Creates a Start Menu shortcut (**AI Agents Launcher**) — open Start, search **AI Agents Launcher**, right-click → **Pin to taskbar**.
3. Creates a per-user Startup shortcut in `%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\` with `--minimized` so it starts quietly at sign-in.

On each launch, the app keeps the startup shortcut aligned with the saved **Launch automatically when Windows starts** and **Start minimized in the background** settings.

## Using the Launcher

### Full View
- Switch workspace tabs or click **+ Add Folder** to add another shortcut folder as a tab.
- Click **Compact Mode** to collapse to the pinned strip.
- Search in the left search box; click the folder path chip or folder utility button to open the current workspace in File Explorer.
- Click any app tile to launch it (the launcher then minimizes to the taskbar).
- Right-click a tile to launch, pin/unpin Compact Mode, or reveal the shortcut file in Explorer.
- Use the chevron (`⌄`) menu for Refresh, Open current folder, Add folder, Settings, and Switch to Compact Mode.

### Compact Mode
- Shows pinned apps only, anchored above the right side of the taskbar near the tray.
- Use **Full View** to expand, the gear for Settings, or the close button to follow the configured close behavior.
- Right-click a pinned tile to unpin it (or pin/unpin through the menu).

### Settings
Open Settings with the gear button in either view or from the more-options menu:
- **Folders & Workspaces** — add folders, set the default folder with the star, or remove a folder from the list (files on disk are untouched). Folder changes are local until **Save**.
- **Default View Mode** — `Full View` or `Compact Mode`. Switching views at runtime does not overwrite this default.
- **Theme** — `Dark (Windows 11)` or `Light`.
- **Close button** — `Exit application` (default) or `Minimize to taskbar`.
- **Startup options** — launch at Windows startup, start minimized, and a live verification status line.
- **Auto-refresh** — refresh automatically when workspace folder contents change.
- **Reset to Defaults** — resets folders, pinned apps, categories, and preferences immediately and syncs startup registration on Windows.
- **Save** validates and persists changes; adding/removing folders prunes pinned apps that lived in removed folders.

## Uninstall

```powershell
.\uninstall.ps1
```

To also remove saved preferences (`%LOCALAPPDATA%\AIAgentsLauncher\settings.json`), run:

```powershell
.\uninstall.ps1 -RemoveSettings
```

## Project Layout

- `main.py` — Entry point, AppUserModelID, single-instance lock/toggle, `--minimized` startup handling, startup sync, global exception dialog.
- `launcher/__init__.py` — App name, version, AppUserModelID, default shortcuts folder.
- `launcher/window.py` — Frameless horizontal launcher with Full View and Compact Mode, folder tabs, search, pinned strip, watcher, positioning, menus, and launch/reveal actions.
- `launcher/shortcuts.py` — Non-destructive multi-folder `.lnk`/`.url` scanner and `ShellExecuteW` launcher preserving arguments and working directory; Explorer helpers.
- `launcher/icons.py` — Windows icon extraction (`ExtractIconExW` + `QFileIconProvider`) with monogram fallback.
- `launcher/glyphs.py` — Cached high-DPI QPainter vector icons (no emoji/icon-font dependency).
- `launcher/widgets.py` — Shared `AppTile`, `ElidedLabel`, `StyledComboBox`, and theme glyph palette.
- `launcher/categories.py` — Keyword-based auto-categorization (`AI Assistants`, `AI Coding Agents`, `AI Research`, `Development Tools`, `Other`) with manual override support.
- `launcher/settings.py` — Atomic JSON settings persistence, multi-folder schema, legacy single-folder migration, pinned apps.
- `launcher/settings_dialog.py` — Rounded frameless Settings dialog (folders, default folder, view/theme/close behavior, startup, auto-refresh, reset, save).
- `launcher/startup.py` — Per-user Startup shortcut registration/verification with COM then hidden PowerShell fallback.
- `launcher/styles.py` — Windows 11-inspired Dark and Light QSS themes for Full View, Compact Mode, and Settings.
- `launcher/icon_gen.py` — Generates `assets\app_icon.ico` and the checkbox `assets\check_white.png`.
- `tests/test_core.py` — Automated unit tests.
- `build.ps1`, `install.ps1`, `uninstall.ps1` — Per-user build/install/uninstall helpers.

## Testing Report

### Automated Tests
Run in PowerShell from the project folder:

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

Coverage includes:
- Category auto-detection, manual override precedence, and invalid override fallback.
- Settings defaults, persistence, reset, corrupt JSON recovery, legacy `shortcut_dir` migration, multi-folder normalization/deduplication/default ordering, pinned-app add/remove/pruning, and invalid enum fallback.
- Missing shortcut directory warnings, `.url`/`.lnk` discovery, broken `.url` detection, non-destructive scanning, multi-folder workspace scanning/labels, and empty-target `.lnk` handling.
- Startup command absolute paths, COM registration and disable, PowerShell fallback when COM fails, failure reporting when both paths fail, and startup shortcut verification.

GUI smoke checks were also run offscreen with Qt (`QT_QPA_PLATFORM=offscreen`) to verify Full View, Compact Mode (including 8/10/zero pinned widths and wheel overflow), folder switching/filtering, Settings folder editing/save/pruning, and Dark/Light rendering.

### Manual Windows 11 Verification Checklist
1. Run `.\build.ps1` and confirm `dist\AIAgentsLauncher.exe` launches without a console window.
2. Confirm all shortcuts in `C:\Tyn\AI Agents ★` appear with icons and none were modified.
3. Click an app tile in Full View and verify the correct target, arguments, and working directory launch.
4. Type in search, switch folder tabs, and confirm the current-path chip updates.
5. Right-click a tile and pin/unpin it; switch to Compact Mode and confirm the pinned strip, header buttons, and dynamic width/overflow behavior.
6. Add a folder from the launcher and from Settings; confirm it becomes a tab and is remembered after restart.
7. Change theme, default view mode, close behavior, and auto-refresh in Settings; confirm Save applies them and Cancel discards folder edits.
8. Confirm a single taskbar icon appears, clicking outside dismisses the window, and launching the app twice toggles the existing instance instead of spawning a duplicate.
9. Enable startup in Settings, sign out and back in, and confirm it launches minimized with no terminal window.
10. Run `.\uninstall.ps1` and confirm only launcher-created files/shortcuts are removed.

## Known Limitations

- **PySide6 `--onefile` binary size:** Typically tens of MB on disk and around 40–65 MB idle RAM; cold start takes roughly 1–2 seconds while PyInstaller extracts runtime files. Switching to `--onedir` makes cold start faster if preferred.
- **Windows 11 frameless click behavior:** Clicking the taskbar icon toggles the window via the single-instance handler. Very rapid double-clicks can feel slightly sensitive; tune the `80 ms` dismiss timer in `launcher/window.py` if desired.
- **Startup shortcut path encoding:** The per-user startup shortcut is created through `WScript.Shell` COM (with hidden PowerShell fallback). Install to the default ASCII path (`%LOCALAPPDATA%\Programs\AIAgentsLauncher\`, as `install.ps1` does). Running directly from source under a path containing characters outside the current ANSI code page (such as `★`) can cause startup registration to fail; the Settings dialog will report the error.
- **Tray anchoring:** Full View anchors bottom-centre and Compact Mode bottom-right using the primary screen's `availableGeometry()`; multi-monitor placement follows the primary display and respects the taskbar area.
