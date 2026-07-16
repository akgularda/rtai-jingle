import json
from pathlib import Path

import pytest

from rtai_jingle.music_library import MusicLibrary, MusicLibraryError


def write_manifest(root: Path, *, relative_file: str = "bed.mp3") -> Path:
    manifest = root / "assets" / "music" / "library.json"
    manifest.parent.mkdir(parents=True)
    (manifest.parent / "bed.mp3").write_bytes(b"audio")
    manifest.write_text(
        json.dumps(
            {
                "version": 1,
                "tracks": [
                    {
                        "id": "test-bed",
                        "title": "Test Bed",
                        "genre": "Demo",
                        "file": relative_file,
                        "creator": "Test Creator",
                        "source_url": "https://example.com/source",
                        "license": "CC BY 4.0",
                        "license_url": "https://creativecommons.org/licenses/by/4.0/",
                        "attribution": "Test attribution",
                        "modification": "30-second excerpt",
                    }
                ],
            }
        ),
        encoding="utf-8",
    )
    return manifest


def test_loads_valid_bundled_track(tmp_path: Path) -> None:
    library = MusicLibrary.load(write_manifest(tmp_path))
    assert len(library.tracks) == 1
    track = library.tracks[0]
    assert track.title == "Test Bed"
    assert track.path == tmp_path / "assets" / "music" / "bed.mp3"
    assert "Test attribution" in library.attribution_text()


def test_manifest_rejects_missing_audio(tmp_path: Path) -> None:
    manifest = write_manifest(tmp_path)
    (manifest.parent / "bed.mp3").unlink()
    with pytest.raises(MusicLibraryError, match="missing"):
        MusicLibrary.load(manifest)


def test_manifest_rejects_path_escape(tmp_path: Path) -> None:
    manifest = write_manifest(tmp_path, relative_file="../../outside.mp3")
    (tmp_path / "outside.mp3").write_bytes(b"audio")
    with pytest.raises(MusicLibraryError, match="inside"):
        MusicLibrary.load(manifest)


@pytest.mark.parametrize("suffix", [".mp3", ".wav", ".flac", ".ogg", ".m4a"])
def test_import_accepts_supported_audio(tmp_path: Path, suffix: str) -> None:
    path = tmp_path / f"my music{suffix}"
    path.write_bytes(b"audio")
    track = MusicLibrary.import_track(path)
    assert track.path == path.resolve()
    assert track.genre == "Imported"


def test_import_rejects_unsupported_or_missing_file(tmp_path: Path) -> None:
    with pytest.raises(MusicLibraryError):
        MusicLibrary.import_track(tmp_path / "notes.txt")
    missing = tmp_path / "missing.mp3"
    with pytest.raises(MusicLibraryError):
        MusicLibrary.import_track(missing)

