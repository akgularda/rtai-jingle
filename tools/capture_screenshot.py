"""Render a deterministic README screenshot without model setup or network access."""

from __future__ import annotations

import os
import sys
from pathlib import Path

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication  # noqa: E402

from rtai_jingle.main_window import MainWindow  # noqa: E402
from rtai_jingle.resources import resource_path  # noqa: E402


def main() -> int:
    app = QApplication(sys.argv)
    stylesheet = resource_path("src", "rtai_jingle", "styles.qss")
    app.setStyleSheet(stylesheet.read_text(encoding="utf-8"))
    window = MainWindow(show_model_prompt=False)
    window.resize(1440, 930)
    window.script_edit.setPlainText(
        "Your story deserves a voice. Create polished narration, automatically mixed "
        "with music — privately, on your own computer."
    )
    window.tone_edit.setText("warm, confident, modern, premium broadcast delivery")
    window.show()
    app.processEvents()
    destination = Path("docs/images/rtai-jingle-main.png")
    destination.parent.mkdir(parents=True, exist_ok=True)
    if not window.grab().save(str(destination), "PNG"):
        return 1
    print(destination.resolve())
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

