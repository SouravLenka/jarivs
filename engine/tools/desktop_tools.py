"""A small, allow-listed set of local Windows tools for the Jarvis agent."""
from __future__ import annotations

import os
from pathlib import Path
from typing import Any

from engine.desktop import (
    APP_ALIASES,
    FOLDER_ALIASES,
    get_system_summary,
    open_application,
    open_folder,
    take_screenshot,
)


def _user_folder(alias: str) -> Path:
    folder_name = FOLDER_ALIASES.get(alias.strip().lower())
    if not folder_name:
        raise ValueError("Choose Downloads, Desktop, Documents, Pictures, Music, or Videos.")
    path = Path.home() / folder_name
    if not path.exists():
        raise FileNotFoundError(f"{folder_name} does not exist on this computer.")
    return path


def search_files(query: str, location: str = "downloads", extension: str = "", limit: int = 20) -> str:
    """Search a known user folder. Does not open, modify, or upload files."""
    query = query.strip().lower()
    if len(query) < 2:
        raise ValueError("Please provide at least two characters to search for.")
    root = _user_folder(location)
    suffix = extension.strip().lower()
    if suffix and not suffix.startswith("."):
        suffix = "." + suffix

    matches: list[str] = []
    # Limit traversal results to keep the assistant responsive.
    for current_root, dirs, filenames in os.walk(root):
        dirs[:] = [d for d in dirs if d not in {"$RECYCLE.BIN", "System Volume Information"}]
        for filename in filenames:
            candidate = Path(filename)
            if query in filename.lower() and (not suffix or candidate.suffix.lower() == suffix):
                matches.append(str(Path(current_root) / filename))
                if len(matches) >= max(1, min(limit, 50)):
                    break
        if len(matches) >= max(1, min(limit, 50)):
            break

    if not matches:
        return f"No files matching {query!r} were found in {root}."
    return "Found these files:\n" + "\n".join(matches)


def create_folder(name: str, location: str = "documents") -> str:
    """Create one new folder inside a known user folder."""
    folder_name = name.strip()
    if not folder_name or folder_name in {".", ".."} or any(x in folder_name for x in ("/", "\\", ":")):
        raise ValueError("Use a simple folder name without a path.")
    parent = _user_folder(location)
    destination = parent / folder_name
    destination.mkdir(exist_ok=False)
    return f"Created folder: {destination}"


def get_available_applications() -> str:
    """Return application aliases that Jarvis currently knows how to launch."""
    return "Supported applications: " + ", ".join(sorted(APP_ALIASES))


TOOL_HANDLERS = {
    "open_application": lambda arguments: open_application(arguments["name"]),
    "open_folder": lambda arguments: open_folder(arguments["name"]),
    "take_screenshot": lambda arguments: take_screenshot(),
    "get_system_summary": lambda arguments: get_system_summary(),
    "search_files": lambda arguments: search_files(
        arguments["query"],
        arguments.get("location", "downloads"),
        arguments.get("extension", ""),
        arguments.get("limit", 20),
    ),
    "create_folder": lambda arguments: create_folder(
        arguments["name"], arguments.get("location", "documents")
    ),
    "get_available_applications": lambda arguments: get_available_applications(),
}


TOOL_DEFINITIONS: list[dict[str, Any]] = [
    {
        "type": "function",
        "function": {
            "name": "open_application",
            "description": "Open a supported application installed on this Windows computer.",
            "parameters": {
                "type": "object",
                "properties": {"name": {"type": "string", "enum": sorted(APP_ALIASES)}},
                "required": ["name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "open_folder",
            "description": "Open one of the user's standard folders in File Explorer.",
            "parameters": {
                "type": "object",
                "properties": {"name": {"type": "string", "enum": sorted(FOLDER_ALIASES)}},
                "required": ["name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "take_screenshot",
            "description": "Capture the current desktop and save the screenshot locally in Pictures/Jarvis.",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_system_summary",
            "description": "Get basic operating system and computer information.",
            "parameters": {"type": "object", "properties": {}},
        },
    },
    {
        "type": "function",
        "function": {
            "name": "search_files",
            "description": "Find local files by filename inside Downloads, Desktop, Documents, or Pictures. Read-only; does not open or send files.",
            "parameters": {
                "type": "object",
                "properties": {
                    "query": {"type": "string", "description": "Text contained in the filename."},
                    "location": {"type": "string", "enum": ["downloads", "desktop", "documents", "pictures", "music", "videos"]},
                    "extension": {"type": "string", "description": "Optional extension such as pdf, png, jpg."},
                    "limit": {"type": "integer", "minimum": 1, "maximum": 50},
                },
                "required": ["query"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "create_folder",
            "description": "Create a new folder inside a standard user folder. Never overwrite an existing folder.",
            "parameters": {
                "type": "object",
                "properties": {
                    "name": {"type": "string", "description": "New folder name, not a path."},
                    "location": {"type": "string", "enum": ["downloads", "desktop", "documents", "pictures", "music", "videos"]},
                },
                "required": ["name"],
            },
        },
    },
    {
        "type": "function",
        "function": {
            "name": "get_available_applications",
            "description": "List application names that Jarvis can currently open.",
            "parameters": {"type": "object", "properties": {}},
        },
    },
]
