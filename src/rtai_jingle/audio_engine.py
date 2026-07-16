"""FFmpeg-based music ducking, mixing, and two-pass mastering."""

from __future__ import annotations

import json
import os
import re
import subprocess
import time
from dataclasses import dataclass
from pathlib import Path
from threading import Event
from typing import Callable, Sequence
from uuid import uuid4

from rtai_jingle.domain import GenerationSettings, OutputFormat


OUTPUT_SAMPLE_RATE = 48000
MP3_BITRATE = "320k"
MASTER_LOUDNESS_LUFS = -16
MASTER_TRUE_PEAK_DBTP = -2
SIDECHAIN_THRESHOLD_DB = -24.0
SIDECHAIN_THRESHOLD_LINEAR = 10 ** (SIDECHAIN_THRESHOLD_DB / 20)
MASTER_LIMITER_LINEAR = 10 ** (MASTER_TRUE_PEAK_DBTP / 20)


class AudioEngineError(RuntimeError):
    pass


class MediaProbeError(AudioEngineError):
    pass


class RenderError(AudioEngineError):
    pass


class RenderingCancelled(AudioEngineError):
    pass


@dataclass(frozen=True, slots=True)
class MediaInfo:
    duration: float
    codec: str
    sample_rate: int
    channels: int
    bit_rate: int | None = None


@dataclass(frozen=True, slots=True)
class LoudnessMeasurement:
    input_i: float
    input_lra: float
    input_tp: float
    input_thresh: float
    target_offset: float


@dataclass(frozen=True, slots=True)
class ProcessResult:
    stdout: str
    stderr: str


Progress = Callable[[str], None]


class AudioEngine:
    def __init__(
        self,
        *,
        ffmpeg_bin: str = "ffmpeg",
        ffprobe_bin: str = "ffprobe",
        process_timeout_seconds: float = 300.0,
        process_factory: Callable[..., subprocess.Popen[str]] = subprocess.Popen,
    ) -> None:
        self.ffmpeg_bin = ffmpeg_bin
        self.ffprobe_bin = ffprobe_bin
        self.process_timeout_seconds = process_timeout_seconds
        self._process_factory = process_factory

    @staticmethod
    def sidechain_ratio(ducking_db: float) -> float:
        attenuation = abs(float(ducking_db))
        headroom = abs(SIDECHAIN_THRESHOLD_DB)
        if not 0 < attenuation < headroom:
            raise ValueError("Nominal ducking must be between -23 dB and -1 dB.")
        return 1.0 / (1.0 - attenuation / headroom)

    def run_process(self, command: Sequence[str], cancel_event: Event) -> ProcessResult:
        creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
        try:
            process = self._process_factory(
                list(command),
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
                creationflags=creationflags,
            )
        except OSError as error:
            raise RenderError(f"Unable to start {command[0]}: {error}") from error
        started = time.monotonic()
        while process.poll() is None:
            if cancel_event.is_set():
                process.terminate()
                try:
                    process.communicate(timeout=3)
                except subprocess.TimeoutExpired:
                    process.kill()
                    process.communicate()
                raise RenderingCancelled("Generation cancelled.")
            if time.monotonic() - started > self.process_timeout_seconds:
                process.kill()
                process.communicate()
                raise RenderError(f"{command[0]} timed out.")
            time.sleep(0.05)
        stdout, stderr = process.communicate()
        if process.returncode:
            diagnostic = "\n".join((stderr or "No diagnostic output").splitlines()[-18:])
            raise RenderError(f"{command[0]} failed:\n{diagnostic}")
        return ProcessResult(stdout or "", stderr or "")

    def probe(self, media_path: Path) -> MediaInfo:
        command = [
            self.ffprobe_bin,
            "-v",
            "error",
            "-show_entries",
            "format=duration,bit_rate:stream=codec_name,sample_rate,channels",
            "-of",
            "json",
            str(media_path),
        ]
        try:
            result = subprocess.run(
                command,
                check=True,
                capture_output=True,
                text=True,
                timeout=30,
                creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
            )
            payload = json.loads(result.stdout)
            stream = payload["streams"][0]
            format_info = payload["format"]
            duration = float(format_info["duration"])
            if duration <= 0:
                raise ValueError("non-positive duration")
            return MediaInfo(
                duration=duration,
                codec=str(stream.get("codec_name", "unknown")),
                sample_rate=int(stream.get("sample_rate", 0)),
                channels=int(stream.get("channels", 0)),
                bit_rate=(
                    int(format_info["bit_rate"]) if format_info.get("bit_rate") else None
                ),
            )
        except (
            OSError,
            subprocess.SubprocessError,
            json.JSONDecodeError,
            KeyError,
            IndexError,
            TypeError,
            ValueError,
        ) as error:
            raise MediaProbeError(f"Unable to inspect '{media_path}': {error}") from error

    def build_filtergraph(
        self, settings: GenerationSettings, voice_duration: float
    ) -> str:
        duration = settings.program_duration(voice_duration)
        fade_out_start = duration - settings.fade_out_seconds
        delay_ms = int(round(settings.intro_seconds * 1000))
        ratio = self.sidechain_ratio(settings.ducking_db)
        filters = [
            (
                f"[0:a]atrim=start={settings.music_offset_seconds:.3f}:"
                f"duration={duration:.3f},asetpts=PTS-STARTPTS,"
                f"aresample={OUTPUT_SAMPLE_RATE},"
                "aformat=sample_fmts=fltp:channel_layouts=stereo,"
                f"afade=t=in:st=0:d={settings.fade_in_seconds:.3f},"
                f"afade=t=out:st={fade_out_start:.3f}:d={settings.fade_out_seconds:.3f},"
                f"volume={settings.music_gain_db:.3f}dB[bed]"
            ),
            (
                "[1:a]anlmdn=s=0.0005:p=0.002:r=0.006:o=o,"
                "highpass=f=75,lowpass=f=16500,"
                "acompressor=threshold=0.125:ratio=3:attack=5:release=80:makeup=1.5,"
                f"volume={settings.voice_gain_db:.3f}dB,"
                f"aresample={OUTPUT_SAMPLE_RATE},"
                "aformat=sample_fmts=fltp:channel_layouts=stereo,"
                f"adelay=delays={delay_ms}:all=1,"
                f"apad=whole_dur={duration:.3f},atrim=duration={duration:.3f},"
                "asetpts=PTS-STARTPTS[voice_clean]"
            ),
            "[voice_clean]asplit=2[voice_mix][voice_key]",
            (
                "[bed][voice_key]sidechaincompress="
                f"threshold={SIDECHAIN_THRESHOLD_LINEAR:.6f}:ratio={ratio:.3f}:"
                f"attack={settings.duck_attack_ms:.1f}:"
                f"release={settings.duck_release_ms:.1f}:makeup=1[ducked]"
            ),
            (
                "[ducked][voice_mix]amix=inputs=2:duration=first:normalize=0:"
                f"dropout_transition={settings.outro_seconds:.3f},"
                f"alimiter=limit={MASTER_LIMITER_LINEAR:.6f}:attack=5:release=50:"
                "level=false[premaster]"
            ),
        ]
        return ";".join(filters)

    def build_pcm_mix_command(
        self,
        settings: GenerationSettings,
        voice_path: Path,
        output_path: Path,
        voice_duration: float,
    ) -> list[str]:
        return [
            self.ffmpeg_bin,
            "-hide_banner",
            "-nostdin",
            "-y",
            "-loglevel",
            "error",
            "-stream_loop",
            "-1",
            "-i",
            str(settings.music_path),
            "-i",
            str(voice_path),
            "-filter_complex",
            self.build_filtergraph(settings, voice_duration),
            "-map",
            "[premaster]",
            "-vn",
            "-ar",
            str(OUTPUT_SAMPLE_RATE),
            "-ac",
            "2",
            "-c:a",
            "pcm_s24le",
            "-f",
            "wav",
            str(output_path),
        ]

    @staticmethod
    def parse_loudness(stderr: str) -> LoudnessMeasurement:
        match = re.search(r'\{\s*"input_i"[\s\S]*?\}', stderr)
        if not match:
            raise RenderError("FFmpeg loudness analysis returned no measurement.")
        try:
            payload = json.loads(match.group(0))
            return LoudnessMeasurement(
                input_i=float(payload["input_i"]),
                input_lra=float(payload["input_lra"]),
                input_tp=float(payload["input_tp"]),
                input_thresh=float(payload["input_thresh"]),
                target_offset=float(payload["target_offset"]),
            )
        except (json.JSONDecodeError, KeyError, TypeError, ValueError) as error:
            raise RenderError(f"Invalid loudness measurement: {error}") from error

    def analyze_loudness(
        self, media_path: Path, cancel_event: Event
    ) -> LoudnessMeasurement:
        result = self.run_process(
            [
                self.ffmpeg_bin,
                "-hide_banner",
                "-nostats",
                "-i",
                str(media_path),
                "-af",
                (
                    f"loudnorm=I={MASTER_LOUDNESS_LUFS}:"
                    f"TP={MASTER_TRUE_PEAK_DBTP}:LRA=7:print_format=json"
                ),
                "-f",
                "null",
                "-",
            ],
            cancel_event,
        )
        return self.parse_loudness(result.stderr)

    @staticmethod
    def build_second_pass_filter(measurement: LoudnessMeasurement) -> str:
        return (
            f"loudnorm=I={MASTER_LOUDNESS_LUFS}:TP={MASTER_TRUE_PEAK_DBTP}:LRA=7:"
            f"measured_I={measurement.input_i:g}:"
            f"measured_LRA={measurement.input_lra:g}:"
            f"measured_TP={measurement.input_tp:g}:"
            f"measured_thresh={measurement.input_thresh:g}:"
            f"offset={measurement.target_offset:g}:linear=true,"
            f"alimiter=limit={MASTER_LIMITER_LINEAR:.6f}:attack=5:release=50:level=false"
        )

    def build_master_command(
        self,
        settings: GenerationSettings,
        mix_path: Path,
        output_path: Path,
        measurement: LoudnessMeasurement,
    ) -> list[str]:
        command = [
            self.ffmpeg_bin,
            "-hide_banner",
            "-nostdin",
            "-y",
            "-loglevel",
            "error",
            "-i",
            str(mix_path),
            "-af",
            self.build_second_pass_filter(measurement),
            "-vn",
            "-ar",
            str(OUTPUT_SAMPLE_RATE),
            "-ac",
            "2",
        ]
        if settings.output_format is OutputFormat.MP3:
            command.extend(
                [
                    "-c:a",
                    "libmp3lame",
                    "-b:a",
                    MP3_BITRATE,
                    "-minrate",
                    MP3_BITRATE,
                    "-maxrate",
                    MP3_BITRATE,
                    "-bufsize",
                    "640k",
                    "-write_xing",
                    "0",
                    "-metadata",
                    "title=RTAI Jingle",
                    "-metadata",
                    "artist=RTAI Jingle",
                    "-f",
                    "mp3",
                ]
            )
        else:
            command.extend(["-c:a", "pcm_s24le", "-f", "wav"])
        command.append(str(output_path))
        return command

    def render(
        self,
        *,
        music_path: Path,
        voice_path: Path,
        output_path: Path,
        settings: GenerationSettings | None,
        progress: Progress,
        cancel_event: Event,
    ) -> Path:
        output = Path(output_path)
        if output.exists():
            raise FileExistsError(f"Output already exists: {output}")
        if settings is None:
            raise ValueError("Generation settings are required.")
        if Path(music_path).resolve() != settings.music_path.resolve():
            raise ValueError("Music path does not match generation settings.")
        errors = settings.validate(require_existing_music=True)
        if errors:
            raise ValueError(" ".join(errors))
        voice_info = self.probe(Path(voice_path))
        self.probe(Path(music_path))
        output.parent.mkdir(parents=True, exist_ok=True)
        token = uuid4().hex
        premaster = output.parent / f".{output.stem}.{token}.premaster.wav"
        temporary = output.parent / f".{output.stem}.{token}.tmp{output.suffix}"
        try:
            progress("Mixing voice and music")
            self.run_process(
                self.build_pcm_mix_command(
                    settings, Path(voice_path), premaster, voice_info.duration
                ),
                cancel_event,
            )
            if not premaster.is_file() or premaster.stat().st_size == 0:
                raise RenderError("FFmpeg produced no premaster audio.")
            progress("Analyzing loudness")
            measurement = self.analyze_loudness(premaster, cancel_event)
            progress("Mastering output")
            self.run_process(
                self.build_master_command(settings, premaster, temporary, measurement),
                cancel_event,
            )
            if not temporary.is_file() or temporary.stat().st_size == 0:
                raise RenderError("FFmpeg produced no mastered output.")
            os.replace(temporary, output)
            progress("Complete")
            return output
        finally:
            premaster.unlink(missing_ok=True)
            temporary.unlink(missing_ok=True)
