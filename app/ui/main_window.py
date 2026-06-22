"""
Skooby Shield - Fenetre principale
Sidebar de navigation + zone de contenu (QStackedWidget) + icone dans la
zone de notification (system tray) pour un comportement de vrai logiciel
installe (reduction en arriere-plan, alertes temps reel).
"""
from __future__ import annotations

import os

from PySide6.QtCore import Qt, QSize
from PySide6.QtGui import QIcon, QPixmap, QAction
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, QPushButton, QLabel,
    QStackedWidget, QSystemTrayIcon, QMenu, QButtonGroup, QMessageBox,
)

from .dashboard_page import DashboardPage
from .scan_page import ScanPage
from .file_scanner_page import FileScannerPage
from .quarantine_page import QuarantinePage
from .history_page import HistoryPage
from .settings_page import SettingsPage
from .widgets import RealtimeAlertDialog

RESOURCES_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "resources")


class MainWindow(QMainWindow):
    def __init__(self, app_ctx, parent=None):
        super().__init__(parent)
        self.app_ctx = app_ctx
        self.setWindowTitle("Skooby Shield")
        self.setMinimumSize(1080, 700)
        icon_path = os.path.join(RESOURCES_DIR, "icon.ico")
        if os.path.exists(icon_path):
            self.setWindowIcon(QIcon(icon_path))

        self._build_ui()
        self._connect_app_signals()
        self._setup_tray()

    # ------------------------------------------------------------------ UI
    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        layout = QHBoxLayout(central)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        layout.addWidget(self._build_sidebar())

        right_col = QVBoxLayout()
        right_col.setContentsMargins(0, 0, 0, 0)
        right_col.setSpacing(0)

        self.stack = QStackedWidget()
        self.dashboard_page = DashboardPage(self.app_ctx)
        self.scan_page = ScanPage(self.app_ctx)
        self.file_scanner_page = FileScannerPage(self.app_ctx)
        self.quarantine_page = QuarantinePage(self.app_ctx)
        self.history_page = HistoryPage(self.app_ctx)
        self.settings_page = SettingsPage(self.app_ctx)

        self.pages = {
            "dashboard": self.dashboard_page,
            "scan": self.scan_page,
            "file_scanner": self.file_scanner_page,
            "quarantine": self.quarantine_page,
            "history": self.history_page,
            "settings": self.settings_page,
        }
        for page in self.pages.values():
            self.stack.addWidget(page)

        self.dashboard_page.navigate.connect(self.show_page)
        self.dashboard_page.quick_scan_requested.connect(lambda: self._start_scan_page("rapide"))
        self.dashboard_page.full_scan_requested.connect(lambda: self._start_scan_page("complete"))

        right_col.addWidget(self.stack)
        right_widget = QWidget()
        right_widget.setLayout(right_col)
        layout.addWidget(right_widget, stretch=1)

        self.show_page("dashboard")

    def _build_sidebar(self) -> QWidget:
        sidebar = QWidget()
        sidebar.setObjectName("Sidebar")
        sidebar.setFixedWidth(232)
        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(0, 0, 0, 16)
        layout.setSpacing(2)

        logo_box = QWidget()
        logo_box.setObjectName("SidebarLogo")
        logo_layout = QHBoxLayout(logo_box)
        logo_layout.setContentsMargins(20, 24, 16, 16)
        logo_layout.setSpacing(10)

        icon_lbl = QLabel()
        logo_path = os.path.join(RESOURCES_DIR, "logo.png")
        if os.path.exists(logo_path):
            pix = QPixmap(logo_path).scaled(34, 34, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            icon_lbl.setPixmap(pix)
        text_col = QVBoxLayout()
        text_col.setSpacing(0)
        brand = QLabel("Skooby Shield")
        brand.setObjectName("SidebarBrand")
        tag = QLabel("PROTECT WHAT MATTERS")
        tag.setObjectName("SidebarTag")
        text_col.addWidget(brand)
        text_col.addWidget(tag)
        logo_layout.addWidget(icon_lbl)
        logo_layout.addLayout(text_col)
        layout.addWidget(logo_box)

        self.nav_group = QButtonGroup(self)
        self.nav_group.setExclusive(True)

        nav_items = [
            ("dashboard", "\U0001F3E0  Tableau de bord"),
            ("scan", "\U0001F50D  Analyse"),
            ("file_scanner", "\U0001F4C4  Scanner un fichier"),
            ("quarantine", "\U0001F512  Quarantaine"),
            ("history", "\U0001F4CA  Historique"),
            ("settings", "\u2699  Parametres"),
        ]
        self.nav_buttons = {}
        for key, label in nav_items:
            btn = QPushButton(label)
            btn.setObjectName("NavButton")
            btn.setCheckable(True)
            btn.setCursor(Qt.PointingHandCursor)
            btn.setMinimumHeight(42)
            btn.clicked.connect(lambda _, k=key: self.show_page(k))
            self.nav_group.addButton(btn)
            self.nav_buttons[key] = btn
            layout.addWidget(btn)

        layout.addStretch()

        version_lbl = QLabel("v1.0.0")
        version_lbl.setObjectName("MutedLabel")
        version_lbl.setAlignment(Qt.AlignCenter)
        layout.addWidget(version_lbl)

        return sidebar

    def show_page(self, key: str):
        if key == "scan":
            self._start_scan_page("rapide")
            return
        page = self.pages.get(key)
        if not page:
            return
        if hasattr(page, "refresh"):
            page.refresh()
        self.stack.setCurrentWidget(page)
        if key in self.nav_buttons:
            self.nav_buttons[key].setChecked(True)

    def _start_scan_page(self, kind: str):
        if kind == "rapide":
            roots = self.app_ctx.quick_scan_targets()
            self.scan_page.configure("Analyse rapide", roots)
        else:
            roots = self.app_ctx.full_scan_targets()
            self.scan_page.configure("Analyse complete", roots)
        self.stack.setCurrentWidget(self.scan_page)
        self.nav_buttons["scan"].setChecked(True)

    # ------------------------------------------------------------ App signals
    def _connect_app_signals(self):
        self.app_ctx.file_alert.connect(self._on_file_alert)
        self.app_ctx.behavior_alert.connect(self._on_behavior_alert)
        self.app_ctx.data_changed.connect(self.refresh_all_pages)

    def _on_file_alert(self, result):
        if not self.app_ctx.settings.settings.notifications_enabled:
            return
        details = result.notes[0] if result.notes else ""
        dialog = RealtimeAlertDialog(result.file_name, details, result.risk_score, parent=self)
        dialog.quarantine_requested.connect(lambda r=result: self._quarantine_from_alert(r))
        self._position_bottom_right(dialog)
        dialog.show()
        self.dashboard_page.set_protection_state(True, alert_text=f"{result.file_name} - {result.verdict.value}")

    def _on_behavior_alert(self, report):
        if not self.app_ctx.settings.settings.notifications_enabled:
            return
        details = report.activities[0].label if report.activities else ""
        dialog = RealtimeAlertDialog(report.process_name, details, report.risk_score, parent=self)
        self._position_bottom_right(dialog)
        dialog.show()
        self.dashboard_page.set_protection_state(True, alert_text=f"{report.process_name} - risque {report.risk_score}%")

    def _position_bottom_right(self, dialog):
        screen = self.screen().availableGeometry() if self.screen() else None
        if screen:
            x = screen.right() - dialog.width() - 24
            y = screen.bottom() - dialog.height() - 24
            dialog.move(x, y)

    def _quarantine_from_alert(self, result):
        try:
            self.app_ctx.quarantine.quarantine_file(
                result.file_path, result.sha256,
                reason=result.notes[0] if result.notes else "Menace detectee",
                danger_level=result.verdict.value,
            )
        except Exception:
            pass
        self.app_ctx.refresh_all()

    # ------------------------------------------------------------------ Tray
    def _setup_tray(self):
        icon_path = os.path.join(RESOURCES_DIR, "icon.ico")
        self.tray = QSystemTrayIcon(QIcon(icon_path), self)
        self.tray.setToolTip("Skooby Shield - Protection active")
        menu = QMenu()
        show_action = QAction("Ouvrir Skooby Shield", self)
        show_action.triggered.connect(self.showNormal)
        quit_action = QAction("Quitter", self)
        quit_action.triggered.connect(self._quit_app)
        menu.addAction(show_action)
        menu.addSeparator()
        menu.addAction(quit_action)
        self.tray.setContextMenu(menu)
        self.tray.activated.connect(self._on_tray_activated)
        self.tray.show()

    def _on_tray_activated(self, reason):
        if reason == QSystemTrayIcon.Trigger:
            self.showNormal()
            self.activateWindow()

    def _quit_app(self):
        self.app_ctx.shutdown()
        from PySide6.QtWidgets import QApplication
        QApplication.instance().quit()

    def closeEvent(self, event):
        """Reduit dans la zone de notification au lieu de fermer, comme un vrai logiciel de securite."""
        event.ignore()
        self.hide()
        self.tray.showMessage(
            "Skooby Shield",
            "Toujours actif en arriere-plan. La protection en temps reel continue.",
            QSystemTrayIcon.Information,
            3000,
        )

    def refresh_all_pages(self):
        self.dashboard_page.refresh()
        self.quarantine_page.refresh()
        self.history_page.refresh()
        if hasattr(self.settings_page, "refresh_stats"):
            self.settings_page.refresh_stats()
