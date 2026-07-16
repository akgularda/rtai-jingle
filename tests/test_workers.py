from __future__ import annotations

from pathlib import Path

from rtai_jingle.workers import ModelDownloadWorker, WorkerCancelled


class FakeManager:
    def download(self, model_root, progress, cancel_event):
        progress("download step")
        if cancel_event.is_set():
            raise WorkerCancelled("cancelled")
        return Path(model_root) / "ready-model"


def test_model_download_worker_emits_progress_and_finished(qtbot, tmp_path: Path) -> None:
    worker = ModelDownloadWorker(FakeManager(), tmp_path)
    progress = []
    finished = []
    failed = []
    worker.progress.connect(progress.append)
    worker.finished.connect(finished.append)
    worker.failed.connect(failed.append)
    worker.run()
    assert progress == ["download step"]
    assert finished == [str(tmp_path / "ready-model")]
    assert failed == []


def test_worker_cancel_is_safe_before_run(qtbot, tmp_path: Path) -> None:
    worker = ModelDownloadWorker(FakeManager(), tmp_path)
    cancelled = []
    worker.cancelled.connect(lambda: cancelled.append(True))
    worker.cancel()
    worker.run()
    assert cancelled == [True]
