from pathlib import Path
from threading import Event

import pytest

from rtai_jingle.audio_engine import AudioEngine, LoudnessMeasurement, RenderingCancelled
from rtai_jingle.domain import GenerationSettings, Language, OutputFormat


def settings(tmp_path: Path, **overrides) -> GenerationSettings:
    values = dict(
        text="Narrate anything.",
        language=Language.ENGLISH,
        tone="Professional",
        warmth=60,
        energy=60,
        pace=50,
        pronunciation_find="",
        pronunciation_replace="",
        seed=1,
        music_path=tmp_path / "music.mp3",
        output_path=tmp_path / "output.mp3",
        output_format=OutputFormat.MP3,
        music_offset_seconds=3.0,
        intro_seconds=1.5,
        outro_seconds=2.5,
        fade_in_seconds=1.0,
        fade_out_seconds=1.5,
        music_gain_db=-4.5,
        voice_gain_db=1.0,
        ducking_db=-15.0,
        duck_attack_ms=25.0,
        duck_release_ms=550.0,
    )
    values.update(overrides)
    return GenerationSettings(**values)


@pytest.mark.parametrize(
    ("ducking", "ratio"), [(-18.0, 4.0), (-15.0, 8 / 3), (-12.0, 2.0), (-10.0, 12 / 7)]
)
def test_sidechain_ratio_maps_nominal_target(ducking: float, ratio: float) -> None:
    assert AudioEngine.sidechain_ratio(ducking) == pytest.approx(ratio)


def test_filtergraph_contains_complete_music_voice_and_ducking_flow(tmp_path: Path) -> None:
    graph = AudioEngine().build_filtergraph(settings(tmp_path), voice_duration=4.0)
    assert "atrim=start=3.000:duration=8.000" in graph
    assert "afade=t=in:st=0:d=1.000" in graph
    assert "afade=t=out:st=6.500:d=1.500" in graph
    assert "volume=-4.500dB" in graph
    assert "anlmdn=s=0.0005:p=0.002:r=0.006:o=o" in graph
    assert "highpass=f=75" in graph and "lowpass=f=16500" in graph
    assert "volume=1.000dB" in graph
    assert "adelay=delays=1500:all=1" in graph
    assert "sidechaincompress=threshold=0.063096:ratio=2.667" in graph
    assert "attack=25.0:release=550.0" in graph
    assert "amix=inputs=2:duration=first" in graph
    assert graph.endswith("[premaster]")


def test_pcm_mix_command_loops_music_and_writes_pcm24(tmp_path: Path) -> None:
    command = AudioEngine().build_pcm_mix_command(
        settings(tmp_path), tmp_path / "voice.wav", tmp_path / "premaster.wav", 4.0
    )
    assert command[:4] == ["ffmpeg", "-hide_banner", "-nostdin", "-y"]
    assert "-stream_loop" in command and command[command.index("-stream_loop") + 1] == "-1"
    assert "pcm_s24le" in command
    assert command[-1].endswith("premaster.wav")


def measurement() -> LoudnessMeasurement:
    return LoudnessMeasurement(-20.0, 2.0, -3.0, -30.0, 0.1)


def test_master_command_has_single_high_quality_mp3_encode(tmp_path: Path) -> None:
    command = AudioEngine().build_master_command(
        settings(tmp_path), tmp_path / "mix.wav", tmp_path / "out.mp3", measurement()
    )
    filter_value = command[command.index("-af") + 1]
    assert "measured_I=-20" in filter_value and "linear=true" in filter_value
    assert "libmp3lame" in command
    assert command.count("320k") == 3
    assert "artist=RTAI Jingle" in command


def test_master_command_can_write_pcm24_wav(tmp_path: Path) -> None:
    s = settings(
        tmp_path,
        output_format=OutputFormat.WAV,
        output_path=tmp_path / "out.wav",
    )
    command = AudioEngine().build_master_command(
        s, tmp_path / "mix.wav", tmp_path / "out.wav", measurement()
    )
    assert "pcm_s24le" in command
    assert "libmp3lame" not in command


def test_cancelled_run_terminates_process(tmp_path: Path) -> None:
    class FakeProcess:
        returncode = None

        def __init__(self):
            self.terminated = False

        def poll(self):
            return None

        def terminate(self):
            self.terminated = True
            self.returncode = -1

        def kill(self):
            self.returncode = -9

        def communicate(self, timeout=None):
            return "", ""

    fake = FakeProcess()
    engine = AudioEngine(process_factory=lambda *args, **kwargs: fake)
    cancel = Event()
    cancel.set()
    with pytest.raises(RenderingCancelled):
        engine.run_process(["ffmpeg"], cancel)
    assert fake.terminated

