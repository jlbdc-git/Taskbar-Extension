"""Automated unit tests for AI Agents Launcher core logic (cross-platform)."""

from __future__ import annotations

import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

from launcher import startup
from launcher.categories import categorize_shortcut
from launcher.settings import (
    DEFAULT_SETTINGS,
    SettingsManager,
    normalize_folder_path,
    normalize_folders,
    path_within,
)
from launcher.shortcuts import _is_target_missing, scan_shortcuts, scan_workspaces, workspace_labels, workspace_name


class TestCategorization(unittest.TestCase):
    def test_auto_categories(self) -> None:
        self.assertEqual(categorize_shortcut("Cursor"), "AI Coding Agents")
        self.assertEqual(categorize_shortcut("Windsurf Editor"), "AI Coding Agents")
        self.assertEqual(categorize_shortcut("Perplexity Desktop"), "AI Research")
        self.assertEqual(categorize_shortcut("NotebookLM"), "AI Research")
        self.assertEqual(categorize_shortcut("ChatGPT"), "AI Assistants")
        self.assertEqual(categorize_shortcut("Claude"), "AI Assistants")
        self.assertEqual(categorize_shortcut("Visual Studio Code"), "Development Tools")
        self.assertEqual(categorize_shortcut("Random Mystery App"), "Other")

    def test_manual_override_wins(self) -> None:
        self.assertEqual(
            categorize_shortcut("Cursor", manual_override="AI Research"),
            "AI Research",
        )

    def test_invalid_manual_override_falls_back(self) -> None:
        self.assertEqual(
            categorize_shortcut("ChatGPT", manual_override="Nonexistent"),
            "AI Assistants",
        )


class TestSettingsManager(unittest.TestCase):
    def test_defaults_and_persistence(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cfg = Path(tmp) / "settings.json"
            mgr = SettingsManager(cfg)
            self.assertEqual(mgr.get("theme"), DEFAULT_SETTINGS["theme"])
            self.assertEqual(mgr.get("default_view_mode"), "full")
            self.assertEqual(mgr.get("close_behavior"), "exit")
            self.assertTrue(mgr.set("theme", "light"))
            self.assertTrue(mgr.set("auto_refresh", False))
            self.assertTrue(mgr.set_manual_category(r"C:\Tyn\AI Agents ★\Cursor.lnk", "Development Tools"))
            mgr.record_recent(r"C:\Tyn\AI Agents ★\Cursor.lnk")
            mgr.record_recent(r"C:\Tyn\AI Agents ★\Claude.lnk")
            mgr.record_recent(r"C:\Tyn\AI Agents ★\Cursor.lnk")

            reloaded = SettingsManager(cfg)
            self.assertEqual(reloaded.get("theme"), "light")
            self.assertFalse(reloaded.get("auto_refresh"))
            self.assertEqual(
                reloaded.get_manual_category(r"c:\tyn\ai agents ★\cursor.lnk"),
                "Development Tools",
            )
            self.assertEqual(
                reloaded.get("recent_apps"),
                [r"C:\Tyn\AI Agents ★\Cursor.lnk", r"C:\Tyn\AI Agents ★\Claude.lnk"],
            )

    def test_corrupt_json_falls_back_gracefully(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cfg = Path(tmp) / "settings.json"
            cfg.write_text("{not valid json", encoding="utf-8")
            mgr = SettingsManager(cfg)
            self.assertIsNotNone(mgr.last_error)
            self.assertEqual(mgr.get("theme"), "dark")
            self.assertEqual(mgr.get_folders(), DEFAULT_SETTINGS["folders"])

    def test_reset(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cfg = Path(tmp) / "settings.json"
            mgr = SettingsManager(cfg)
            mgr.set("theme", "light")
            mgr.set_manual_category("foo.lnk", "Other")
            mgr.set_pinned(["C:/Apps/Tool.lnk"])
            mgr.add_folder(str(Path(tmp) / "Extra"))
            mgr.reset()
            self.assertEqual(mgr.get("theme"), "dark")
            self.assertEqual(mgr.get("manual_categories"), {})
            self.assertEqual(mgr.get_folders(), DEFAULT_SETTINGS["folders"])
            self.assertEqual(mgr.get_pinned(), [])
            self.assertFalse(mgr.get("pinned_initialized"))
            disk = json.loads(cfg.read_text(encoding="utf-8"))
            self.assertEqual(disk["theme"], "dark")

    def test_legacy_single_folder_migration(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cfg = Path(tmp) / "settings.json"
            cfg.write_text(
                json.dumps(
                    {
                        "shortcut_dir": r"C:\Tyn\AI Agents ★",
                        "theme": "light",
                        "close_behavior": "minimize",
                    }
                ),
                encoding="utf-8",
            )
            mgr = SettingsManager(cfg)
            self.assertEqual(mgr.get_folders(), [normalize_folder_path(r"C:\Tyn\AI Agents ★")])
            self.assertEqual(mgr.get("theme"), "light")
            self.assertEqual(mgr.get("close_behavior"), "minimize")
            self.assertEqual(mgr.get("default_view_mode"), "full")
            self.assertEqual(mgr.get_pinned(), [])

    def test_multi_folder_default_and_deduplication(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            first = Path(tmp) / "AI Agents"
            second = Path(tmp) / "Development"
            third = Path(tmp) / "Research"
            mgr = SettingsManager(Path(tmp) / "settings.json")
            self.assertTrue(mgr.set_folders([str(first), str(second), str(first), ""]))
            self.assertEqual(mgr.get_folders(), [normalize_folder_path(str(first)), normalize_folder_path(str(second))])
            self.assertFalse(mgr.add_folder(str(second)))
            self.assertTrue(mgr.add_folder(str(third)))
            self.assertTrue(mgr.set_default_folder(str(third)))
            self.assertEqual(mgr.get_folders()[0], normalize_folder_path(str(third)))
            reloaded = SettingsManager(Path(tmp) / "settings.json")
            self.assertEqual(reloaded.get_folders()[0], normalize_folder_path(str(third)))

    def test_pinned_deduplication_toggle_and_removed_folder_cleanup(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            first = normalize_folder_path(str(Path(tmp) / "AI Agents"))
            second = normalize_folder_path(str(Path(tmp) / "Pinned"))
            config = normalize_folder_path(str(Path(tmp) / "Config"))
            pin_a = os.path.join(first, "ChatGPT.lnk")
            pin_b = os.path.join(first, "Claude.lnk")
            pin_second = os.path.join(second, "Cursor.lnk")
            pin_removed = os.path.join(config, "Old.lnk")

            mgr = SettingsManager(Path(tmp) / "settings.json")
            mgr.set_folders([first, second, config])
            mgr.set_pinned([pin_a, pin_a, pin_b, pin_second, pin_removed])
            self.assertEqual(mgr.get_pinned(), [pin_a, pin_b, pin_second, pin_removed])
            self.assertTrue(mgr.get("pinned_initialized"))
            self.assertTrue(mgr.is_pinned(pin_a.upper()))

            now_pinned, ok = mgr.toggle_pin(pin_b)
            self.assertTrue(ok)
            self.assertFalse(now_pinned)
            self.assertNotIn(pin_b, mgr.get_pinned())

            self.assertTrue(mgr.remove_folder(config))
            self.assertEqual(mgr.get_pinned(), [pin_a, pin_second])
            self.assertNotIn(pin_removed, mgr.get_pinned())

            # Removing a missing folder must not mutate saved state.
            self.assertFalse(mgr.remove_folder(config))
            self.assertEqual(mgr.get_folders(), [first, second])

    def test_invalid_enum_values_fall_back(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            cfg = Path(tmp) / "settings.json"
            cfg.write_text(
                json.dumps({"theme": "neon", "close_behavior": "explode", "default_view_mode": "grid"}),
                encoding="utf-8",
            )
            mgr = SettingsManager(cfg)
            self.assertEqual(mgr.get("theme"), "dark")
            self.assertEqual(mgr.get("close_behavior"), "exit")
            self.assertEqual(mgr.get("default_view_mode"), "full")

    def test_normalize_folders_and_path_within(self) -> None:
        self.assertEqual(normalize_folders("not-a-list"), [])
        self.assertEqual(normalize_folders([{"path": "/tmp/a"}, None, 3]), [normalize_folder_path("/tmp/a")])
        self.assertTrue(path_within(r"C:\Tyn\AI Agents ★\Cursor.lnk", r"C:\Tyn\AI Agents ★"))
        self.assertTrue(path_within("/home/user/Apps/ChatGPT.lnk", "/home/user/Apps/"))
        self.assertFalse(path_within(r"C:\Tyn\AI Agents Extra\Cursor.lnk", r"C:\Tyn\AI Agents"))


class TestShortcutScanning(unittest.TestCase):
    def test_empty_lnk_target_not_flagged_missing(self) -> None:
        # AppX / MSIX / shell shortcuts often return empty TargetPath via WScript.Shell
        self.assertFalse(_is_target_missing("", is_web=False, is_lnk=True))
        self.assertTrue(_is_target_missing("", is_web=True, is_lnk=False))
        self.assertFalse(_is_target_missing("shell:AppsFolder\\Something", is_web=False, is_lnk=True))

    def test_missing_directory_returns_warning(self) -> None:
        entries, warnings = scan_shortcuts("/nonexistent/path/ai_agents_test")
        self.assertEqual(entries, [])
        self.assertTrue(warnings)

    def test_discovers_url_and_lnk_without_modifying(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            url_file = folder / "Perplexity.url"
            url_file.write_text("[InternetShortcut]\nURL=https://www.perplexity.ai\n", encoding="utf-8")
            broken_url = folder / "BrokenWeb.url"
            broken_url.write_text("[InternetShortcut]\n", encoding="utf-8")
            lnk_file = folder / "Cursor.lnk"
            lnk_file.write_bytes(b"placeholder-lnk")
            ignored = folder / "notes.txt"
            ignored.write_text("ignore me", encoding="utf-8")

            entries, warnings = scan_shortcuts(folder)
            names = [e.name for e in entries]
            self.assertIn("Cursor", names)
            self.assertIn("Perplexity", names)
            self.assertIn("BrokenWeb", names)
            self.assertNotIn("notes", names)

            perplexity = next(e for e in entries if e.name == "Perplexity")
            self.assertTrue(perplexity.is_web_shortcut)
            self.assertFalse(perplexity.is_broken)
            self.assertEqual(perplexity.category, "AI Research")

            broken = next(e for e in entries if e.name == "BrokenWeb")
            self.assertTrue(broken.is_broken)
            self.assertTrue(url_file.exists())
            self.assertTrue(lnk_file.exists())
            self.assertEqual(warnings, [])

    def test_scan_workspaces_multi_folder(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            first = root / "AI Agents"
            second = root / "Development"
            missing = root / "Missing"
            first.mkdir()
            second.mkdir()
            (first / "ChatGPT.url").write_text("[InternetShortcut]\nURL=https://chatgpt.com\n", encoding="utf-8")
            (second / "Cursor.url").write_text("[InternetShortcut]\nURL=https://cursor.com\n", encoding="utf-8")
            (second / "Notes.txt").write_text("ignored", encoding="utf-8")

            results, warnings = scan_workspaces([str(first), str(second), str(missing)])
            self.assertEqual(set(results), {str(first), str(second), str(missing)})
            self.assertEqual([e.name for e in results[str(first)]], ["ChatGPT"])
            self.assertEqual([e.name for e in results[str(second)]], ["Cursor"])
            self.assertEqual(results[str(missing)], [])
            self.assertTrue(any(str(missing) in warning for warning in warnings))
            self.assertTrue((first / "ChatGPT.url").exists())
            self.assertTrue((second / "Cursor.url").exists())

    def test_workspace_labels(self) -> None:
        self.assertEqual(workspace_name(r"C:\Tyn\AI Agents ★"), "AI Agents ★")
        self.assertEqual(workspace_name("/home/user/Tools"), "Tools")
        labels = workspace_labels([r"C:\A\Tools", r"D:\B\Tools", "/home/user/Apps"])
        self.assertEqual([label for _folder, label in labels], ["Tools", "Tools (2)", "Apps"])


class TestStartupRegistration(unittest.TestCase):
    def test_startup_command_uses_absolute_paths(self) -> None:
        exe, args, work_dir = startup.get_startup_command(minimized=True)
        self.assertTrue(Path(exe).is_absolute())
        self.assertTrue(Path(work_dir).is_absolute())
        self.assertIn("--minimized", args)
        if not getattr(sys, "frozen", False):
            self.assertIn(str((Path(__file__).resolve().parent.parent / "main.py").resolve()), args)
        _exe, plain_args, _wd = startup.get_startup_command(minimized=False)
        self.assertNotIn("--minimized", plain_args)

    def test_com_registration_and_disable(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            calls: list[str] = []

            def fake_com(path, exe, args, work_dir):
                calls.append("com")
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("shortcut", encoding="utf-8")

            with mock.patch.object(startup.os, "name", "nt"), mock.patch.dict(os.environ, {"APPDATA": tmp}):
                lnk = startup.get_startup_shortcut_path().resolve()
                with mock.patch.object(startup, "_create_via_com", side_effect=fake_com), mock.patch.object(
                    startup, "_create_via_powershell"
                ) as fallback:
                    ok, err = startup.set_startup_enabled(True, minimized=True)
                    self.assertTrue(ok)
                    self.assertIsNone(err)
                    self.assertEqual(calls, ["com"])
                    fallback.assert_not_called()
                    self.assertTrue(lnk.exists())

                ok, err = startup.set_startup_enabled(False)
                self.assertTrue(ok)
                self.assertIsNone(err)
                self.assertFalse(lnk.exists())

    def test_powershell_fallback_when_com_fails(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            fallback_calls: list[tuple[str, str, str, str]] = []

            def fake_fallback(path, exe, args, work_dir):
                fallback_calls.append((str(path), exe, args, work_dir))
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text("shortcut", encoding="utf-8")
                return True, None

            with mock.patch.object(startup.os, "name", "nt"), mock.patch.dict(os.environ, {"APPDATA": tmp}):
                lnk = startup.get_startup_shortcut_path().resolve()
                with mock.patch.object(startup, "_create_via_com", side_effect=RuntimeError("COM unavailable")):
                    with mock.patch.object(startup, "_create_via_powershell", side_effect=fake_fallback):
                        ok, err = startup.set_startup_enabled(True, minimized=False)
            self.assertTrue(ok)
            self.assertIsNone(err)
            self.assertEqual(len(fallback_calls), 1)
            self.assertEqual(fallback_calls[0][0], str(lnk.resolve()))
            self.assertNotIn("--minimized", fallback_calls[0][2])
            self.assertTrue(lnk.exists())

    def test_registration_reports_failure_when_both_paths_fail(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.object(startup.os, "name", "nt"), mock.patch.dict(os.environ, {"APPDATA": tmp}):
                with mock.patch.object(startup, "_create_via_com", side_effect=RuntimeError("COM unavailable")):
                    with mock.patch.object(startup, "_create_via_powershell", return_value=(False, "PowerShell missing")):
                        ok, err = startup.set_startup_enabled(True)
            self.assertFalse(ok)
            self.assertIn("COM unavailable", err or "")
            self.assertIn("PowerShell missing", err or "")

    def test_verify_startup_shortcut_states(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            with mock.patch.object(startup.os, "name", "nt"), mock.patch.dict(os.environ, {"APPDATA": tmp}):
                lnk = startup.get_startup_shortcut_path().resolve()
                ok, message = startup.verify_startup_shortcut()
                self.assertFalse(ok)
                self.assertIn("not registered", message)

                lnk.parent.mkdir(parents=True, exist_ok=True)
                lnk.write_text("shortcut", encoding="utf-8")
                # Simulate unavailable COM inspection; existing shortcut still counts as present.
                with mock.patch.dict(sys.modules, {"pythoncom": None, "win32com": None, "win32com.client": None}):
                    ok, message = startup.verify_startup_shortcut(minimized=True)
                self.assertTrue(ok)
                self.assertIn("exists", message)


if __name__ == "__main__":
    unittest.main()
