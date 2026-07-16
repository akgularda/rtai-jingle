"""Versioned, atomic, per-user application settings."""

from __future__ import annotations

import json
import os
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path

from rtai_jingle.resources import app_data_dir, local_data_dir


@dataclass(frozen=True, slots=True)
class AppSettings:
    model_root: Path
    output_dir: Path
    last_music_dir: Path | None = None
    fixed_seed: int | None = None
    version: int = 1

    @classmethod
    def defaults(cls) -> "AppSettings":
        user = Path(os.environ.get("USERPROFILE", Path.home()))
        return cls(
            model_root=local_data_dir() / "models",
            output_dir=user / "Documents" / "RTAI Jingles",
        )


class SettingsStore:
    def __init__(self, path: Path | None = None) -> None:
        self.path = Path(path) if path else app_data_dir() / "settings.json"

    def load(self) -> AppSettings:
        if not self.path.is_file():
            return AppSettings.defaults()
        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
            if int(raw.get("version", 0)) != 1:
                raise ValueError("Unsupported settings version")
            return AppSettings(
                model_root=Path(raw["model_root"]),
                output_dir=Path(raw["output_dir"]),
                last_music_dir=(
                    Path(raw["last_music_dir"]) if raw.get("last_music_dir") else None
                ),
                fixed_seed=raw.get("fixed_seed"),
                version=1,
            )
        except (OSError, ValueError, TypeError, KeyError, json.JSONDecodeError):
            self._quarantine_corrupt_file()
            return AppSettings.defaults()

    def save(self, settings: AppSettings) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        payload = asdict(settings)
        for key in ("model_root", "output_dir", "last_music_dir"):
            value = payload[key]
            payload[key] = str(value) if value is not None else None
        temporary = self.path.with_suffix(self.path.suffix + ".tmp")
        temporary.write_text(
            json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        os.replace(temporary, self.path)

    def _quarantine_corrupt_file(self) -> None:
        if not self.path.exists():
            return
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        target = self.path.with_name(f"{self.path.stem}.corrupt-{stamp}{self.path.suffix}")
        try:
            os.replace(self.path, target)
        except OSError:
            self.path.unlink(missing_ok=True)
