"""python -m wake_sleep"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from PySide6.QtWidgets import QApplication

from wake_sleep.autostart import apply_autostart
from wake_sleep.config import default_config_path, load_config, load_state, save_config, save_state, state_path_for
from wake_sleep.packet import magic_packet
from wake_sleep.window import MainWindow


def sample_config_path() -> Path:
    candidates = [
        Path.cwd() / "config.example.json",
        Path(__file__).resolve().parents[1] / "config.example.json",
    ]
    for path in candidates:
        if path.is_file():
            return path
    raise FileNotFoundError("config.example.json")


def run_selftest() -> int:
    """Load the sample list, build one magic packet, open and close off-screen."""
    config = load_config(sample_config_path())
    machines = config.get("machines") or []
    if not machines or not machines[0].get("mac"):
        return 1
    packet = magic_packet(machines[0]["mac"])
    if len(packet) != 102:
        return 1
    app = QApplication.instance() or QApplication([sys.argv[0]])
    window = MainWindow(
        config,
        {"records": {}, "fired": {}},
        on_save=lambda: None,
        prober=lambda _machine: ("down", "selftest"),
        sender=lambda *_args: b"",
        runner=lambda *_args: None,
    )
    window.status_timer.stop()
    window.schedule_timer.stop()
    window.move(-20000, -20000)
    window.show()
    app.processEvents()
    opened = window.isVisible()
    window.close()
    app.processEvents()
    return 0 if opened else 1


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Wake, check, and sleep home computers.")
    parser.add_argument("--config", help="Path to machines.json")
    parser.add_argument(
        "--selftest",
        action="store_true",
        help="Load the sample config, build one magic packet, open and close the window off-screen, then exit.",
    )
    args = parser.parse_args(argv)
    if args.selftest:
        return run_selftest()
    path = Path(args.config) if args.config else default_config_path()
    config = load_config(path)
    state = load_state(state_path_for(path))
    app = QApplication([sys.argv[0]])
    system = "windows" if os.name == "nt" else "linux"
    exe = sys.executable if getattr(sys, "frozen", False) else f"{sys.executable} -m wake_sleep"
    seen = {"flag": None}

    def persist() -> None:
        save_config(path, config)
        save_state(state_path_for(path), state)
        flag = bool(config.get("start_with_session"))
        if seen["flag"] == flag:
            return
        if seen["flag"] is None and not flag:
            # Opening the app must not create a login entry.
            seen["flag"] = False
            return
        apply_autostart(flag, system, Path.home(), exe)
        seen["flag"] = flag

    window = MainWindow(config, state, persist)
    window.attach_tray()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
