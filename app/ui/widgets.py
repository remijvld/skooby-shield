"""
Skooby Shield - Widgets reutilisables
"""
from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import (
    QFrame, QHBoxLayout, QVBoxLayout, QLabel, QPushButton, QGraphicsDropShadowEffect,
    QDialog,
)
from PySide6.QtGui import QColor


def card(object_name: str = "Card") -> QFrame:
    f = QFrame()
    f.setObjectName(object_name)
    return f


def add_shadow(widget, blur=24, alpha=80, color="#2ea3ff", y_offset=0):
    effect = QGraphicsDropShadowEffect()
    effect.setBlurRadius(blur)
    c = QColor(color)
    c.setAlpha(alpha)
    effect.setColor(c)
    effect.setOffset(0, y_offset)
    widget.setGraphicsEffect(effect)


class StatCard(QFrame):
    def __init__(self, label: str, value: str, accent: str = "#2ea3ff", parent=None):
        super().__init__(parent)
        self.setObjectName("Card")
        self.setMinimumHeight(92)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 16, 18, 14)
        layout.setSpacing(4)

        self.value_label = QLabel(value)
        self.value_label.setObjectName("StatCardValue")
        self.value_label.setStyleSheet(f"color: {accent};")

        self.label_label = QLabel(label)
        self.label_label.setObjectName("StatCardLabel")

        layout.addWidget(self.value_label)
        layout.addWidget(self.label_label)
        layout.addStretch()

    def set_value(self, value: str):
        self.value_label.setText(value)


def verdict_badge(verdict_text: str) -> QLabel:
    lbl = QLabel(verdict_text)
    mapping = {
        "Securise": "BadgeSafe",
        "Suspect": "BadgeSuspect",
        "Dangereux": "BadgeDanger",
    }
    lbl.setObjectName(mapping.get(verdict_text, "BadgeSafe"))
    lbl.setAlignment(Qt.AlignCenter)
    return lbl


class ActionTile(QPushButton):
    def __init__(self, icon_emoji: str, title: str, subtitle: str, parent=None):
        super().__init__(parent)
        self.setObjectName("ActionTile")
        self.setMinimumHeight(76)
        self.setCursor(Qt.PointingHandCursor)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(14, 12, 14, 12)
        layout.setSpacing(2)
        top = QHBoxLayout()
        icon_lbl = QLabel(icon_emoji)
        icon_lbl.setStyleSheet("font-size: 18px; background: transparent;")
        title_lbl = QLabel(title)
        title_lbl.setStyleSheet("font-size: 14px; font-weight: 600; color: #f4f7fb; background: transparent;")
        top.addWidget(icon_lbl)
        top.addWidget(title_lbl)
        top.addStretch()
        layout.addLayout(top)
        sub_lbl = QLabel(subtitle)
        sub_lbl.setObjectName("MutedLabel")
        sub_lbl.setStyleSheet("background: transparent;")
        sub_lbl.setWordWrap(True)
        layout.addWidget(sub_lbl)


class RealtimeAlertDialog(QDialog):
    """Fenetre de notification 'activite suspecte detectee' avec actions Quarantaine / Autoriser."""

    quarantine_requested = Signal()
    allow_requested = Signal()

    def __init__(self, program_name: str, details: str, risk_score: int, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Skooby Shield")
        self.setFixedSize(380, 230)
        self.setWindowFlags(Qt.Dialog | Qt.WindowStaysOnTopHint | Qt.FramelessWindowHint)
        self.setObjectName("Card")

        outer = QVBoxLayout(self)
        outer.setContentsMargins(22, 20, 22, 20)
        outer.setSpacing(10)

        header = QHBoxLayout()
        warn = QLabel("\u26A0")
        warn.setStyleSheet("font-size: 20px; color: #ff6b7d; background: transparent;")
        title = QLabel("Skooby Shield")
        title.setStyleSheet("font-size: 15px; font-weight: 700; color: #f4f7fb; background: transparent;")
        header.addWidget(warn)
        header.addWidget(title)
        header.addStretch()
        outer.addLayout(header)

        msg = QLabel("Une activite suspecte a ete detectee.")
        msg.setWordWrap(True)
        msg.setStyleSheet("color: #e8edf5; font-size: 13px; background: transparent;")
        outer.addWidget(msg)

        prog_label = QLabel("Programme :")
        prog_label.setObjectName("MutedLabel")
        prog_label.setStyleSheet("background: transparent;")
        prog_value = QLabel(program_name)
        prog_value.setStyleSheet("color: #f4f7fb; font-weight: 600; font-size: 13px; background: transparent;")
        prog_value.setWordWrap(True)
        outer.addWidget(prog_label)
        outer.addWidget(prog_value)

        if details:
            detail_lbl = QLabel(details)
            detail_lbl.setObjectName("MutedLabel")
            detail_lbl.setStyleSheet("background: transparent;")
            detail_lbl.setWordWrap(True)
            outer.addWidget(detail_lbl)

        risk_lbl = QLabel(f"Niveau de risque : {risk_score}%")
        risk_lbl.setStyleSheet("color: #ff8a96; font-weight: 600; font-size: 12.5px; background: transparent;")
        outer.addWidget(risk_lbl)

        outer.addStretch()
        btn_row = QHBoxLayout()
        quarantine_btn = QPushButton("Mettre en quarantaine")
        quarantine_btn.setObjectName("PrimaryButton")
        allow_btn = QPushButton("Autoriser")
        allow_btn.setObjectName("SecondaryButton")
        quarantine_btn.clicked.connect(self._quarantine)
        allow_btn.clicked.connect(self._allow)
        btn_row.addWidget(allow_btn)
        btn_row.addWidget(quarantine_btn)
        outer.addLayout(btn_row)

        add_shadow(self, blur=40, alpha=140, color="#000000")

    def _quarantine(self):
        self.quarantine_requested.emit()
        self.accept()

    def _allow(self):
        self.allow_requested.emit()
        self.reject()
