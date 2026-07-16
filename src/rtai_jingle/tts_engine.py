"""Lazy, local Qwen3-TTS VoiceDesign inference."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from threading import Event
from typing import Callable, Protocol
from uuid import uuid4


class SynthesisCancelled(RuntimeError):
    pass


@dataclass(frozen=True, slots=True)
class VoiceSynthesisRequest:
    text: str
    language: str
    instruction: str
    seed: int | None = None


@dataclass(frozen=True, slots=True)
class ModelLoadConfig:
    model_path: Path
    device: str = "auto"
    dtype: str = "auto"
    attention_implementation: str = "sdpa"


class VoiceDesignModel(Protocol):
    def generate_voice_design(
        self, *, text: str, language: str, instruct: str
    ) -> tuple[list[object], int]: ...


ModelLoader = Callable[[ModelLoadConfig], VoiceDesignModel]
WavWriter = Callable[[Path, object, int], None]
Progress = Callable[[str], None]


def _default_writer(path: Path, audio: object, sample_rate: int) -> None:
    import soundfile as sf

    sf.write(str(path), audio, sample_rate, format="WAV", subtype="PCM_24")


class TTSEngine:
    def __init__(
        self,
        model_path: Path,
        *,
        device: str = "auto",
        dtype: str = "auto",
        attention_implementation: str = "sdpa",
        model_loader: ModelLoader | None = None,
        wav_writer: WavWriter | None = None,
    ) -> None:
        self.config = ModelLoadConfig(
            Path(model_path), device, dtype, attention_implementation
        )
        self._model_loader = model_loader or self._load_model
        self._wav_writer = wav_writer or _default_writer
        self._model: VoiceDesignModel | None = None

    @staticmethod
    def resolve_device(torch_module: object, configured: str) -> str:
        if configured != "auto":
            return configured
        if torch_module.cuda.is_available():  # type: ignore[attr-defined]
            return "cuda:0"
        mps = getattr(getattr(torch_module, "backends", None), "mps", None)
        if mps is not None and mps.is_available():
            return "mps"
        return "cpu"

    @staticmethod
    def resolve_dtype(torch_module: object, configured: str, device: str) -> object:
        values = {
            "float32": torch_module.float32,  # type: ignore[attr-defined]
            "float16": torch_module.float16,  # type: ignore[attr-defined]
            "bfloat16": torch_module.bfloat16,  # type: ignore[attr-defined]
        }
        if configured == "auto":
            if device.startswith("cuda"):
                return values["bfloat16"]
            if device == "mps":
                return values["float16"]
            return values["float32"]
        if configured not in values:
            raise ValueError(f"Unsupported model dtype: {configured}")
        return values[configured]

    def _load_model(self, config: ModelLoadConfig) -> VoiceDesignModel:
        import torch
        from qwen_tts import Qwen3TTSModel

        device = self.resolve_device(torch, config.device)
        dtype = self.resolve_dtype(torch, config.dtype, device)
        return Qwen3TTSModel.from_pretrained(
            str(config.model_path),
            device_map=device,
            dtype=dtype,
            attn_implementation=config.attention_implementation,
        )

    def _get_model(self, progress: Progress) -> VoiceDesignModel:
        if self._model is None:
            progress("Loading Qwen model")
            self._model = self._model_loader(self.config)
        return self._model

    @staticmethod
    def _set_seed(seed: int | None) -> None:
        if seed is None:
            return
        import torch

        torch.manual_seed(seed)
        if torch.cuda.is_available():
            torch.cuda.manual_seed_all(seed)

    def synthesize(
        self,
        request: VoiceSynthesisRequest,
        output_path: Path,
        progress: Progress,
        cancel_event: Event,
    ) -> Path:
        if cancel_event.is_set():
            raise SynthesisCancelled("Voice synthesis cancelled before loading.")
        if not request.text.strip():
            raise ValueError("Voice text is empty.")
        model = self._get_model(progress)
        if cancel_event.is_set():
            raise SynthesisCancelled("Voice synthesis cancelled.")
        self._set_seed(request.seed)
        progress("Synthesizing voice")
        try:
            wavs, sample_rate = model.generate_voice_design(
                text=request.text,
                language=request.language,
                instruct=request.instruction,
            )
        except Exception as error:
            raise RuntimeError(f"Qwen voice synthesis failed: {error}") from error
        if cancel_event.is_set():
            raise SynthesisCancelled(
                "Voice synthesis cancellation applied after the current model pass."
            )
        if not wavs or sample_rate <= 0:
            raise RuntimeError("Qwen returned no usable voice samples.")
        output = Path(output_path)
        output.parent.mkdir(parents=True, exist_ok=True)
        temporary = output.with_name(f".{output.stem}.{uuid4().hex}.tmp.wav")
        try:
            progress("Writing voice audio")
            self._wav_writer(temporary, wavs[0], int(sample_rate))
            if not temporary.is_file() or temporary.stat().st_size == 0:
                raise RuntimeError("Voice writer produced no usable WAV file.")
            if cancel_event.is_set():
                raise SynthesisCancelled("Voice synthesis cancelled before publication.")
            os.replace(temporary, output)
            progress("Voice ready")
            return output
        finally:
            temporary.unlink(missing_ok=True)

