"""
Skooby Shield
Point d'entree de l'application.
"""
from __future__ import annotations

import os
import sys

from PySide6.QtCore import Qt
from PySide6.QtGui import QIcon
from PySide6.QtWidgets import QApplication

# Permet l'execution directe (python app/main.py) en ajoutant la racine du
# projet au path, pour que les imports "from app.core..." fonctionnent.
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if PROJECT_ROOT not in sys.path:
    sys.path.insert(0, PROJECT_ROOT)

from app.app_context import AppContext
from app.ui.main_window import MainWindow

RESOURCES_DIR = os.path.join(os.path.dirname(__file__), "resources")


def load_stylesheet() -> str:
    path = os.path.join(RESOURCES_DIR, "style.qss")
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as f:
            return f.read()
    return ""


def main():
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    app = QApplication(sys.argv)
    app.setApplicationName("Skooby Shield")
    app.setOrganizationName("Skooby")
    app.setStyleSheet(load_stylesheet())
    app.setQuitOnLastWindowClosed(False)

    icon_path = os.path.join(RESOURCES_DIR, "icon.ico")
    if os.path.exists(icon_path):
        app.setWindowIcon(QIcon(icon_path))

    app_ctx = AppContext()
    window = MainWindow(app_ctx)

    background_mode = "--background" in sys.argv
    if not background_mode:
        window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()
