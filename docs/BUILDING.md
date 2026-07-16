# Building RTAI Jingle on Windows

## Supported build environment

- Windows 10 or 11, 64-bit
- Python 3.11–3.14 (Python 3.12 is recommended for reproducible releases)
- Git
- Inno Setup 6 for the installer
- FFmpeg and FFprobe for source runs and packaging

The model weights are never packaged.

The official version 1.0 package uses the CPU PyTorch wheel for broad Windows
compatibility. Developers may create a separate GPU build by installing a
compatible CUDA-enabled PyTorch distribution before PyInstaller; such a build
must be tested and identified as a distinct release artifact.

## Create an isolated environment

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e . -r requirements-dev.txt
```

The dependency pins are intentional. In particular, `qwen-tts==0.0.5` requires
`transformers==4.57.3`.

## Test

```powershell
$env:QT_QPA_PLATFORM = "offscreen"
python -m pytest -q
Remove-Item Env:QT_QPA_PLATFORM
python -m rtai_jingle --self-test
```

The suite includes unit tests, Qt smoke tests, and real FFmpeg MP3/WAV renders
that are decoded again for verification.

## Prepare distributable audio tools

Place 64-bit `ffmpeg.exe` and `ffprobe.exe` under `assets\bin`. Confirm that the
license of the selected FFmpeg build is compatible with the way it will be
distributed, and update `THIRD_PARTY_NOTICES.md` when the build source changes.

## Build the portable application

```powershell
.\.venv\Scripts\python.exe tools\build_release.py --portable
```

The script runs PyInstaller in onedir mode, excludes model weights, performs the
frozen `--self-test`, and creates
`dist\RTAI-Jingle-Portable-1.0.0-win64.zip`.

## Build the installer

After installing Inno Setup 6:

```powershell
.\.venv\Scripts\python.exe tools\build_release.py --installer
```

The compiled installer is written to
`dist\RTAI-Jingle-Setup-1.0.0.exe`. The installer adds Start Menu and optional
desktop shortcuts but does not download the Qwen model.

## Release verification

Before tagging a release:

1. Run the complete test suite in the clean virtual environment.
2. Build the portable ZIP and installer from a clean source checkout.
3. Run `RTAI Jingle.exe --self-test` from the frozen directory.
4. Install silently into a temporary directory and rerun `--self-test`.
5. Confirm that first launch shows the model-consent dialog without network activity.
6. Verify a real narration generation on at least one supported GPU or CPU system.
7. Confirm both MP3 and WAV playback and inspect the loudness report.
8. Check every README download and example link.
9. Review bundled binary and music licenses.
10. Sign artifacts where a code-signing certificate is available, then publish checksums.

## GitHub Actions

The workflows in `.github/workflows` run tests on Windows and build release
artifacts for version tags. Model downloads and live synthesis are excluded from
CI; the TTS adapter is tested with deterministic fakes, while the FFmpeg path is
tested with synthetic source audio.
