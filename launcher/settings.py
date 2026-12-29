"""Persistent JSON settings storage for AI Agents Launcher."""

from __future__ import annotations

import copy
import json
import os
import re
from pathlib import Path
from typing import Any

from launcher import APP_NAME, DEFAULT_SHORTCUT_DIR

VALID_THEMES = ("dark", "light")
VALID_CLOSE_BEHAVIORS = ("minimize", "exit")
VALID_VIEW_MODES = ("full", "compact")

_WINDOWS_PATH_RE = re.compile(r"^[A-Za-z]:[\\/]")

DEFAULT_SETTINGS: dict[str, Any] = {
    "folders": [DEFAULT_SHORTCUT_DIR],
    "pinned": [],  # [shortcut_path, ...] shown in Compact Mode
    "pinned_initialized": False,
    "default_view_mode": "full",
    "launch_at_startup": True,
    "start_minimized": True,
    "theme": "dark",
    "auto_refresh": True,
    "close_behavior": "exit",
    "manual_categories": {},  # {shortcut_path_lower: category_name}
    "recent_apps": [],        # [shortcut_path, ...] newest first
    "max_recent": 6,
}


def _looks_like_windows_path(text: str) -> bool:
    return bool(_WINDOWS_PATH_RE.match(text)) or text.startswith(("\\\\", "//"))


def normalize_folder_path(value: str) -> str:
    """Return a clean absolute folder path, preserving drive paths on non-Windows hosts."""
    text = str(value or "").strip()
    if len(text) >= 2 and text[0] == text[-1] and text[0] in ('"', "'"):
        text = text[1:-1].strip()
    if not text:
        return ""
    text = os.path.expandvars(os.path.expanduser(text))
    if os.name == "nt":
        try:
            return os.path.abspath(text)
        except (OSError, ValueError):
            return text
    if _looks_like_windows_path(text):
        # Lets cross-platform unit tests exercise Windows-style settings safely.
        if re.match(r"^[A-Za-z]:[\\/]*$", text):
            return text[:2] + "\\"
        stripped = text.rstrip("\\/")
        return stripped if stripped else text
    try:
        return os.path.abspath(text)
    except (OSError, ValueError):
        return text


def path_key(path: str) -> str:
    """Case-insensitive comparison key for Windows shortcut and folder paths."""
    text = str(path or "")
    if os.name == "nt" or _looks_like_windows_path(text):
        return text.replace("/", "\\").rstrip("\\").casefold()
    return text.casefold()


def normalize_folders(values: Any) -> list[str]:
    """Normalize and de-duplicate a folder list while preserving order."""
    if not isinstance(values, (list, tuple)):
        return []
    result: list[str] = []
    seen: set[str] = set()
    for item in values:
        if isinstance(item, dict):
            item = item.get("path", "")
        if not isinstance(item, str):
            continue
        normalized = normalize_folder_path(item)
        if not normalized:
            continue
        key = path_key(normalized)
        if key in seen:
            continue
        seen.add(key)
        result.append(normalized)
    return result


def path_within(path: str, folder: str) -> bool:
    """Return True when path is inside folder (Windows case-insensitive semantics)."""
    def _clean(value: str) -> str:
        return value.replace("\\", "/").rstrip("/").casefold()

    folder_clean = _clean(folder)
    if not folder_clean:
        return False
    return _clean(path).startswith(folder_clean + "/")


def normalize_pinned(values: Any) -> list[str]:
    """Normalize and de-duplicate pinned shortcut paths while preserving order."""
    if not isinstance(values, (list, tuple)):
        return []
    result: list[str] = []
    seen: set[str] = set()
    for item in values:
        if not isinstance(item, str):
            continue
        text = item.strip()
        if not text:
            continue
        key = text.casefold()
        if key in seen:
            continue
        seen.add(key)
        result.append(text)
    return result


def get_settings_dir() -> Path:
    """Return the per-user configuration directory without needing admin rights."""
    if os.name == "nt":
        base = os.environ.get("LOCALAPPDATA") or str(Path.home() / "AppData" / "Local")
        return Path(base) / "AIAgentsLauncher"
    base = os.environ.get("XDG_CONFIG_HOME") or str(Path.home() / ".config")
    return Path(base) / "AIAgentsLauncher"


def get_settings_path() -> Path:
    return get_settings_dir() / "settings.json"


class SettingsManager:
    """Loads, validates, persists, and resets application settings."""

    def __init__(self, path: Path | str | None = None) -> None:
        self.path = Path(path) if path is not None else get_settings_path()
        self._data: dict[str, Any] = copy.deepcopy(DEFAULT_SETTINGS)
        self.last_error: str | None = None
        self.load()

    def load(self) -> dict[str, Any]:
        """Load settings from disk, migrating the legacy single-folder schema."""
        self.last_error = None
        defaults = copy.deepcopy(DEFAULT_SETTINGS)
        if not self.path.exists():
            self._data = defaults
            return self._data

        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
            if not isinstance(raw, dict):
                raise ValueError("Settings root must be a JSON object.")
        except (OSError, json.JSONDecodeError, ValueError) as exc:
            self.last_error = f"Could not read settings ({self.path.name}): {exc}. Using defaults."
            self._data = defaults
            return self._data

        merged = copy.deepcopy(DEFAULT_SETTINGS)
        for key, default_val in DEFAULT_SETTINGS.items():
            if key not in raw or key in ("folders", "pinned", "pinned_initialized"):
                continue
            val = raw[key]
            if isinstance(default_val, bool):
                merged[key] = bool(val)
            elif isinstance(default_val, int):
                try:
                    merged[key] = max(1, int(val))
                except (TypeError, ValueError):
                    merged[key] = default_val
            elif isinstance(default_val, dict):
                merged[key] = {str(k): str(v) for k, v in val.items()} if isinstance(val, dict) else {}
            elif isinstance(default_val, list):
                merged[key] = [str(x) for x in val if isinstance(x, str)] if isinstance(val, list) else []
            elif isinstance(default_val, str):
                merged[key] = str(val)

        # Multi-folder migration: old versions stored a single "shortcut_dir".
        if "folders" in raw:
            raw_folders = raw.get("folders")
            merged["folders"] = normalize_folders(raw_folders) if isinstance(raw_folders, list) else list(defaults["folders"])
        elif "shortcut_dir" in raw and isinstance(raw.get("shortcut_dir"), str):
            migrated = normalize_folder_path(raw["shortcut_dir"])
            merged["folders"] = [migrated] if migrated else list(defaults["folders"])
        else:
            merged["folders"] = list(defaults["folders"])

        merged["pinned"] = normalize_pinned(raw.get("pinned", []))
        if "pinned_initialized" in raw:
            merged["pinned_initialized"] = bool(raw.get("pinned_initialized"))
        else:
            merged["pinned_initialized"] = bool(merged["pinned"])

        if merged["theme"] not in VALID_THEMES:
            merged["theme"] = DEFAULT_SETTINGS["theme"]
        if merged["close_behavior"] not in VALID_CLOSE_BEHAVIORS:
            merged["close_behavior"] = DEFAULT_SETTINGS["close_behavior"]
        if merged["default_view_mode"] not in VALID_VIEW_MODES:
            merged["default_view_mode"] = DEFAULT_SETTINGS["default_view_mode"]

        self._data = merged
        return self._data

    def save(self) -> bool:
        """Persist current settings atomically to disk."""
        self.last_error = None
        try:
            self.path.parent.mkdir(parents=True, exist_ok=True)
            tmp_path = self.path.with_suffix(".tmp")
            tmp_path.write_text(
                json.dumps(self._data, indent=2, ensure_ascii=False),
                encoding="utf-8",
            )
            tmp_path.replace(self.path)
            return True
        except OSError as exc:
            self.last_error = f"Failed to save {APP_NAME} settings: {exc}"
            return False

    def get(self, key: str, default: Any = None) -> Any:
        return self._data.get(key, default)

    def set(self, key: str, value: Any, autosave: bool = True) -> bool:
        if key == "folders":
            return self.set_folders(value, autosave=autosave)
        if key == "pinned":
            return self.set_pinned(value, autosave=autosave)
        self._data[key] = value
        if autosave:
            return self.save()
        return True

    def all(self) -> dict[str, Any]:
        return copy.deepcopy(self._data)

    def reset(self, autosave: bool = True) -> bool:
        self._data = copy.deepcopy(DEFAULT_SETTINGS)
        if autosave:
            return self.save()
        return True

    # ------------------------------------------------------------------ folders
    def get_folders(self) -> list[str]:
        return list(self._data.get("folders", []))

    def set_folders(self, folders: Any, autosave: bool = True) -> bool:
        self._data["folders"] = normalize_folders(folders)
        if autosave:
            return self.save()
        return True

    def add_folder(self, folder: str, autosave: bool = True) -> bool:
        normalized = normalize_folder_path(folder)
        if not normalized:
            return False
        folders = self.get_folders()
        existing = {path_key(p) for p in folders}
        if path_key(normalized) in existing:
            return False
        folders.append(normalized)
        return self.set_folders(folders, autosave=autosave)

    def remove_folder(self, folder: str, autosave: bool = True) -> bool:
        target = path_key(folder)
        folders = self.get_folders()
        kept = [p for p in folders if path_key(p) != target]
        if len(kept) == len(folders):
            return False
        self._data["folders"] = kept
        # Drop pins that lived inside the removed workspace.
        self._data["pinned"] = [pin for pin in self.get_pinned() if not path_within(pin, folder)]
        if autosave:
            return self.save()
        return True

    def set_default_folder(self, folder: str, autosave: bool = True) -> bool:
        target = path_key(folder)
        folders = self.get_folders()
        match = next((p for p in folders if path_key(p) == target), None)
        if match is None:
            return False
        reordered = [match] + [p for p in folders if p is not match]
        if reordered == folders:
            return True
        return self.set_folders(reordered, autosave=autosave)

    # ------------------------------------------------------------------- pinned
    def get_pinned(self) -> list[str]:
        return list(self._data.get("pinned", []))

    def is_pinned(self, shortcut_path: str) -> bool:
        key = shortcut_path.casefold()
        return any(p.casefold() == key for p in self.get_pinned())

    def set_pinned(self, pinned: Any, autosave: bool = True, mark_initialized: bool = True) -> bool:
        self._data["pinned"] = normalize_pinned(pinned)
        if mark_initialized:
            self._data["pinned_initialized"] = True
        if autosave:
            return self.save()
        return True

    def pin(self, shortcut_path: str, autosave: bool = True) -> bool:
        pinned = self.get_pinned()
        if any(p.casefold() == shortcut_path.casefold() for p in pinned):
            return True
        pinned.append(shortcut_path)
        return self.set_pinned(pinned, autosave=autosave)

    def unpin(self, shortcut_path: str, autosave: bool = True) -> bool:
        target = shortcut_path.casefold()
        pinned = [p for p in self.get_pinned() if p.casefold() != target]
        return self.set_pinned(pinned, autosave=autosave)

    def toggle_pin(self, shortcut_path: str, autosave: bool = True) -> tuple[bool, bool]:
        """Toggle pin state and return (is_now_pinned, save_succeeded)."""
        if self.is_pinned(shortcut_path):
            return False, self.unpin(shortcut_path, autosave=autosave)
        return True, self.pin(shortcut_path, autosave=autosave)

    # ------------------------------------------------------------------ recents
    def get_manual_category(self, shortcut_path: str) -> str | None:
        return self._data.get("manual_categories", {}).get(shortcut_path.lower())

    def set_manual_category(self, shortcut_path: str, category: str | None) -> bool:
        cats = dict(self._data.get("manual_categories", {}))
        key = shortcut_path.lower()
        if category is None:
            cats.pop(key, None)
        else:
            cats[key] = category
        self._data["manual_categories"] = cats
        return self.save()

    def record_recent(self, shortcut_path: str) -> bool:
        recent: list[str] = list(self._data.get("recent_apps", []))
        target_norm = shortcut_path.lower()
        recent = [p for p in recent if p.lower() != target_norm]
        recent.insert(0, shortcut_path)
        max_recent = int(self._data.get("max_recent", 6))
        self._data["recent_apps"] = recent[:max_recent]
        return self.save()
