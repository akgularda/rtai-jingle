from pathlib import Path

from rtai_jingle.domain import (
    GenerationSettings,
    Language,
    MixPreset,
    OutputFormat,
    preset_profile,
)


def make_settings(tmp_path: Path, **overrides) -> GenerationSettings:
    values = dict(
        text="From Ankara, this is RadioTEDU.",
        language=Language.ENGLISH,
        tone="Confident and polished",
        warmth=65,
        energy=70,
        pace=55,
        pronunciation_find="RadioTEDU",
        pronunciation_replace="Radio Ted You",
        seed=1234,
        music_path=tmp_path / "music.mp3",
        output_path=tmp_path / "jingle.mp3",
        output_format=OutputFormat.MP3,
        music_offset_seconds=10.0,
        intro_seconds=1.5,
        outro_seconds=2.5,
        fade_in_seconds=1.0,
        fade_out_seconds=1.5,
        music_gain_db=-4.5,
        voice_gain_db=0.0,
        ducking_db=-15.0,
        duck_attack_ms=25.0,
        duck_release_ms=550.0,
    )
    values.update(overrides)
    return GenerationSettings(**values)


def test_balanced_fast_and_cinematic_presets_have_expected_flow() -> None:
    balanced = preset_profile(MixPreset.BALANCED)
    assert (balanced.intro_seconds, balanced.outro_seconds, balanced.ducking_db) == (
        1.5,
        2.5,
        -15.0,
    )
    fast = preset_profile(MixPreset.FAST_HIT)
    assert (fast.intro_seconds, fast.outro_seconds, fast.fade_out_seconds) == (
        0.7,
        1.2,
        0.8,
    )
    cinematic = preset_profile(MixPreset.CINEMATIC)
    assert (cinematic.intro_seconds, cinematic.outro_seconds, cinematic.ducking_db) == (
        2.5,
        3.5,
        -18.0,
    )


def test_program_duration_includes_music_intro_voice_and_return(tmp_path: Path) -> None:
    settings = make_settings(tmp_path, intro_seconds=1.25, outro_seconds=2.75)
    assert settings.program_duration(voice_duration=4.5) == 8.5


def test_valid_settings_have_no_errors(tmp_path: Path) -> None:
    settings = make_settings(tmp_path)
    assert settings.validate(require_existing_music=False) == []


def test_validation_reports_actionable_errors(tmp_path: Path) -> None:
    settings = make_settings(
        tmp_path,
        text=" ",
        warmth=101,
        energy=-1,
        pace=150,
        intro_seconds=-1,
        outro_seconds=0,
        fade_out_seconds=3,
        ducking_db=-25,
        duck_attack_ms=0,
        output_path=tmp_path / "wrong.wav",
    )
    errors = " ".join(settings.validate(require_existing_music=True)).lower()
    assert "spoken text" in errors
    assert "warmth" in errors
    assert "energy" in errors
    assert "pace" in errors
    assert "intro" in errors
    assert "outro" in errors
    assert "ducking" in errors
    assert "attack" in errors
    assert "does not exist" in errors
    assert "extension" in errors


def test_all_public_languages_are_available() -> None:
    names = {language.value for language in Language}
    assert {"Auto", "English", "Turkish", "French", "German", "Spanish"} <= names

