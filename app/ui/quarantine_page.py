"""
Skooby Shield - Page Quarantaine
"""
from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QTableWidget,
    QTableWidgetItem, QHeaderView, QAbstractItemView, QMessageBox,
)


class QuarantinePage(QWidget):
    def __init__(self, app_ctx, parent=None):
        super().__init__(parent)
        self.app_ctx = app_ctx
        self._build_ui()
        self.refresh()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(28, 24, 28, 28)
        root.setSpacing(16)

        title = QLabel("Quarantaine")
        title.setObjectName("PageTitle")
        root.addWidget(title)

        subtitle = QLabel("Fichiers isoles. Ils ne peuvent pas s'executer tant qu'ils restent ici.")
        subtitle.setObjectName("PageSubtitle")
        root.addWidget(subtitle)

        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(["Fichier", "Detecte le", "Raison", "Taille", "Actions"])
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        self.table.verticalHeader().hide()
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        root.addWidget(self.table, stretch=1)

        self.empty_lbl = QLabel("Aucun fichier en quarantaine. Tout est propre.")
        self.empty_lbl.setObjectName("MutedLabel")
        self.empty_lbl.setAlignment(Qt.AlignCenter)
        root.addWidget(self.empty_lbl)

    def refresh(self):
        files = self.app_ctx.quarantine.list_files()
        self.table.setRowCount(0)
        self.empty_lbl.setVisible(len(files) == 0)
        for f in files:
            row = self.table.rowCount()
            self.table.insertRow(row)
            self.table.setItem(row, 0, QTableWidgetItem(f.original_name))
            self.table.setItem(row, 1, QTableWidgetItem(f.quarantined_at))
            self.table.setItem(row, 2, QTableWidgetItem(f.reason))
            self.table.setItem(row, 3, QTableWidgetItem(self._human_size(f.size_bytes)))

            action_widget = QWidget()
            action_layout = QHBoxLayout(action_widget)
            action_layout.setContentsMargins(4, 2, 4, 2)
            action_layout.setSpacing(6)
            restore_btn = QPushButton("Restaurer")
            restore_btn.setObjectName("SecondaryButton")
            restore_btn.setCursor(Qt.PointingHandCursor)
            restore_btn.clicked.connect(lambda _, fid=f.id: self._restore(fid))
            delete_btn = QPushButton("Supprimer")
            delete_btn.setObjectName("DangerButton")
            delete_btn.setCursor(Qt.PointingHandCursor)
            delete_btn.clicked.connect(lambda _, fid=f.id, name=f.original_name: self._delete(fid, name))
            action_layout.addWidget(restore_btn)
            action_layout.addWidget(delete_btn)
            self.table.setCellWidget(row, 4, action_widget)

    @staticmethod
    def _human_size(size_bytes: int) -> str:
        size = float(size_bytes)
        for unit in ("o", "Ko", "Mo", "Go"):
            if size < 1024:
                return f"{size:.1f} {unit}"
            size /= 1024
        return f"{size:.1f} To"

    def _restore(self, file_id: str):
        ok = self.app_ctx.quarantine.restore(file_id)
        if ok:
            QMessageBox.information(self, "Skooby Shield", "Fichier restaure a son emplacement d'origine.")
        else:
            QMessageBox.warning(self, "Skooby Shield", "Impossible de restaurer ce fichier.")
        self.refresh()
        self.app_ctx.refresh_all()

    def _delete(self, file_id: str, name: str):
        confirm = QMessageBox.question(
            self, "Skooby Shield",
            f"Supprimer definitivement '{name}' ? Cette action est irreversible.",
            QMessageBox.Yes | QMessageBox.No,
        )
        if confirm == QMessageBox.Yes:
            self.app_ctx.quarantine.delete_permanently(file_id)
            self.refresh()
            self.app_ctx.refresh_all()
