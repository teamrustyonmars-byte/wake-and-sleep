"""Is the machine answering? Ping, plus an optional TCP port."""

from __future__ import annotations

import socket
import subprocess


def ping_host(host: str) -> bool:
    if not host or host.startswith("-") or any(ch.isspace() for ch in host):
        return False
    try:
        proc = subprocess.run(
            ["ping", "-c", "1", "-W", "2", host],
            capture_output=True,
            text=True,
            timeout=8,
        )
    except (FileNotFoundError, subprocess.TimeoutExpired):
        return False
    return proc.returncode == 0


def port_open(host: str, port: int, timeout: float = 2) -> bool:
    try:
        with socket.create_connection((host, int(port)), timeout=timeout):
            return True
    except OSError:
        return False


def probe(machine: dict, ping=ping_host, tcp=port_open) -> tuple[str, str]:
    host = machine.get("host") or ""
    if not ping(host):
        return "down", "No answer."
    port = machine.get("check_port")
    if port:
        if not tcp(host, int(port)):
            return "down", "Up, port closed."
    return "up", "It answers."
