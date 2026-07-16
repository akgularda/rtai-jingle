# RTAI Jingle Windows Application Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans to implement this plan inline. The user explicitly requested no further approval prompts and authorized best-judgment execution.

**Goal:** Deliver and publicly publish an English-language Windows application that creates unrestricted general-purpose narrations and jingles locally with QwenTTS/FFmpeg and user-controlled voice/music flow.

**Architecture:** A PySide6 presentation layer delegates to Qt-independent domain, model, TTS, music, and FFmpeg services. Long-running operations run in cancellable Qt workers. PyInstaller produces a Windows executable without bundling the Qwen model; the application obtains explicit consent before a resumable first-run model download.

**Tech Stack:** Python 3.14, PySide6, Qwen3-TTS, PyTorch, Hugging Face Hub, FFmpeg/FFprobe, pytest, PyInstaller, Inno Setup, GitHub Actions.

## Global constraints

- Project root: `C:\Users\akgul\OneDrive\Desktop\jingle\RTAI-Jingle`.
- All application UI and public documentation are English.
- The application never uploads user text, music, speech, or output.
- Model download never starts without explicit user confirmation.
- Use the supplied RTAI logo as the application identity; use RadioTEDU only in About/acknowledgments and labeled examples.
- Never force RadioTEDU, a station name, or any default script into user narration or output metadata.
- Include four compact attributed starter music beds and six representative output MP3 examples.
- Use MP3 320 kbps or WAV PCM24, 48 kHz stereo, with two-pass loudness normalization.
- Keep core engines independent of PySide6 and fully testable.
- Publish only after local tests, frozen self-test, secret scan, license scan, and artifact checksum verification pass.

---

### Task 1: Project scaffold, dependencies, branding, and repository metadata

**Files:**
- Create: `pyproject.toml`, `requirements.txt`, `requirements-dev.txt`, `.gitignore`
- Create: `src/rtai_jingle/__init__.py`, `src/rtai_jingle/resources.py`
- Create: `assets/branding/rtai.png`, `assets/branding/radiotedu.png`
- Create: `LICENSE`, `THIRD_PARTY_NOTICES.md`, `SECURITY.md`, `CONTRIBUTING.md`, `CODE_OF_CONDUCT.md`
- Test: `tests/test_resources.py`

**Steps:**

- [ ] Copy the supplied logos unchanged and define resource lookup that works from source and `sys._MEIPASS` when frozen.
- [ ] Write a failing resource-path test for source and simulated frozen modes.
- [ ] Install PySide6 and build dependencies, pin the resolved compatible versions, and make the resource tests pass.
- [ ] Initialize Git on `main` and add MIT/third-party notices without committing generated models, caches, build folders, or user outputs.

### Task 2: Typed domain model, presets, prompting, and persistent settings

**Files:**
- Create: `src/rtai_jingle/domain.py`, `src/rtai_jingle/prompting.py`, `src/rtai_jingle/settings.py`
- Test: `tests/test_domain.py`, `tests/test_prompting.py`, `tests/test_settings.py`

**Interfaces:**

- `GenerationSettings.validate() -> list[str]`
- `MixPreset` values: Balanced Station ID, Fast Hit, Cinematic, Custom.
- `build_qwen_text(text, find, replacement) -> str`
- `build_voice_instruction(settings) -> str`
- `SettingsStore.load() -> AppSettings`; `SettingsStore.save(settings) -> None`

**Steps:**

- [ ] Write failing tests for range validation, computed duration, preset values, optional blank-by-default pronunciation replacement, unrestricted narration text, slider-to-language descriptors, seed behavior, default paths, corrupt settings recovery, and atomic JSON persistence.
- [ ] Implement immutable dataclasses/enums and deterministic prompt construction.
- [ ] Implement versioned settings storage under `%APPDATA%\RTAI Jingle` using temporary-file replacement.
- [ ] Run focused tests and then the full suite.

### Task 3: Model consent, state, and resumable download service

**Files:**
- Create: `src/rtai_jingle/model_manager.py`
- Test: `tests/test_model_manager.py`

**Interfaces:**

- `ModelState`: Not installed, Downloading, Ready, Error.
- `ModelManager.status(model_root) -> ModelStatus`
- `ModelManager.required_free_bytes() -> int`
- `ModelManager.download(model_root, progress, cancel_event) -> Path`
- `ModelManager.verify(snapshot_path) -> None`

**Steps:**

- [ ] Write failing tests with a mocked Hugging Face downloader for absent, partial, ready, cancelled, invalid, insufficient-disk, and successful states.
- [ ] Implement state detection and disk-space validation without initiating network work from constructors or status checks.
- [ ] Implement resumable `snapshot_download` for `Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign` and a completion marker written only after verification.
- [ ] Confirm tests prove that download requires an explicit service call from the consented UI action.

### Task 4: Music library, attributed starter beds, and example corpus

**Files:**
- Create: `src/rtai_jingle/music_library.py`, `assets/music/library.json`
- Create: `tools/prepare_audio_assets.py`
- Create: four `assets/music/*.mp3` starter beds
- Create: six `examples/*.mp3` output examples and `examples/README.md`
- Test: `tests/test_music_library.py`, `tests/test_audio_assets.py`

**Steps:**

- [ ] Write failing tests for manifest validation, bundled path resolution, import-format filtering, attribution retrieval, and missing/corrupt files.
- [ ] Extract 30-second 192 kbps starter excerpts from the documented Classical, Jazz, Pop, and Rock CC BY 4.0 sources; preserve title, creator, source URL, modification note, and license in `library.json`.
- [ ] Copy four English format examples plus French Classical and Jazz examples into `examples/`.
- [ ] Implement bundled and imported music discovery and verify every audio file with FFprobe.

### Task 5: FFmpeg audio engine and integration verification

**Files:**
- Create: `src/rtai_jingle/audio_engine.py`
- Test: `tests/test_audio_engine.py`, `tests/test_audio_integration.py`

**Interfaces:**

- `AudioEngine.probe(path) -> MediaInfo`
- `AudioEngine.sidechain_ratio(ducking_db) -> float`
- `AudioEngine.build_filtergraph(settings, voice_duration) -> str`
- `AudioEngine.render(music, voice, output, settings, progress, cancel_event) -> Path`

**Steps:**

- [ ] Write failing unit tests for the intro/voice/outro duration model, fades, music looping, voice delay, `anlmdn`, `sidechaincompress` routing, attack/release, nominal ducking mapping, PCM premaster, two-pass `loudnorm`, MP3/WAV commands, cancellation, and atomic output.
- [ ] Implement process execution with argument arrays, timeout handling, concise diagnostics, and cleanup.
- [ ] Generate synthetic fixtures in tests and render real MP3/WAV integration outputs.
- [ ] Fully decode outputs and assert 48 kHz stereo, expected duration tolerance, audible intro/outro regions, and loudness/peak target proximity.

### Task 6: Local QwenTTS engine and background workers

**Files:**
- Create: `src/rtai_jingle/tts_engine.py`, `src/rtai_jingle/workers.py`
- Test: `tests/test_tts_engine.py`, `tests/test_workers.py`

**Interfaces:**

- `TTSEngine.synthesize(request, output_path, progress, cancel_event) -> Path`
- `GenerationWorker`, `ModelDownloadWorker` with progress, finished, failed, and cancelled Qt signals.

**Steps:**

- [ ] Write failing tests around lazy loading, device/dtype resolution, seed propagation, exact `generate_voice_design` arguments, PCM24 output, cancellation boundaries, and model errors.
- [ ] Implement Qwen loading from the verified local model snapshot and reuse one loaded model per process.
- [ ] Implement workers that keep the UI responsive and never expose raw stack traces to users.
- [ ] Run headless worker tests with fake engines.

### Task 7: Branded PySide6 interface and model-consent flow

**Files:**
- Create: `src/rtai_jingle/widgets.py`, `src/rtai_jingle/main_window.py`, `src/rtai_jingle/app.py`, `src/rtai_jingle/styles.qss`
- Test: `tests/test_ui_smoke.py`

**Steps:**

- [ ] Write offscreen UI tests for application launch, branded header, defaults, language/tone/text controls, preset behavior, custom timing controls, music import, validation, exact prompt preview, model consent, progress/cancel state, output preview, and Settings/About dialogs.
- [ ] Implement the responsive single-window workspace, custom flow timeline, accessible labels/tooltips, and dark RTAI theme.
- [ ] Implement first-run model dialog showing model source, storage estimate, folder chooser, local-only privacy, Download/Not now actions, and no automatic download.
- [ ] Integrate generation workers, QtMultimedia preview, Explorer reveal, diagnostics log, and graceful close/cancel behavior.
- [ ] Add `--self-test` mode that checks packaged resources and FFmpeg without loading/downloading Qwen.

### Task 8: English README, examples, screenshots, and user documentation

**Files:**
- Create: `README.md`, `docs/USER_GUIDE.md`, `docs/PRIVACY.md`, `docs/BUILDING.md`
- Create: `docs/images/main-window.png`, `docs/images/model-consent.png`
- Test: `tests/test_documentation.py`

**Steps:**

- [ ] Write failing documentation checks for required sections, six valid example links, four example workflow cards, logo references, privacy/model-consent statements, licenses, and build commands.
- [ ] Create polished English README sections for features, screenshots, system requirements, installation, first run, quick start, audio flow, advanced controls, examples, troubleshooting, local privacy, licensing, development, and acknowledgments.
- [ ] Add direct links to the six example MP3s and exact Classical/Jazz/Pop/Rock settings used to create them.
- [ ] Capture deterministic screenshots from the application and verify every relative README link.

### Task 9: Windows executable, portable ZIP, installer, and CI

**Files:**
- Create: `packaging/rtai_jingle.spec`, `packaging/installer.iss`, `scripts/build.ps1`, `scripts/verify_release.ps1`
- Create: `.github/workflows/test.yml`, `.github/workflows/release.yml`
- Test: `tests/test_packaging_contract.py`

**Steps:**

- [ ] Write packaging-contract tests for entry point, assets, FFmpeg discovery, version metadata, installer consent/license pages, model exclusion, and artifact names.
- [ ] Build a PyInstaller onedir application and launch `RTAI-Jingle.exe --self-test`.
- [ ] Install Inno Setup through the available Windows package manager and build `RTAI-Jingle-Setup-1.0.0.exe`.
- [ ] Produce `RTAI-Jingle-Portable-1.0.0.zip` and `SHA256SUMS.txt`.
- [ ] Add Windows CI that runs tests and tagged-release packaging.

### Task 10: Final audit and public GitHub release

**Files:**
- Verify all tracked source, docs, examples, assets, and release artifacts.

**Steps:**

- [ ] Run Python compilation, full pytest suite, FFmpeg integration tests, offscreen UI tests, frozen self-test, installer extraction/install smoke check, README link check, secret scan, license/attribution scan, and SHA-256 verification.
- [ ] Review repository status and ensure models, caches, temporary audio, logs, and unrelated source recordings are excluded.
- [ ] Create the public `rtai-jingle` GitHub repository using the authenticated account, push `main`, and verify the rendered README page.
- [ ] Tag `v1.0.0`, create a GitHub release, attach installer/portable/checksum artifacts, and verify public release URLs.
