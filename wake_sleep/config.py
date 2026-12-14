"""Machine list. The sample file uses documentation addresses only."""

from __future__ import annotations

import json
import os
from pathlib import Path


def default_config_path() -> Path:
    if os.name == "nt":
        base = os.environ.get("APPDATA") or str(Path.home() / "AppData" / "Roaming")
        return Path(base) / "wake-and-sleep" / "machines.json"
    base = os.environ.get("XDG_CONFIG_HOME") or str(Path.home() / ".config")
    return Path(base) / "wake-and-sleep" / "machines.json"


def state_path_for(config_path: Path) -> Path:
    return config_path.with_name("state.json")


def blank_machine() -> dict:
    return {
        "name": "",
        "mac": "",
        "host": "",
        "broadcast": "192.0.2.255",
        "wol_port": 9,
        "check_port": None,
        "os": "linux",
        "ssh_user": "admin",
        "ssh_key": "",
        "never_off": False,
        "hold": False,
        "watts": 40,
        "wake_at": "",
        "sleep_at": "",
    }


def load_config(path: Path) -> dict:
    if not path.is_file():
        return {"start_with_session": False, "machines": []}
    data = json.loads(path.read_text(encoding="utf-8"))
    data.setdefault("start_with_session", False)
    machines = []
    for item in data.get("machines") or []:
        machine = blank_machine()
        machine.update(item)
        if machine["check_port"] in ("", None):
            machine["check_port"] = None
        machines.append(machine)
    data["machines"] = machines
    return data


def save_config(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")


def load_state(path: Path) -> dict:
    if not path.is_file():
        return {"records": {}, "fired": {}}
    data = json.loads(path.read_text(encoding="utf-8"))
    data.setdefault("records", {})
    data.setdefault("fired", {})
    return data


def save_state(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
