"""Qt worker objects for model download and jingle generation."""

from __future__ import annotations

from pathlib import Path
from threading import Event
from uuid import uuid4

from PySide6.QtCore import QObject, Signal, Slot

from rtai_jingle.audio_engine import RenderingCancelled
from rtai_jingle.model_manager import DownloadCancelled
from rtai_jingle.tts_engine import SynthesisCancelled


class WorkerCancelled(RuntimeError):
    pass


class BaseWorker(QObject):
    progress = Signal(str)
    finished = Signal(str)
    failed = Signal(str)
    cancelled = Signal()

    def __init__(self) -> None:
        super().__init__()
        self.cancel_event = Event()

    @Slot()
    def cancel(self) -> None:
        self.cancel_event.set()


class ModelDownloadWorker(BaseWorker):
    def __init__(self, manager: object, model_root: Path) -> None:
        super().__init__()
        self.manager = manager
        self.model_root = Path(model_root)

    @Slot()
    def run(self) -> None:
        if self.cancel_event.is_set():
            self.cancelled.emit()
            return
        try:
            path = self.manager.download(  # type: ignore[attr-defined]
                self.model_root, self.progress.emit, self.cancel_event
            )
        except (DownloadCancelled, WorkerCancelled):
            self.cancelled.emit()
        except Exception as error:
            self.failed.emit(str(error))
        else:
            self.finished.emit(str(path))


class GenerationWorker(BaseWorker):
    def __init__(
        self,
        tts_engine: object,
        audio_engine: object,
        request: object,
        settings: object,
        output_path: Path,
    ) -> None:
        super().__init__()
        self.tts_engine = tts_engine
        self.audio_engine = audio_engine
        self.request = request
        self.settings = settings
        self.output_path = Path(output_path)

    @Slot()
    def run(self) -> None:
        voice_path = self.output_path.parent / f".rtai-voice-{uuid4().hex}.wav"
        try:
            self.tts_engine.synthesize(  # type: ignore[attr-defined]
                self.request, voice_path, self.progress.emit, self.cancel_event
            )
            result = self.audio_engine.render(  # type: ignore[attr-defined]
                music_path=self.settings.music_path,  # type: ignore[attr-defined]
                voice_path=voice_path,
                output_path=self.output_path,
                settings=self.settings,
                progress=self.progress.emit,
                cancel_event=self.cancel_event,
            )
        except (SynthesisCancelled, RenderingCancelled, WorkerCancelled):
            self.cancelled.emit()
        except Exception as error:
            self.failed.emit(str(error))
        else:
            self.finished.emit(str(result))
        finally:
            voice_path.unlink(missing_ok=True)
