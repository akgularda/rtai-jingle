"""Consent-driven local Qwen model lifecycle management."""

from __future__ import annotations

import json
import os
import shutil
from dataclasses import dataclass
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from threading import Event
from typing import Callable


MODEL_ID = "Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign"
MODEL_DIRECTORY = "Qwen3-TTS-12Hz-1.7B-VoiceDesign"
READY_MARKER = ".rtai-model-ready.json"
REQUIRED_FREE_BYTES = 8 * 1024**3


class ModelManagerError(RuntimeError):
    pass


class DownloadCancelled(ModelManagerError):
    pass


class InsufficientDiskSpace(ModelManagerError):
    pass


class ModelVerificationError(ModelManagerError):
    pass


class ModelState(str, Enum):
    NOT_INSTALLED = "Not installed"
    DOWNLOADING = "Downloading"
    READY = "Ready"
    ERROR = "Error"


@dataclass(frozen=True, slots=True)
class ModelStatus:
    state: ModelState
    path: Path
    message: str


Downloader = Callable[..., str]
Progress = Callable[[str], None]
FreeSpace = Callable[[Path], int]


def _default_downloader(**kwargs: object) -> str:
    from huggingface_hub import snapshot_download

    return str(snapshot_download(**kwargs))


def _default_free_space(path: Path) -> int:
    return int(shutil.disk_usage(path).free)


class ModelManager:
    """Inspect and download a model only when ``download`` is explicitly called."""

    def __init__(
        self,
        *,
        downloader: Downloader | None = None,
        free_space: FreeSpace | None = None,
    ) -> None:
        self._downloader = downloader or _default_downloader
        self._free_space = free_space or _default_free_space

    @staticmethod
    def required_free_bytes() -> int:
        return REQUIRED_FREE_BYTES

    @staticmethod
    def model_path(model_root: Path) -> Path:
        return Path(model_root) / MODEL_DIRECTORY

    def status(self, model_root: Path) -> ModelStatus:
        target = self.model_path(model_root)
        marker = target / READY_MARKER
        if not marker.is_file():
            message = "Model not installed"
            if target.exists() and any(target.iterdir()):
                message = "Incomplete download is available and can be resumed"
            return ModelStatus(ModelState.NOT_INSTALLED, target, message)
        try:
            metadata = json.loads(marker.read_text(encoding="utf-8"))
            if metadata.get("model_id") != MODEL_ID:
                raise ModelVerificationError("Ready marker belongs to another model.")
            self.verify(target)
        except (OSError, ValueError, json.JSONDecodeError, ModelVerificationError) as error:
            return ModelStatus(ModelState.ERROR, target, str(error))
        return ModelStatus(ModelState.READY, target, "Model ready")

    @staticmethod
    def verify(snapshot_path: Path) -> None:
        snapshot_path = Path(snapshot_path)
        if not (snapshot_path / "config.json").is_file():
            raise ModelVerificationError("Model config.json is missing.")
        weights = [
            item
            for item in snapshot_path.rglob("*.safetensors")
            if item.is_file() and item.stat().st_size > 0
        ]
        if not weights:
            raise ModelVerificationError("Model weight files are missing or empty.")

    def download(
        self,
        model_root: Path,
        progress: Progress,
        cancel_event: Event,
    ) -> Path:
        """Download and verify after a consented UI action."""

        if cancel_event.is_set():
            raise DownloadCancelled("Model download cancelled before it started.")
        root = Path(model_root)
        root.mkdir(parents=True, exist_ok=True)
        if self._free_space(root) < self.required_free_bytes():
            required_gib = self.required_free_bytes() / 1024**3
            raise InsufficientDiskSpace(
                f"At least {required_gib:.0f} GiB of free space is required."
            )
        target = self.model_path(root)
        target.mkdir(parents=True, exist_ok=True)
        marker = target / READY_MARKER
        marker.unlink(missing_ok=True)
        progress(f"Preparing download: {MODEL_ID}")
        if cancel_event.is_set():
            raise DownloadCancelled("Model download cancelled.")
        progress("Downloading model files (resumable)")
        downloaded = Path(
            self._downloader(
                repo_id=MODEL_ID,
                local_dir=str(target),
            )
        )
        if cancel_event.is_set():
            raise DownloadCancelled(
                "Model download cancelled. Partial files were kept for resume."
            )
        progress("Verifying model files")
        self.verify(downloaded)
        payload = {
            "model_id": MODEL_ID,
            "verified_at": datetime.now(timezone.utc).isoformat(),
        }
        temporary = marker.with_suffix(".tmp")
        temporary.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
        os.replace(temporary, marker)
        progress("Model ready")
        return target
