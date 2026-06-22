"""
Skooby Shield - Page Scanner un fichier
"""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QFileDialog,
    QGridLayout, QMessageBox, QFrame,
)

from .widgets import card, verdict_badge
from .scan_worker import SingleFileScanWorker
from app.core.scanner import ScanResult, Verdict


class DropZone(QFrame):
    def __init__(self, on_file_dropped, parent=None):
        super().__init__(parent)
        self.on_file_dropped = on_file_dropped
        self.setObjectName("Card")
        self.setAcceptDrops(True)
        self.setMinimumHeight(160)
        layout = QVBoxLayout(self)
        layout.setAlignment(Qt.AlignCenter)
        icon = QLabel("\U0001F4C2")
        icon.setAlignment(Qt.AlignCenter)
        icon.setStyleSheet("font-size: 32px; background: transparent;")
        text = QLabel("Glissez un fichier ici, ou cliquez sur Parcourir")
        text.setAlignment(Qt.AlignCenter)
        text.setObjectName("MutedLabel")
        text.setStyleSheet("background: transparent;")
        layout.addWidget(icon)
        layout.addWidget(text)

    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dropEvent(self, event):
        urls = event.mimeData().urls()
        if urls:
            path = urls[0].toLocalFile()
            if path:
                self.on_file_dropped(path)


class FileScannerPage(QWidget):
    def __init__(self, app_ctx, parent=None):
        super().__init__(parent)
        self.app_ctx = app_ctx
        self.worker: SingleFileScanWorker | None = None
        self._build_ui()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(28, 24, 28, 28)
        root.setSpacing(16)

        title = QLabel("Scanner un fichier")
        title.setObjectName("PageTitle")
        root.addWidget(title)

        self.drop_zone = DropZone(self._scan_path)
        root.addWidget(self.drop_zone)

        browse_row = QHBoxLayout()
        browse_btn = QPushButton("Parcourir...")
        browse_btn.setObjectName("PrimaryButton")
        browse_btn.setCursor(Qt.PointingHandCursor)
        browse_btn.clicked.connect(self._browse)
        browse_row.addWidget(browse_btn)
        browse_row.addStretch()
        root.addLayout(browse_row)

        self.status_lbl = QLabel("")
        self.status_lbl.setObjectName("MutedLabel")
        root.addWidget(self.status_lbl)

        # ----- Carte de resultats -----
        self.result_card = card()
        self.result_card.hide()
        rc_layout = QVBoxLayout(self.result_card)
        rc_layout.setContentsMargins(20, 18, 20, 18)
        rc_layout.setSpacing(12)

        header_row = QHBoxLayout()
        self.result_filename_lbl = QLabel("")
        self.result_filename_lbl.setStyleSheet("font-size: 16px; font-weight: 700; color: #f4f7fb; background: transparent;")
        header_row.addWidget(self.result_filename_lbl)
        header_row.addStretch()
        self.result_badge_holder = QHBoxLayout()
        header_row.addLayout(self.result_badge_holder)
        rc_layout.addLayout(header_row)

        self.meta_grid = QGridLayout()
        self.meta_grid.setHorizontalSpacing(28)
        self.meta_grid.setVerticalSpacing(10)
        rc_layout.addLayout(self.meta_grid)

        notes_lbl = QLabel("Observations")
        notes_lbl.setObjectName("SectionLabel")
        rc_layout.addWidget(notes_lbl)
        self.notes_label = QLabel("")
        self.notes_label.setWordWrap(True)
        self.notes_label.setObjectName("MutedLabel")
        rc_layout.addWidget(self.notes_label)

        action_row = QHBoxLayout()
        self.quarantine_btn = QPushButton("Mettre en quarantaine")
        self.quarantine_btn.setObjectName("DangerButton")
        self.quarantine_btn.clicked.connect(self._quarantine_current)
        action_row.addWidget(self.quarantine_btn)
        action_row.addStretch()
        rc_layout.addLayout(action_row)

        root.addWidget(self.result_card)
        root.addStretch()
        self._current_result: ScanResult | None = None

    def _browse(self):
        path, _ = QFileDialog.getOpenFileName(self, "Selectionner un fichier a analyser")
        if path:
            self._scan_path(path)

    def _scan_path(self, path: str):
        self.status_lbl.setText("Analyse en cours...")
        self.result_card.hide()
        self.worker = SingleFileScanWorker(path, self.app_ctx.threat_db)
        self.worker.finished_scan.connect(self._on_result)
        self.worker.error.connect(self._on_error)
        self.worker.start()

    def _on_error(self, message: str):
        self.status_lbl.setText("")
        QMessageBox.warning(self, "Skooby Shield", f"Impossible d'analyser ce fichier : {message}")

    def _clear_grid(self):
        while self.meta_grid.count():
            item = self.meta_grid.takeAt(0)
            w = item.widget()
            if w:
                w.deleteLater()
        while self.result_badge_holder.count():
            item = self.result_badge_holder.takeAt(0)
            w = item.widget()
            if w:
                w.deleteLater()

    def _meta_row(self, row: int, label: str, value: str):
        l = QLabel(label)
        l.setObjectName("MutedLabel")
        v = QLabel(value)
        v.setObjectName("MonoLabel")
        v.setWordWrap(True)
        self.meta_grid.addWidget(l, row, 0)
        self.meta_grid.addWidget(v, row, 1)

    def _on_result(self, result: ScanResult):
        self._current_result = result
        self.status_lbl.setText("")
        self._clear_grid()
        self.result_filename_lbl.setText(result.file_name)
        self.result_badge_holder.addWidget(verdict_badge(result.verdict.value))

        self._meta_row(0, "Emplacement", result.file_path)
        self._meta_row(1, "Taille", result.size_human)
        self._meta_row(2, "Extension", result.extension)
        self._meta_row(3, "Date de creation", result.created)
        self._meta_row(4, "Derniere modification", result.modified)
        self._meta_row(5, "Hash SHA-256", result.sha256)
        self._meta_row(6, "Signature numerique", result.signature_info)
        self._meta_row(7, "Score de risque", f"{result.risk_score}/100")

        if result.notes:
            self.notes_label.setText("\n".join(f"- {n}" for n in result.notes))
        else:
            self.notes_label.setText("Aucune observation particuliere.")

        self.quarantine_btn.setEnabled(result.verdict != Verdict.SAFE)
        self.result_card.show()

        # Enregistre dans l'historique comme une analyse de fichier unique
        threat_dicts = []
        if result.verdict != Verdict.SAFE:
            threat_dicts.append({
                "file_name": result.file_name, "file_path": result.file_path,
                "sha256": result.sha256, "verdict": result.verdict.value,
                "risk_score": result.risk_score, "action_taken": "ignore",
            })
        self.app_ctx.history.record_scan("Scan de fichier", result.scan_duration_ms / 1000.0, 1, threat_dicts)
        self.app_ctx.refresh_all()

    def _quarantine_current(self):
        if not self._current_result:
            return
        try:
            self.app_ctx.quarantine.quarantine_file(
                self._current_result.file_path, self._current_result.sha256,
                reason=self._current_result.notes[0] if self._current_result.notes else "Menace detectee",
                danger_level=self._current_result.verdict.value,
            )
            QMessageBox.information(self, "Skooby Shield", "Fichier mis en quarantaine avec succes.")
            self.quarantine_btn.setEnabled(False)
            self.app_ctx.refresh_all()
        except Exception as exc:
            QMessageBox.warning(self, "Skooby Shield", f"Impossible de mettre en quarantaine : {exc}")
