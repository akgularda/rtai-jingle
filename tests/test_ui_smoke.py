from __future__ import annotations

from pathlib import Path

import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QMessageBox

from rtai_jingle.domain import MixPreset, OutputFormat
from rtai_jingle.main_window import AppSettingsDialog, FirstRunModelDialog, MainWindow
from rtai_jingle.music_library import MusicLibrary
from rtai_jingle.settings import AppSettings, SettingsStore


@pytest.fixture
def settings_store(tmp_path: Path) -> SettingsStore:
    store = SettingsStore(tmp_path / "settings.json")
    store.save(
        AppSettings(
            model_root=tmp_path / "models",
            output_dir=tmp_path / "outputs",
        )
    )
    return store


@pytest.fixture
def window(qtbot, settings_store: SettingsStore) -> MainWindow:
    widget = MainWindow(
        settings_store=settings_store,
        music_library=MusicLibrary.load(),
        show_model_prompt=False,
    )
    qtbot.addWidget(widget)
    widget.show()
    return widget


def test_public_app_starts_with_blank_general_purpose_fields(window: MainWindow) -> None:
    assert window.windowTitle() == "RTAI Jingle"
    assert window.script_edit.toPlainText() == ""
    assert window.tone_edit.text() == ""
    assert window.pronunciation_find.text() == ""
    assert window.pronunciation_replace.text() == ""
    assert window.music_combo.count() >= 4
    assert "RadioTEDU" not in window.script_edit.toPlainText()


def test_prompt_preview_reflects_user_controls(window: MainWindow, qtbot) -> None:
    window.script_edit.setPlainText("Welcome to my independent radio station.")
    qtbot.keyClicks(window.tone_edit, "calm and intimate")
    window.warmth_slider.setValue(90)

    preview = window.prompt_preview.toPlainText()

    assert "calm and intimate" in preview
    assert "professional adult narrator" in preview.lower()
    assert "child" in preview.lower()


def test_preset_updates_mix_controls(window: MainWindow) -> None:
    index = window.preset_combo.findData(MixPreset.CINEMATIC.value)
    window.preset_combo.setCurrentIndex(index)

    assert window.intro_spin.value() == pytest.approx(2.5)
    assert window.outro_spin.value() == pytest.approx(3.5)
    assert window.ducking_spin.value() == pytest.approx(-18.0)


def test_build_settings_accepts_arbitrary_narration(window: MainWindow, tmp_path: Path) -> None:
    window.script_edit.setPlainText("This is a custom narration for any creator.")
    window.output_edit.setText(str(tmp_path / "custom.mp3"))
    window.format_combo.setCurrentIndex(window.format_combo.findData(OutputFormat.MP3.value))

    settings = window.build_generation_settings()

    assert settings.text == "This is a custom narration for any creator."
    assert settings.output_path == tmp_path / "custom.mp3"
    assert settings.output_format is OutputFormat.MP3
    assert settings.pronunciation_find == ""


def test_first_run_dialog_requires_explicit_download_action(qtbot, tmp_path: Path) -> None:
    dialog = FirstRunModelDialog(tmp_path / "models")
    qtbot.addWidget(dialog)

    assert dialog.result() == 0
    assert "Qwen" in dialog.model_description.text()
    assert dialog.download_button.text() == "Download model"
    assert dialog.not_now_button.text() == "Not now"
    assert dialog.download_button.isDefault()
    assert dialog.windowModality() in (Qt.WindowModal, Qt.ApplicationModal, Qt.NonModal)


def test_model_dialog_rejects_an_empty_folder(qtbot, monkeypatch, tmp_path: Path) -> None:
    dialog = FirstRunModelDialog(tmp_path / "models")
    qtbot.addWidget(dialog)
    dialog.folder_edit.clear()
    messages: list[str] = []
    monkeypatch.setattr(
        "rtai_jingle.main_window.QMessageBox.warning",
        lambda _parent, _title, message: messages.append(message),
    )

    dialog.accept()

    assert dialog.result() == 0
    assert messages == ["Choose a folder for the local Qwen model."]


def test_settings_dialog_rejects_empty_required_folders(
    qtbot, monkeypatch, tmp_path: Path
) -> None:
    settings = AppSettings(model_root=tmp_path / "model", output_dir=tmp_path / "out")
    dialog = AppSettingsDialog(settings)
    qtbot.addWidget(dialog)
    dialog.output_dir_edit.clear()
    messages: list[str] = []
    monkeypatch.setattr(
        "rtai_jingle.main_window.QMessageBox.warning",
        lambda _parent, _title, message: messages.append(message),
    )

    dialog.accept()

    assert dialog.result() == 0
    assert messages == ["Model and output folders are required."]


def test_close_waits_for_background_worker(window: MainWindow, monkeypatch) -> None:
    class FakeWorker:
        cancelled = False

        def cancel(self) -> None:
            self.cancelled = True

    class FakeCloseEvent:
        accepted = False
        ignored = False

        def accept(self) -> None:
            self.accepted = True

        def ignore(self) -> None:
            self.ignored = True

    worker = FakeWorker()
    event = FakeCloseEvent()
    window._worker = worker
    monkeypatch.setattr(
        "rtai_jingle.main_window.QMessageBox.question",
        lambda *_args, **_kwargs: QMessageBox.StandardButton.Yes,
    )

    window.closeEvent(event)

    assert worker.cancelled
    assert window._close_when_stopped
    assert event.ignored
    assert not event.accepted
    window._worker = None
    window._close_when_stopped = False
