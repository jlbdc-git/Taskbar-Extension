"""Non-destructive discovery, metadata resolution, and launching of Windows shortcuts."""

from __future__ import annotations

import configparser
import ntpath
import os
import re
import subprocess
from dataclasses import dataclass
from pathlib import Path

from launcher.categories import categorize_shortcut
from launcher.settings import path_key


@dataclass(frozen=True)
class ShortcutEntry:
    """Represents a single discovered .lnk or .url shortcut."""

    name: str
    shortcut_path: str
    target_path: str
    arguments: str = ""
    working_dir: str = ""
    icon_location: str = ""
    description: str = ""
    category: str = "Other"
    is_web_shortcut: bool = False
    is_broken: bool = False
    error_reason: str = ""


def _parse_url_file(path: Path) -> tuple[str, str]:
    """Parse a Windows .url internet shortcut file safely without executing it."""
    parser = configparser.ConfigParser(interpolation=None)
    content = path.read_text(encoding="utf-8", errors="replace")
    parser.read_string(content)
    section = "InternetShortcut"
    if not parser.has_section(section):
        return "", ""
    url = parser.get(section, "URL", fallback="").strip()
    icon_file = parser.get(section, "IconFile", fallback="").strip()
    return url, icon_file


def _resolve_lnk_windows(path: Path) -> tuple[str, str, str, str, str]:
    """Resolve a .lnk shortcut via WScript.Shell COM without executing it.

    Returns (target_path, arguments, working_dir, icon_location, description).
    """
    import win32com.client  # type: ignore

    shell = win32com.client.Dispatch("WScript.Shell")
    shortcut = shell.CreateShortcut(str(path))
    target = (shortcut.TargetPath or "").strip()
    args = (shortcut.Arguments or "").strip()
    work_dir = (shortcut.WorkingDirectory or "").strip()
    icon_loc = (shortcut.IconLocation or "").strip()
    desc = (shortcut.Description or "").strip()
    return target, args, work_dir, icon_loc, desc


def _is_target_missing(target_path: str, is_web: bool, is_lnk: bool = False) -> bool:
    """Determine whether a shortcut target is clearly missing on disk.

    Note: Microsoft Store / AppX / MSIX / shell-target .lnk files often return an
    empty TargetPath from WScript.Shell even though Windows launches them normally.
    Those should NOT be flagged as broken.
    """
    if is_web:
        return not target_path
    if not target_path:
        return not is_lnk
    expanded = os.path.expandvars(target_path)
    lower = expanded.lower()
    if lower.startswith(("http://", "https://", "shell:", "ms-")):
        return False
    return not os.path.exists(expanded)


def scan_shortcuts(
    directory: str | Path,
    manual_categories: dict[str, str] | None = None,
) -> tuple[list[ShortcutEntry], list[str]]:
    """Scan a folder for .lnk and .url shortcuts without modifying or executing them.

    Returns (sorted_entries, warnings).
    """
    folder = Path(directory)
    manual = {k.lower(): v for k, v in (manual_categories or {}).items()}
    entries: list[ShortcutEntry] = []
    warnings: list[str] = []

    if not folder.exists():
        return [], [f"Shortcuts directory does not exist: {folder}"]
    if not folder.is_dir():
        return [], [f"Shortcuts path is not a folder: {folder}"]

    try:
        items = sorted(folder.iterdir(), key=lambda p: p.name.lower())
    except PermissionError:
        return [], [f"Permission denied reading shortcuts folder: {folder}"]
    except OSError as exc:
        return [], [f"Unable to read shortcuts folder: {exc}"]

    for item in items:
        if not item.is_file():
            continue
        suffix = item.suffix.lower()
        if suffix not in (".lnk", ".url"):
            continue

        name = item.stem.strip() or item.name
        shortcut_str = str(item)
        override = manual.get(shortcut_str.lower())

        try:
            if suffix == ".url":
                url, icon_loc = _parse_url_file(item)
                broken = _is_target_missing(url, is_web=True, is_lnk=False)
                category = categorize_shortcut(name, url, "", override)
                entries.append(
                    ShortcutEntry(
                        name=name,
                        shortcut_path=shortcut_str,
                        target_path=url,
                        icon_location=icon_loc,
                        category=category,
                        is_web_shortcut=True,
                        is_broken=broken,
                        error_reason="Missing URL in web shortcut" if broken else "",
                    )
                )
            else:
                if os.name == "nt":
                    target, args, work_dir, icon_loc, desc = _resolve_lnk_windows(item)
                    is_web = target.lower().startswith(("http://", "https://"))
                    broken = _is_target_missing(target, is_web=is_web, is_lnk=True)
                    reason = "Target file not found" if broken else ""
                else:
                    # Non-Windows fallback (for unit testing discovery logic).
                    target, args, work_dir, icon_loc, desc = "", "", "", "", ""
                    is_web = False
                    broken = False
                    reason = ""

                category = categorize_shortcut(name, target, args, override)
                entries.append(
                    ShortcutEntry(
                        name=name,
                        shortcut_path=shortcut_str,
                        target_path=target,
                        arguments=args,
                        working_dir=work_dir,
                        icon_location=icon_loc,
                        description=desc,
                        category=category,
                        is_web_shortcut=is_web,
                        is_broken=broken,
                        error_reason=reason,
                    )
                )
        except Exception as exc:
            warnings.append(f"Could not read shortcut '{item.name}': {exc}")
            entries.append(
                ShortcutEntry(
                    name=name,
                    shortcut_path=shortcut_str,
                    target_path="",
                    category=categorize_shortcut(name, "", "", override),
                    is_broken=True,
                    error_reason=f"Invalid shortcut: {exc}",
                )
            )

    entries.sort(key=lambda e: (e.is_broken, e.name.lower()))
    return entries, warnings


def workspace_name(folder: str | Path) -> str:
    """Return a short, friendly tab label for a workspace folder."""
    raw = str(folder)
    text = raw.rstrip("\\/")
    if not text:
        return raw
    is_windows_path = bool(re.match(r"^[A-Za-z]:[\\/]", raw)) or raw.startswith(("\\\\", "//"))
    name = ntpath.basename(text) if is_windows_path else Path(text).name
    if name:
        return name
    # Root drive such as "C:\" or "/" keeps its full path as the label.
    return raw


def workspace_labels(folders: list[str]) -> list[tuple[str, str]]:
    """Return (folder, unique tab label) pairs for the workspace tabs."""
    used: dict[str, int] = {}
    result: list[tuple[str, str]] = []
    for folder in folders:
        base = workspace_name(folder)
        key = base.casefold()
        count = used.get(key, 0) + 1
        used[key] = count
        label = base if count == 1 else f"{base} ({count})"
        result.append((folder, label))
    return result


def scan_workspaces(
    folders: list[str] | tuple[str, ...],
    manual_categories: dict[str, str] | None = None,
) -> tuple[dict[str, list[ShortcutEntry]], list[str]]:
    """Scan every configured workspace without modifying or executing shortcuts.

    Returns ({folder: entries}, warnings). Missing folders are represented by an
    empty entry list so their tab can still show a helpful warning.
    """
    results: dict[str, list[ShortcutEntry]] = {}
    warnings: list[str] = []
    seen: set[str] = set()
    for folder in folders:
        key = path_key(str(folder))
        if key in seen:
            continue
        seen.add(key)
        entries, folder_warnings = scan_shortcuts(folder, manual_categories)
        results[str(folder)] = entries
        warnings.extend(folder_warnings)
    return results, warnings


def launch_shortcut(entry: ShortcutEntry) -> tuple[bool, str | None]:
    """Launch the resolved shortcut target preserving arguments and working directory.

    Falls back to ShellExecute on the .lnk/.url itself when appropriate (e.g., UWP,
    MSIX, shell:AppsFolder, or web shortcuts).
    """
    shortcut_file = Path(entry.shortcut_path)
    if not shortcut_file.exists():
        return False, f"Shortcut no longer exists:\n{entry.shortcut_path}"

    if os.name != "nt":
        return False, "Launching Windows shortcuts is only supported on Windows."

    try:
        expanded_target = os.path.expandvars(entry.target_path) if entry.target_path else ""
        # Web shortcuts and shell: / ms- URIs are best launched directly via os.startfile.
        if (
            entry.is_web_shortcut
            or not expanded_target
            or expanded_target.lower().startswith(("shell:", "ms-", "http://", "https://"))
        ):
            os.startfile(entry.shortcut_path)  # type: ignore[attr-defined]
            return True, None

        if os.path.exists(expanded_target):
            import ctypes

            expanded_wd = os.path.expandvars(entry.working_dir) if entry.working_dir else ""
            work_dir = expanded_wd if (expanded_wd and os.path.isdir(expanded_wd)) else str(Path(expanded_target).parent)
            # ShellExecuteW preserves arguments, working directory, and UAC prompts cleanly.
            result = ctypes.windll.shell32.ShellExecuteW(
                None,
                "open",
                expanded_target,
                entry.arguments or None,
                work_dir,
                1,  # SW_SHOWNORMAL
            )
            if result <= 32:
                os.startfile(entry.shortcut_path)  # type: ignore[attr-defined]
            return True, None

        # Fallback: let Windows Shell resolve the .lnk itself (e.g. AppX / Store apps).
        os.startfile(entry.shortcut_path)  # type: ignore[attr-defined]
        return True, None
    except OSError as exc:
        return False, f"Could not launch '{entry.name}':\n{exc}"
    except Exception as exc:
        return False, f"Unexpected error launching '{entry.name}':\n{exc}"


def reveal_in_explorer(path: str | Path) -> tuple[bool, str | None]:
    """Open Explorer with the given shortcut selected (non-destructive)."""
    target = Path(path)
    if not target.exists():
        return False, f"File no longer exists:\n{target}"
    try:
        if os.name == "nt":
            subprocess.Popen(["explorer.exe", "/select,", str(target.resolve())])
        else:
            subprocess.Popen(["xdg-open", str(target.parent)])
        return True, None
    except OSError as exc:
        return False, f"Could not open file location:\n{exc}"


def open_folder_in_explorer(folder: str | Path) -> tuple[bool, str | None]:
    """Open the configured shortcuts folder in Windows Explorer."""
    target = Path(folder)
    if not target.exists():
        return False, f"Folder does not exist:\n{target}"
    try:
        if os.name == "nt":
            subprocess.Popen(["explorer.exe", str(target)])
        else:
            subprocess.Popen(["xdg-open", str(target)])
        return True, None
    except OSError as exc:
        return False, f"Could not open folder:\n{exc}"
