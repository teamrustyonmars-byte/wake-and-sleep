"""Logic tests. No network, no SSH, no real login entry."""

from __future__ import annotations

import socket
from datetime import datetime, timedelta

import pytest

from wake_sleep.autostart import apply_autostart, autostart_file
from wake_sleep.packet import magic_packet, send_magic
from wake_sleep.power import WINDOWS_SLEEP_NOTE, Refused, shutdown_command, sleep_command
from wake_sleep.savings import observe, watt_hours
from wake_sleep.schedule import planned
from wake_sleep.status import probe


def test_magic_packet_shape():
    packet = magic_packet("AA:BB:CC:DD:EE:FF")
    assert len(packet) == 102
    assert packet[:6] == b"\xff" * 6
    assert packet[6:12] == bytes.fromhex("AABBCCDDEEFF")
    assert packet.endswith(bytes.fromhex("AABBCCDDEEFF"))


def test_send_uses_broadcast_and_port(monkeypatch):
    seen = {}

    class FakeSocket:
        def setsockopt(self, *_args):
            return None

        def bind(self, *_args):
            return None

        def sendto(self, payload, address):
            seen["payload"] = payload
            seen["address"] = address
            return len(payload)

        def close(self):
            return None

    monkeypatch.setattr(socket, "socket", lambda *_args: FakeSocket())
    send_magic("AA:BB:CC:DD:EE:FF", "192.0.2.255", 9)
    assert seen["address"] == ("192.0.2.255", 9)
    assert len(seen["payload"]) == 102


def test_confirm_required_and_never_off():
    machine = {"name": "media-pc", "host": "192.0.2.50", "os": "linux", "ssh_user": "admin", "never_off": False}
    with pytest.raises(Refused):
        sleep_command(machine, confirm=False)
    with pytest.raises(Refused):
        shutdown_command(machine, confirm=False)
    locked = dict(machine, never_off=True)
    with pytest.raises(Refused):
        sleep_command(locked, confirm=True)
    with pytest.raises(Refused):
        shutdown_command(locked, confirm=True)


def test_hold_skips_scheduled_sleep_not_manual():
    now = datetime(2026, 12, 13, 23, 0)
    machine = {
        "name": "media-pc",
        "host": "192.0.2.50",
        "os": "linux",
        "ssh_user": "admin",
        "never_off": False,
        "hold": True,
        "wake_at": "08:00",
        "sleep_at": "23:00",
    }
    assert planned(machine, "up", now, {}) is None
    manual = sleep_command(dict(machine, hold=True), confirm=True)
    assert manual[0][-1] == "suspend"
    free = dict(machine, hold=False)
    assert planned(free, "up", now, {}) == "sleep"
    assert planned(free, "up", now, {"sleep": "2026-12-13"}) is None


def test_windows_sleep_sends_nothing():
    machine = {"name": "media-pc", "host": "192.0.2.50", "os": "windows", "never_off": False}
    argv, note = sleep_command(machine, confirm=True)
    assert argv is None
    assert note == WINDOWS_SLEEP_NOTE
    off, note = shutdown_command(machine, confirm=True)
    assert off[0] == "shutdown"
    assert off[3] == "\\\\192.0.2.50"
    assert note == ""


def test_savings_two_hours():
    assert watt_hours(2, 80) == 160
    start = datetime(2026, 12, 13, 1, 0)
    end = start + timedelta(hours=2)
    down = observe({}, "up", "down", 80, start)
    up = observe(down, "down", "up", 80, end)
    assert up["watt_hours"] == 160
    assert up["down_since"] is None


def test_schedule_once_per_day():
    now = datetime(2026, 12, 13, 8, 0)
    machine = {"wake_at": "08:00", "sleep_at": "23:00", "hold": False, "never_off": False}
    assert planned(machine, "down", now, {}) == "wake"
    assert planned(machine, "down", now, {"wake": "2026-12-13"}) is None
    later = datetime(2026, 12, 14, 8, 0)
    assert planned(machine, "down", later, {"wake": "2026-12-13"}) == "wake"


def test_autostart_absent_until_enabled(tmp_path):
    path = autostart_file("linux", tmp_path)
    assert not path.exists()
    apply_autostart(False, "linux", tmp_path, "/usr/bin/python3 -m wake_sleep")
    assert not path.exists()
    apply_autostart(True, "linux", tmp_path, "/usr/bin/python3 -m wake_sleep")
    assert path.is_file()
    assert "Exec=" in path.read_text(encoding="utf-8")
    apply_autostart(False, "linux", tmp_path, "/usr/bin/python3 -m wake_sleep")
    assert not path.exists()


def test_probe_words():
    machine = {"host": "192.0.2.50", "check_port": 22}
    assert probe(machine, ping=lambda _h: False, tcp=lambda *_a: True) == ("down", "No answer.")
    assert probe(machine, ping=lambda _h: True, tcp=lambda *_a: False) == ("down", "Up, port closed.")
    assert probe(machine, ping=lambda _h: True, tcp=lambda *_a: True) == ("up", "It answers.")


@pytest.mark.parametrize(
    ("platform", "options"),
    [("win32", ["-n", "1", "-w", "2000"]), ("linux", ["-c", "1", "-W", "2"])],
)
def test_status_ping_uses_native_timeout(monkeypatch, platform, options):
    from types import SimpleNamespace
    from wake_sleep import status

    calls = []

    def run(argv, **kwargs):
        calls.append(argv)
        return SimpleNamespace(returncode=0)

    monkeypatch.setattr("sys.platform", platform)
    monkeypatch.setattr(status.subprocess, "run", run)
    assert status.probe({"host": "192.0.2.50"}) == ("up", "It answers.")
    assert calls == [["ping", *options, "192.0.2.50"]]


def test_local_ping_error_does_not_trigger_scheduled_wake(monkeypatch):
    from types import SimpleNamespace
    from wake_sleep import status

    machine = {"host": "192.0.2.50", "wake_at": "08:00"}
    monkeypatch.setattr(status.subprocess, "run", lambda *a, **kw: SimpleNamespace(returncode=2))
    state, reason = status.probe(machine)
    assert state == "unknown"
    assert "Ping" in reason
    assert planned(machine, state, datetime(2026, 12, 14, 8, 0)) is None
