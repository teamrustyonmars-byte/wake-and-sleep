"""Start with the session only when the user turns it on."""

from __future__ import annotations

from pathlib import Path


def autostart_file(system: str, home: Path) -> Path:
    if system == "windows":
        return home / "AppData" / "Roaming" / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup" / "WakeAndSleep.cmd"
    return home / ".config" / "autostart" / "wake-and-sleep.desktop"


def apply_autostart(enabled: bool, system: str, home: Path, exe: str) -> Path:
    path = autostart_file(system, home)
    if not enabled:
        if path.exists():
            path.unlink()
        return path
    path.parent.mkdir(parents=True, exist_ok=True)
    if system == "windows":
        path.write_text(f'@echo off\r\nstart "" "{exe}"\r\n', encoding="utf-8")
    else:
        path.write_text(
            "\n".join(
                [
                    "[Desktop Entry]",
                    "Type=Application",
                    "Name=Wake and Sleep",
                    "Comment=Wake, check, and sleep home computers",
                    f"Exec={exe}",
                    "Terminal=false",
                    "X-GNOME-Autostart-enabled=true",
                    "",
                ]
            ),
            encoding="utf-8",
        )
    return path
