# RTAI Jingle Windows Application — Design Specification

## Product objective

Build a polished, public, English-language Windows desktop application named **RTAI Jingle**. It creates general-purpose narrations, station imaging, promos, podcast intros, announcements, and jingles locally with Qwen3-TTS and FFmpeg. Users can narrate any lawful text for any organization or personal project. They control language, warmth, an open-ended tone direction, spoken copy, music, timing, ducking, fades, mastering, and output format. No text or audio is uploaded to an application server.

The user has authorized non-interactive execution and asked the implementer to make remaining product decisions without further approval gates.

## Target users and platform

- Windows 10/11 x64.
- Radio staff, university broadcasters, podcasters, streamers, and creators who may not know audio engineering.
- CPU operation is supported but may be slow. CUDA is selected automatically when available.
- The application is distributed as a Windows executable, portable ZIP, and installer, with source and release assets on a public GitHub repository.

## Technology choice

Use Python 3.14 and PySide6 for the desktop interface, Qwen3-TTS VoiceDesign for local speech synthesis, FFmpeg/FFprobe for audio processing, PyInstaller for the Windows build, and Inno Setup for the installer. This preserves one implementation language across UI, model inference, and the existing validated imaging engine.

Alternatives considered:

1. **PySide6/Python — selected:** direct Qwen and FFmpeg integration; native-quality widgets; practical Windows packaging.
2. **Tauri plus Python sidecar:** smaller UI runtime but introduces Rust/Node/sidecar lifecycle complexity without improving local model size.
3. **Electron plus Python service:** rapid UI development but high memory use and additional IPC/packaging failure modes.

## Brand and visual design

- Application name: **RTAI Jingle**.
- Use the supplied RTAI and RadioTEDU logos without altering their artwork.
- Visual language: near-black charcoal surfaces, warm white typography, RTAI red accent, restrained borders, generous spacing, rounded controls, accessible focus states.
- The RTAI logo appears in the header and installer. RadioTEDU appears only in the About screen, acknowledgments, and labeled demo examples as the originating broadcast project; it is not a forced application identity.
- Minimum window size 1180×760; responsive resizing; high-DPI support.
- Main composition flow uses one screen with grouped cards instead of a multi-page wizard so experienced users can iterate quickly.

## Main user workflow

1. Launch the application.
2. If the Qwen model is absent, show a consent dialog before downloading anything. Display model name, approximate download/storage requirement, license/source, selected folder, privacy statement, and offline-after-install behavior. Offer **Download**, **Choose folder**, and **Not now**.
3. Enter the words to be spoken.
4. Choose language and optional station-name pronunciation replacement.
5. Set warmth, energy, pace, and an open-ended tone direction.
6. Select a bundled music bed or import MP3/WAV/FLAC/OGG/M4A.
7. Choose a flow preset or edit intro, outro, fade, music level, voice level, ducking, attack, release, and source offset.
8. Choose MP3 or WAV and an output location.
9. Generate in a cancellable background task.
10. Preview the result in the app, reveal it in Explorer, or generate another variation.

## Voice controls

- Language: Auto, English, Turkish, French, German, Spanish, Italian, Portuguese, Russian, Japanese, Korean, and Chinese.
- Warmth: 0–100 slider translated into stable natural-language descriptors.
- Energy: 0–100 slider.
- Pace: 0–100 slider.
- Tone direction: unrestricted text field, e.g. “confident late-night presenter with a subtle smile.”
- Spoken text: multiline editor with character count and validation.
- Custom pronunciation: optional find/replacement pair that starts blank. Help text may illustrate `RadioTEDU` to `Radio Ted You`, but the application never inserts or transforms a brand name unless the user explicitly enables and fills this control.
- Seed: advanced control; randomized or fixed.
- Prompt preview: read-only exact Qwen instruction assembled from the controls.

## Music and timing controls

- Four bundled compact starter beds: Classical, Jazz, Pop, and Rock. They are 30-second excerpts derived from the previously documented Kevin MacLeod CC BY 4.0 sources and retain attribution.
- Users may import supported local audio files. The application warns that users are responsible for rights to imported audio.
- Flow presets:
  - **Balanced Station ID:** 1.5 s intro, voice, 2.5 s music return, 1.5 s fade-out, -15 dB nominal ducking.
  - **Fast Hit:** 0.7 s intro, voice, 1.2 s return, 0.8 s fade-out, -12 dB ducking.
  - **Cinematic:** 2.5 s intro, voice, 3.5 s return, 2.5 s fade-out, -18 dB ducking.
  - **Custom:** exposes all values.
- Source offset, intro length, post-voice outro length, fade-in, fade-out, music gain, voice gain, nominal ducking, attack, and release are editable.
- A custom timeline widget shows intro, speech/ducking, music return, and fade-out phases before rendering.

## Audio-engineering contract

1. Probe the generated voice and chosen music with FFprobe.
2. Loop music when needed, trim from the selected source offset to the calculated program duration, reset timestamps, resample to 48 kHz floating-point stereo, and apply music gain and fades.
3. Process speech with `anlmdn`, high-pass at 75 Hz, low-pass at 16.5 kHz, compression, user voice gain, resampling, stereo conversion, and intro delay.
4. Split conditioned speech into audible and sidechain-key streams.
5. Apply `sidechaincompress` to music using the speech key. Map nominal ducking to compressor ratio at a -24 dB threshold reference; actual reduction remains signal-dependent.
6. Sum music and voice, limit, and write a lossless 24-bit PCM premaster.
7. Analyze loudness and apply a measured second `loudnorm` pass targeting -16 LUFS, LRA 7, and -2 dBTP.
8. Encode MP3 with `libmp3lame` at 320 kbps or WAV as 24-bit PCM, both at 48 kHz stereo.
9. Publish atomically and remove temporary files on success, failure, or cancellation.

The resulting flow is music first, automatic ducking during speech, music recovery after speech, and a final fade-out.

## Model management

- Default model: `Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign`.
- Default storage: `%LOCALAPPDATA%\RTAI Jingle\models`, editable before download.
- Never begin download without user confirmation.
- Use Hugging Face Hub resumable downloads and verify the downloaded snapshot before marking it ready.
- Persist the selected model path and allow removal/redownload from Settings.
- Show model state: Not installed, Downloading, Ready, Error.
- Cancel generation safely. Model download cancellation is best-effort and must leave resumable cache data rather than a falsely ready state.

## Application architecture

- `src/rtai_jingle/app.py`: process entry and high-DPI initialization.
- `src/rtai_jingle/main_window.py`: composition workspace and application orchestration.
- `src/rtai_jingle/widgets.py`: timeline, branded cards, and reusable controls.
- `src/rtai_jingle/domain.py`: typed immutable generation settings and validation.
- `src/rtai_jingle/prompting.py`: deterministic Qwen instruction/text construction.
- `src/rtai_jingle/settings.py`: versioned atomic JSON settings persistence.
- `src/rtai_jingle/model_manager.py`: local model detection and consented download.
- `src/rtai_jingle/tts_engine.py`: lazy Qwen model loading and PCM24 voice output.
- `src/rtai_jingle/audio_engine.py`: FFprobe validation, FFmpeg graph/commands, two-pass mastering, cancellation, and atomic output.
- `src/rtai_jingle/music_library.py`: bundled/imported music discovery and attribution metadata.
- `src/rtai_jingle/workers.py`: Qt background workers and progress/error/cancel signals.
- `src/rtai_jingle/resources.py`: packaged-resource resolution for source and frozen builds.

Core engines do not import PySide6. UI workers adapt engine callbacks to Qt signals, allowing deterministic unit and integration testing.

## Error handling and safety

- Validate text, model readiness, music path, output directory, numeric ranges, free disk space, FFmpeg availability, and media readability before generation.
- Run subprocesses with argument arrays and no shell interpolation.
- Capture concise FFmpeg diagnostics and show actionable messages without stack traces in the main UI.
- Log detailed diagnostics under `%LOCALAPPDATA%\RTAI Jingle\logs` with rotation.
- Never overwrite an output without an explicit replace decision; default to a timestamped filename.
- Keep UI responsive during model download, model loading, synthesis, analysis, and rendering.
- A failure in one stage never publishes a partial final file.

## Public repository and documentation

- Repository name: `rtai-jingle` under the authenticated GitHub account, public visibility.
- English README with screenshots, privacy statement, system requirements, installation, first-run model consent, usage, audio-flow explanation, advanced controls, troubleshooting, development/build commands, licenses, acknowledgments, and six playable/downloadable example MP3 links.
- Example workflow cards for Classical, Jazz, Pop, and Rock settings.
- Include `LICENSE` (MIT for application code), `THIRD_PARTY_NOTICES.md`, `SECURITY.md`, `CONTRIBUTING.md`, and a code of conduct.
- Include six representative RadioTEDU output examples as labeled demonstrations of the general-purpose engine: four English format examples plus French Classical and Jazz.
- GitHub Actions runs tests and builds Windows release artifacts. Tagged releases attach the portable ZIP, installer EXE, checksums, and source archive.

## Test strategy

- Unit tests for prompt construction, station-name replacement, settings migration/atomicity, validation bounds, presets, music discovery, model state, resource paths, sidechain ratio mapping, filtergraph construction, command construction, and output naming.
- FFmpeg integration tests generate synthetic voice/music fixtures, render MP3/WAV, fully decode outputs, and confirm duration, sample rate, channel layout, intro/voice/outro timing, and loudness proximity.
- Qt smoke tests use the offscreen platform and verify launch, control defaults, preset changes, validation, and worker state transitions.
- Packaging smoke test launches the frozen executable with `--self-test` without loading the model.
- Secret scan, license/attribution check, README link check, and release checksum verification before publishing.

## Non-goals for version 1.0

- Cloud inference, accounts, telemetry, and remote project storage.
- Voice cloning or impersonation features.
- Multitrack DAW editing.
- Automatic music copyright clearance.
- Automatic musical key, beat, or high-energy-segment detection.
- Code signing certificate procurement; artifacts are structured so signing can be added later.

## Completion criteria

- Source, tests, documentation, logos, starter beds, and examples are present in the public repository.
- Local development tests and packaged self-test pass.
- Windows executable, portable ZIP, installer, and SHA-256 checksums are produced.
- First-run model consent and local-only privacy behavior are visible and tested.
- A complete jingle can be rendered from a bundled bed after model installation.
- GitHub README renders correctly and links to the six example MP3 files.
