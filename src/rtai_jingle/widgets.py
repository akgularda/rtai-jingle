"""Small reusable Qt widgets for the RTAI Jingle interface."""

from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QHBoxLayout, QLabel, QSlider, QVBoxLayout, QWidget


class LabeledSlider(QWidget):
    """A horizontal 0–100 slider with a live numeric value."""

    def __init__(self, title: str, value: int, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        title_label = QLabel(title)
        self.value_label = QLabel(str(value))
        self.value_label.setAlignment(Qt.AlignmentFlag.AlignRight)
        self.value_label.setMinimumWidth(30)
        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.slider.setRange(0, 100)
        self.slider.setValue(value)
        self.slider.valueChanged.connect(lambda number: self.value_label.setText(str(number)))

        caption = QHBoxLayout()
        caption.addWidget(title_label)
        caption.addStretch()
        caption.addWidget(self.value_label)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(3)
        layout.addLayout(caption)
        layout.addWidget(self.slider)

    def value(self) -> int:
        return self.slider.value()

    def setValue(self, value: int) -> None:  # noqa: N802 - mirrors Qt API
        self.slider.setValue(value)

    def valueChanged(self):  # noqa: N802 - convenient Qt-style signal accessor
        return self.slider.valueChanged


class MixTimeline(QWidget):
    """Compact visual explanation of intro, narration ducking, and outro."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.intro_seconds = 1.5
        self.outro_seconds = 2.5
        self.ducking_db = -15.0
        self.setMinimumHeight(92)
        self.setToolTip("Music starts, ducks automatically under speech, then returns and fades out.")

    def set_profile(self, intro_seconds: float, outro_seconds: float, ducking_db: float) -> None:
        self.intro_seconds = intro_seconds
        self.outro_seconds = outro_seconds
        self.ducking_db = ducking_db
        self.update()

    def paintEvent(self, event) -> None:  # noqa: N802 - Qt override
        del event
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = self.rect().adjusted(12, 18, -12, -18)
        total = max(self.intro_seconds + self.outro_seconds + 5.0, 1.0)
        intro_width = max(38, int(rect.width() * self.intro_seconds / total))
        outro_width = max(48, int(rect.width() * self.outro_seconds / total))
        voice_start = rect.left() + intro_width
        voice_end = rect.right() - outro_width

        painter.setPen(QPen(QColor("#31363f"), 12, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        painter.drawLine(rect.left(), rect.center().y(), rect.right(), rect.center().y())
        painter.setPen(QPen(QColor("#ed1c24"), 7, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        painter.drawLine(rect.left(), rect.center().y(), voice_start, rect.center().y())
        painter.drawLine(voice_end, rect.center().y(), rect.right(), rect.center().y())
        painter.setPen(QPen(QColor("#8d98a8"), 4, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        painter.drawLine(voice_start, rect.center().y(), voice_end, rect.center().y())

        painter.setPen(QColor("#e8ebef"))
        painter.drawText(rect.left(), rect.top(), "MUSIC IN")
        painter.drawText(voice_start + 8, rect.top(), f"VOICE · DUCK {self.ducking_db:.0f} dB")
        painter.drawText(max(voice_end, rect.right() - 92), rect.bottom() + 14, "MUSIC OUT")

