"""Resolve packaged resources in source and PyInstaller builds."""

from __future__ import annotations

import os
import sys
from pathlib import Path


APP_NAME = "RTAI Jingle"


def bundle_root() -> Path:
    """Return the directory containing packaged application assets."""

    frozen_root = getattr(sys, "_MEIPASS", None)
    if frozen_root:
        return Path(frozen_root).resolve()
    override = os.environ.get("RTAI_JINGLE_ROOT")
    if override:
        return Path(override).expanduser().resolve()
    return Path(__file__).resolve().parents[2]


def resource_path(*parts: str) -> Path:
    """Return an absolute resource path without requiring it to exist."""

    if not parts or any(not part for part in parts):
        raise ValueError("At least one non-empty resource path component is required.")
    return bundle_root().joinpath(*parts)


def app_data_dir() -> Path:
    """Return the roaming per-user settings directory."""

    base = Path(os.environ.get("APPDATA", Path.home() / "AppData" / "Roaming"))
    return base / APP_NAME


def local_data_dir() -> Path:
    """Return the local per-user cache/model/log directory."""

    base = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local"))
    return base / APP_NAME

