from pathlib import Path

from rtai_jingle.domain import GenerationSettings, Language, OutputFormat
from rtai_jingle.prompting import (
    build_qwen_text,
    build_voice_instruction,
    energy_descriptor,
    pace_descriptor,
    warmth_descriptor,
)


def settings(tmp_path: Path, **overrides) -> GenerationSettings:
    data = dict(
        text="RadioTEDU. RadioTEDU Jazz.",
        language=Language.ENGLISH,
        tone="Smoky late-night baritone with rhythmic phrasing",
        warmth=85,
        energy=35,
        pace=40,
        pronunciation_find="RadioTEDU",
        pronunciation_replace="Radio Ted You",
        seed=2026,
        music_path=tmp_path / "bed.mp3",
        output_path=tmp_path / "out.mp3",
        output_format=OutputFormat.MP3,
    )
    data.update(overrides)
    return GenerationSettings(**data)


def test_station_name_replacement_is_explicit_and_complete() -> None:
    assert build_qwen_text("RadioTEDU / RadioTEDU", "RadioTEDU", "Radio Ted You") == (
        "Radio Ted You / Radio Ted You"
    )
    assert build_qwen_text("RadioTEDU", "", "anything") == "RadioTEDU"


def test_slider_descriptors_cover_boundaries() -> None:
    assert warmth_descriptor(0) == "cool and neutral"
    assert warmth_descriptor(100) == "deeply warm and intimate"
    assert energy_descriptor(0) == "restrained energy"
    assert energy_descriptor(100) == "maximum high-impact energy"
    assert pace_descriptor(0) == "very slow, spacious pacing"
    assert pace_descriptor(100) == "very fast, punchy pacing"


def test_instruction_contains_adult_timbre_controls_and_open_tone(tmp_path: Path) -> None:
    instruction = build_voice_instruction(settings(tmp_path))
    assert "professional adult narrator or presenter" in instruction.lower()
    assert "never childlike" in instruction.lower()
    assert "deeply warm and intimate" in instruction
    assert "Smoky late-night baritone" in instruction
    assert "RadioTEDU" in instruction and "Radio Ted You" in instruction


def test_blank_tone_still_produces_stable_instruction(tmp_path: Path) -> None:
    instruction = build_voice_instruction(settings(tmp_path, tone="  "))
    assert "clear, confident professional narration" in instruction.lower()
