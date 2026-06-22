"""
Skooby Shield - Page Historique et rapports
"""
from __future__ import annotations

import os

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QTableWidget,
    QTableWidgetItem, QHeaderView, QAbstractItemView, QFileDialog, QMessageBox,
    QTextEdit, QTabWidget,
)


class HistoryPage(QWidget):
    def __init__(self, app_ctx, parent=None):
        super().__init__(parent)
        self.app_ctx = app_ctx
        self._build_ui()
        self.refresh()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(28, 24, 28, 28)
        root.setSpacing(16)

        title = QLabel("Historique et rapports")
        title.setObjectName("PageTitle")
        root.addWidget(title)

        self.tabs = QTabWidget()
        root.addWidget(self.tabs, stretch=1)

        # ----- Onglet Scans -----
        scans_tab = QWidget()
        scans_layout = QVBoxLayout(scans_tab)
        self.scans_table = QTableWidget(0, 6)
        self.scans_table.setHorizontalHeaderLabels(["Date", "Type", "Duree", "Fichiers", "Menaces", "Rapport"])
        self.scans_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self.scans_table.verticalHeader().hide()
        self.scans_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.scans_table.setSelectionBehavior(QAbstractItemView.SelectRows)
        scans_layout.addWidget(self.scans_table)
        self.tabs.addTab(scans_tab, "Analyses")

        # ----- Onglet Menaces -----
        threats_tab = QWidget()
        threats_layout = QVBoxLayout(threats_tab)
        self.threats_table = QTableWidget(0, 5)
        self.threats_table.setHorizontalHeaderLabels(["Date", "Fichier", "Verdict", "Risque", "Action"])
        self.threats_table.horizontalHeader().setSectionResizeMode(1, QHeaderView.Stretch)
        self.threats_table.verticalHeader().hide()
        self.threats_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        threats_layout.addWidget(self.threats_table)
        self.tabs.addTab(threats_tab, "Menaces detectees")

        # ----- Onglet Rapport -----
        report_tab = QWidget()
        report_layout = QVBoxLayout(report_tab)
        self.report_view = QTextEdit()
        self.report_view.setReadOnly(True)
        self.report_view.setObjectName("MonoLabel")
        self.report_view.setPlaceholderText("Selectionnez une analyse dans l'onglet 'Analyses' pour voir son rapport.")
        report_layout.addWidget(self.report_view)
        export_row = QHBoxLayout()
        self.export_btn = QPushButton("Exporter en JSON")
        self.export_btn.setObjectName("SecondaryButton")
        self.export_btn.clicked.connect(self._export_report)
        self.export_btn.setEnabled(False)
        export_row.addWidget(self.export_btn)
        export_row.addStretch()
        report_layout.addLayout(export_row)
        self.tabs.addTab(report_tab, "Rapport")

        self._selected_scan_id = None

    def refresh(self):
        scans = self.app_ctx.history.recent_scans()
        self.scans_table.setRowCount(0)
        for s in scans:
            row = self.scans_table.rowCount()
            self.scans_table.insertRow(row)
            self.scans_table.setItem(row, 0, QTableWidgetItem(s.started_at))
            self.scans_table.setItem(row, 1, QTableWidgetItem(s.scan_type))
            self.scans_table.setItem(row, 2, QTableWidgetItem(s.duration_human))
            self.scans_table.setItem(row, 3, QTableWidgetItem(f"{s.files_scanned:,}".replace(",", " ")))
            self.scans_table.setItem(row, 4, QTableWidgetItem(str(s.threats_found)))
            view_btn = QPushButton("Voir le rapport")
            view_btn.setObjectName("GhostButton")
            view_btn.setCursor(Qt.PointingHandCursor)
            view_btn.clicked.connect(lambda _, sid=s.id: self._show_report(sid))
            self.scans_table.setCellWidget(row, 5, view_btn)

        threats = self.app_ctx.history.recent_threats()
        self.threats_table.setRowCount(0)
        for t in threats:
            row = self.threats_table.rowCount()
            self.threats_table.insertRow(row)
            self.threats_table.setItem(row, 0, QTableWidgetItem(t.detected_at))
            self.threats_table.setItem(row, 1, QTableWidgetItem(t.file_name))
            self.threats_table.setItem(row, 2, QTableWidgetItem(t.verdict))
            self.threats_table.setItem(row, 3, QTableWidgetItem(f"{t.risk_score}%"))
            self.threats_table.setItem(row, 4, QTableWidgetItem(t.action_taken))

    def _show_report(self, scan_id: int):
        self._selected_scan_id = scan_id
        text = self.app_ctx.history.generate_report_text(scan_id)
        self.report_view.setPlainText(text)
        self.export_btn.setEnabled(True)
        self.tabs.setCurrentIndex(2)

    def _export_report(self):
        if self._selected_scan_id is None:
            return
        path, _ = QFileDialog.getSaveFileName(self, "Exporter le rapport", "rapport_skooby_shield.json", "JSON (*.json)")
        if path:
            self.app_ctx.history.export_report_json(self._selected_scan_id, path)
            QMessageBox.information(self, "Skooby Shield", f"Rapport exporte : {os.path.basename(path)}")
