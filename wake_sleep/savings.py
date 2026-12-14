"""Estimate watt-hours from the time this app saw a machine stay off."""

from __future__ import annotations

from datetime import datetime


def watt_hours(hours: float, watts: float) -> float:
    return float(hours) * float(watts)


def observe(record: dict, previous: str, current: str, watts: float, now: datetime) -> dict:
    """Update one machine record. previous and current are up or down."""
    record = {
        "down_since": record.get("down_since"),
        "watt_hours": float(record.get("watt_hours") or 0),
    }
    if previous == "up" and current == "down":
        record["down_since"] = now.isoformat()
    elif previous == "down" and current == "up" and record["down_since"]:
        start = datetime.fromisoformat(record["down_since"])
        hours = (now - start).total_seconds() / 3600
        record["watt_hours"] += watt_hours(hours, watts)
        record["down_since"] = None
    return record


def total_watt_hours(records: dict) -> float:
    return sum(float(item.get("watt_hours") or 0) for item in records.values())
