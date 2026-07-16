from __future__ import annotations

from pathlib import Path
from threading import Event

import pytest

from rtai_jingle.model_manager import (
    MODEL_DIRECTORY,
    MODEL_ID,
    DownloadCancelled,
    InsufficientDiskSpace,
    ModelManager,
    ModelState,
    ModelVerificationError,
)


def create_valid_snapshot(path: Path) -> Path:
    path.mkdir(parents=True, exist_ok=True)
    (path / "config.json").write_text("{}", encoding="utf-8")
    (path / "model-00001-of-00001.safetensors").write_bytes(b"weights")
    return path


def test_status_is_not_installed_without_network_or_files(tmp_path: Path) -> None:
    calls = []
    manager = ModelManager(downloader=lambda **kwargs: calls.append(kwargs))
    status = manager.status(tmp_path)
    assert status.state is ModelState.NOT_INSTALLED
    assert status.path == tmp_path / MODEL_DIRECTORY
    assert calls == []


def test_partial_snapshot_is_not_marked_ready(tmp_path: Path) -> None:
    target = tmp_path / MODEL_DIRECTORY
    create_valid_snapshot(target)
    status = ModelManager().status(tmp_path)
    assert status.state is ModelState.NOT_INSTALLED
    assert "incomplete" in status.message.lower()


def test_download_writes_marker_only_after_verified_snapshot(tmp_path: Path) -> None:
    progress = []

    def downloader(**kwargs):
        assert kwargs["repo_id"] == MODEL_ID
        return str(create_valid_snapshot(Path(kwargs["local_dir"])))

    manager = ModelManager(
        downloader=downloader,
        free_space=lambda _: manager.required_free_bytes() + 1,
    )
    result = manager.download(tmp_path, progress.append, Event())
    assert result == tmp_path / MODEL_DIRECTORY
    assert manager.status(tmp_path).state is ModelState.READY
    assert (result / ".rtai-model-ready.json").is_file()
    assert progress[0].startswith("Preparing")
    assert progress[-1] == "Model ready"


def test_cancel_before_download_does_not_call_network(tmp_path: Path) -> None:
    cancel = Event()
    cancel.set()
    called = False

    def downloader(**kwargs):
        nonlocal called
        called = True

    with pytest.raises(DownloadCancelled):
        ModelManager(downloader=downloader).download(tmp_path, lambda _: None, cancel)
    assert called is False


def test_cancel_after_download_leaves_resumable_data_without_ready_marker(
    tmp_path: Path,
) -> None:
    cancel = Event()

    def downloader(**kwargs):
        result = create_valid_snapshot(Path(kwargs["local_dir"]))
        cancel.set()
        return str(result)

    manager = ModelManager(
        downloader=downloader,
        free_space=lambda _: manager.required_free_bytes() + 1,
    )
    with pytest.raises(DownloadCancelled):
        manager.download(tmp_path, lambda _: None, cancel)
    assert not (tmp_path / MODEL_DIRECTORY / ".rtai-model-ready.json").exists()


def test_insufficient_disk_space_fails_before_downloader(tmp_path: Path) -> None:
    called = False

    def downloader(**kwargs):
        nonlocal called
        called = True

    manager = ModelManager(downloader=downloader, free_space=lambda _: 1)
    with pytest.raises(InsufficientDiskSpace):
        manager.download(tmp_path, lambda _: None, Event())
    assert called is False


def test_invalid_snapshot_is_never_ready(tmp_path: Path) -> None:
    def downloader(**kwargs):
        target = Path(kwargs["local_dir"])
        target.mkdir(parents=True, exist_ok=True)
        (target / "config.json").write_text("{}", encoding="utf-8")
        return str(target)

    manager = ModelManager(
        downloader=downloader,
        free_space=lambda _: manager.required_free_bytes() + 1,
    )
    with pytest.raises(ModelVerificationError):
        manager.download(tmp_path, lambda _: None, Event())
    assert manager.status(tmp_path).state is ModelState.NOT_INSTALLED


def test_verify_rejects_missing_config_or_weights(tmp_path: Path) -> None:
    manager = ModelManager()
    with pytest.raises(ModelVerificationError):
        manager.verify(tmp_path)
    (tmp_path / "config.json").write_text("{}", encoding="utf-8")
    with pytest.raises(ModelVerificationError):
        manager.verify(tmp_path)
