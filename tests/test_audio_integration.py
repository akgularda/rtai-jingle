from __future__ import annotations

import json
import subprocess
from pathlib import Path
from threading import Event

import pytest

from rtai_jingle.audio_engine import AudioEngine
from rtai_jingle.domain import GenerationSettings, Language, OutputFormat


def make_fixture(path: Path, *, frequency: int, duration: float, codec: str) -> None:
    command = [
        "ffmpeg",
        "-hide_banner",
        "-loglevel",
        "error",
        "-y",
        "-f",
        "lavfi",
        "-i",
        f"sine=frequency={frequency}:duration={duration}:sample_rate=48000",
        "-ac",
        "2",
        "-c:a",
        codec,
        str(path),
    ]
    subprocess.run(command, check=True)


def probe(path: Path) -> dict:
    result = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration,bit_rate:stream=codec_name,sample_rate,channels",
            "-of",
            "json",
            str(path),
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    return json.loads(result.stdout)


@pytest.mark.parametrize("output_format", [OutputFormat.MP3, OutputFormat.WAV])
def test_real_render_has_intro_voice_return_and_mastered_output(
    tmp_path: Path, output_format: OutputFormat
) -> None:
    music = tmp_path / "music.mp3"
    voice = tmp_path / "voice.wav"
    output = tmp_path / f"jingle{output_format.extension}"
    make_fixture(music, frequency=220, duration=12, codec="libmp3lame")
    make_fixture(voice, frequency=880, duration=3, codec="pcm_s24le")
    settings = GenerationSettings(
        text="Any narration",
        language=Language.ENGLISH,
        tone="Professional",
        warmth=50,
        energy=50,
        pace=50,
        pronunciation_find="",
        pronunciation_replace="",
        seed=7,
        music_path=music,
        output_path=output,
        output_format=output_format,
        music_offset_seconds=1.0,
        intro_seconds=1.0,
        outro_seconds=2.0,
        fade_in_seconds=0.5,
        fade_out_seconds=1.0,
        music_gain_db=-6.0,
        voice_gain_db=0.0,
        ducking_db=-15.0,
        duck_attack_ms=20.0,
        duck_release_ms=400.0,
    )
    progress = []
    rendered = AudioEngine().render(
        music_path=music,
        voice_path=voice,
        output_path=output,
        settings=settings,
        progress=progress.append,
        cancel_event=Event(),
    )
    assert rendered == output
    assert progress == ["Mixing voice and music", "Analyzing loudness", "Mastering output", "Complete"]
    info = probe(output)
    stream = info["streams"][0]
    assert int(stream["sample_rate"]) == 48000
    assert int(stream["channels"]) == 2
    assert float(info["format"]["duration"]) == pytest.approx(6.0, abs=0.12)
    if output_format is OutputFormat.MP3:
        assert stream["codec_name"] == "mp3"
        assert 319000 <= int(info["format"]["bit_rate"]) <= 321000
    else:
        assert stream["codec_name"] == "pcm_s24le"
    subprocess.run(
        ["ffmpeg", "-v", "error", "-i", str(output), "-f", "null", "-"],
        check=True,
    )


def test_render_refuses_to_overwrite_existing_output(tmp_path: Path) -> None:
    output = tmp_path / "exists.mp3"
    output.write_bytes(b"keep")
    with pytest.raises(FileExistsError):
        AudioEngine().render(
            music_path=tmp_path / "music.mp3",
            voice_path=tmp_path / "voice.wav",
            output_path=output,
            settings=None,
            progress=lambda _: None,
            cancel_event=Event(),
        )
    assert output.read_bytes() == b"keep"
