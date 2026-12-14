"""Is the machine answering? Ping, plus an optional TCP port."""

from __future__ import annotations

import socket
import subprocess
import sys


def ping_host(host: str) -> bool | None:
    if not host or host.startswith("-") or any(ch.isspace() for ch in host):
        return None
    options = ["-n", "1", "-w", "2000"] if sys.platform == "win32" else ["-c", "1", "-W", "2"]
    try:
        proc = subprocess.run(
            ["ping", *options, host],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            timeout=8,
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    if proc.returncode not in (0, 1):
        return None
    return proc.returncode == 0


def port_open(host: str, port: int, timeout: float = 2) -> bool:
    try:
        with socket.create_connection((host, int(port)), timeout=timeout):
            return True
    except OSError:
        return False


def probe(machine: dict, ping=ping_host, tcp=port_open) -> tuple[str, str]:
    host = machine.get("host") or ""
    reachable = ping(host)
    if reachable is None:
        return "unknown", "Ping could not check this host."
    if not reachable:
        return "down", "No answer."
    port = machine.get("check_port")
    if port:
        if not tcp(host, int(port)):
            return "down", "Up, port closed."
    return "up", "It answers."
