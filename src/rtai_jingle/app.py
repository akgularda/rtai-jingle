"""Application entry point and frozen-build diagnostics."""

from __future__ import annotations

import argparse
import os
import shutil
import sys
from pathlib import Path

from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

from rtai_jingle.main_window import MainWindow, _binary
from rtai_jingle.music_library import MusicLibrary
from rtai_jingle.resources import resource_path


def self_test() -> list[str]:
    """Return diagnostic errors without loading or downloading the Qwen model."""

    errors: list[str] = []
    for asset in (
        resource_path("assets", "branding", "rtai.png"),
        resource_path("assets", "branding", "radiotedu.png"),
        resource_path("assets", "music", "library.json"),
    ):
        if not asset.is_file():
            errors.append(f"Missing packaged resource: {asset}")
    try:
        library = MusicLibrary.load()
        for track in library.tracks:
            if not track.path.is_file():
                errors.append(f"Missing music asset: {track.path}")
    except Exception as error:
        errors.append(f"Music library error: {error}")
    for binary_name in ("ffmpeg", "ffprobe"):
        resolved = _binary(binary_name)
        if not Path(resolved).is_file() and shutil.which(resolved) is None:
            errors.append(f"Missing audio tool: {binary_name}")
    return errors


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="RTAI Jingle")
    parser.add_argument(
        "--self-test",
        action="store_true",
        help="verify packaged resources and FFmpeg without opening the UI",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    if args.self_test:
        errors = self_test()
        if errors:
            print("RTAI Jingle self-test failed:", file=sys.stderr)
            for error in errors:
                print(f"- {error}", file=sys.stderr)
            return 1
        print("RTAI Jingle self-test passed")
        return 0

    os.environ.setdefault("QT_MEDIA_BACKEND", "windows")
    app = QApplication(sys.argv if argv is None else [sys.argv[0], *argv])
    app.setApplicationName("RTAI Jingle")
    app.setOrganizationName("RTAI")
    app.setWindowIcon(QIcon(str(resource_path("assets", "branding", "rtai.png"))))
    stylesheet = resource_path("src", "rtai_jingle", "styles.qss")
    if stylesheet.is_file():
        app.setStyleSheet(stylesheet.read_text(encoding="utf-8"))
    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())

