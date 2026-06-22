"""
Skooby Shield - Surveillance reseau
Liste les connexions reseau actives et signale les ports inhabituels
souvent associes a des outils d'acces distant non autorise ou des canaux
de commande-et-controle (C2).
"""
from __future__ import annotations

from dataclasses import dataclass

try:
    import psutil
    PSUTIL_AVAILABLE = True
except ImportError:  # pragma: no cover
    PSUTIL_AVAILABLE = False

# Ports frequemment associes a des outils d'acces distant detournes / RAT connus
SUSPICIOUS_PORTS = {4444, 1337, 31337, 6666, 6667, 12345, 54321, 5555}


@dataclass
class ConnectionInfo:
    pid: int
    process_name: str
    local_address: str
    remote_address: str
    status: str
    is_suspicious: bool


def list_active_connections() -> list[ConnectionInfo]:
    if not PSUTIL_AVAILABLE:
        return []
    results = []
    try:
        conns = psutil.net_connections(kind="inet")
    except (psutil.AccessDenied, PermissionError):
        return []
    for c in conns:
        if not c.raddr:
            continue
        try:
            proc_name = psutil.Process(c.pid).name() if c.pid else "(systeme)"
        except (psutil.NoSuchProcess, psutil.AccessDenied, Exception):
            proc_name = "(inconnu)"
        remote_port = c.raddr.port if c.raddr else 0
        results.append(
            ConnectionInfo(
                pid=c.pid or 0,
                process_name=proc_name,
                local_address=f"{c.laddr.ip}:{c.laddr.port}" if c.laddr else "",
                remote_address=f"{c.raddr.ip}:{c.raddr.port}" if c.raddr else "",
                status=c.status,
                is_suspicious=remote_port in SUSPICIOUS_PORTS,
            )
        )
    return sorted(results, key=lambda r: r.is_suspicious, reverse=True)
