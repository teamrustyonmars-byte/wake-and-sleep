"""Wake-on-LAN magic packet. No shell."""

from __future__ import annotations

import socket


def mac_bytes(mac: str) -> bytes:
    raw = bytes.fromhex(mac.replace(":", "").replace("-", "").strip())
    if len(raw) != 6:
        raise ValueError("MAC address must be 6 bytes.")
    return raw


def magic_packet(mac: str) -> bytes:
    raw = mac_bytes(mac)
    return b"\xff" * 6 + raw * 16


def send_magic(mac: str, broadcast: str, port: int = 9, bind_host: str | None = None) -> bytes:
    packet = magic_packet(mac)
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        if bind_host:
            sock.bind((bind_host, 0))
        sock.sendto(packet, (broadcast, int(port)))
    finally:
        sock.close()
    return packet
