"""Prepare compact public starter beds and README examples from verified assets."""

from __future__ import annotations

import argparse
import shutil
import subprocess
from pathlib import Path


BED_SOURCES = {
    "classical-egmont.mp3": "music_pool/classical/00_actual_01_egmont_overture.mp3",
    "jazz-george-street.mp3": "music_pool/jazz/00_actual_01_george_street_shuffle.mp3",
    "pop-happy-alley.mp3": "music_pool/pop/00_actual_01_happy_alley.mp3",
    "rock-big-rock.mp3": "music_pool/rock/00_actual_01_big_rock.mp3",
}

EXAMPLES = (
    "radio_tedu_classical_jingle_01.mp3",
    "radio_tedu_jazz_jingle_01.mp3",
    "radio_tedu_pop_jingle_01.mp3",
    "radio_tedu_rock_jingle_01.mp3",
    "radio_tedu_classical_jingle_fr_01.mp3",
    "radio_tedu_jazz_jingle_fr_01.mp3",
)


def run(command: list[str]) -> None:
    subprocess.run(command, check=True, capture_output=True, text=True)


def prepare(source_root: Path, project_root: Path) -> None:
    music_dir = project_root / "assets" / "music"
    examples_dir = project_root / "examples"
    music_dir.mkdir(parents=True, exist_ok=True)
    examples_dir.mkdir(parents=True, exist_ok=True)
    for output_name, relative_source in BED_SOURCES.items():
        source = source_root / relative_source
        if not source.is_file():
            raise FileNotFoundError(source)
        output = music_dir / output_name
        run(
            [
                "ffmpeg",
                "-hide_banner",
                "-loglevel",
                "error",
                "-y",
                "-ss",
                "10",
                "-t",
                "30",
                "-i",
                str(source),
                "-af",
                "loudnorm=I=-18:LRA=9:TP=-2",
                "-ar",
                "48000",
                "-ac",
                "2",
                "-c:a",
                "libmp3lame",
                "-b:a",
                "192k",
                str(output),
            ]
        )
    for name in EXAMPLES:
        source = source_root / "generated_jingles" / name
        if not source.is_file():
            raise FileNotFoundError(source)
        shutil.copy2(source, examples_dir / name)


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("source_root", type=Path)
    parser.add_argument("project_root", type=Path)
    args = parser.parse_args()
    prepare(args.source_root.resolve(), args.project_root.resolve())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

