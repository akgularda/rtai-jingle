"""Public, general-purpose Windows interface for local Qwen jingle production."""

from __future__ import annotations

import shutil
from dataclasses import replace
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import QThread, QTimer, Qt, QUrl
from PySide6.QtGui import QDesktopServices, QPixmap
from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFileDialog,
    QFormLayout,
    QFrame,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPlainTextEdit,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QSplitter,
    QVBoxLayout,
    QWidget,
)

from rtai_jingle.audio_engine import AudioEngine
from rtai_jingle.domain import (
    GenerationSettings,
    Language,
    MixPreset,
    OutputFormat,
    preset_profile,
)
from rtai_jingle.model_manager import MODEL_ID, ModelManager, ModelState
from rtai_jingle.music_library import MusicLibrary, MusicTrack
from rtai_jingle.prompting import build_qwen_text, build_voice_instruction
from rtai_jingle.resources import resource_path
from rtai_jingle.settings import AppSettings, SettingsStore
from rtai_jingle.tts_engine import TTSEngine, VoiceSynthesisRequest
from rtai_jingle.widgets import LabeledSlider, MixTimeline
from rtai_jingle.workers import GenerationWorker, ModelDownloadWorker


def _binary(name: str) -> str:
    bundled = resource_path("assets", "bin", f"{name}.exe")
    if bundled.is_file():
        return str(bundled)
    return shutil.which(name) or name


def _enum_value(enum_type, value):
    """Normalize Qt's string QVariant representation back to a Python Enum."""

    return value if isinstance(value, enum_type) else enum_type(value)


class FirstRunModelDialog(QDialog):
    """Consent gate: merely opening the app can never start a model download."""

    def __init__(self, model_root: Path, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Install the local voice model")
        self.setMinimumWidth(590)
        self.setModal(True)

        title = QLabel("One-time local model setup")
        title.setObjectName("dialogTitle")
        self.model_description = QLabel(
            f"RTAI Jingle uses <b>{MODEL_ID}</b> for local QwenTTS narration. "
            "The download is approximately 4–6 GB; at least 8 GB of free space is "
            "required. Nothing is downloaded until you click <b>Download model</b>. "
            "After setup, narration works offline."
        )
        self.model_description.setWordWrap(True)
        self.folder_edit = QLineEdit(str(model_root))
        choose_button = QPushButton("Choose folder…")
        choose_button.clicked.connect(self._choose_folder)

        folder_row = QHBoxLayout()
        folder_row.addWidget(self.folder_edit, 1)
        folder_row.addWidget(choose_button)
        self.download_button = QPushButton("Download model")
        self.download_button.setObjectName("primaryButton")
        self.download_button.setDefault(True)
        self.not_now_button = QPushButton("Not now")
        self.download_button.clicked.connect(self.accept)
        self.not_now_button.clicked.connect(self.reject)
        actions = QHBoxLayout()
        actions.addStretch()
        actions.addWidget(self.not_now_button)
        actions.addWidget(self.download_button)

        layout = QVBoxLayout(self)
        layout.setSpacing(14)
        layout.addWidget(title)
        layout.addWidget(self.model_description)
        layout.addWidget(QLabel("Model folder"))
        layout.addLayout(folder_row)
        layout.addLayout(actions)

    @property
    def selected_root(self) -> Path:
        return Path(self.folder_edit.text()).expanduser()

    def accept(self) -> None:
        if not self.folder_edit.text().strip():
            QMessageBox.warning(self, "Model folder required", "Choose a folder for the local Qwen model.")
            return
        super().accept()

    def _choose_folder(self) -> None:
        selected = QFileDialog.getExistingDirectory(
            self, "Choose model folder", self.folder_edit.text()
        )
        if selected:
            self.folder_edit.setText(selected)


class AppSettingsDialog(QDialog):
    def __init__(self, settings: AppSettings, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Settings")
        self.setMinimumWidth(620)
        self.model_root_edit = QLineEdit(str(settings.model_root))
        self.output_dir_edit = QLineEdit(str(settings.output_dir))
        self.seed_spin = QSpinBox()
        self.seed_spin.setRange(-1, 2**31 - 1)
        self.seed_spin.setSpecialValueText("Random")
        self.seed_spin.setValue(settings.fixed_seed if settings.fixed_seed is not None else -1)

        model_row = self._folder_row(self.model_root_edit, "Choose model folder")
        output_row = self._folder_row(self.output_dir_edit, "Choose output folder")
        form = QFormLayout()
        form.addRow("Local model folder", model_row)
        form.addRow("Default output folder", output_row)
        form.addRow("Reproducible seed", self.seed_spin)
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout = QVBoxLayout(self)
        layout.addLayout(form)
        layout.addWidget(buttons)

    def _folder_row(self, line_edit: QLineEdit, caption: str) -> QWidget:
        container = QWidget()
        button = QPushButton("Browse…")

        def choose() -> None:
            selected = QFileDialog.getExistingDirectory(self, caption, line_edit.text())
            if selected:
                line_edit.setText(selected)

        button.clicked.connect(choose)
        layout = QHBoxLayout(container)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(line_edit, 1)
        layout.addWidget(button)
        return container

    def result_settings(self, current: AppSettings) -> AppSettings:
        return replace(
            current,
            model_root=Path(self.model_root_edit.text()).expanduser(),
            output_dir=Path(self.output_dir_edit.text()).expanduser(),
            fixed_seed=None if self.seed_spin.value() < 0 else self.seed_spin.value(),
        )

    def accept(self) -> None:
        if not self.model_root_edit.text().strip() or not self.output_dir_edit.text().strip():
            QMessageBox.warning(self, "Folders required", "Model and output folders are required.")
            return
        super().accept()


class AboutDialog(QDialog):
    def __init__(self, library: MusicLibrary, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("About RTAI Jingle")
        self.resize(680, 560)
        logo = QLabel()
        pixmap = QPixmap(str(resource_path("assets", "branding", "rtai.png")))
        logo.setPixmap(pixmap.scaledToWidth(240, Qt.TransformationMode.SmoothTransformation))
        copy = QLabel(
            "<h2>RTAI Jingle 1.0</h2>"
            "<p>A privacy-first desktop studio for producing narrated radio imaging, "
            "promos, podcast bumpers, event IDs, and other lawful voice-and-music content.</p>"
            "<p>QwenTTS inference and FFmpeg mastering run locally. The app has no account, "
            "telemetry, or cloud narration service.</p>"
            "<p><b>Acknowledgment:</b> RadioTEDU contributed the original broadcast-imaging "
            "use case and appears only in the optional demo files.</p>"
            "<p>Software: MIT License. Users remain responsible for copy, voice, and imported "
            "music rights.</p>"
        )
        copy.setWordWrap(True)
        attributions = QPlainTextEdit(library.attribution_text())
        attributions.setReadOnly(True)
        attributions.setMaximumHeight(150)
        close_button = QPushButton("Close")
        close_button.clicked.connect(self.accept)
        layout = QVBoxLayout(self)
        layout.addWidget(logo, alignment=Qt.AlignmentFlag.AlignHCenter)
        layout.addWidget(copy)
        layout.addWidget(QLabel("Bundled music attribution"))
        layout.addWidget(attributions)
        layout.addWidget(close_button, alignment=Qt.AlignmentFlag.AlignRight)


class MainWindow(QMainWindow):
    """The public application shell; no station-specific copy is pre-filled."""

    def __init__(
        self,
        *,
        settings_store: SettingsStore | None = None,
        model_manager: ModelManager | None = None,
        music_library: MusicLibrary | None = None,
        audio_engine: AudioEngine | None = None,
        show_model_prompt: bool = True,
    ) -> None:
        super().__init__()
        self.setWindowTitle("RTAI Jingle")
        self.resize(1220, 820)
        self.setMinimumSize(980, 680)
        self.settings_store = settings_store or SettingsStore()
        self.app_settings = self.settings_store.load()
        self.model_manager = model_manager or ModelManager()
        self.music_library = music_library or MusicLibrary.load()
        self.audio_engine = audio_engine or AudioEngine(
            ffmpeg_bin=_binary("ffmpeg"), ffprobe_bin=_binary("ffprobe")
        )
        self.tts_engine: TTSEngine | None = None
        self._thread: QThread | None = None
        self._worker = None
        self._close_when_stopped = False
        self._imported_tracks: list[MusicTrack] = []
        self._last_output: Path | None = None

        self._build_ui()
        self._connect_signals()
        self._populate_music()
        self._set_default_output()
        self._apply_preset(MixPreset.BALANCED)
        self._refresh_prompt_preview()
        self._refresh_model_status()
        if show_model_prompt and self.model_manager.status(self.app_settings.model_root).state is not ModelState.READY:
            QTimer.singleShot(150, self._offer_model_install)

    def _build_ui(self) -> None:
        self._build_menu()
        root = QWidget()
        outer = QVBoxLayout(root)
        outer.setContentsMargins(22, 16, 22, 18)
        outer.setSpacing(14)
        outer.addLayout(self._header())

        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setChildrenCollapsible(False)
        splitter.addWidget(self._narration_panel())
        splitter.addWidget(self._production_panel())
        splitter.setStretchFactor(0, 5)
        splitter.setStretchFactor(1, 4)
        outer.addWidget(splitter, 1)

        footer = QHBoxLayout()
        self.model_status = QLabel()
        self.model_status.setObjectName("statusPill")
        self.progress_label = QLabel("Ready")
        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self.progress_bar.setTextVisible(False)
        self.progress_bar.setMaximumWidth(180)
        self.cancel_button = QPushButton("Cancel")
        self.cancel_button.setEnabled(False)
        self.generate_button = QPushButton("Generate jingle")
        self.generate_button.setObjectName("primaryButton")
        footer.addWidget(self.model_status)
        footer.addWidget(self.progress_label, 1)
        footer.addWidget(self.progress_bar)
        footer.addWidget(self.cancel_button)
        footer.addWidget(self.generate_button)
        outer.addLayout(footer)
        self.setCentralWidget(root)

    def _build_menu(self) -> None:
        file_menu = self.menuBar().addMenu("File")
        file_menu.addAction("Import music…", self._import_music)
        file_menu.addAction("Open output folder", self._reveal_output)
        file_menu.addSeparator()
        file_menu.addAction("Exit", self.close)
        tools_menu = self.menuBar().addMenu("Tools")
        tools_menu.addAction("Install / verify voice model…", self._offer_model_install)
        tools_menu.addAction("Settings…", self._show_settings)
        help_menu = self.menuBar().addMenu("Help")
        help_menu.addAction("About RTAI Jingle…", self._show_about)

    def _header(self) -> QHBoxLayout:
        logo = QLabel()
        logo.setObjectName("brandLogo")
        logo.setAccessibleName("RTAI logo")
        pixmap = QPixmap(str(resource_path("assets", "branding", "rtai.png")))
        if not pixmap.isNull():
            logo.setPixmap(pixmap.scaledToWidth(155, Qt.TransformationMode.SmoothTransformation))
        logo_card = QFrame()
        logo_card.setObjectName("brandCard")
        logo_layout = QVBoxLayout(logo_card)
        logo_layout.setContentsMargins(12, 8, 12, 8)
        logo_layout.addWidget(logo)
        headline = QLabel("Create broadcast-ready narration over music")
        headline.setObjectName("headline")
        subtitle = QLabel("Any lawful script · local QwenTTS voice · automatic music ducking · private by design")
        subtitle.setObjectName("subtitle")
        copy = QVBoxLayout()
        copy.addWidget(headline)
        copy.addWidget(subtitle)
        row = QHBoxLayout()
        row.addWidget(logo_card)
        row.addSpacing(16)
        row.addLayout(copy, 1)
        return row

    def _narration_panel(self) -> QWidget:
        panel = QFrame()
        panel.setObjectName("panel")
        layout = QVBoxLayout(panel)
        title = QLabel("1  NARRATION")
        title.setObjectName("sectionTitle")
        layout.addWidget(title)
        self.script_edit = QPlainTextEdit()
        self.script_edit.setObjectName("scriptEdit")
        self.script_edit.setPlaceholderText(
            "Type anything you want narrated: a station ID, podcast bumper, event promo, "
            "course announcement, brand message, or your own creative copy…"
        )
        self.script_edit.setMaximumBlockCount(200)
        layout.addWidget(self.script_edit, 2)

        form = QFormLayout()
        self.language_combo = QComboBox()
        for language in Language:
            self.language_combo.addItem(language.value, language)
        self.tone_edit = QLineEdit()
        self.tone_edit.setPlaceholderText("e.g. calm, authoritative, late-night, energetic, cinematic")
        form.addRow("Language", self.language_combo)
        form.addRow("Open-ended tone", self.tone_edit)
        layout.addLayout(form)

        sliders = QGridLayout()
        self.warmth_control = LabeledSlider("Warmth", 60)
        self.energy_control = LabeledSlider("Energy", 60)
        self.pace_control = LabeledSlider("Pace", 50)
        self.warmth_slider = self.warmth_control.slider
        self.energy_slider = self.energy_control.slider
        self.pace_slider = self.pace_control.slider
        sliders.addWidget(self.warmth_control, 0, 0)
        sliders.addWidget(self.energy_control, 0, 1)
        sliders.addWidget(self.pace_control, 1, 0, 1, 2)
        layout.addLayout(sliders)

        self.pronunciation_check = QCheckBox("Use a custom pronunciation replacement")
        self.pronunciation_find = QLineEdit()
        self.pronunciation_find.setPlaceholderText("Text in the script")
        self.pronunciation_replace = QLineEdit()
        self.pronunciation_replace.setPlaceholderText("How Qwen should read it")
        pronunciation = QHBoxLayout()
        pronunciation.addWidget(self.pronunciation_find)
        pronunciation.addWidget(QLabel("→"))
        pronunciation.addWidget(self.pronunciation_replace)
        layout.addWidget(self.pronunciation_check)
        layout.addLayout(pronunciation)
        self._toggle_pronunciation(False)

        layout.addWidget(QLabel("Qwen voice direction preview"))
        self.prompt_preview = QPlainTextEdit()
        self.prompt_preview.setObjectName("promptPreview")
        self.prompt_preview.setReadOnly(True)
        self.prompt_preview.setMaximumHeight(105)
        layout.addWidget(self.prompt_preview)
        return panel

    def _production_panel(self) -> QWidget:
        wrapper = QScrollArea()
        wrapper.setWidgetResizable(True)
        wrapper.setFrameShape(QFrame.Shape.NoFrame)
        panel = QFrame()
        panel.setObjectName("panel")
        layout = QVBoxLayout(panel)
        title = QLabel("2  MUSIC & MIX")
        title.setObjectName("sectionTitle")
        layout.addWidget(title)

        music_row = QHBoxLayout()
        self.music_combo = QComboBox()
        self.import_button = QPushButton("Import…")
        music_row.addWidget(self.music_combo, 1)
        music_row.addWidget(self.import_button)
        layout.addLayout(music_row)
        self.music_credit = QLabel()
        self.music_credit.setWordWrap(True)
        self.music_credit.setObjectName("caption")
        layout.addWidget(self.music_credit)

        form = QFormLayout()
        self.preset_combo = QComboBox()
        for preset in MixPreset:
            self.preset_combo.addItem(preset.value, preset)
        self.offset_spin = self._seconds_spin(0.0, 3600.0)
        self.intro_spin = self._seconds_spin(1.5, 20.0)
        self.outro_spin = self._seconds_spin(2.5, 20.0)
        self.fade_in_spin = self._seconds_spin(1.0, 10.0)
        self.fade_out_spin = self._seconds_spin(1.5, 10.0)
        self.ducking_spin = QDoubleSpinBox()
        self.ducking_spin.setRange(-23.0, -1.0)
        self.ducking_spin.setSuffix(" dB")
        self.ducking_spin.setDecimals(1)
        self.music_gain_spin = QDoubleSpinBox()
        self.music_gain_spin.setRange(-30.0, 6.0)
        self.music_gain_spin.setValue(-4.5)
        self.music_gain_spin.setSuffix(" dB")
        self.voice_gain_spin = QDoubleSpinBox()
        self.voice_gain_spin.setRange(-12.0, 12.0)
        self.voice_gain_spin.setValue(0.0)
        self.voice_gain_spin.setSuffix(" dB")
        form.addRow("Mix preset", self.preset_combo)
        form.addRow("Music source offset", self.offset_spin)
        form.addRow("Music-only intro", self.intro_spin)
        form.addRow("Music-only outro", self.outro_spin)
        form.addRow("Fade in", self.fade_in_spin)
        form.addRow("Fade out", self.fade_out_spin)
        form.addRow("Ducking under voice", self.ducking_spin)
        form.addRow("Music gain", self.music_gain_spin)
        form.addRow("Voice gain", self.voice_gain_spin)
        layout.addLayout(form)

        self.timeline = MixTimeline()
        layout.addWidget(self.timeline)
        output_group = QGroupBox("Output")
        output_layout = QGridLayout(output_group)
        self.format_combo = QComboBox()
        for output_format in OutputFormat:
            self.format_combo.addItem(output_format.value, output_format)
        self.output_edit = QLineEdit()
        self.output_button = QPushButton("Save as…")
        output_layout.addWidget(QLabel("Format"), 0, 0)
        output_layout.addWidget(self.format_combo, 0, 1)
        output_layout.addWidget(self.output_edit, 1, 0, 1, 2)
        output_layout.addWidget(self.output_button, 1, 2)
        layout.addWidget(output_group)

        playback = QHBoxLayout()
        self.play_button = QPushButton("Play result")
        self.play_button.setEnabled(False)
        self.stop_button = QPushButton("Stop")
        self.stop_button.setEnabled(False)
        self.reveal_button = QPushButton("Show in folder")
        self.reveal_button.setEnabled(False)
        playback.addWidget(self.play_button)
        playback.addWidget(self.stop_button)
        playback.addWidget(self.reveal_button)
        layout.addLayout(playback)
        layout.addStretch()
        wrapper.setWidget(panel)

        self.audio_output = QAudioOutput(self)
        self.audio_output.setVolume(0.8)
        self.player = QMediaPlayer(self)
        self.player.setAudioOutput(self.audio_output)
        return wrapper

    @staticmethod
    def _seconds_spin(value: float, maximum: float) -> QDoubleSpinBox:
        spin = QDoubleSpinBox()
        spin.setRange(0.0, maximum)
        spin.setDecimals(1)
        spin.setSingleStep(0.1)
        spin.setSuffix(" s")
        spin.setValue(value)
        return spin

    def _connect_signals(self) -> None:
        self.script_edit.textChanged.connect(self._refresh_prompt_preview)
        self.tone_edit.textChanged.connect(self._refresh_prompt_preview)
        self.language_combo.currentIndexChanged.connect(self._refresh_prompt_preview)
        for slider in (self.warmth_slider, self.energy_slider, self.pace_slider):
            slider.valueChanged.connect(self._refresh_prompt_preview)
        self.pronunciation_check.toggled.connect(self._toggle_pronunciation)
        self.pronunciation_find.textChanged.connect(self._refresh_prompt_preview)
        self.pronunciation_replace.textChanged.connect(self._refresh_prompt_preview)
        self.music_combo.currentIndexChanged.connect(self._update_music_credit)
        self.preset_combo.currentIndexChanged.connect(self._preset_changed)
        for spin in (self.intro_spin, self.outro_spin, self.ducking_spin):
            spin.valueChanged.connect(self._refresh_timeline)
        self.import_button.clicked.connect(self._import_music)
        self.output_button.clicked.connect(self._choose_output)
        self.format_combo.currentIndexChanged.connect(self._format_changed)
        self.generate_button.clicked.connect(self._generate)
        self.cancel_button.clicked.connect(self._cancel_active)
        self.play_button.clicked.connect(self.player.play)
        self.stop_button.clicked.connect(self.player.stop)
        self.reveal_button.clicked.connect(self._reveal_output)

    def _populate_music(self) -> None:
        self.music_combo.clear()
        for track in (*self.music_library.tracks, *self._imported_tracks):
            self.music_combo.addItem(f"{track.genre} · {track.title}", track)
        self._update_music_credit()

    def _update_music_credit(self) -> None:
        track = self.music_combo.currentData()
        if not isinstance(track, MusicTrack):
            self.music_credit.setText("No music selected")
            return
        self.music_credit.setText(
            track.attribution if track.bundled else "Imported audio — you confirm that you have permission to use it."
        )

    def _toggle_pronunciation(self, enabled: bool) -> None:
        self.pronunciation_find.setEnabled(enabled)
        self.pronunciation_replace.setEnabled(enabled)
        self._refresh_prompt_preview()

    def _preset_changed(self) -> None:
        preset = self.preset_combo.currentData()
        if preset is not None:
            self._apply_preset(_enum_value(MixPreset, preset))

    def _apply_preset(self, preset: MixPreset) -> None:
        profile = preset_profile(preset)
        self.intro_spin.setValue(profile.intro_seconds)
        self.outro_spin.setValue(profile.outro_seconds)
        self.fade_in_spin.setValue(profile.fade_in_seconds)
        self.fade_out_spin.setValue(profile.fade_out_seconds)
        self.ducking_spin.setValue(profile.ducking_db)
        self._refresh_timeline()

    def _refresh_timeline(self) -> None:
        self.timeline.set_profile(
            self.intro_spin.value(), self.outro_spin.value(), self.ducking_spin.value()
        )

    def _preview_settings(self) -> GenerationSettings:
        track = self.music_combo.currentData()
        music_path = track.path if isinstance(track, MusicTrack) else Path("music.mp3")
        enabled = self.pronunciation_check.isChecked()
        return GenerationSettings(
            text=self.script_edit.toPlainText(),
            language=_enum_value(
                Language, self.language_combo.currentData() or Language.AUTO.value
            ),
            tone=self.tone_edit.text(),
            warmth=self.warmth_slider.value(),
            energy=self.energy_slider.value(),
            pace=self.pace_slider.value(),
            pronunciation_find=self.pronunciation_find.text() if enabled else "",
            pronunciation_replace=self.pronunciation_replace.text() if enabled else "",
            seed=self.app_settings.fixed_seed,
            music_path=music_path,
            output_path=Path(self.output_edit.text() or "jingle.mp3"),
            output_format=_enum_value(
                OutputFormat, self.format_combo.currentData() or OutputFormat.MP3.value
            ),
            music_offset_seconds=self.offset_spin.value(),
            intro_seconds=self.intro_spin.value(),
            outro_seconds=self.outro_spin.value(),
            fade_in_seconds=self.fade_in_spin.value(),
            fade_out_seconds=self.fade_out_spin.value(),
            music_gain_db=self.music_gain_spin.value(),
            voice_gain_db=self.voice_gain_spin.value(),
            ducking_db=self.ducking_spin.value(),
        )

    def build_generation_settings(self) -> GenerationSettings:
        settings = self._preview_settings()
        expected_suffix = settings.output_format.extension
        output = settings.output_path
        if output.suffix.lower() != expected_suffix:
            output = output.with_suffix(expected_suffix)
        return replace(settings, output_path=output)

    def _refresh_prompt_preview(self) -> None:
        try:
            instruction = build_voice_instruction(self._preview_settings())
        except (AttributeError, ValueError):
            return
        self.prompt_preview.setPlainText(instruction)

    def _set_default_output(self) -> None:
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.output_edit.setText(str(self.app_settings.output_dir / f"rtai_jingle_{stamp}.mp3"))

    def _format_changed(self) -> None:
        output_format = self.format_combo.currentData()
        if output_format is not None and self.output_edit.text():
            output_format = _enum_value(OutputFormat, output_format)
            self.output_edit.setText(str(Path(self.output_edit.text()).with_suffix(output_format.extension)))

    def _choose_output(self) -> None:
        output_format = _enum_value(
            OutputFormat, self.format_combo.currentData() or OutputFormat.MP3.value
        )
        filter_text = "MP3 audio (*.mp3)" if output_format is OutputFormat.MP3 else "WAV audio (*.wav)"
        selected, _ = QFileDialog.getSaveFileName(
            self, "Save generated jingle", self.output_edit.text(), filter_text
        )
        if selected:
            self.output_edit.setText(selected)

    def _import_music(self) -> None:
        start = str(self.app_settings.last_music_dir or Path.home())
        selected, _ = QFileDialog.getOpenFileName(
            self,
            "Import music",
            start,
            "Audio files (*.mp3 *.wav *.flac *.ogg *.m4a)",
        )
        if not selected:
            return
        try:
            track = self.music_library.import_track(Path(selected))
        except Exception as error:
            QMessageBox.critical(self, "Unable to import music", str(error))
            return
        self._imported_tracks.append(track)
        self.app_settings = replace(self.app_settings, last_music_dir=Path(selected).parent)
        self.settings_store.save(self.app_settings)
        self._populate_music()
        self.music_combo.setCurrentIndex(self.music_combo.count() - 1)

    def _refresh_model_status(self) -> None:
        status = self.model_manager.status(self.app_settings.model_root)
        self.model_status.setText(f"Qwen: {status.message}")
        self.model_status.setProperty("ready", status.state is ModelState.READY)
        self.model_status.style().unpolish(self.model_status)
        self.model_status.style().polish(self.model_status)

    def _offer_model_install(self) -> bool:
        status = self.model_manager.status(self.app_settings.model_root)
        if status.state is ModelState.READY:
            QMessageBox.information(self, "Voice model", f"The Qwen model is ready at:\n{status.path}")
            return True
        dialog = FirstRunModelDialog(self.app_settings.model_root, self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            self.progress_label.setText("Model installation postponed")
            return False
        self.app_settings = replace(self.app_settings, model_root=dialog.selected_root)
        self.settings_store.save(self.app_settings)
        self._start_model_download()
        return False

    def _start_model_download(self) -> None:
        worker = ModelDownloadWorker(self.model_manager, self.app_settings.model_root)
        self._start_worker(worker, "Downloading local Qwen model…", self._model_downloaded)

    def _model_downloaded(self, path: str) -> None:
        self.tts_engine = None
        self.progress_label.setText(f"Voice model ready: {path}")
        self._refresh_model_status()

    def _generate(self) -> None:
        if self._thread is not None:
            return
        status = self.model_manager.status(self.app_settings.model_root)
        if status.state is not ModelState.READY:
            self._offer_model_install()
            return
        settings = self.build_generation_settings()
        errors = settings.validate(require_existing_music=True)
        if settings.output_path.exists():
            errors.append("The output file already exists. Choose a new filename.")
        if errors:
            QMessageBox.warning(self, "Check generation settings", "\n".join(f"• {item}" for item in errors))
            return
        settings.output_path.parent.mkdir(parents=True, exist_ok=True)
        if self.tts_engine is None or self.tts_engine.config.model_path != status.path:
            self.tts_engine = TTSEngine(status.path)
        request = VoiceSynthesisRequest(
            text=build_qwen_text(
                settings.text, settings.pronunciation_find, settings.pronunciation_replace
            ),
            language=settings.language.value,
            instruction=build_voice_instruction(settings),
            seed=settings.seed,
        )
        worker = GenerationWorker(
            self.tts_engine, self.audio_engine, request, settings, settings.output_path
        )
        self._start_worker(worker, "Starting local generation…", self._generation_finished)

    def _start_worker(self, worker, message: str, success_callback) -> None:
        thread = QThread(self)
        worker.moveToThread(thread)
        thread.started.connect(worker.run)
        worker.progress.connect(self._worker_progress)
        worker.finished.connect(success_callback)
        worker.finished.connect(thread.quit)
        worker.failed.connect(self._worker_failed)
        worker.failed.connect(thread.quit)
        worker.cancelled.connect(self._worker_cancelled)
        worker.cancelled.connect(thread.quit)
        thread.finished.connect(worker.deleteLater)
        thread.finished.connect(thread.deleteLater)
        thread.finished.connect(self._worker_stopped)
        self._thread = thread
        self._worker = worker
        self.generate_button.setEnabled(False)
        self.cancel_button.setEnabled(True)
        self.progress_bar.setRange(0, 0)
        self.progress_label.setText(message)
        thread.start()

    def _worker_progress(self, message: str) -> None:
        self.progress_label.setText(message)

    def _worker_failed(self, message: str) -> None:
        self.progress_label.setText("Operation failed")
        QMessageBox.critical(self, "RTAI Jingle could not complete the operation", message)

    def _worker_cancelled(self) -> None:
        self.progress_label.setText("Cancelled safely")

    def _worker_stopped(self) -> None:
        self._thread = None
        self._worker = None
        self.generate_button.setEnabled(True)
        self.cancel_button.setEnabled(False)
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        self._refresh_model_status()
        if self._close_when_stopped:
            self._close_when_stopped = False
            QTimer.singleShot(0, self.close)

    def _generation_finished(self, path: str) -> None:
        self._last_output = Path(path)
        self.progress_label.setText(f"Complete: {self._last_output.name}")
        self.player.setSource(QUrl.fromLocalFile(str(self._last_output)))
        self.play_button.setEnabled(True)
        self.stop_button.setEnabled(True)
        self.reveal_button.setEnabled(True)

    def _cancel_active(self) -> None:
        if self._worker is not None:
            self.progress_label.setText("Cancelling after the current safe step…")
            self._worker.cancel()

    def _reveal_output(self) -> None:
        target = self._last_output.parent if self._last_output else self.app_settings.output_dir
        target.mkdir(parents=True, exist_ok=True)
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(target)))

    def _show_settings(self) -> None:
        dialog = AppSettingsDialog(self.app_settings, self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        old_root = self.app_settings.model_root
        self.app_settings = dialog.result_settings(self.app_settings)
        self.settings_store.save(self.app_settings)
        self.app_settings.output_dir.mkdir(parents=True, exist_ok=True)
        if old_root != self.app_settings.model_root:
            self.tts_engine = None
        self._set_default_output()
        self._refresh_model_status()

    def _show_about(self) -> None:
        AboutDialog(self.music_library, self).exec()

    def closeEvent(self, event) -> None:  # noqa: N802 - Qt override
        if self._worker is not None:
            answer = QMessageBox.question(
                self,
                "Generation is active",
                "Cancel the active operation and close RTAI Jingle?",
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            )
            if answer is not QMessageBox.StandardButton.Yes:
                event.ignore()
                return
            self._worker.cancel()
            self._close_when_stopped = True
            event.ignore()
            return
        event.accept()
