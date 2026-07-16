# Third-party notices

RTAI Jingle depends on third-party software and separately distributed model
weights. Their licenses remain their own.

## Qwen3-TTS

- Project: <https://github.com/QwenLM/Qwen3-TTS>
- Default model: `Qwen/Qwen3-TTS-12Hz-1.7B-VoiceDesign`
- License: Apache License 2.0 (verify the model card at download time)
- The model is not bundled. The user explicitly approves its download.

## FFmpeg

- Project: <https://ffmpeg.org/>
- Windows release build: `N-121583-g4348bde2d2-win64-gpl`, distributed by the
  yt-dlp FFmpeg package through WinGet.
- License: GNU General Public License version 3 for the selected binary build.
- The complete build license is included as `assets/bin/FFMPEG_LICENSE.txt`.
- Corresponding FFmpeg source and build information are available from
  <https://github.com/yt-dlp/FFmpeg-Builds> and <https://ffmpeg.org/download.html>.
- FFmpeg and FFprobe are separate executables invoked by RTAI Jingle; their GPL
  license does not replace the MIT license of this application's Python source.

## Starter music and examples

Starter beds and example mixes use music by Kevin MacLeod
(<https://incompetech.com>), licensed under Creative Commons Attribution 4.0.
Each asset's title, source, attribution, and modification note are recorded in
`assets/music/library.json` and `examples/README.md`.

## Python dependencies

PySide6, PyTorch, Transformers, QwenTTS, SoundFile, Hugging Face Hub, NumPy,
PyInstaller, and their transitive dependencies retain their respective
licenses. Release builds include the license metadata produced by their
installed distributions.
