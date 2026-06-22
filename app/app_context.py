"""
Skooby Shield - Contexte applicatif
Point central qui instancie et relie tous les gestionnaires du coeur de
l'application (base de menaces, scanner, quarantaine, historique, parametres,
protection temps reel) et expose des signaux Qt pour que les alertes venant
de threads d'arriere-plan puissent etre affichees en toute securite dans
l'interface (thread principal).
"""
from __future__ import annotations

import os
import sys

from PySide6.QtCore import QObject, Signal

from app.core.threat_db import ThreatDatabase
from app.core.quarantine import QuarantineManager
from app.core.history import HistoryStore
from app.core.settings import SettingsManager
from app.core.realtime import RealtimeProtection


def get_app_data_dir() -> str:
    if sys.platform == "win32":
        base = os.environ.get("APPDATA", os.path.expanduser("~"))
    else:
        base = os.path.join(os.path.expanduser("~"), ".local", "share")
    path = os.path.join(base, "SkoobyShield")
    os.makedirs(path, exist_ok=True)
    return path


class AppContext(QObject):
    file_alert = Signal(object)       # ScanResult
    behavior_alert = Signal(object)   # BehaviorReport
    data_changed = Signal()

    def __init__(self):
        super().__init__()
        self.app_data_dir = get_app_data_dir()

        threat_db_path = os.path.join(os.path.dirname(__file__), "data", "threat_db.json")
        self.threat_db = ThreatDatabase(path=threat_db_path)
        self.quarantine = QuarantineManager(self.app_data_dir)
        self.history = HistoryStore(self.app_data_dir)
        self.settings = SettingsManager(self.app_data_dir)

        self.realtime: RealtimeProtection | None = None
        self._init_realtime()

    def _init_realtime(self):
        watched = self.settings.settings.scan_folders
        self.realtime = RealtimeProtection(
            threat_db=self.threat_db,
            watched_dirs=watched,
            exclusions=set(self.settings.settings.exclusions),
            on_file_alert=lambda result: self.file_alert.emit(result),
            on_behavior_alert=lambda report: self.behavior_alert.emit(report),
        )
        if self.settings.settings.realtime_protection_enabled:
            self.realtime.start()

    def set_realtime_protection(self, enabled: bool):
        if not self.realtime:
            return
        if enabled and not self.realtime.active:
            self.realtime.start()
        elif not enabled and self.realtime.active:
            self.realtime.stop()

    def toggle_realtime_protection(self):
        new_state = not self.settings.settings.realtime_protection_enabled
        self.settings.update(realtime_protection_enabled=new_state)
        self.set_realtime_protection(new_state)

    def update_realtime_watched_dirs(self, dirs: list[str]):
        if self.realtime:
            self.realtime.update_watched_dirs(dirs)

    def quick_scan_targets(self) -> list[str]:
        home = os.path.expanduser("~")
        candidates = [
            os.path.join(home, "Downloads"),
            os.path.join(home, "Desktop"),
        ]
        existing = [c for c in candidates if os.path.isdir(c)]
        return existing or self.settings.settings.scan_folders

    def full_scan_targets(self) -> list[str]:
        folders = self.settings.settings.scan_folders
        if folders:
            return folders
        return [os.path.expanduser("~")]

    def refresh_all(self):
        self.data_changed.emit()

    def shutdown(self):
        if self.realtime:
            self.realtime.stop()
