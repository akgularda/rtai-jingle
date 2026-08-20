<p align="center">
  <img src="assets/branding/rtai.png" width="330" alt="RTAI logo">
</p>

<h1 align="center">RTAI Jingle</h1>

<p align="center">
  A privacy-first Windows studio for turning any lawful script into polished
  QwenTTS narration mixed automatically over music.
</p>

<p align="center">
  <a href="https://github.com/akgularda/rtai-jingle/releases/latest"><img alt="Latest release" src="https://img.shields.io/github/v/release/akgularda/rtai-jingle"></a>
  <a href="LICENSE"><img alt="MIT License" src="https://img.shields.io/badge/license-MIT-blue.svg"></a>
  <img alt="Windows 10 and 11" src="https://img.shields.io/badge/platform-Windows%2010%20%7C%2011-0078d4">
  <img alt="Local processing" src="https://img.shields.io/badge/voice-local%20QwenTTS-ed1c24">
</p>

![RTAI Jingle main window](docs/images/rtai-jingle-main.png)

RTAI Jingle is for everyone. It does not force a station name, brand, language,
or script. Write your own copy, describe the voice in plain English, select a
built-in royalty-cleared music bed or import audio you are licensed to use, and
let the app engineer the result.

## Download for Windows

- [RTAI Jingle installer](https://github.com/akgularda/rtai-jingle/releases/latest/download/RTAI-Jingle-Setup-1.0.0.exe) — recommended for most people.
- [Portable Windows build](https://github.com/akgularda/rtai-jingle/releases/latest/download/RTAI-Jingle-Portable-1.0.0-win64.zip) — unzip and run without installation.

Windows 10/11 64-bit is supported. The Qwen voice model is intentionally not
bundled with the installer. On first run, the app explains the download, shows
the destination folder, and waits for explicit consent. After the one-time model
setup, voice generation works offline. Version 1.0 release binaries include the
portable CPU runtime; it works without a dedicated GPU, although synthesis can
take several minutes on slower computers.

## What it does

- Narrates arbitrary user-written text with local
  `Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign`.
- Supports automatic language selection plus English, Turkish, French, German,
  Spanish, Italian, Portuguese, Russian, Japanese, Korean, and Chinese.
- Exposes an open-ended tone field and simple warmth, energy, and pace controls.
- Offers optional, blank-by-default pronunciation replacement for names and brands.
- Includes four attributed starter beds: Classical, Jazz, Pop, and Rock.
- Imports MP3, WAV, FLAC, OGG, and M4A music supplied by the user.
- Starts with music, ducks it automatically under the voice, restores it after
  speech, and finishes with a smooth fade-out.
- Denoises and compresses narration, sidechain-compresses the music, performs
  two-pass loudness normalization, and exports 48 kHz stereo MP3 at 320 kbps or
  24-bit WAV.
- Runs without an account, telemetry, or a cloud narration service.

## Four example workflows

### 1. Independent radio station ID

Copy: “Live from the city, independent voices and new music. You are listening
to Northline Radio.” Set tone to `confident, contemporary FM imaging`, choose
Pop, and use the Fast Hit preset.

### 2. Podcast bumper

Copy: “You are listening to The Research Desk. New evidence, clearly explained.”
Set tone to `intimate, intelligent, close-mic podcast host`, reduce Energy, choose
Jazz, and use the Balanced preset.

### 3. University event announcement

Copy: “The spring innovation festival begins Friday at the central auditorium.
Admission is open to everyone.” Select the required language, set tone to
`warm, inclusive, clearly articulated`, choose Classical, and use Cinematic.

### 4. Small-business promo

Copy: “Freshly roasted every morning. Visit Harbor Coffee on Market Street.” Set
tone to `friendly adult commercial voice, bright but natural`, choose a licensed
imported bed, and adjust the intro/outro visually.

## Listen to the included demonstrations

The following files are RadioTEDU demo IDs produced by the same general-purpose
engine. They are examples only; RadioTEDU is not pre-filled anywhere in the app.

| Format | English | French |
|---|---|---|
| Classical | [MP3](examples/radio_tedu_classical_jingle_01.mp3) | [MP3](examples/radio_tedu_classical_jingle_fr_01.mp3) |
| Jazz | [MP3](examples/radio_tedu_jazz_jingle_01.mp3) | [MP3](examples/radio_tedu_jazz_jingle_fr_01.mp3) |
| Pop | [MP3](examples/radio_tedu_pop_jingle_01.mp3) | — |
| Rock | [MP3](examples/radio_tedu_rock_jingle_01.mp3) | — |

All demo music credits are recorded in [examples/README.md](examples/README.md)
and [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md).

## How the mix works

1. QwenTTS creates a high-resolution narration from the script and voice direction.
2. FFmpeg denoises the voice with `anlmdn`, filters it, and applies controlled compression.
3. The music begins alone and fades in.
4. `sidechaincompress` responds to the actual narration waveform, lowering the
   bed during speech and releasing smoothly through pauses.
5. The music returns after the narration and fades out.
6. A measured two-pass master targets −16 LUFS with a −2 dBTP ceiling before MP3
   or WAV encoding.

## Privacy and responsible use

Scripts and generated audio stay on the computer. Network access is used only
when the user explicitly starts the model download from Hugging Face. The app
does not collect analytics. Users must have rights to their scripts, voices,
brands, and imported music, and must not use the software for impersonation,
deception, harassment, or unlawful content. See [Privacy](docs/PRIVACY.md) and
[Security](SECURITY.md).

## Documentation

- [User guide](docs/USER_GUIDE.md)
- [Academic methods, exact prompts, production matrix, and study design](ACADEMIC_METHODS_AND_PROMPTS.md)
- [Build and packaging guide](docs/BUILDING.md)
- [Contributing](CONTRIBUTING.md)
- [Third-party notices](THIRD_PARTY_NOTICES.md)
- [Changelog](CHANGELOG.md)

## Run from source

```powershell
git clone https://github.com/akgularda/rtai-jingle.git
cd rtai-jingle
py -3.12 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -e . -r requirements-dev.txt
python -m rtai_jingle
```

FFmpeg and FFprobe must be on `PATH` for source runs. Release builds bundle both.
Use `python -m rtai_jingle --self-test` to verify resources without loading or
downloading a model.

## Development status

Version 1.0 is designed around deterministic settings, explicit model consent,
atomic output publication, cancellable background work, and automated unit plus
real FFmpeg integration tests. See [BUILDING.md](docs/BUILDING.md) for the exact
test and release commands.

## Credits

<p align="center">
  <img src="assets/branding/radiotedu.png" width="150" alt="RadioTEDU logo">
</p>

RTAI Jingle is an RTAI project. RadioTEDU contributed the original university
radio imaging use case and the optional demo corpus. Bundled starter music is by
Kevin MacLeod and is licensed under CC BY 4.0; exact attribution is embedded in
the application and repository manifest.

Software source is released under the [MIT License](LICENSE). Model weights,
FFmpeg, music, and Python dependencies retain their own licenses.

## Technical architecture

RTAI Jingle is a local desktop audio pipeline. The PySide6 application gathers
the script, voice, pronunciation, and mix choices; QwenTTS renders narration on
the workstation; and FFmpeg combines that narration with user-supplied music and
effects. Intermediate and exported audio remain on the local filesystem unless
the operator deliberately moves them elsewhere.

```mermaid
flowchart LR
    User["Producer"] --> UI["PySide6 desktop UI\nsrc/rtai_jingle/app.py"]
    UI --> Project["Project settings\ntext · voice · timing · levels"]
    Project --> TTS["Local QwenTTS inference"]
    TTS --> Voice["Narration waveform"]
    Media["Music and effects"] --> Mixer["FFmpeg mix pipeline"]
    Voice --> Mixer
    Project --> Mixer
    Mixer --> Preview["Local preview"]
    Mixer --> Export["WAV / release audio"]
```

| Component | Responsibility | Important paths |
| --- | --- | --- |
| Desktop application | Input validation, project state, progress, preview and export | `src/rtai_jingle/app.py`, `src/rtai_jingle/` |
| Speech generation | Local model loading and narration rendering | QwenTTS integration under `src/rtai_jingle/` |
| Audio production | Timing, gain, fades, layering and final encoding | FFmpeg-facing modules and `tools/` |
| Examples and evidence | Reproducible prompts, mixes, methods and sample workflows | `examples/`, `docs/`, `ACADEMIC_METHODS_AND_PROMPTS.md` |
| Quality gates | Unit tests, packaging checks and release automation | `tests/`, `packaging/`, `.github/` |

Model weights, generated speech, source music, and exported masters have
separate licensing and consent requirements; the application does not turn those
inputs into automatically redistributable assets.
