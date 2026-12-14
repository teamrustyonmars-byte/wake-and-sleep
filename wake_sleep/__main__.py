"""python -m wake_sleep"""

from __future__ import annotations

import argparse
import os
import sys
from pathlib import Path

from PySide6.QtWidgets import QApplication

from wake_sleep.autostart import apply_autostart
from wake_sleep.config import default_config_path, load_config, load_state, save_config, save_state, state_path_for
from wake_sleep.window import MainWindow


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Wake, check, and sleep home computers.")
    parser.add_argument("--config", help="Path to machines.json")
    args = parser.parse_args(argv)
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
