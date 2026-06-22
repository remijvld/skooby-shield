"""
Skooby Shield - Parametres
Persistance des preferences utilisateur (JSON) + gestion du lancement
automatique au demarrage de Windows (cle de registre Run, methode standard
utilisee par la majorite des logiciels grand public - pas besoin de service
ni de tache planifiee).
"""
from __future__ import annotations

import json
import os
import platform
import sys
from dataclasses import dataclass, field, asdict

IS_WINDOWS = platform.system() == "Windows"
APP_NAME = "SkoobyShield"
RUN_KEY_PATH = r"Software\Microsoft\Windows\CurrentVersion\Run"


@dataclass
class Settings:
    realtime_protection_enabled: bool = True
    launch_at_startup: bool = False
    scan_folders: list[str] = field(default_factory=list)
    exclusions: list[str] = field(default_factory=list)
    notifications_enabled: bool = True
    auto_quarantine_critical: bool = True
    theme: str = "dark"
    last_update_check: str = ""
    update_channel: str = "stable"


class SettingsManager:
    def __init__(self, app_data_dir: str):
        self.path = os.path.join(app_data_dir, "settings.json")
        os.makedirs(app_data_dir, exist_ok=True)
        self.settings = self._load()

    def _default_scan_folders(self) -> list[str]:
        home = os.path.expanduser("~")
        candidates = [
            os.path.join(home, "Downloads"),
            os.path.join(home, "Desktop"),
            os.path.join(home, "Documents"),
        ]
        return [c for c in candidates if os.path.isdir(c)]

    def _load(self) -> Settings:
        if os.path.exists(self.path):
            try:
                with open(self.path, "r", encoding="utf-8") as f:
                    data = json.load(f)
                return Settings(**data)
            except Exception:
                pass
        s = Settings()
        s.scan_folders = self._default_scan_folders()
        self.settings = s
        self.save()
        return s

    def save(self) -> None:
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(asdict(self.settings), f, indent=2, ensure_ascii=False)

    def update(self, **kwargs) -> None:
        for k, v in kwargs.items():
            if hasattr(self.settings, k):
                setattr(self.settings, k, v)
        self.save()
        if "launch_at_startup" in kwargs:
            self.apply_startup_registration(kwargs["launch_at_startup"])

    def apply_startup_registration(self, enabled: bool) -> bool:
        """Ajoute/retire l'entree de demarrage automatique Windows.
        Retourne False silencieusement hors de Windows (no-op, utile pour le dev/test)."""
        if not IS_WINDOWS:
            return False
        try:
            import winreg
            exe_path = sys.executable
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, RUN_KEY_PATH, 0, winreg.KEY_SET_VALUE) as key:
                if enabled:
                    winreg.SetValueEx(key, APP_NAME, 0, winreg.REG_SZ, f'"{exe_path}" --background')
                else:
                    try:
                        winreg.DeleteValue(key, APP_NAME)
                    except FileNotFoundError:
                        pass
            return True
        except Exception:
            return False
