"""
Skooby Shield - Mises a jour
Verifie la version actuelle face a un manifeste distant (JSON). Aucun
serveur n'est fourni par defaut: ce module est cable et pret a fonctionner
des qu'une URL de manifeste est configuree (ex: hebergee sur GitHub Pages,
S3, ou votre propre site). Tant qu'aucune URL n'est configuree, il indique
simplement que l'application est a jour.
"""
from __future__ import annotations

import json
from dataclasses import dataclass
from typing import Optional

APP_VERSION = "1.0.0"


@dataclass
class UpdateCheckResult:
    current_version: str
    latest_version: str
    update_available: bool
    download_url: str = ""
    error: Optional[str] = None


def check_for_updates(manifest_url: str = "") -> UpdateCheckResult:
    if not manifest_url:
        return UpdateCheckResult(current_version=APP_VERSION, latest_version=APP_VERSION, update_available=False)
    try:
        import urllib.request
        with urllib.request.urlopen(manifest_url, timeout=5) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        latest = data.get("version", APP_VERSION)
        url = data.get("download_url", "")
        return UpdateCheckResult(
            current_version=APP_VERSION,
            latest_version=latest,
            update_available=_version_tuple(latest) > _version_tuple(APP_VERSION),
            download_url=url,
        )
    except Exception as exc:
        return UpdateCheckResult(
            current_version=APP_VERSION, latest_version=APP_VERSION, update_available=False, error=str(exc)
        )


def _version_tuple(v: str) -> tuple:
    try:
        return tuple(int(x) for x in v.split("."))
    except ValueError:
        return (0,)
