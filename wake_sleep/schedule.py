"""Once-a-day wake and sleep times. Hold and never-off skip scheduled sleep."""

from __future__ import annotations

from datetime import datetime


def planned(machine: dict, status: str, now: datetime, fired: dict | None = None) -> str | None:
    fired = fired or {}
    today = now.date().isoformat()
    clock = now.strftime("%H:%M")
    if machine.get("wake_at") == clock and status == "down" and fired.get("wake") != today:
        return "wake"
    if (
        machine.get("sleep_at") == clock
        and status == "up"
        and not machine.get("hold")
        and not machine.get("never_off")
        and fired.get("sleep") != today
    ):
        return "sleep"
    return None
