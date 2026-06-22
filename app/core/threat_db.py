"""
Skooby Shield - Threat Database
Base de signatures locale (hash SHA-256 -> menace connue).

Le fichier data/threat_db.json contient des signatures de démonstration,
dont le hash standard du fichier de test EICAR (le "faux virus" officiel
utilisé par l'industrie de l'antivirus pour tester la détection sans danger
réel). Les administrateurs peuvent enrichir cette base avec leurs propres
signatures (flux de threat intel, exports d'autres antivirus, etc.).
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass, asdict
from typing import Optional


DEFAULT_DB_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "threat_db.json")


@dataclass
class ThreatSignature:
    name: str
    sha256: str
    danger_level: str  # "faible", "moyen", "eleve", "critique"
    description: str
    category: str = "generique"


class ThreatDatabase:
    """Charge et interroge la base de signatures locale."""

    def __init__(self, path: str = DEFAULT_DB_PATH):
        self.path = os.path.abspath(path)
        self._signatures: dict[str, ThreatSignature] = {}
        self.last_update: Optional[str] = None
        self.load()

    def load(self) -> None:
        self._signatures.clear()
        if not os.path.exists(self.path):
            self._write_default()
        with open(self.path, "r", encoding="utf-8") as f:
            data = json.load(f)
        self.last_update = data.get("last_update")
        for entry in data.get("signatures", []):
            sig = ThreatSignature(
                name=entry["name"],
                sha256=entry["sha256"].lower(),
                danger_level=entry.get("danger_level", "moyen"),
                description=entry.get("description", ""),
                category=entry.get("category", "generique"),
            )
            self._signatures[sig.sha256] = sig

    def _write_default(self) -> None:
        os.makedirs(os.path.dirname(self.path), exist_ok=True)
        default = {
            "last_update": "2026-06-22",
            "signatures": [
                {
                    "name": "EICAR-Test-File",
                    "sha256": "275a021bbfb6489e54d471899f7db9d1663fc695ec2fe2a2c4538aabf651fd0f",
                    "danger_level": "faible",
                    "description": (
                        "Fichier de test standard de l'industrie (EICAR). "
                        "Ne contient aucun code malveillant : il sert uniquement "
                        "a verifier que la detection antivirus fonctionne."
                    ),
                    "category": "fichier_test",
                },
                {
                    "name": "Generic.Ransomware.Marker",
                    "sha256": "0000000000000000000000000000000000000000000000000000000000aaaa",
                    "danger_level": "critique",
                    "description": (
                        "Exemple de signature generique pour demonstration. "
                        "Remplacez par de vraies signatures issues d'un flux "
                        "de threat intelligence."
                    ),
                    "category": "exemple",
                },
                {
                    "name": "Generic.Trojan.Sample",
                    "sha256": "1111111111111111111111111111111111111111111111111111111111bbbb",
                    "danger_level": "eleve",
                    "description": "Exemple de signature generique pour demonstration.",
                    "category": "exemple",
                },
            ],
        }
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(default, f, indent=2, ensure_ascii=False)

    def lookup(self, sha256_hash: str) -> Optional[ThreatSignature]:
        return self._signatures.get(sha256_hash.lower())

    def count(self) -> int:
        return len(self._signatures)

    def add_signature(self, sig: ThreatSignature, persist: bool = True) -> None:
        self._signatures[sig.sha256.lower()] = sig
        if persist:
            self.save()

    def remove_signature(self, sha256_hash: str, persist: bool = True) -> bool:
        existed = self._signatures.pop(sha256_hash.lower(), None) is not None
        if existed and persist:
            self.save()
        return existed

    def save(self) -> None:
        data = {
            "last_update": self.last_update,
            "signatures": [asdict(s) for s in self._signatures.values()],
        }
        with open(self.path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)

    def all_signatures(self) -> list[ThreatSignature]:
        return list(self._signatures.values())
