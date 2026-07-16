"""Build stable Qwen VoiceDesign text and instructions from UI controls."""

from __future__ import annotations

from rtai_jingle.domain import GenerationSettings


def _bucket(value: int, labels: tuple[str, str, str, str, str]) -> str:
    if not 0 <= value <= 100:
        raise ValueError("Voice control values must be between 0 and 100.")
    return labels[min(value // 20, 4)]


def warmth_descriptor(value: int) -> str:
    return _bucket(
        value,
        (
            "cool and neutral",
            "lightly warm",
            "warm and balanced",
            "rich and warmly resonant",
            "deeply warm and intimate",
        ),
    )


def energy_descriptor(value: int) -> str:
    return _bucket(
        value,
        (
            "restrained energy",
            "relaxed, controlled energy",
            "lively, balanced energy",
            "high, confident energy",
            "maximum high-impact energy",
        ),
    )


def pace_descriptor(value: int) -> str:
    return _bucket(
        value,
        (
            "very slow, spacious pacing",
            "unhurried pacing",
            "natural radio pacing",
            "fast, rhythmic pacing",
            "very fast, punchy pacing",
        ),
    )


def build_qwen_text(text: str, find: str, replacement: str) -> str:
    """Apply only the explicit station-pronunciation replacement."""

    return text.replace(find, replacement) if find else text


def build_voice_instruction(settings: GenerationSettings) -> str:
    tone = settings.tone.strip() or "Clear, confident professional narration"
    components = [
        "Professional adult narrator or presenter with a mature vocal timbre; never childlike.",
        f"Vocal warmth: {warmth_descriptor(settings.warmth)}.",
        f"Energy: {energy_descriptor(settings.energy)}.",
        f"Pace: {pace_descriptor(settings.pace)}.",
        f"Creative direction: {tone}.",
        "Use precise articulation and a polished, production-ready cadence.",
    ]
    if settings.pronunciation_find and settings.pronunciation_replace:
        components.append(
            f"When the copy contains '{settings.pronunciation_find}', pronounce it as "
            f"'{settings.pronunciation_replace}'. Do not spell individual letters unless "
            "the copy explicitly asks for that."
        )
    return " ".join(components)
