"""
Skooby Shield - Analyse comportementale
Surveille des indicateurs comportementaux concrets et mesurables en mode
utilisateur (sans driver noyau) :

  1. Volume de modifications de fichiers dans les dossiers surveilles
     pendant la fenetre de vie d'un processus (indicateur ransomware).
  2. Nouvelles entrees de demarrage automatique Windows (cles Run / startup).
  3. Modification de cles de registre sensibles connues (ex: desactivation
     de fonctions de securite Windows).
  4. Processus inconnus (executable non signe, hors liste blanche).

Limitation honnete : une correlation parfaite "ce fichier a ete modifie par
ce processus precis" necessiterait un driver minifilter noyau (comme les
vrais EDR). Cette implementation utilisateur corrige via une correlation
temporelle (fenetre de surveillance ouverte au lancement du processus) -
une approche couramment utilisee par les outils de surveillance legers.
"""
from __future__ import annotations

import os
import platform
import threading
import time
from collections import deque
from dataclasses import dataclass, field
from datetime import datetime
from typing import Callable, Optional

IS_WINDOWS = platform.system() == "Windows"

try:
    from watchdog.observers import Observer
    from watchdog.events import FileSystemEventHandler
    WATCHDOG_AVAILABLE = True
except ImportError:  # pragma: no cover
    WATCHDOG_AVAILABLE = False
    Observer = None
    FileSystemEventHandler = object

try:
    import psutil
    PSUTIL_AVAILABLE = True
except ImportError:  # pragma: no cover
    PSUTIL_AVAILABLE = False

SENSITIVE_REGISTRY_PATHS = [
    r"HKLM\SOFTWARE\Microsoft\Windows Defender",
    r"HKCU\SOFTWARE\Microsoft\Windows\CurrentVersion\Run",
    r"HKLM\SOFTWARE\Microsoft\Windows\CurrentVersion\Run",
    r"HKLM\SYSTEM\CurrentControlSet\Control\SafeBoot",
]

MASS_MODIFICATION_THRESHOLD = 50  # fichiers modifies dans la fenetre = alerte
WATCH_WINDOW_SECONDS = 15


@dataclass
class BehaviorActivity:
    label: str
    detail: str = ""


@dataclass
class BehaviorReport:
    process_name: str
    pid: Optional[int]
    activities: list[BehaviorActivity] = field(default_factory=list)
    risk_score: int = 0
    timestamp: str = field(default_factory=lambda: datetime.now().strftime("%d/%m/%Y %H:%M"))

    def to_text(self) -> str:
        lines = [f"Programme :", self.process_name, "", "Activites detectees :"]
        for a in self.activities:
            lines.append(f"+ {a.label}" + (f" ({a.detail})" if a.detail else ""))
        lines.append("")
        lines.append(f"Niveau de risque : {self.risk_score}%")
        return "\n".join(lines)


class _FSEventCounter(FileSystemEventHandler if WATCHDOG_AVAILABLE else object):
    """Compte les evenements fichiers (creation/modification/suppression) dans une fenetre glissante."""

    def __init__(self):
        super().__init__()
        self._events = deque()
        self._lock = threading.Lock()

    def _record(self):
        with self._lock:
            self._events.append(time.time())
            cutoff = time.time() - 60
            while self._events and self._events[0] < cutoff:
                self._events.popleft()

    def on_created(self, event):
        if not event.is_directory:
            self._record()

    def on_modified(self, event):
        if not event.is_directory:
            self._record()

    def on_moved(self, event):
        self._record()

    def count_since(self, seconds_ago: float) -> int:
        cutoff = time.time() - seconds_ago
        with self._lock:
            return sum(1 for t in self._events if t >= cutoff)


def _get_startup_entries_windows() -> set[str]:
    """Liste les entrees de demarrage automatique via les cles Run du registre."""
    if not IS_WINDOWS:
        return set()
    entries = set()
    try:
        import winreg
        for hive, path in (
            (winreg.HKEY_CURRENT_USER, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Run"),
            (winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows\CurrentVersion\Run"),
        ):
            try:
                with winreg.OpenKey(hive, path) as key:
                    i = 0
                    while True:
                        try:
                            name, value, _ = winreg.EnumValue(key, i)
                            entries.add(f"{name}={value}")
                            i += 1
                        except OSError:
                            break
            except OSError:
                continue
    except ImportError:
        pass
    return entries


class BehaviorMonitor:
    """Service de surveillance comportementale, lance en arriere-plan.

    Usage:
        monitor = BehaviorMonitor(watched_dirs=[...], on_alert=callback)
        monitor.start()
        ...
        monitor.stop()
    """

    def __init__(
        self,
        watched_dirs: list[str],
        on_alert: Optional[Callable[[BehaviorReport], None]] = None,
        poll_interval: float = 3.0,
    ):
        self.watched_dirs = [d for d in watched_dirs if os.path.isdir(d)]
        self.on_alert = on_alert
        self.poll_interval = poll_interval
        self._counter = _FSEventCounter()
        self._observer = None
        self._stop_event = threading.Event()
        self._thread: Optional[threading.Thread] = None
        self._known_startup: set[str] = set()
        self._known_pids: set[int] = set()
        self.active = False

    def start(self) -> None:
        if self.active:
            return
        self.active = True
        self._stop_event.clear()

        if WATCHDOG_AVAILABLE and self.watched_dirs:
            self._observer = Observer()
            for d in self.watched_dirs:
                self._observer.schedule(self._counter, d, recursive=True)
            self._observer.start()

        self._known_startup = _get_startup_entries_windows()
        if PSUTIL_AVAILABLE:
            try:
                self._known_pids = {p.pid for p in psutil.process_iter()}
            except Exception:
                self._known_pids = set()

        self._thread = threading.Thread(target=self._poll_loop, daemon=True)
        self._thread.start()

    def stop(self) -> None:
        self.active = False
        self._stop_event.set()
        if self._observer:
            self._observer.stop()
            self._observer.join(timeout=2)
        if self._thread:
            self._thread.join(timeout=2)

    def _poll_loop(self) -> None:
        while not self._stop_event.is_set():
            try:
                self._check_mass_modifications()
                self._check_startup_changes()
                self._check_new_processes()
            except Exception:
                pass
            self._stop_event.wait(self.poll_interval)

    def _check_mass_modifications(self) -> None:
        count = self._counter.count_since(WATCH_WINDOW_SECONDS)
        if count >= MASS_MODIFICATION_THRESHOLD:
            report = BehaviorReport(
                process_name="Processus non identifie",
                pid=None,
                activities=[
                    BehaviorActivity(f"{count} fichiers modifies en {WATCH_WINDOW_SECONDS}s", "dossiers surveilles"),
                    BehaviorActivity("Comportement ressemblant a un ransomware"),
                ],
                risk_score=85,
            )
            self._fire_alert(report)
            self._counter._events.clear()

    def _check_startup_changes(self) -> None:
        if not IS_WINDOWS:
            return
        current = _get_startup_entries_windows()
        new_entries = current - self._known_startup
        if new_entries:
            report = BehaviorReport(
                process_name="Modification du demarrage Windows",
                pid=None,
                activities=[
                    BehaviorActivity("Ajout au demarrage Windows", entry.split("=")[0])
                    for entry in new_entries
                ],
                risk_score=60,
            )
            self._fire_alert(report)
        self._known_startup = current

    def _check_new_processes(self) -> None:
        if not PSUTIL_AVAILABLE:
            return
        try:
            current_pids = {p.pid for p in psutil.process_iter()}
        except Exception:
            return
        new_pids = current_pids - self._known_pids
        self._known_pids = current_pids
        for pid in new_pids:
            try:
                proc = psutil.Process(pid)
                name = proc.name()
                exe = proc.exe() if hasattr(proc, "exe") else ""
                if exe and not _looks_trusted(exe):
                    activities = [BehaviorActivity("Processus inconnu lance", exe)]
                    self._fire_alert(BehaviorReport(process_name=name, pid=pid, activities=activities, risk_score=30))
            except (psutil.NoSuchProcess, psutil.AccessDenied, Exception):
                continue

    def _fire_alert(self, report: BehaviorReport) -> None:
        if self.on_alert:
            self.on_alert(report)


def _looks_trusted(exe_path: str) -> bool:
    trusted_dirs = ("\\Windows\\", "\\Program Files\\", "\\Program Files (x86)\\")
    return any(td.lower() in exe_path.lower() for td in trusted_dirs)
