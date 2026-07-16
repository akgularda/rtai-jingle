from __future__ import annotations

from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]


def test_pyinstaller_spec_packages_runtime_assets_but_not_model_weights() -> None:
    text = (ROOT / "packaging" / "RTAI-Jingle.spec").read_text(encoding="utf-8")
    assert "assets" in text
    assert "styles.qss" in text
    assert "Qwen3-TTS-12Hz-1.7B-VoiceDesign" not in text
    assert "*.safetensors" not in text


def test_installer_never_downloads_or_bundles_a_model() -> None:
    text = (ROOT / "packaging" / "RTAI-Jingle.iss").read_text(encoding="utf-8")
    lowered = text.lower()
    assert "rtai jingle.exe" in lowered
    assert "safetensors" not in lowered
    assert "huggingface" not in lowered
    assert "download" not in lowered


def test_release_workflow_runs_tests_and_frozen_self_test() -> None:
    text = (ROOT / ".github" / "workflows" / "release.yml").read_text(encoding="utf-8")
    assert "pytest" in text
    assert "--self-test" in text
    assert "RTAI-Jingle-Portable" in text

