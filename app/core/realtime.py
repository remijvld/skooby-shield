"""
Skooby Shield - Protection en temps reel
Orchestre la surveillance active : nouveaux fichiers telecharges/crees dans
les dossiers surveilles sont analyses automatiquement des leur apparition;
les nouveaux processus et changements de demarrage sont remontes via le
moteur comportemental (core.behavior).
"""
from __future__ import annotations

import os
import threading
import time
from dataclasses import dataclass
from typing import Callable, Optional

from .scanner import scan_file, ScanResult, Verdict
from .threat_db import ThreatDatabase
from .behavior import BehaviorMonitor, BehaviorReport

try:
    from watchdog.observers import Observer
    from watchdog.events import FileSystemEventHandler
    WATCHDOG_AVAILABLE = True
except ImportError:  # pragma: no cover
    WATCHDOG_AVAILABLE = False
    Observer = None
    FileSystemEventHandler = object

SETTLE_DELAY_SECONDS = 1.5  # attend que le fichier termine d'etre ecrit avant de le scanner


class _NewFileHandler(FileSystemEventHandler if WATCHDOG_AVAILABLE else object):
    def __init__(self, on_new_file: Callable[[str], None]):
        super().__init__()
        self.on_new_file = on_new_file

    def on_created(self, event):
        if not event.is_directory:
            self.on_new_file(event.src_path)

    def on_moved(self, event):
        if not event.is_directory:
            self.on_new_file(event.dest_path)


class RealtimeProtection:
    def __init__(
        self,
        threat_db: ThreatDatabase,
        watched_dirs: list[str],
        exclusions: Optional[set[str]] = None,
        on_file_alert: Optional[Callable[[ScanResult], None]] = None,
        on_behavior_alert: Optional[Callable[[BehaviorReport], None]] = None,
        on_file_scanned: Optional[Callable[[str], None]] = None,
    ):
        self.threat_db = threat_db
        self.watched_dirs = [d for d in watched_dirs if os.path.isdir(d)]
        self.exclusions = exclusions or set()
        self.on_file_alert = on_file_alert
        self.on_behavior_alert = on_behavior_alert
        self.on_file_scanned = on_file_scanned

        self._observer = None
        self._pending_lock = threading.Lock()
        self._pending: set[str] = set()
        self.behavior_monitor = BehaviorMonitor(watched_dirs=self.watched_dirs, on_alert=self._handle_behavior_alert)
        self.active = False
        self.files_auto_scanned = 0

    def start(self) -> None:
        if self.active:
            return
        self.active = True

        if WATCHDOG_AVAILABLE and self.watched_dirs:
            handler = _NewFileHandler(self._queue_scan)
            self._observer = Observer()
            for d in self.watched_dirs:
                self._observer.schedule(handler, d, recursive=False)
            self._observer.start()

        self.behavior_monitor.start()

    def stop(self) -> None:
        self.active = False
        if self._observer:
            self._observer.stop()
            self._observer.join(timeout=2)
            self._observer = None
        self.behavior_monitor.stop()

    def _queue_scan(self, path: str) -> None:
        if path in self.exclusions:
            return
        with self._pending_lock:
            if path in self._pending:
                return
            self._pending.add(path)
        t = threading.Thread(target=self._delayed_scan, args=(path,), daemon=True)
        t.start()

    def _delayed_scan(self, path: str) -> None:
        time.sleep(SETTLE_DELAY_SECONDS)
        try:
            if not os.path.exists(path):
                return
            result = scan_file(path, self.threat_db)
            self.files_auto_scanned += 1
            if self.on_file_scanned:
                self.on_file_scanned(path)
            if result.verdict != Verdict.SAFE and self.on_file_alert:
                self.on_file_alert(result)
        except Exception:
            pass
        finally:
            with self._pending_lock:
                self._pending.discard(path)

    def _handle_behavior_alert(self, report: BehaviorReport) -> None:
        if self.on_behavior_alert:
            self.on_behavior_alert(report)

    def update_watched_dirs(self, dirs: list[str]) -> None:
        was_active = self.active
        if was_active:
            self.stop()
        self.watched_dirs = [d for d in dirs if os.path.isdir(d)]
        self.behavior_monitor = BehaviorMonitor(watched_dirs=self.watched_dirs, on_alert=self._handle_behavior_alert)
        if was_active:
            self.start()
