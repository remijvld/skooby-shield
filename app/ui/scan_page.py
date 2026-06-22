"""
Skooby Shield - Page Analyse (rapide / complete)
"""
from __future__ import annotations

import os

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QProgressBar,
    QTableWidget, QTableWidgetItem, QHeaderView, QFrame, QMessageBox, QAbstractItemView,
)

from .widgets import card, verdict_badge
from .scan_worker import ScanWorker
from app.core.scanner import ScanResult, Verdict


class ScanPage(QWidget):
    def __init__(self, app_ctx, parent=None):
        super().__init__(parent)
        self.app_ctx = app_ctx
        self.worker: ScanWorker | None = None
        self.threats: list[ScanResult] = []
        self.scan_type = "Analyse rapide"
        self._build_ui()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(28, 24, 28, 28)
        root.setSpacing(16)

        self.title_lbl = QLabel("Analyse rapide")
        self.title_lbl.setObjectName("PageTitle")
        root.addWidget(self.title_lbl)

        # ----- Carte de progression -----
        progress_card = card()
        pc_layout = QVBoxLayout(progress_card)
        pc_layout.setContentsMargins(20, 18, 20, 18)
        pc_layout.setSpacing(10)

        self.status_lbl = QLabel("Pret a lancer l'analyse")
        self.status_lbl.setStyleSheet("font-size: 14px; font-weight: 600; color: #f4f7fb; background: transparent;")
        pc_layout.addWidget(self.status_lbl)

        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 0)
        self.progress_bar.setTextVisible(False)
        self.progress_bar.hide()
        pc_layout.addWidget(self.progress_bar)

        self.current_file_lbl = QLabel("")
        self.current_file_lbl.setObjectName("MonoLabel")
        self.current_file_lbl.setStyleSheet("background: transparent;")
        self.current_file_lbl.setWordWrap(True)
        pc_layout.addWidget(self.current_file_lbl)

        counters_row = QHBoxLayout()
        self.files_count_lbl = QLabel("0 fichiers analyses")
        self.files_count_lbl.setObjectName("MutedLabel")
        self.files_count_lbl.setStyleSheet("background: transparent;")
        self.threats_count_lbl = QLabel("0 menaces trouvees")
        self.threats_count_lbl.setObjectName("MutedLabel")
        self.threats_count_lbl.setStyleSheet("background: transparent;")
        counters_row.addWidget(self.files_count_lbl)
        counters_row.addWidget(self.threats_count_lbl)
        counters_row.addStretch()
        pc_layout.addLayout(counters_row)

        btn_row = QHBoxLayout()
        self.start_btn = QPushButton("Lancer l'analyse")
        self.start_btn.setObjectName("PrimaryButton")
        self.start_btn.setCursor(Qt.PointingHandCursor)
        self.start_btn.clicked.connect(self._on_start_clicked)
        self.stop_btn = QPushButton("Arreter")
        self.stop_btn.setObjectName("SecondaryButton")
        self.stop_btn.clicked.connect(self._on_stop_clicked)
        self.stop_btn.hide()
        btn_row.addWidget(self.start_btn)
        btn_row.addWidget(self.stop_btn)
        btn_row.addStretch()
        pc_layout.addLayout(btn_row)

        root.addWidget(progress_card)

        # ----- Tableau des resultats -----
        results_lbl = QLabel("Menaces detectees")
        results_lbl.setObjectName("SectionLabel")
        root.addWidget(results_lbl)

        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["Fichier", "Emplacement", "Verdict", "Action"])
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(3, QHeaderView.ResizeToContents)
        self.table.verticalHeader().hide()
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        root.addWidget(self.table, stretch=1)

        self.empty_lbl = QLabel("Aucune menace pour le moment. Lancez une analyse pour commencer.")
        self.empty_lbl.setObjectName("MutedLabel")
        self.empty_lbl.setAlignment(Qt.AlignCenter)
        root.addWidget(self.empty_lbl)

    def configure(self, scan_type: str, roots: list[str]):
        self.scan_type = scan_type
        self.title_lbl.setText(scan_type)
        self.pending_roots = roots
        self.status_lbl.setText(f"Pret a lancer : {scan_type.lower()}")
        self.current_file_lbl.setText("")
        self.files_count_lbl.setText("0 fichiers analyses")
        self.threats_count_lbl.setText("0 menaces trouvees")
        self.threats = []
        self.table.setRowCount(0)
        self.empty_lbl.show()

    def _on_start_clicked(self):
        if not self.pending_roots:
            QMessageBox.warning(self, "Skooby Shield", "Aucun dossier a analyser. Verifiez vos parametres.")
            return
        self.threats = []
        self.table.setRowCount(0)
        self.start_btn.hide()
        self.stop_btn.show()
        self.progress_bar.show()
        self.empty_lbl.hide()
        self.status_lbl.setText(f"{self.scan_type} en cours...")

        exclusions = set(self.app_ctx.settings.settings.exclusions)
        self.worker = ScanWorker(self.pending_roots, self.app_ctx.threat_db, exclusions)
        self.worker.progress.connect(self._on_progress)
        self.worker.threat_found.connect(self._on_threat_found)
        self.worker.finished_scan.connect(self._on_finished)
        self.worker.start()

    def _on_stop_clicked(self):
        if self.worker:
            self.worker.stop()
        self.status_lbl.setText("Arret de l'analyse...")

    def _on_progress(self, count: int, current_file: str):
        self.files_count_lbl.setText(f"{count:,} fichiers analyses".replace(",", " "))
        short = current_file if len(current_file) < 80 else "..." + current_file[-77:]
        self.current_file_lbl.setText(short)

    def _on_threat_found(self, result: ScanResult):
        self.threats.append(result)
        self.threats_count_lbl.setText(f"{len(self.threats)} menaces trouvees")
        self._add_threat_row(result)
        self.empty_lbl.hide()

    def _add_threat_row(self, result: ScanResult):
        row = self.table.rowCount()
        self.table.insertRow(row)
        self.table.setItem(row, 0, QTableWidgetItem(result.file_name))
        self.table.setItem(row, 1, QTableWidgetItem(os.path.dirname(result.file_path)))
        self.table.setCellWidget(row, 2, verdict_badge(result.verdict.value))

        action_widget = QWidget()
        action_layout = QHBoxLayout(action_widget)
        action_layout.setContentsMargins(4, 2, 4, 2)
        action_layout.setSpacing(6)
        q_btn = QPushButton("Quarantaine")
        q_btn.setObjectName("SecondaryButton")
        q_btn.setCursor(Qt.PointingHandCursor)
        q_btn.clicked.connect(lambda: self._quarantine_result(result, row))
        ignore_btn = QPushButton("Ignorer")
        ignore_btn.setObjectName("GhostButton")
        ignore_btn.clicked.connect(lambda: self._ignore_result(result, row))
        action_layout.addWidget(q_btn)
        action_layout.addWidget(ignore_btn)
        self.table.setCellWidget(row, 3, action_widget)

    def _quarantine_result(self, result: ScanResult, row: int):
        try:
            self.app_ctx.quarantine.quarantine_file(
                result.file_path, result.sha256,
                reason=result.notes[0] if result.notes else "Menace detectee",
                danger_level=result.verdict.value,
            )
            result.action_taken = "quarantaine"
            self.table.setItem(row, 0, QTableWidgetItem(f"{result.file_name}  (en quarantaine)"))
            self.app_ctx.refresh_all()
        except Exception as exc:
            QMessageBox.warning(self, "Skooby Shield", f"Impossible de mettre en quarantaine : {exc}")

    def _ignore_result(self, result: ScanResult, row: int):
        result.action_taken = "ignore"
        self.table.setItem(row, 0, QTableWidgetItem(f"{result.file_name}  (ignore)"))

    def _on_finished(self, duration: float, files_scanned: int, threats: list):
        self.start_btn.show()
        self.stop_btn.hide()
        self.progress_bar.hide()
        self.current_file_lbl.setText("")
        m, s = divmod(int(duration), 60)
        self.status_lbl.setText(f"Analyse terminee en {m}min {s:02d}s" if m else f"Analyse terminee en {s}s")

        threat_dicts = [
            {
                "file_name": t.file_name,
                "file_path": t.file_path,
                "sha256": t.sha256,
                "verdict": t.verdict.value,
                "risk_score": t.risk_score,
                "action_taken": getattr(t, "action_taken", "ignore"),
            }
            for t in threats
        ]
        self.app_ctx.history.record_scan(self.scan_type, duration, files_scanned, threat_dicts)
        self.app_ctx.refresh_all()
        if not threats:
            self.empty_lbl.setText("Aucune menace detectee. Votre systeme est propre.")
            self.empty_lbl.show()
