import json
from pathlib import Path

from rtai_jingle.settings import AppSettings, SettingsStore


def test_defaults_use_local_model_and_documents_output(monkeypatch, tmp_path: Path) -> None:
    monkeypatch.setenv("LOCALAPPDATA", str(tmp_path / "local"))
    monkeypatch.setenv("USERPROFILE", str(tmp_path / "user"))
    defaults = AppSettings.defaults()
    assert defaults.model_root == tmp_path / "local" / "RTAI Jingle" / "models"
    assert defaults.output_dir == tmp_path / "user" / "Documents" / "RTAI Jingles"


def test_settings_round_trip_is_atomic(tmp_path: Path) -> None:
    path = tmp_path / "config" / "settings.json"
    store = SettingsStore(path)
    original = AppSettings(
        model_root=tmp_path / "models",
        output_dir=tmp_path / "outputs",
        last_music_dir=tmp_path / "music",
        fixed_seed=42,
    )
    store.save(original)
    assert store.load() == original
    assert not path.with_suffix(".json.tmp").exists()
    payload = json.loads(path.read_text(encoding="utf-8"))
    assert payload["version"] == 1


def test_corrupt_settings_are_quarantined_and_defaults_returned(tmp_path: Path) -> None:
    path = tmp_path / "settings.json"
    path.write_text("not json", encoding="utf-8")
    store = SettingsStore(path)
    loaded = store.load()
    assert loaded == AppSettings.defaults()
    assert not path.exists()
    assert list(tmp_path.glob("settings.corrupt-*.json"))


def test_unknown_future_fields_do_not_break_loading(tmp_path: Path) -> None:
    path = tmp_path / "settings.json"
    path.write_text(
        json.dumps(
            {
                "version": 1,
                "model_root": str(tmp_path / "m"),
                "output_dir": str(tmp_path / "o"),
                "last_music_dir": None,
                "fixed_seed": None,
                "future_field": "ignored",
            }
        ),
        encoding="utf-8",
    )
    assert SettingsStore(path).load().model_root == tmp_path / "m"
