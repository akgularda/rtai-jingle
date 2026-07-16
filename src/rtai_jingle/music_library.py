"""Bundled and user-imported music library metadata."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

from rtai_jingle.resources import resource_path


SUPPORTED_AUDIO_EXTENSIONS = frozenset({".mp3", ".wav", ".flac", ".ogg", ".m4a"})


class MusicLibraryError(RuntimeError):
    pass


@dataclass(frozen=True, slots=True)
class MusicTrack:
    id: str
    title: str
    genre: str
    path: Path
    creator: str
    source_url: str
    license: str
    license_url: str
    attribution: str
    modification: str
    bundled: bool = True


@dataclass(frozen=True, slots=True)
class MusicLibrary:
    tracks: tuple[MusicTrack, ...]

    @classmethod
    def load(cls, manifest_path: Path | None = None) -> "MusicLibrary":
        manifest = Path(manifest_path) if manifest_path else resource_path(
            "assets", "music", "library.json"
        )
        try:
            payload = json.loads(manifest.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as error:
            raise MusicLibraryError(f"Unable to read music library: {error}") from error
        if payload.get("version") != 1 or not isinstance(payload.get("tracks"), list):
            raise MusicLibraryError("Music library manifest has an unsupported schema.")
        base = manifest.parent.resolve()
        tracks: list[MusicTrack] = []
        required = {
            "id",
            "title",
            "genre",
            "file",
            "creator",
            "source_url",
            "license",
            "license_url",
            "attribution",
            "modification",
        }
        for index, item in enumerate(payload["tracks"], 1):
            if not isinstance(item, dict) or not required <= item.keys():
                raise MusicLibraryError(f"Music entry {index} is incomplete.")
            resolved = (base / str(item["file"])).resolve()
            if resolved != base and base not in resolved.parents:
                raise MusicLibraryError("Bundled music files must remain inside the library.")
            if not resolved.is_file():
                raise MusicLibraryError(f"Bundled music file is missing: {resolved.name}")
            if resolved.suffix.lower() not in SUPPORTED_AUDIO_EXTENSIONS:
                raise MusicLibraryError(f"Unsupported bundled music type: {resolved.suffix}")
            tracks.append(
                MusicTrack(
                    id=str(item["id"]),
                    title=str(item["title"]),
                    genre=str(item["genre"]),
                    path=resolved,
                    creator=str(item["creator"]),
                    source_url=str(item["source_url"]),
                    license=str(item["license"]),
                    license_url=str(item["license_url"]),
                    attribution=str(item["attribution"]),
                    modification=str(item["modification"]),
                )
            )
        if not tracks:
            raise MusicLibraryError("Music library contains no tracks.")
        return cls(tuple(tracks))

    @staticmethod
    def import_track(path: Path) -> MusicTrack:
        resolved = Path(path).expanduser().resolve()
        if not resolved.is_file():
            raise MusicLibraryError(f"Imported music file does not exist: {resolved}")
        if resolved.suffix.lower() not in SUPPORTED_AUDIO_EXTENSIONS:
            allowed = ", ".join(sorted(SUPPORTED_AUDIO_EXTENSIONS))
            raise MusicLibraryError(f"Unsupported audio format. Choose one of: {allowed}")
        return MusicTrack(
            id=f"imported:{resolved}",
            title=resolved.stem,
            genre="Imported",
            path=resolved,
            creator="User supplied",
            source_url="",
            license="User responsible",
            license_url="",
            attribution="The user is responsible for rights to imported audio.",
            modification="None by RTAI Jingle before generation",
            bundled=False,
        )

    def attribution_text(self) -> str:
        unique: list[str] = []
        for track in self.tracks:
            if track.attribution not in unique:
                unique.append(track.attribution)
        return "\n".join(unique)

