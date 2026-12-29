"""Per-user Windows startup registration (no administrator privileges required).

Registration is intentionally defensive:

1. Initialise COM on the calling thread (``pythoncom.CoInitialize``).
2. Normalise the shortcut, executable, script, and working-directory paths to
   absolute paths.
3. Create the ``.lnk`` through ``WScript.Shell``.
4. If that fails, fall back to a hidden PowerShell process.
"""

from __future__ import annotations

import os
import subprocess
import sys
from pathlib import Path

from launcher import APP_NAME

RUN_KEY_PATH = r"Software\Microsoft\Windows\CurrentVersion\Run"
STARTUP_VALUE_NAME = "AIAgentsLauncher"
STARTUP_LNK_NAME = f"{APP_NAME}.lnk"
_CREATE_NO_WINDOW = 0x08000000

_PS_CREATE_SCRIPT = r"""
$ErrorActionPreference = 'Stop'
$shell = New-Object -ComObject WScript.Shell
$shortcut = $shell.CreateShortcut($env:AIA_STARTUP_LNK)
$shortcut.TargetPath = $env:AIA_STARTUP_TARGET
$shortcut.Arguments = $env:AIA_STARTUP_ARGS
$shortcut.WorkingDirectory = $env:AIA_STARTUP_WORKDIR
$shortcut.Description = $env:AIA_STARTUP_DESC
$shortcut.IconLocation = ($env:AIA_STARTUP_TARGET + ',0')
$shortcut.WindowStyle = 7
$shortcut.Save()
"""


def get_startup_command(minimized: bool = True) -> tuple[str, str, str]:
    """Return normalized (executable, arguments, working_dir) for startup."""
    args = "--minimized" if minimized else ""
    if getattr(sys, "frozen", False):
        exe = str(Path(sys.executable).resolve())
        work_dir = str(Path(exe).parent)
        return exe, args, work_dir

    # Development fallback: prefer pythonw.exe on Windows to avoid a console window.
    py_exe = Path(sys.executable).resolve()
    if os.name == "nt":
        pythonw = py_exe.with_name("pythonw.exe")
        if pythonw.exists():
            py_exe = pythonw
    script = (Path(__file__).resolve().parent.parent / "main.py").resolve()
    full_args = f'"{script}" {args}'.strip()
    return str(py_exe), full_args, str(script.parent)


def get_startup_folder() -> Path:
    """Return the current user's Windows Startup folder."""
    appdata = os.environ.get("APPDATA")
    if appdata:
        return Path(os.path.abspath(appdata)) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup"
    return Path.home() / "AppData" / "Roaming" / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup"


def get_startup_shortcut_path() -> Path:
    return get_startup_folder() / STARTUP_LNK_NAME


def is_startup_enabled() -> bool:
    """Check whether the per-user startup shortcut exists."""
    if os.name != "nt":
        return False
    return get_startup_shortcut_path().exists()


def _co_initialize():
    """Import pythoncom and initialize COM on this thread."""
    import pythoncom  # type: ignore

    try:
        pythoncom.CoInitialize()
    except Exception:
        # Harmless if COM is already initialized on this thread.
        pass
    return pythoncom


def _co_uninitialize(pythoncom) -> None:
    try:
        pythoncom.CoUninitialize()
    except Exception:
        pass


def _do_create_via_wscript(lnk_path: Path, exe: str, args: str, work_dir: str) -> None:
    import win32com.client  # type: ignore

    shell = win32com.client.Dispatch("WScript.Shell")
    shortcut = shell.CreateShortcut(str(lnk_path.resolve()))
    shortcut.TargetPath = exe
    shortcut.Arguments = args
    shortcut.WorkingDirectory = work_dir
    shortcut.Description = f"Start {APP_NAME} in the background"
    shortcut.IconLocation = f"{exe},0"
    shortcut.WindowStyle = 7  # Minimized
    shortcut.Save()


def _create_via_com(lnk_path: Path, exe: str, args: str, work_dir: str) -> None:
    """Create the Startup shortcut through WScript.Shell COM."""
    pythoncom = _co_initialize()
    try:
        _do_create_via_wscript(lnk_path, exe, args, work_dir)
    finally:
        _co_uninitialize(pythoncom)


def _create_via_powershell(lnk_path: Path, exe: str, args: str, work_dir: str) -> tuple[bool, str | None]:
    """Fallback shortcut creation through a hidden PowerShell process."""
    env = os.environ.copy()
    env.update(
        {
            "AIA_STARTUP_LNK": str(lnk_path.resolve()),
            "AIA_STARTUP_TARGET": exe,
            "AIA_STARTUP_ARGS": args,
            "AIA_STARTUP_WORKDIR": work_dir,
            "AIA_STARTUP_DESC": f"Start {APP_NAME} in the background",
        }
    )
    creationflags = _CREATE_NO_WINDOW if os.name == "nt" else 0
    try:
        completed = subprocess.run(
            [
                "powershell.exe",
                "-NoProfile",
                "-NonInteractive",
                "-ExecutionPolicy",
                "Bypass",
                "-Command",
                _PS_CREATE_SCRIPT,
            ],
            env=env,
            capture_output=True,
            text=True,
            timeout=25,
            creationflags=creationflags,
            check=False,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        return False, f"PowerShell startup fallback could not run: {exc}"

    if completed.returncode != 0:
        detail = (completed.stderr or completed.stdout or "").strip()
        return False, f"PowerShell startup fallback failed: {detail or 'unknown error'}"
    if not lnk_path.exists():
        return False, "PowerShell startup fallback finished without creating the shortcut."
    return True, None


def set_startup_enabled(enabled: bool, minimized: bool = True) -> tuple[bool, str | None]:
    """Create or remove the per-user Startup folder shortcut without admin rights.

    Returns ``(success, error_message)``.
    """
    if os.name != "nt":
        return False, "Windows startup registration is only available on Windows."

    lnk_path = get_startup_shortcut_path().resolve()
    try:
        if not enabled:
            if lnk_path.exists():
                lnk_path.unlink()
            return True, None

        lnk_path.parent.mkdir(parents=True, exist_ok=True)
        exe, args, work_dir = get_startup_command(minimized=minimized)
        errors: list[str] = []

        # 1. WScript.Shell COM (works for ordinary ANSI-safe installation paths).
        try:
            _create_via_com(lnk_path, exe, args, work_dir)
        except Exception as exc:
            errors.append(f"COM: {exc}")

        if lnk_path.exists():
            return True, None

        # 2. Hidden PowerShell fallback.
        ok, fallback_error = _create_via_powershell(lnk_path, exe, args, work_dir)
        if not ok:
            errors.append(fallback_error or "PowerShell startup fallback failed")
            reason = "; ".join(errors) or "unknown startup error"
            return False, f"Failed to update Windows startup shortcut: {reason}"

        return True, None
    except OSError as exc:
        return False, f"Failed to update Windows startup shortcut: {exc}"
    except Exception as exc:  # COM errors and unexpected shell failures
        return False, f"Windows startup error: {exc}"


def _do_read_via_shell_link(pythoncom, lnk_path: Path) -> tuple[str, str]:
    from win32com.shell import shell  # type: ignore

    link = pythoncom.CoCreateInstance(
        shell.CLSID_ShellLink,
        None,
        pythoncom.CLSCTX_INPROC_SERVER,
        shell.IID_IShellLink,
    )
    persist = link.QueryInterface(pythoncom.IID_IPersistFile)
    persist.Load(str(lnk_path), 0)
    raw_target = link.GetPath(0)
    target = raw_target[0] if isinstance(raw_target, tuple) else raw_target
    args = link.GetArguments()
    if isinstance(args, tuple):
        args = args[0]
    return str(target or "").strip(), str(args or "").strip()


def _do_read_via_wscript(lnk_path: Path) -> tuple[str, str]:
    import win32com.client  # type: ignore

    shell = win32com.client.Dispatch("WScript.Shell")
    shortcut = shell.CreateShortcut(str(lnk_path))
    return str(shortcut.TargetPath or "").strip(), str(shortcut.Arguments or "").strip()


def _read_shortcut(lnk_path: Path) -> tuple[str, str]:
    """Read target and arguments, preferring the Unicode-safe interface."""
    pythoncom = _co_initialize()
    try:
        try:
            return _do_read_via_shell_link(pythoncom, lnk_path)
        except Exception:
            return _do_read_via_wscript(lnk_path)
    finally:
        _co_uninitialize(pythoncom)


def _compare_paths(left: str, right: str) -> bool:
    try:
        a = os.path.normcase(os.path.abspath(os.path.expandvars(left)))
        b = os.path.normcase(os.path.abspath(os.path.expandvars(right)))
        return a == b
    except (OSError, ValueError):
        return left.strip().casefold() == right.strip().casefold()


def verify_startup_shortcut(minimized: bool | None = None) -> tuple[bool, str]:
    """Verify the Startup shortcut exists and points at this installation.

    When ``minimized`` is provided its argument state is checked as well.
    """
    if os.name != "nt":
        return False, "Windows startup registration is only available on Windows."

    lnk_path = get_startup_shortcut_path()
    if not lnk_path.exists():
        return False, "Startup shortcut is not registered."

    expected_exe, expected_args, _ = get_startup_command(
        minimized=True if minimized is None else bool(minimized)
    )

    try:
        target, args = _read_shortcut(lnk_path)
    except Exception:
        # Shortcut exists but COM inspection was unavailable.
        return True, "Startup shortcut exists."

    if not target:
        return False, "Startup shortcut has no target."
    if not _compare_paths(target, expected_exe):
        return False, "Startup shortcut points to a different location."
    if minimized is not None and args.strip() != expected_args.strip():
        return False, "Startup shortcut options are out of date."
    return True, "Startup shortcut verified"
