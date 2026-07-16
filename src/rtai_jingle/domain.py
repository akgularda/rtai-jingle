"""Typed, UI-independent domain values for jingle generation."""

from __future__ import annotations

from dataclasses import dataclass
from enum import Enum
from pathlib import Path


class Language(str, Enum):
    AUTO = "Auto"
    ENGLISH = "English"
    TURKISH = "Turkish"
    FRENCH = "French"
    GERMAN = "German"
    SPANISH = "Spanish"
    ITALIAN = "Italian"
    PORTUGUESE = "Portuguese"
    RUSSIAN = "Russian"
    JAPANESE = "Japanese"
    KOREAN = "Korean"
    CHINESE = "Chinese"


class OutputFormat(str, Enum):
    MP3 = "MP3"
    WAV = "WAV"

    @property
    def extension(self) -> str:
        return ".mp3" if self is OutputFormat.MP3 else ".wav"


class MixPreset(str, Enum):
    BALANCED = "Balanced"
    FAST_HIT = "Fast Hit"
    CINEMATIC = "Cinematic"
    CUSTOM = "Custom"


@dataclass(frozen=True, slots=True)
class MixProfile:
    intro_seconds: float
    outro_seconds: float
    fade_in_seconds: float
    fade_out_seconds: float
    ducking_db: float
    duck_attack_ms: float
    duck_release_ms: float


_PRESETS = {
    MixPreset.BALANCED: MixProfile(1.5, 2.5, 1.0, 1.5, -15.0, 25.0, 550.0),
    MixPreset.FAST_HIT: MixProfile(0.7, 1.2, 0.35, 0.8, -12.0, 8.0, 220.0),
    MixPreset.CINEMATIC: MixProfile(2.5, 3.5, 2.0, 2.5, -18.0, 45.0, 900.0),
}


def preset_profile(preset: MixPreset) -> MixProfile:
    """Return a stable profile; Custom begins with Balanced values."""

    return _PRESETS.get(preset, _PRESETS[MixPreset.BALANCED])


@dataclass(frozen=True, slots=True)
class GenerationSettings:
    text: str
    language: Language
    tone: str
    warmth: int
    energy: int
    pace: int
    pronunciation_find: str
    pronunciation_replace: str
    seed: int | None
    music_path: Path
    output_path: Path
    output_format: OutputFormat
    music_offset_seconds: float = 0.0
    intro_seconds: float = 1.5
    outro_seconds: float = 2.5
    fade_in_seconds: float = 1.0
    fade_out_seconds: float = 1.5
    music_gain_db: float = -4.5
    voice_gain_db: float = 0.0
    ducking_db: float = -15.0
    duck_attack_ms: float = 25.0
    duck_release_ms: float = 550.0

    def program_duration(self, voice_duration: float) -> float:
        if voice_duration <= 0:
            raise ValueError("Voice duration must be greater than zero.")
        return self.intro_seconds + voice_duration + self.outro_seconds

    def validate(self, *, require_existing_music: bool = True) -> list[str]:
        errors: list[str] = []
        if not self.text.strip():
            errors.append("Spoken text is required.")
        elif len(self.text) > 5000:
            errors.append("Spoken text must contain at most 5,000 characters.")
        for label, value in (
            ("Warmth", self.warmth),
            ("Energy", self.energy),
            ("Pace", self.pace),
        ):
            if not 0 <= value <= 100:
                errors.append(f"{label} must be between 0 and 100.")
        if self.seed is not None and not 0 <= self.seed <= 2**31 - 1:
            errors.append("Seed must be between 0 and 2,147,483,647.")
        if self.music_offset_seconds < 0:
            errors.append("Music source offset cannot be negative.")
        if self.intro_seconds < 0:
            errors.append("Music intro cannot be negative.")
        if self.outro_seconds <= 0:
            errors.append("Music outro must be greater than zero.")
        if self.fade_in_seconds < 0:
            errors.append("Fade-in cannot be negative.")
        if not 0 <= self.fade_out_seconds <= self.outro_seconds:
            errors.append("Fade-out must fit inside the music outro.")
        if not -60 <= self.music_gain_db <= 12:
            errors.append("Music gain must be between -60 dB and +12 dB.")
        if not -24 <= self.voice_gain_db <= 24:
            errors.append("Voice gain must be between -24 dB and +24 dB.")
        if not -23 <= self.ducking_db <= -1:
            errors.append("Ducking must be between -23 dB and -1 dB.")
        if not 1 <= self.duck_attack_ms <= 2000:
            errors.append("Ducking attack must be between 1 and 2,000 ms.")
        if not 10 <= self.duck_release_ms <= 9000:
            errors.append("Ducking release must be between 10 and 9,000 ms.")
        if require_existing_music and not self.music_path.is_file():
            errors.append(f"Music file does not exist: {self.music_path}")
        if self.output_path.suffix.lower() != self.output_format.extension:
            errors.append(
                f"Output extension must be {self.output_format.extension} for "
                f"{self.output_format.value}."
            )
        try:
            if self.music_path.resolve() == self.output_path.resolve():
                errors.append("Output path must be different from the music source.")
        except OSError:
            pass
        return errors
