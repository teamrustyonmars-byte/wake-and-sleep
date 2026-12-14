"""Build the sleep and shut-down commands. They refuse without a confirmation."""

from __future__ import annotations


class Refused(Exception):
    """The app will not run this power command."""


WINDOWS_SLEEP_NOTE = (
    "Windows sleep from another PC is not available with shutdown /m. "
    "Use Shut down, or set the machine to SSH if it runs an SSH server."
)


def _ssh(machine: dict, remote: list[str]) -> list[str]:
    argv = ["ssh", "-o", "BatchMode=yes", "-o", "StrictHostKeyChecking=yes"]
    key = machine.get("ssh_key") or ""
    if key:
        argv.extend(["-i", key])
    user = machine.get("ssh_user") or "admin"
    host = machine.get("host") or ""
    argv.append(f"{user}@{host}")
    argv.extend(remote)
    return argv


def _guard(machine: dict, confirm: bool) -> None:
    if not confirm:
        raise Refused("Confirmation is required.")
    if machine.get("never_off"):
        raise Refused("This machine is marked never off.")


def sleep_command(machine: dict, confirm: bool) -> tuple[list[str] | None, str]:
    _guard(machine, confirm)
    system = (machine.get("os") or "linux").lower()
    if system == "windows":
        return None, WINDOWS_SLEEP_NOTE
    if system == "macos":
        return _ssh(machine, ["sudo", "-n", "pmset", "sleepnow"]), ""
    return _ssh(machine, ["sudo", "-n", "systemctl", "suspend"]), ""


def shutdown_command(machine: dict, confirm: bool) -> tuple[list[str], str]:
    _guard(machine, confirm)
    system = (machine.get("os") or "linux").lower()
    host = machine.get("host") or ""
    if system == "windows":
        return [
            "shutdown",
            "/s",
            "/m",
            "\\\\" + host,
            "/t",
            "30",
            "/c",
            "Wake and Sleep",
        ], ""
    if system == "macos":
        return _ssh(machine, ["sudo", "-n", "shutdown", "-h", "now"]), ""
    return _ssh(machine, ["sudo", "-n", "systemctl", "poweroff"]), ""
