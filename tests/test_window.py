"""The window builds off-screen with the two example machines."""

from __future__ import annotations

import json
from pathlib import Path

from PySide6.QtWidgets import QApplication, QPushButton

from wake_sleep.window import MainWindow


def _examples() -> dict:
    path = Path(__file__).resolve().parents[1] / "config.example.json"
    return json.loads(path.read_text(encoding="utf-8"))


def test_selftest_loads_sample_and_exits_zero():
    from wake_sleep.__main__ import main

    assert main(["--selftest"]) == 0


def test_window_builds_and_locks_never_off():
    app = QApplication.instance() or QApplication([])
    config = _examples()
    state = {"records": {}, "fired": {}}
    window = MainWindow(
        config,
        state,
        on_save=lambda: None,
        prober=lambda machine: ("up", "It answers.") if machine["name"] == "nas" else ("down", "No answer."),
        sender=lambda *_args: b"",
        runner=lambda *_args: None,
    )
    window.show()
    app.processEvents()
    assert window.windowTitle() == "Wake & Sleep"
    sleeps = [button for button in window.findChildren(QPushButton) if button.text() == "Sleep"]
    assert sleeps[0].isEnabled() is False
    assert sleeps[1].isEnabled() is True
    window.close()
    app.processEvents()
