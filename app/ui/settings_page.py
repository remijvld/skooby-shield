"""
Skooby Shield - Page Parametres (+ outils avances)
"""
from __future__ import annotations

import os

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton, QCheckBox, QListWidget,
    QListWidgetItem, QFileDialog, QTabWidget, QTableWidget, QTableWidgetItem,
    QHeaderView, QAbstractItemView, QMessageBox, QFrame,
)

from .widgets import card
from app.core.processes import list_active_processes
from app.core.network import list_active_connections
from app.core.updater import check_for_updates, APP_VERSION


class SettingsPage(QWidget):
    def __init__(self, app_ctx, parent=None):
        super().__init__(parent)
        self.app_ctx = app_ctx
        self._build_ui()
        self._load_settings()

    def _build_ui(self):
        root = QVBoxLayout(self)
        root.setContentsMargins(28, 24, 28, 28)
        root.setSpacing(16)

        title = QLabel("Parametres")
        title.setObjectName("PageTitle")
        root.addWidget(title)

        self.tabs = QTabWidget()
        root.addWidget(self.tabs, stretch=1)

        self.tabs.addTab(self._build_general_tab(), "General")
        self.tabs.addTab(self._build_folders_tab(), "Dossiers et exclusions")
        self.tabs.addTab(self._build_processes_tab(), "Processus actifs")
        self.tabs.addTab(self._build_network_tab(), "Reseau")
        self.tabs.addTab(self._build_stats_tab(), "Statistiques")
        self.tabs.addTab(self._build_update_tab(), "Mises a jour")

    # ---------------------------------------------------------------- General
    def _build_general_tab(self) -> QWidget:
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setSpacing(14)

        c = card()
        c_layout = QVBoxLayout(c)
        c_layout.setContentsMargins(20, 18, 20, 18)
        c_layout.setSpacing(14)

        self.realtime_checkbox = QCheckBox("Protection en temps reel")
        self.realtime_checkbox.toggled.connect(self._on_realtime_toggled)
        c_layout.addWidget(self.realtime_checkbox)
        hint1 = QLabel("Analyse automatiquement les nouveaux fichiers et surveille les comportements suspects.")
        hint1.setObjectName("MutedLabel")
        hint1.setWordWrap(True)
        c_layout.addWidget(hint1)

        self.startup_checkbox = QCheckBox("Lancer Skooby Shield au demarrage de Windows")
        self.startup_checkbox.toggled.connect(self._on_startup_toggled)
        c_layout.addWidget(self.startup_checkbox)

        self.notifications_checkbox = QCheckBox("Afficher les notifications de menaces")
        self.notifications_checkbox.toggled.connect(self._on_notifications_toggled)
        c_layout.addWidget(self.notifications_checkbox)

        self.auto_quarantine_checkbox = QCheckBox("Mettre automatiquement en quarantaine les menaces critiques")
        self.auto_quarantine_checkbox.toggled.connect(self._on_auto_quarantine_toggled)
        c_layout.addWidget(self.auto_quarantine_checkbox)

        layout.addWidget(c)
        layout.addStretch()
        return tab

    # ---------------------------------------------------------------- Folders
    def _build_folders_tab(self) -> QWidget:
        tab = QWidget()
        layout = QHBoxLayout(tab)
        layout.setSpacing(16)

        folders_card = card()
        fc_layout = QVBoxLayout(folders_card)
        fc_layout.setContentsMargins(18, 16, 18, 16)
        fc_layout.addWidget(self._section_title("Dossiers a analyser"))
        self.folders_list = QListWidget()
        fc_layout.addWidget(self.folders_list)
        folders_btn_row = QHBoxLayout()
        add_folder_btn = QPushButton("Ajouter...")
        add_folder_btn.setObjectName("SecondaryButton")
        add_folder_btn.clicked.connect(self._add_folder)
        remove_folder_btn = QPushButton("Retirer")
        remove_folder_btn.setObjectName("GhostButton")
        remove_folder_btn.clicked.connect(self._remove_selected_folder)
        folders_btn_row.addWidget(add_folder_btn)
        folders_btn_row.addWidget(remove_folder_btn)
        folders_btn_row.addStretch()
        fc_layout.addLayout(folders_btn_row)

        exclusions_card = card()
        ec_layout = QVBoxLayout(exclusions_card)
        ec_layout.setContentsMargins(18, 16, 18, 16)
        ec_layout.addWidget(self._section_title("Exclusions"))
        ec_hint = QLabel("Les fichiers et dossiers exclus ne seront jamais analyses.")
        ec_hint.setObjectName("MutedLabel")
        ec_layout.addWidget(ec_hint)
        self.exclusions_list = QListWidget()
        ec_layout.addWidget(self.exclusions_list)
        excl_btn_row = QHBoxLayout()
        add_excl_btn = QPushButton("Ajouter...")
        add_excl_btn.setObjectName("SecondaryButton")
        add_excl_btn.clicked.connect(self._add_exclusion)
        remove_excl_btn = QPushButton("Retirer")
        remove_excl_btn.setObjectName("GhostButton")
        remove_excl_btn.clicked.connect(self._remove_selected_exclusion)
        excl_btn_row.addWidget(add_excl_btn)
        excl_btn_row.addWidget(remove_excl_btn)
        excl_btn_row.addStretch()
        ec_layout.addLayout(excl_btn_row)

        layout.addWidget(folders_card)
        layout.addWidget(exclusions_card)
        return tab

    # ---------------------------------------------------------------- Processes
    def _build_processes_tab(self) -> QWidget:
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setSpacing(10)
        header = QHBoxLayout()
        header.addWidget(self._section_title("Processus actifs"))
        header.addStretch()
        refresh_btn = QPushButton("Actualiser")
        refresh_btn.setObjectName("SecondaryButton")
        refresh_btn.clicked.connect(self._refresh_processes)
        header.addWidget(refresh_btn)
        layout.addLayout(header)

        self.processes_table = QTableWidget(0, 5)
        self.processes_table.setHorizontalHeaderLabels(["PID", "Nom", "Chemin", "Memoire", "Statut"])
        self.processes_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        self.processes_table.verticalHeader().hide()
        self.processes_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        layout.addWidget(self.processes_table)
        return tab

    def _refresh_processes(self):
        procs = list_active_processes()
        self.processes_table.setRowCount(0)
        for p in procs[:200]:
            row = self.processes_table.rowCount()
            self.processes_table.insertRow(row)
            self.processes_table.setItem(row, 0, QTableWidgetItem(str(p.pid)))
            self.processes_table.setItem(row, 1, QTableWidgetItem(p.name))
            self.processes_table.setItem(row, 2, QTableWidgetItem(p.exe_path))
            self.processes_table.setItem(row, 3, QTableWidgetItem(f"{p.memory_mb} Mo"))
            status = QTableWidgetItem("Connu" if p.is_known else "Inconnu")
            self.processes_table.setItem(row, 4, status)

    # ---------------------------------------------------------------- Network
    def _build_network_tab(self) -> QWidget:
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setSpacing(10)
        header = QHBoxLayout()
        header.addWidget(self._section_title("Connexions reseau actives"))
        header.addStretch()
        refresh_btn = QPushButton("Actualiser")
        refresh_btn.setObjectName("SecondaryButton")
        refresh_btn.clicked.connect(self._refresh_network)
        header.addWidget(refresh_btn)
        layout.addLayout(header)

        self.network_table = QTableWidget(0, 4)
        self.network_table.setHorizontalHeaderLabels(["Processus", "Local", "Distant", "Etat"])
        self.network_table.horizontalHeader().setSectionResizeMode(2, QHeaderView.Stretch)
        self.network_table.verticalHeader().hide()
        self.network_table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        layout.addWidget(self.network_table)
        return tab

    def _refresh_network(self):
        conns = list_active_connections()
        self.network_table.setRowCount(0)
        for c in conns[:200]:
            row = self.network_table.rowCount()
            self.network_table.insertRow(row)
            self.network_table.setItem(row, 0, QTableWidgetItem(c.process_name))
            self.network_table.setItem(row, 1, QTableWidgetItem(c.local_address))
            item_remote = QTableWidgetItem(c.remote_address + ("  \u26A0" if c.is_suspicious else ""))
            self.network_table.setItem(row, 2, item_remote)
            self.network_table.setItem(row, 3, QTableWidgetItem(c.status))

    # ---------------------------------------------------------------- Stats
    def _build_stats_tab(self) -> QWidget:
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setSpacing(14)
        c = card()
        c_layout = QVBoxLayout(c)
        c_layout.setContentsMargins(20, 18, 20, 18)
        c_layout.setSpacing(10)
        self.stats_labels = {}
        for key, label in [
            ("total_scans", "Analyses effectuees"),
            ("total_files", "Fichiers analyses au total"),
            ("total_threats", "Menaces detectees au total"),
            ("quarantine_count", "Fichiers actuellement en quarantaine"),
            ("threat_db_count", "Signatures dans la base de menaces"),
        ]:
            row = QHBoxLayout()
            l = QLabel(label)
            l.setObjectName("MutedLabel")
            v = QLabel("0")
            v.setStyleSheet("font-weight: 700; color: #f4f7fb;")
            row.addWidget(l)
            row.addStretch()
            row.addWidget(v)
            c_layout.addLayout(row)
            self.stats_labels[key] = v
        layout.addWidget(c)
        layout.addStretch()
        return tab

    def refresh_stats(self):
        h = self.app_ctx.history
        self.stats_labels["total_scans"].setText(str(len(h.recent_scans(limit=10_000))))
        self.stats_labels["total_files"].setText(f"{h.total_files_scanned():,}".replace(",", " "))
        self.stats_labels["total_threats"].setText(str(h.total_threats_found()))
        self.stats_labels["quarantine_count"].setText(str(self.app_ctx.quarantine.count()))
        self.stats_labels["threat_db_count"].setText(str(self.app_ctx.threat_db.count()))

    # ---------------------------------------------------------------- Updates
    def _build_update_tab(self) -> QWidget:
        tab = QWidget()
        layout = QVBoxLayout(tab)
        layout.setSpacing(14)
        c = card()
        c_layout = QVBoxLayout(c)
        c_layout.setContentsMargins(20, 18, 20, 18)
        c_layout.setSpacing(10)
        version_lbl = QLabel(f"Version actuelle : {APP_VERSION}")
        version_lbl.setStyleSheet("font-weight: 600; color: #f4f7fb;")
        c_layout.addWidget(version_lbl)
        self.update_status_lbl = QLabel("Cliquez sur le bouton pour verifier les mises a jour.")
        self.update_status_lbl.setObjectName("MutedLabel")
        c_layout.addWidget(self.update_status_lbl)
        check_btn = QPushButton("Verifier les mises a jour")
        check_btn.setObjectName("PrimaryButton")
        check_btn.clicked.connect(self._check_updates)
        c_layout.addWidget(check_btn, alignment=Qt.AlignLeft)
        layout.addWidget(c)
        layout.addStretch()
        return tab

    def _check_updates(self):
        result = check_for_updates()
        if result.update_available:
            self.update_status_lbl.setText(f"Une nouvelle version est disponible : {result.latest_version}")
        else:
            self.update_status_lbl.setText("Skooby Shield est a jour.")

    # ---------------------------------------------------------------- Helpers
    @staticmethod
    def _section_title(text: str) -> QLabel:
        l = QLabel(text)
        l.setObjectName("SectionLabel")
        return l

    def _load_settings(self):
        s = self.app_ctx.settings.settings
        self.realtime_checkbox.setChecked(s.realtime_protection_enabled)
        self.startup_checkbox.setChecked(s.launch_at_startup)
        self.notifications_checkbox.setChecked(s.notifications_enabled)
        self.auto_quarantine_checkbox.setChecked(s.auto_quarantine_critical)
        self.folders_list.clear()
        for folder in s.scan_folders:
            self.folders_list.addItem(QListWidgetItem(folder))
        self.exclusions_list.clear()
        for excl in s.exclusions:
            self.exclusions_list.addItem(QListWidgetItem(excl))
        self.refresh_stats()

    def _on_realtime_toggled(self, checked: bool):
        self.app_ctx.settings.update(realtime_protection_enabled=checked)
        self.app_ctx.set_realtime_protection(checked)
        self.app_ctx.refresh_all()

    def _on_startup_toggled(self, checked: bool):
        self.app_ctx.settings.update(launch_at_startup=checked)

    def _on_notifications_toggled(self, checked: bool):
        self.app_ctx.settings.update(notifications_enabled=checked)

    def _on_auto_quarantine_toggled(self, checked: bool):
        self.app_ctx.settings.update(auto_quarantine_critical=checked)

    def _add_folder(self):
        folder = QFileDialog.getExistingDirectory(self, "Choisir un dossier a analyser")
        if folder:
            self.folders_list.addItem(QListWidgetItem(folder))
            self._save_folders()

    def _remove_selected_folder(self):
        for item in self.folders_list.selectedItems():
            self.folders_list.takeItem(self.folders_list.row(item))
        self._save_folders()

    def _save_folders(self):
        folders = [self.folders_list.item(i).text() for i in range(self.folders_list.count())]
        self.app_ctx.settings.update(scan_folders=folders)
        self.app_ctx.update_realtime_watched_dirs(folders)

    def _add_exclusion(self):
        path, _ = QFileDialog.getOpenFileName(self, "Choisir un fichier a exclure")
        if not path:
            path = QFileDialog.getExistingDirectory(self, "Ou choisir un dossier a exclure")
        if path:
            self.exclusions_list.addItem(QListWidgetItem(path))
            self._save_exclusions()

    def _remove_selected_exclusion(self):
        for item in self.exclusions_list.selectedItems():
            self.exclusions_list.takeItem(self.exclusions_list.row(item))
        self._save_exclusions()

    def _save_exclusions(self):
        exclusions = [self.exclusions_list.item(i).text() for i in range(self.exclusions_list.count())]
        self.app_ctx.settings.update(exclusions=exclusions)
