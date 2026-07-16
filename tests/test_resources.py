from __future__ import annotations

import sys
from pathlib import Path

import pytest

from rtai_jingle import resources


def test_source_bundle_root_uses_environment_override(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.delattr(sys, "_MEIPASS", raising=False)
    monkeypatch.setenv("RTAI_JINGLE_ROOT", str(tmp_path))
    assert resources.bundle_root() == tmp_path.resolve()
    assert resources.resource_path("assets", "branding") == tmp_path / "assets" / "branding"


def test_frozen_bundle_root_takes_precedence(monkeypatch, tmp_path: Path) -> None:
    frozen = tmp_path / "frozen"
    override = tmp_path / "override"
    monkeypatch.setattr(sys, "_MEIPASS", str(frozen), raising=False)
    monkeypatch.setenv("RTAI_JINGLE_ROOT", str(override))
    assert resources.bundle_root() == frozen.resolve()


def test_resource_path_rejects_empty_components() -> None:
    with pytest.raises(ValueError):
        resources.resource_path()
    with pytest.raises(ValueError):
        resources.resource_path("assets", "")


def test_data_directories_follow_windows_environment(monkeypatch, tmp_path: Path) -> None:
    roaming = tmp_path / "roaming"
    local = tmp_path / "local"
    monkeypatch.setenv("APPDATA", str(roaming))
    monkeypatch.setenv("LOCALAPPDATA", str(local))
    assert resources.app_data_dir() == roaming / "RTAI Jingle"
    assert resources.local_data_dir() == local / "RTAI Jingle"

