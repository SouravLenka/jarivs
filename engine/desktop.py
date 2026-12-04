"""Safe, Windows-first desktop actions for Jarvis.

This module deliberately avoids arbitrary shell execution. Add new applications
and website aliases to the dictionaries below as the project grows.
"""
from __future__ import annotations

import os
import platform
import shutil
import subprocess
import webbrowser
from datetime import datetime
from pathlib import Path
from typing import Optional, Tuple


APP_ALIASES = {
    "notepad": ("notepad.exe", "notepad.exe"),
    "calculator": ("calc.exe", "CalculatorApp.exe"),
    "calc": ("calc.exe", "CalculatorApp.exe"),
    "chrome": ("chrome.exe", "chrome.exe"),
    "google chrome": ("chrome.exe", "chrome.exe"),
    "edge": ("msedge.exe", "msedge.exe"),
    "microsoft edge": ("msedge.exe", "msedge.exe"),
    "vscode": ("Code.exe", "Code.exe"),
    "vs code": ("Code.exe", "Code.exe"),
    "visual studio code": ("Code.exe", "Code.exe"),
    "explorer": ("explorer.exe", "explorer.exe"),
    "file explorer": ("explorer.exe", "explorer.exe"),
    "task manager": ("Taskmgr.exe", "Taskmgr.exe"),
    "paint": ("mspaint.exe", "mspaint.exe"),
    "command prompt": ("cmd.exe", "cmd.exe"),
}

WEBSITE_ALIASES = {
    "google": "https://www.google.com",
    "youtube": "https://www.youtube.com",
    "github": "https://github.com",
    "gmail": "https://mail.google.com",
    "linkedin": "https://www.linkedin.com",
    "stackoverflow": "https://stackoverflow.com",
}

FOLDER_ALIASES = {
    "downloads": "Downloads",
    "download": "Downloads",
    "desktop": "Desktop",
    "documents": "Documents",
    "document": "Documents",
    "pictures": "Pictures",
    "music": "Music",
    "videos": "Videos",
}


def _windows_only() -> None:
    if platform.system() != "Windows":
        raise OSError("This desktop action is currently supported on Windows only.")


def open_application(name: str) -> str:
    """Open a supported application without passing user text to a shell."""
    _windows_only()
    key = name.strip().lower()
    if key not in APP_ALIASES:
        raise ValueError(f"I don't have an application shortcut for {name!r} yet.")

    executable, process_name = APP_ALIASES[key]
    executable_path = shutil.which(executable)
    if executable_path:
        subprocess.Popen([executable_path], close_fds=True)
    elif key in {"explorer", "file explorer"}:
        subprocess.Popen(["explorer.exe"], close_fds=True)
    else:
        # Windows app execution aliases (for example calc.exe) are resolved by
        # CreateProcess on supported Windows installations.
        subprocess.Popen([executable], close_fds=True)
    return f"Opening {name}."


def close_application(name: str) -> str:
    """Close a known application. Force-close is limited to explicit aliases."""
    _windows_only()
    key = name.strip().lower()
    if key not in APP_ALIASES:
        raise ValueError(f"I don't have a close shortcut for {name!r} yet.")

    process_name = APP_ALIASES[key][1]
    result = subprocess.run(
        ["taskkill", "/IM", process_name, "/T"],
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode == 0:
        return f"Closed {name}."
    details = (result.stderr or result.stdout).strip()
    if "not found" in details.lower() or "no running instance" in details.lower():
        return f"{name} is not running."
    raise RuntimeError(details or f"Could not close {name}.")


def open_website(name: str) -> str:
    key = name.strip().lower()
    url = WEBSITE_ALIASES.get(key)
    if not url:
        raise ValueError(f"I don't have a website shortcut for {name!r} yet.")
    webbrowser.open(url)
    return f"Opening {key}."


def open_folder(name: str) -> str:
    _windows_only()
    key = name.strip().lower()
    folder_name = FOLDER_ALIASES.get(key)
    if not folder_name:
        raise ValueError(f"I don't recognize the folder {name!r}.")

    folder_path = Path.home() / folder_name
    if not folder_path.exists():
        raise FileNotFoundError(f"The {folder_name} folder does not exist.")
    os.startfile(str(folder_path))
    return f"Opening {folder_name}."


def take_screenshot() -> str:
    """Save a timestamped screenshot in the user's Pictures/Jarvis folder."""
    try:
        import pyautogui
    except ImportError as exc:
        raise RuntimeError("Screenshot support requires pyautogui.") from exc

    output_dir = Path.home() / "Pictures" / "Jarvis"
    output_dir.mkdir(parents=True, exist_ok=True)
    filename = datetime.now().strftime("screenshot_%Y%m%d_%H%M%S.png")
    output_path = output_dir / filename
    pyautogui.screenshot().save(str(output_path))
    return f"Screenshot saved to {output_path}."


def get_system_summary() -> str:
    """Return basic, non-sensitive system information."""
    return (
        f"You are using {platform.system()} {platform.release()}, "
        f"on a {platform.machine()} machine. "
        f"Your computer name is {platform.node()}."
    )


def execute_desktop_command(query: str) -> Tuple[bool, str]:
    """Parse a small, explicit command set and execute a matching action."""
    text = " ".join(query.lower().strip().split())
    if not text:
        return False, "I didn't receive a command."

    for prefix in ("jarvis ",):
        if text.startswith(prefix):
            text = text[len(prefix):].strip()

    try:
        if text in {"take a screenshot", "take screenshot", "screenshot", "capture screen"}:
            return True, take_screenshot()

        if text in {"system information", "system info", "computer information", "computer info"}:
            return True, get_system_summary()

        for prefix in ("open folder ", "open my "):
            if text.startswith(prefix):
                folder = text[len(prefix):].strip()
                if folder in FOLDER_ALIASES:
                    return True, open_folder(folder)

        if text.startswith("open "):
            target = text[5:].strip()
            if target in FOLDER_ALIASES:
                return True, open_folder(target)
            if target in WEBSITE_ALIASES:
                return True, open_website(target)
            if target in APP_ALIASES:
                return True, open_application(target)
            return False, f"I don't know how to open {target} yet."

        if text.startswith("close "):
            target = text[6:].strip()
            if target in APP_ALIASES:
                return True, close_application(target)
            return False, f"I don't know how to close {target} yet."

        return False, "I couldn't match that to a desktop action."
    except Exception as exc:
        return True, f"I couldn't complete that action: {exc}"
