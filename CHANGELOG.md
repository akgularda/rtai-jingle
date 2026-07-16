# Changelog

All notable changes to RTAI Jingle are documented here.

## 1.0.0 — 2026-07-16

First public Windows release.

### Highlights

- General-purpose narration: the script, brand, tone, language, pronunciation,
  music, and output are all chosen by the user.
- Local Qwen3-TTS VoiceDesign synthesis with no account or cloud narration API.
- Explicit-consent, resumable first-run model setup; model weights are not bundled.
- Adult, non-childlike default voice direction with warmth, energy, pace, and an
  open-ended performance description.
- Four attributed starter music beds plus MP3/WAV/FLAC/OGG/M4A imports.
- FFmpeg denoising, narration compression, true sidechain music ducking, fades,
  limiting, and measured two-pass −16 LUFS mastering.
- 320 kbps MP3 and 24-bit WAV output.
- Responsive Qt worker threads, cancellation, atomic file publication, playback,
  settings, privacy documentation, and six example MP3s.
- Portable ZIP and per-user Inno Setup installer for Windows 10/11 x64.

### Distribution notes

- Version 1.0 packages the broadly compatible CPU PyTorch runtime. Synthesis may
  take several minutes on slower computers.
- The Qwen model is downloaded only after the user explicitly selects
  **Download model**. It requires at least 8 GB of free disk space.
- The initial binaries are not Authenticode-signed. Windows SmartScreen may show
  an unknown-publisher warning; verify downloads against `SHA256SUMS.txt`.
- Bundled FFmpeg/FFprobe and music retain their own licenses; see
  `THIRD_PARTY_NOTICES.md`.
