"""
Skooby Shield - Quarantaine
Isole les fichiers dangereux dans un dossier securise. Les fichiers sont
renommes (extension neutralisee) et leurs metadonnees d'origine sont
sauvegardees dans un index JSON pour permettre une restauration fiable.
"""
from __future__ import annotations

import json
import os
import shutil
import time
import uuid
from dataclasses import dataclass, asdict
from datetime import datetime
from typing import Optional

QUARANTINE_DIR_NAME = "quarantine"
INDEX_FILE_NAME = "quarantine_index.json"


@dataclass
class QuarantinedFile:
    id: str
    original_name: str
    original_path: str
    quarantine_filename: str
    size_bytes: int
    sha256: str
    reason: str
    danger_level: str
    quarantined_at: str

    @property
    def quarantined_at_human(self) -> str:
        return self.quarantined_at


class QuarantineManager:
    def __init__(self, app_data_dir: str):
        self.dir = os.path.join(app_data_dir, QUARANTINE_DIR_NAME)
        self.index_path = os.path.join(app_data_dir, INDEX_FILE_NAME)
        os.makedirs(self.dir, exist_ok=True)
        self._index: dict[str, QuarantinedFile] = {}
        self._load_index()

    def _load_index(self) -> None:
        if os.path.exists(self.index_path):
            with open(self.index_path, "r", encoding="utf-8") as f:
                raw = json.load(f)
            self._index = {k: QuarantinedFile(**v) for k, v in raw.items()}

    def _save_index(self) -> None:
        with open(self.index_path, "w", encoding="utf-8") as f:
            json.dump({k: asdict(v) for k, v in self._index.items()}, f, indent=2, ensure_ascii=False)

    def quarantine_file(self, source_path: str, sha256: str, reason: str, danger_level: str) -> QuarantinedFile:
        """Deplace le fichier vers la quarantaine. Le nom est obfusque (.skbq) pour empecher
        toute execution accidentelle, meme si l'utilisateur explore le dossier manuellement."""
        file_id = uuid.uuid4().hex[:12]
        size = os.path.getsize(source_path)
        dest_name = f"{file_id}.skbq"
        dest_path = os.path.join(self.dir, dest_name)
        shutil.move(source_path, dest_path)
        # Retire les permissions d'execution la ou c'est possible (no-op silencieux sous Windows)
        try:
            os.chmod(dest_path, 0o600)
        except OSError:
            pass

        record = QuarantinedFile(
            id=file_id,
            original_name=os.path.basename(source_path),
            original_path=os.path.abspath(source_path),
            quarantine_filename=dest_name,
            size_bytes=size,
            sha256=sha256,
            reason=reason,
            danger_level=danger_level,
            quarantined_at=datetime.now().strftime("%d/%m/%Y %H:%M"),
        )
        self._index[file_id] = record
        self._save_index()
        return record

    def list_files(self) -> list[QuarantinedFile]:
        return sorted(self._index.values(), key=lambda r: r.quarantined_at, reverse=True)

    def restore(self, file_id: str, restore_to: Optional[str] = None) -> bool:
        record = self._index.get(file_id)
        if not record:
            return False
        dest = restore_to or record.original_path
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        src = os.path.join(self.dir, record.quarantine_filename)
        if not os.path.exists(src):
            return False
        # Evite d'ecraser un fichier existant
        if os.path.exists(dest):
            root, ext = os.path.splitext(dest)
            dest = f"{root}_restaure{ext}"
        shutil.move(src, dest)
        try:
            os.chmod(dest, 0o644)
        except OSError:
            pass
        del self._index[file_id]
        self._save_index()
        return True

    def delete_permanently(self, file_id: str) -> bool:
        record = self._index.get(file_id)
        if not record:
            return False
        src = os.path.join(self.dir, record.quarantine_filename)
        if os.path.exists(src):
            os.remove(src)
        del self._index[file_id]
        self._save_index()
        return True

    def count(self) -> int:
        return len(self._index)
