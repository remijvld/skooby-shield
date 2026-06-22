"""
Skooby Shield - Scanner Engine
Analyse un fichier : metadonnees, hash SHA-256, verification de signature
numerique (Windows), recherche dans la base de menaces, et heuristiques
statiques simples (entropie, sections suspectes) pour estimer un niveau
de risque quand aucune signature connue ne correspond.
"""
from __future__ import annotations

import hashlib
import math
import os
import platform
import subprocess
import time
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Optional

from .threat_db import ThreatDatabase, ThreatSignature

IS_WINDOWS = platform.system() == "Windows"

# Extensions generalement executables / a risque plus eleve
EXECUTABLE_EXT = {".exe", ".dll", ".scr", ".bat", ".cmd", ".ps1", ".vbs", ".js", ".msi", ".com", ".jar"}
HIGH_RISK_EXT = {".scr", ".vbs", ".js", ".com"}


class Verdict(str, Enum):
    SAFE = "Securise"
    SUSPECT = "Suspect"
    DANGEROUS = "Dangereux"


@dataclass
class ScanResult:
    file_name: str
    file_path: str
    size_bytes: int
    extension: str
    created: str
    modified: str
    sha256: str
    is_signed: Optional[bool]
    signature_info: str
    verdict: Verdict
    risk_score: int  # 0-100
    matched_signature: Optional[ThreatSignature]
    notes: list[str] = field(default_factory=list)
    scan_duration_ms: int = 0

    @property
    def size_human(self) -> str:
        size = float(self.size_bytes)
        for unit in ("o", "Ko", "Mo", "Go"):
            if size < 1024:
                return f"{size:.1f} {unit}"
            size /= 1024
        return f"{size:.1f} To"


def _sha256_of_file(path: str, chunk_size: int = 1024 * 1024) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            chunk = f.read(chunk_size)
            if not chunk:
                break
            h.update(chunk)
    return h.hexdigest()


def _shannon_entropy(data: bytes) -> float:
    if not data:
        return 0.0
    freq = [0] * 256
    for b in data:
        freq[b] += 1
    entropy = 0.0
    length = len(data)
    for count in freq:
        if count:
            p = count / length
            entropy -= p * math.log2(p)
    return entropy


def _check_windows_signature(path: str) -> tuple[Optional[bool], str]:
    """Verifie la signature numerique Authenticode via PowerShell (Windows uniquement)."""
    if not IS_WINDOWS:
        return None, "Verification disponible uniquement sous Windows"
    try:
        cmd = [
            "powershell", "-NoProfile", "-NonInteractive", "-Command",
            f"(Get-AuthenticodeSignature -LiteralPath '{path}').Status.ToString()",
        ]
        out = subprocess.run(cmd, capture_output=True, text=True, timeout=10)
        status = out.stdout.strip()
        if status == "Valid":
            return True, "Signature numerique valide"
        if status == "NotSigned":
            return False, "Fichier non signe"
        return False, f"Signature invalide ou suspecte ({status or 'inconnu'})"
    except Exception as exc:  # pragma: no cover - environnement dependant
        return None, f"Verification impossible: {exc}"


def _heuristic_score(path: str, ext: str, size_bytes: int) -> tuple[int, list[str]]:
    """Heuristiques statiques simples appliquees quand il n'y a pas de signature connue."""
    score = 0
    notes: list[str] = []

    if ext in HIGH_RISK_EXT:
        score += 15
        notes.append(f"Extension a risque eleve ({ext})")
    elif ext in EXECUTABLE_EXT:
        score += 5
        notes.append(f"Fichier executable ({ext})")

    # Double extension suspecte: ex "facture.pdf.exe"
    base = os.path.basename(path)
    parts = base.split(".")
    if len(parts) > 2 and parts[-1].lower() in EXECUTABLE_EXT.union({"exe", "scr", "bat", "vbs"}):
        score += 25
        notes.append("Double extension suspecte detectee")

    # Entropie (fichiers binaires fortement compresses/chiffres = packers/obfuscation frequente sur malwares)
    if ext in EXECUTABLE_EXT and 0 < size_bytes < 25_000_000:
        try:
            with open(path, "rb") as f:
                sample = f.read(min(size_bytes, 2_000_000))
            entropy = _shannon_entropy(sample)
            if entropy > 7.5:
                score += 30
                notes.append(f"Entropie tres elevee ({entropy:.2f}/8) - possible packing/obfuscation")
            elif entropy > 7.0:
                score += 12
                notes.append(f"Entropie elevee ({entropy:.2f}/8)")
        except Exception:
            pass

    # Taille anormalement petite pour un .exe (souvent un dropper/stub)
    if ext == ".exe" and 0 < size_bytes < 20_000:
        score += 10
        notes.append("Executable anormalement petit (possible dropper)")

    return min(score, 100), notes


def scan_file(path: str, threat_db: ThreatDatabase) -> ScanResult:
    start = time.time()
    stat = os.stat(path)
    ext = os.path.splitext(path)[1].lower()
    sha256 = _sha256_of_file(path)

    matched = threat_db.lookup(sha256)
    is_signed, sig_info = _check_windows_signature(path) if ext in EXECUTABLE_EXT else (None, "Non applicable")

    notes: list[str] = []
    if matched:
        score = {"faible": 35, "moyen": 65, "eleve": 85, "critique": 100}.get(matched.danger_level, 90)
        notes.append(f"Correspond a une signature connue: {matched.name}")
        verdict = Verdict.DANGEROUS if score >= 60 else Verdict.SUSPECT
    else:
        score, h_notes = _heuristic_score(path, ext, stat.st_size)
        notes.extend(h_notes)
        if is_signed is False and ext in EXECUTABLE_EXT:
            score += 15
            notes.append("Aucune signature numerique valide")
        score = min(score, 100)
        if score >= 60:
            verdict = Verdict.DANGEROUS
        elif score >= 25:
            verdict = Verdict.SUSPECT
        else:
            verdict = Verdict.SAFE
            if not notes:
                notes.append("Aucune menace connue detectee, comportement statique normal")

    duration_ms = int((time.time() - start) * 1000)

    return ScanResult(
        file_name=os.path.basename(path),
        file_path=os.path.abspath(path),
        size_bytes=stat.st_size,
        extension=ext or "(aucune)",
        created=datetime.fromtimestamp(stat.st_ctime).strftime("%d/%m/%Y %H:%M"),
        modified=datetime.fromtimestamp(stat.st_mtime).strftime("%d/%m/%Y %H:%M"),
        sha256=sha256,
        is_signed=is_signed,
        signature_info=sig_info,
        verdict=verdict,
        risk_score=score,
        matched_signature=matched,
        notes=notes,
        scan_duration_ms=duration_ms,
    )


@dataclass
class BulkScanProgress:
    files_scanned: int = 0
    threats_found: int = 0
    current_file: str = ""
    total_estimated: int = 0


def iter_scan_directory(
    root_dir: str,
    threat_db: ThreatDatabase,
    exclusions: Optional[set[str]] = None,
    max_file_size: int = 200 * 1024 * 1024,
):
    """Generateur qui scanne recursivement un dossier et yield chaque ScanResult.
    Permet a l'UI d'afficher une progression en temps reel sans bloquer.
    """
    exclusions = exclusions or set()
    for dirpath, dirnames, filenames in os.walk(root_dir):
        dirnames[:] = [d for d in dirnames if os.path.join(dirpath, d) not in exclusions]
        if dirpath in exclusions:
            continue
        for name in filenames:
            full = os.path.join(dirpath, name)
            if full in exclusions:
                continue
            try:
                if os.path.getsize(full) > max_file_size:
                    continue
                yield scan_file(full, threat_db)
            except (PermissionError, FileNotFoundError, OSError):
                continue
