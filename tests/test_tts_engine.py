from __future__ import annotations

from pathlib import Path
from threading import Event

import numpy as np
import pytest

from rtai_jingle.tts_engine import (
    SynthesisCancelled,
    TTSEngine,
    VoiceSynthesisRequest,
)


class FakeModel:
    def __init__(self, cancel: Event | None = None) -> None:
        self.calls = []
        self.cancel = cancel

    def generate_voice_design(self, **kwargs):
        self.calls.append(kwargs)
        if self.cancel is not None:
            self.cancel.set()
        return [np.zeros(2400, dtype=np.float32)], 24000


def request(seed: int | None = 123) -> VoiceSynthesisRequest:
    return VoiceSynthesisRequest(
        text="Narrate absolutely anything.",
        language="English",
        instruction="Professional adult presenter.",
        seed=seed,
    )


def test_lazy_model_loading_exact_qwen_arguments_and_pcm24_writer(tmp_path: Path) -> None:
    model = FakeModel()
    load_calls = []
    writes = []

    def loader(config):
        load_calls.append(config)
        return model

    def writer(path, audio, sample_rate):
        writes.append((path, len(audio), sample_rate))
        path.write_bytes(b"PCM24")

    engine = TTSEngine(tmp_path / "model", model_loader=loader, wav_writer=writer)
    output = tmp_path / "voice.wav"
    progress = []
    result = engine.synthesize(request(), output, progress.append, Event())
    assert result == output
    assert len(load_calls) == 1
    assert model.calls == [
        {
            "text": "Narrate absolutely anything.",
            "language": "English",
            "instruct": "Professional adult presenter.",
        }
    ]
    assert writes[0][1:] == (2400, 24000)
    assert progress == ["Loading Qwen model", "Synthesizing voice", "Writing voice audio", "Voice ready"]


def test_loaded_model_is_reused(tmp_path: Path) -> None:
    model = FakeModel()
    calls = 0

    def loader(config):
        nonlocal calls
        calls += 1
        return model

    def writer(path, audio, sample_rate):
        path.write_bytes(b"voice")

    engine = TTSEngine(tmp_path / "model", model_loader=loader, wav_writer=writer)
    for index in range(2):
        engine.synthesize(request(index), tmp_path / f"{index}.wav", lambda _: None, Event())
    assert calls == 1
    assert len(model.calls) == 2


def test_cancel_before_loading_does_not_touch_model(tmp_path: Path) -> None:
    called = False

    def loader(config):
        nonlocal called
        called = True

    cancel = Event()
    cancel.set()
    with pytest.raises(SynthesisCancelled):
        TTSEngine(tmp_path / "model", model_loader=loader).synthesize(
            request(), tmp_path / "voice.wav", lambda _: None, cancel
        )
    assert called is False


def test_cancel_after_inference_does_not_publish_voice(tmp_path: Path) -> None:
    cancel = Event()
    model = FakeModel(cancel)
    engine = TTSEngine(
        tmp_path / "model",
        model_loader=lambda config: model,
        wav_writer=lambda path, audio, sr: path.write_bytes(b"voice"),
    )
    output = tmp_path / "voice.wav"
    with pytest.raises(SynthesisCancelled):
        engine.synthesize(request(), output, lambda _: None, cancel)
    assert not output.exists()


def test_empty_model_output_is_rejected(tmp_path: Path) -> None:
    class EmptyModel:
        def generate_voice_design(self, **kwargs):
            return [], 0

    engine = TTSEngine(tmp_path / "model", model_loader=lambda config: EmptyModel())
    with pytest.raises(RuntimeError, match="no usable"):
        engine.synthesize(request(), tmp_path / "voice.wav", lambda _: None, Event())


def test_auto_device_and_dtype_resolution() -> None:
    class Available:
        @staticmethod
        def is_available():
            return True

    class Torch:
        class cuda(Available):
            pass

        class backends:
            class mps:
                @staticmethod
                def is_available():
                    return False

        bfloat16 = "bf16"
        float16 = "f16"
        float32 = "f32"

    assert TTSEngine.resolve_device(Torch, "auto") == "cuda:0"
    assert TTSEngine.resolve_dtype(Torch, "auto", "cuda:0") == "bf16"
    assert TTSEngine.resolve_dtype(Torch, "float32", "cuda:0") == "f32"

