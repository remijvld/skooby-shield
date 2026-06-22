"""
Skooby Shield - Historique et rapports
Stocke l'historique des analyses (rapide/complete/fichier) et des menaces
detectees dans une base SQLite locale (legere, aucune dependance externe).
Genere des rapports texte/JSON exportables.
"""
from __future__ import annotations

import json
import os
import sqlite3
from contextlib import closing
from dataclasses import dataclass
from datetime import datetime
from typing import Optional

SCHEMA = """
CREATE TABLE IF NOT EXISTS scans (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    scan_type TEXT NOT NULL,
    started_at TEXT NOT NULL,
    duration_seconds REAL NOT NULL,
    files_scanned INTEGER NOT NULL,
    threats_found INTEGER NOT NULL,
    actions_summary TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS threats (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    scan_id INTEGER,
    detected_at TEXT NOT NULL,
    file_name TEXT NOT NULL,
    file_path TEXT NOT NULL,
    sha256 TEXT NOT NULL,
    verdict TEXT NOT NULL,
    risk_score INTEGER NOT NULL,
    action_taken TEXT NOT NULL,
    FOREIGN KEY (scan_id) REFERENCES scans (id)
);
"""


@dataclass
class ScanRecord:
    id: int
    scan_type: str
    started_at: str
    duration_seconds: float
    files_scanned: int
    threats_found: int
    actions_summary: str

    @property
    def duration_human(self) -> str:
        total = int(self.duration_seconds)
        m, s = divmod(total, 60)
        return f"{m}min {s:02d}s" if m else f"{s}s"


@dataclass
class ThreatRecord:
    id: int
    scan_id: Optional[int]
    detected_at: str
    file_name: str
    file_path: str
    sha256: str
    verdict: str
    risk_score: int
    action_taken: str


class HistoryStore:
    def __init__(self, app_data_dir: str):
        os.makedirs(app_data_dir, exist_ok=True)
        self.db_path = os.path.join(app_data_dir, "history.db")
        with closing(self._connect()) as conn:
            conn.executescript(SCHEMA)
            conn.commit()

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.db_path)

    def record_scan(
        self,
        scan_type: str,
        duration_seconds: float,
        files_scanned: int,
        threats: list[dict],
    ) -> int:
        """threats: liste de dicts {file_name, file_path, sha256, verdict, risk_score, action_taken}"""
        started_at = datetime.now().strftime("%d/%m/%Y %H:%M")
        deleted = sum(1 for t in threats if t.get("action_taken") == "supprime")
        quarantined = sum(1 for t in threats if t.get("action_taken") == "quarantaine")
        ignored = sum(1 for t in threats if t.get("action_taken") == "ignore")
        parts = []
        if quarantined:
            parts.append(f"{quarantined} en quarantaine")
        if deleted:
            parts.append(f"{deleted} supprime(s)")
        if ignored:
            parts.append(f"{ignored} ignore(s)")
        actions_summary = ", ".join(parts) if parts else "Aucune menace - aucune action requise"

        with closing(self._connect()) as conn:
            cur = conn.execute(
                "INSERT INTO scans (scan_type, started_at, duration_seconds, files_scanned, threats_found, actions_summary) "
                "VALUES (?, ?, ?, ?, ?, ?)",
                (scan_type, started_at, duration_seconds, files_scanned, len(threats), actions_summary),
            )
            scan_id = cur.lastrowid
            for t in threats:
                conn.execute(
                    "INSERT INTO threats (scan_id, detected_at, file_name, file_path, sha256, verdict, risk_score, action_taken) "
                    "VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    (
                        scan_id,
                        started_at,
                        t.get("file_name", ""),
                        t.get("file_path", ""),
                        t.get("sha256", ""),
                        t.get("verdict", ""),
                        t.get("risk_score", 0),
                        t.get("action_taken", "ignore"),
                    ),
                )
            conn.commit()
            return scan_id

    def recent_scans(self, limit: int = 50) -> list[ScanRecord]:
        with closing(self._connect()) as conn:
            rows = conn.execute(
                "SELECT id, scan_type, started_at, duration_seconds, files_scanned, threats_found, actions_summary "
                "FROM scans ORDER BY id DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [ScanRecord(*r) for r in rows]

    def recent_threats(self, limit: int = 100) -> list[ThreatRecord]:
        with closing(self._connect()) as conn:
            rows = conn.execute(
                "SELECT id, scan_id, detected_at, file_name, file_path, sha256, verdict, risk_score, action_taken "
                "FROM threats ORDER BY id DESC LIMIT ?",
                (limit,),
            ).fetchall()
        return [ThreatRecord(*r) for r in rows]

    def last_scan(self) -> Optional[ScanRecord]:
        scans = self.recent_scans(limit=1)
        return scans[0] if scans else None

    def total_files_scanned(self) -> int:
        with closing(self._connect()) as conn:
            row = conn.execute("SELECT COALESCE(SUM(files_scanned), 0) FROM scans").fetchone()
        return row[0] if row else 0

    def total_threats_found(self) -> int:
        with closing(self._connect()) as conn:
            row = conn.execute("SELECT COUNT(*) FROM threats").fetchone()
        return row[0] if row else 0

    def generate_report_text(self, scan_id: int) -> str:
        with closing(self._connect()) as conn:
            scan = conn.execute(
                "SELECT scan_type, started_at, duration_seconds, files_scanned, threats_found, actions_summary "
                "FROM scans WHERE id = ?",
                (scan_id,),
            ).fetchone()
        if not scan:
            return "Rapport introuvable."
        scan_type, started_at, duration, files_scanned, threats_found, actions_summary = scan
        m, s = divmod(int(duration), 60)
        duration_str = f"{m}min {s:02d}s" if m else f"{s}s"
        lines = [
            "Skooby Shield Report",
            "",
            f"Type d'analyse :",
            scan_type,
            "",
            "Temps :",
            duration_str,
            "",
            "Fichiers analyses :",
            f"{files_scanned:,}".replace(",", " "),
            "",
            "Menaces trouvees :",
            str(threats_found),
            "",
            "Actions :",
            actions_summary,
        ]
        return "\n".join(lines)

    def export_report_json(self, scan_id: int, dest_path: str) -> None:
        with closing(self._connect()) as conn:
            scan = conn.execute(
                "SELECT id, scan_type, started_at, duration_seconds, files_scanned, threats_found, actions_summary "
                "FROM scans WHERE id = ?",
                (scan_id,),
            ).fetchone()
            threats = conn.execute(
                "SELECT detected_at, file_name, file_path, sha256, verdict, risk_score, action_taken "
                "FROM threats WHERE scan_id = ?",
                (scan_id,),
            ).fetchall()
        data = {
            "scan_id": scan[0],
            "scan_type": scan[1],
            "started_at": scan[2],
            "duration_seconds": scan[3],
            "files_scanned": scan[4],
            "threats_found": scan[5],
            "actions_summary": scan[6],
            "threats": [
                {
                    "detected_at": t[0], "file_name": t[1], "file_path": t[2],
                    "sha256": t[3], "verdict": t[4], "risk_score": t[5], "action_taken": t[6],
                }
                for t in threats
            ],
        }
        with open(dest_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
