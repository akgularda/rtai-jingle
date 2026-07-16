# Packaged FFmpeg binaries

Release builds place `ffmpeg.exe` and `ffprobe.exe` in this directory before
running PyInstaller. The executables are intentionally ignored by Git because
each exceeds GitHub's 100 MiB source-file limit. They are bundled only in the
versioned release ZIP and installer.

The exact license for the selected local release binaries is stored in
`FFMPEG_LICENSE.txt`. See the repository-level `THIRD_PARTY_NOTICES.md` for the
build provenance and corresponding-source links.
