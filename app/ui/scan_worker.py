"""
Skooby Shield - Worker de scan (thread dedie)
Execute le scan de dossiers en arriere-plan pour ne jamais geler l'interface,
et remonte la progression + les menaces trouvees via des signaux Qt.
"""
from __future__ import annotations

import time

from PySide6.QtCore import QThread, Signal

from app.core.scanner import iter_scan_directory, ScanResult, Verdict
from app.core.threat_db import ThreatDatabase


class ScanWorker(QThread):
    progress = Signal(int, str)          # files_scanned, current_file
    threat_found = Signal(object)        # ScanResult
    finished_scan = Signal(float, int, list)  # duration_seconds, files_scanned, threats(list[ScanResult])

    def __init__(self, roots: list[str], threat_db: ThreatDatabase, exclusions: set[str], parent=None):
        super().__init__(parent)
        self.roots = roots
        self.threat_db = threat_db
        self.exclusions = exclusions
        self._stop_requested = False

    def stop(self):
        self._stop_requested = True

    def run(self):
        start = time.time()
        files_scanned = 0
        threats: list[ScanResult] = []

        for root in self.roots:
            if self._stop_requested:
                break
            for result in iter_scan_directory(root, self.threat_db, exclusions=self.exclusions):
                if self._stop_requested:
                    break
                files_scanned += 1
                self.progress.emit(files_scanned, result.file_path)
                if result.verdict != Verdict.SAFE:
                    threats.append(result)
                    self.threat_found.emit(result)

        duration = time.time() - start
        self.finished_scan.emit(duration, files_scanned, threats)


class SingleFileScanWorker(QThread):
    finished_scan = Signal(object)  # ScanResult
    error = Signal(str)

    def __init__(self, path: str, threat_db: ThreatDatabase, parent=None):
        super().__init__(parent)
        self.path = path
        self.threat_db = threat_db

    def run(self):
        from app.core.scanner import scan_file
        try:
            result = scan_file(self.path, self.threat_db)
            self.finished_scan.emit(result)
        except Exception as exc:
            self.error.emit(str(exc))
