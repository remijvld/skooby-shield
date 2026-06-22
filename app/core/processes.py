"""
Skooby Shield - Processus actifs
Liste les processus en cours d'execution avec une indication simple de
confiance (chemin dans Windows/Program Files = connu, sinon "inconnu").
"""
from __future__ import annotations

from dataclasses import dataclass

try:
    import psutil
    PSUTIL_AVAILABLE = True
except ImportError:  # pragma: no cover
    PSUTIL_AVAILABLE = False


@dataclass
class ProcessInfo:
    pid: int
    name: str
    exe_path: str
    cpu_percent: float
    memory_mb: float
    is_known: bool
    username: str


def _looks_trusted(exe_path: str) -> bool:
    if not exe_path:
        return False
    trusted_dirs = ("\\windows\\", "\\program files\\", "\\program files (x86)\\", "/usr/", "/bin/", "/lib/")
    return any(td in exe_path.lower() for td in trusted_dirs)


def list_active_processes() -> list[ProcessInfo]:
    if not PSUTIL_AVAILABLE:
        return []
    results = []
    for p in psutil.process_iter(["pid", "name", "exe", "memory_info", "username"]):
        try:
            info = p.info
            exe = info.get("exe") or ""
            mem = info.get("memory_info")
            mem_mb = (mem.rss / (1024 * 1024)) if mem else 0.0
            results.append(
                ProcessInfo(
                    pid=info.get("pid", 0),
                    name=info.get("name") or "(inconnu)",
                    exe_path=exe,
                    cpu_percent=p.cpu_percent(interval=None),
                    memory_mb=round(mem_mb, 1),
                    is_known=_looks_trusted(exe),
                    username=info.get("username") or "",
                )
            )
        except (psutil.NoSuchProcess, psutil.AccessDenied, Exception):
            continue
    return sorted(results, key=lambda r: r.memory_mb, reverse=True)
