import json
import subprocess
from pathlib import Path

from rtai_jingle.resources import resource_path


def probe(path: Path) -> dict:
    result = subprocess.run(
        [
            "ffprobe",
            "-v",
            "error",
            "-show_entries",
            "format=duration:stream=codec_name,sample_rate,channels",
            "-of",
            "json",
            str(path),
        ],
        check=True,
        capture_output=True,
        text=True,
    )
    return json.loads(result.stdout)


def test_public_audio_assets_are_complete_and_decodable() -> None:
    manifest_path = resource_path("assets", "music", "library.json")
    payload = json.loads(manifest_path.read_text(encoding="utf-8"))
    assert len(payload["tracks"]) == 4
    for item in payload["tracks"]:
        assert item["license"] == "CC BY 4.0"
        path = manifest_path.parent / item["file"]
        info = probe(path)
        assert float(info["format"]["duration"]) >= 29.9
        stream = info["streams"][0]
        assert stream["codec_name"] == "mp3"
        assert int(stream["sample_rate"]) == 48000
        assert int(stream["channels"]) == 2


def test_six_readme_examples_are_present_and_decodable() -> None:
    examples = sorted(resource_path("examples").glob("*.mp3"))
    assert len(examples) == 6
    for example in examples:
        info = probe(example)
        assert float(info["format"]["duration"]) >= 9.9
