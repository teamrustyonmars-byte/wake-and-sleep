"""Desktop window and tray. Closing hides to the tray when a tray exists."""

from __future__ import annotations

from datetime import datetime

from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QAction, QColor, QIcon, QPainter, QPen, QPixmap
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QSystemTrayIcon,
    QVBoxLayout,
    QWidget,
)

from wake_sleep.packet import send_magic
from wake_sleep.power import WINDOWS_SLEEP_NOTE, shutdown_command, sleep_command
from wake_sleep.savings import observe, total_watt_hours
from wake_sleep.schedule import planned
from wake_sleep.status import probe

STYLE = """
QWidget { background: #071422; color: #e7f1f8; font-size: 16px; }
QFrame#card { background: #10263d; border: 1px solid #1e4468; border-radius: 12px; }
QLabel#title { font-size: 28px; font-weight: 700; }
QLabel#muted, QLabel#detail { color: #93b0c8; }
QPushButton {
  background: #14344f; color: #e7f1f8; border: 1px solid #1e4468;
  border-radius: 8px; padding: 8px 12px; font-size: 16px;
}
QPushButton:disabled { color: #5c7388; background: #0c1c2e; }
QCheckBox { color: #e7f1f8; spacing: 8px; background: transparent; }
QCheckBox::indicator {
  width: 18px; height: 18px;
  border: 1px solid #1e4468; border-radius: 4px; background: #071422;
}
QCheckBox::indicator:checked { background: #38bdf8; border-color: #38bdf8; }
QScrollArea { border: none; background: #071422; }
QLineEdit, QSpinBox, QComboBox {
  background: #071422; color: #e7f1f8; border: 1px solid #1e4468;
  border-radius: 6px; padding: 6px; font-size: 16px;
}
"""


def _monitor_icon() -> QIcon:
    pix = QPixmap(36, 36)
    pix.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pix)
    painter.setPen(QPen(QColor("#38bdf8"), 2))
    painter.setBrush(QColor("#071422"))
    painter.drawRoundedRect(4, 6, 28, 18, 3, 3)
    painter.drawLine(12, 28, 24, 28)
    painter.drawLine(18, 24, 18, 28)
    painter.end()
    return QIcon(pix)


def _dot(color: str) -> QPixmap:
    pix = QPixmap(18, 18)
    pix.fill(Qt.GlobalColor.transparent)
    painter = QPainter(pix)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(QColor(color))
    painter.drawEllipse(1, 1, 16, 16)
    painter.end()
    return pix


class EditDialog(QDialog):
    def __init__(self, machine: dict, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Machine")
        self.setStyleSheet(STYLE)
        form = QFormLayout(self)
        self.fields = {}
        for key, label in (
            ("name", "Name"),
            ("mac", "MAC"),
            ("host", "IP or hostname"),
            ("broadcast", "Broadcast"),
            ("ssh_user", "SSH user"),
            ("ssh_key", "SSH key path"),
            ("wake_at", "Wake at HH:MM"),
            ("sleep_at", "Sleep at HH:MM"),
        ):
            edit = QLineEdit(str(machine.get(key) or ""))
            self.fields[key] = edit
            form.addRow(label, edit)
        self.port = QSpinBox()
        self.port.setRange(1, 65535)
        self.port.setValue(int(machine.get("wol_port") or 9))
        form.addRow("Wake port", self.port)
        self.check_port = QLineEdit("" if not machine.get("check_port") else str(machine["check_port"]))
        form.addRow("Check port", self.check_port)
        self.os = QComboBox()
        self.os.addItems(["linux", "macos", "windows"])
        self.os.setCurrentText((machine.get("os") or "linux").lower())
        form.addRow("System", self.os)
        self.watts = QSpinBox()
        self.watts.setRange(0, 2000)
        self.watts.setValue(int(machine.get("watts") or 0))
        form.addRow("Watts", self.watts)
        self.never = QCheckBox("Never turn this off")
        self.never.setChecked(bool(machine.get("never_off")))
        form.addRow(self.never)
        note = QLabel(
            "Linux and macOS need SSH and passwordless sudo for the power command. "
            "Windows shut down needs the right to use shutdown /m. "
            "Wake needs the machine's wake-on-LAN turned on in its own firmware."
        )
        note.setWordWrap(True)
        note.setObjectName("muted")
        form.addRow(note)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.button(QDialogButtonBox.StandardButton.Ok).setText("Save")
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        form.addRow(buttons)

    def machine(self) -> dict:
        data = {key: edit.text().strip() for key, edit in self.fields.items()}
        port_text = self.check_port.text().strip()
        data.update(
            {
                "wol_port": int(self.port.value()),
                "check_port": int(port_text) if port_text else None,
                "os": self.os.currentText(),
                "watts": int(self.watts.value()),
                "never_off": self.never.isChecked(),
                "hold": False,
            }
        )
        return data


class MainWindow(QMainWindow):
    def __init__(self, config: dict, state: dict, on_save, prober=probe, sender=send_magic, runner=None):
        super().__init__()
        self.config = config
        self.state = state
        self.on_save = on_save
        self.prober = prober
        self.sender = sender
        self.runner = runner
        self.quitting = False
        self.tray = None
        self.cards = []
        self.setWindowTitle("Wake & Sleep")
        self.resize(1100, 700)
        self.setStyleSheet(STYLE)
        root = QWidget()
        self.setCentralWidget(root)
        layout = QVBoxLayout(root)
        title = QLabel("Wake & Sleep")
        title.setObjectName("title")
        sub = QLabel("Wake, check, and sleep the computers on your home network.")
        sub.setObjectName("muted")
        layout.addWidget(title)
        layout.addWidget(sub)
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.list_host = QWidget()
        self.list_layout = QVBoxLayout(self.list_host)
        self.scroll.setWidget(self.list_host)
        layout.addWidget(self.scroll, 1)
        self.savings = QLabel()
        self.savings.setObjectName("detail")
        layout.addWidget(self.savings)
        safety = QLabel("This asks you to confirm, then turns that computer off.")
        safety.setObjectName("muted")
        safety.setWordWrap(True)
        layout.addWidget(safety)
        bar = QHBoxLayout()
        add = QPushButton("Add")
        add.clicked.connect(self.add_machine)
        self.session = QCheckBox("Start when I sign in")
        self.session.setChecked(bool(config.get("start_with_session")))
        self.session.toggled.connect(self._session_toggled)
        bar.addWidget(add)
        bar.addWidget(self.session)
        bar.addStretch(1)
        layout.addLayout(bar)
        self.rebuild()
        self.status_timer = QTimer(self)
        self.status_timer.setInterval(15000)
        self.status_timer.timeout.connect(self.refresh_status)
        self.status_timer.start()
        self.schedule_timer = QTimer(self)
        self.schedule_timer.setInterval(30000)
        self.schedule_timer.timeout.connect(self.run_schedule)
        self.schedule_timer.start()
        QTimer.singleShot(200, self.refresh_status)

    def rebuild(self) -> None:
        while self.list_layout.count():
            item = self.list_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()
        self.cards = []
        for index, machine in enumerate(self.config.get("machines") or []):
            self.cards.append(self._card(index, machine))
        self._paint_savings()

    def _card(self, index: int, machine: dict) -> dict:
        frame = QFrame()
        frame.setObjectName("card")
        row = QHBoxLayout(frame)
        icon = QLabel()
        icon.setPixmap(_monitor_icon().pixmap(36, 36))
        row.addWidget(icon)
        text = QVBoxLayout()
        name = QLabel(machine.get("name") or "Unnamed")
        status = QLabel("Checking")
        detail = QLabel(self._detail(machine))
        detail.setObjectName("detail")
        detail.setWordWrap(True)
        text.addWidget(name)
        text.addWidget(status)
        text.addWidget(detail)
        row.addLayout(text, 1)
        buttons = QVBoxLayout()
        wake = QPushButton("Wake")
        sleep = QPushButton("Sleep")
        off = QPushButton("Shut down")
        hold = QCheckBox("Hold")
        hold.setChecked(bool(machine.get("hold")))
        edit = QPushButton("Edit")
        locked = bool(machine.get("never_off"))
        sleep.setEnabled(not locked)
        off.setEnabled(not locked)
        wake.clicked.connect(lambda _=False, i=index: self.wake(i))
        sleep.clicked.connect(lambda _=False, i=index: self.sleep(i))
        off.clicked.connect(lambda _=False, i=index: self.shutdown(i))
        hold.toggled.connect(lambda on, i=index: self.set_hold(i, on))
        edit.clicked.connect(lambda _=False, i=index: self.edit(i))
        for widget in (wake, sleep, off, hold, edit):
            buttons.addWidget(widget)
        row.addLayout(buttons)
        self.list_layout.addWidget(frame)
        return {"status": status, "frame": frame, "state": "unknown"}

    def _detail(self, machine: dict) -> str:
        bits = [f"{int(machine.get('watts') or 0)} W"]
        if machine.get("wake_at"):
            bits.append(f"wake {machine['wake_at']}")
        if machine.get("sleep_at"):
            bits.append(f"sleep {machine['sleep_at']}")
        if machine.get("never_off"):
            bits.append("never off")
        if machine.get("os") == "windows":
            bits.append("Windows shut down only")
        return " · ".join(bits)

    def _paint_savings(self) -> None:
        wh = total_watt_hours(self.state.get("records") or {})
        self.savings.setText(f"Saved about {wh / 1000:.2f} kWh ({wh:.0f} Wh) from hours asleep times the watts you entered.")

    def apply_status(self, index: int, state: str, reason: str) -> None:
        if index >= len(self.cards):
            return
        card = self.cards[index]
        previous = card["state"]
        card["state"] = state
        color = {"up": "#1faa4a", "down": "#e24b4b"}.get(state, "#8aa0b4")
        card["status"].setStyleSheet(f"color: {color}; font-weight: 700;")
        card["status"].setText(f"{state} — {reason}")
        machine = self.config["machines"][index]
        if previous in {"up", "down"} and state in {"up", "down"} and previous != state:
            key = machine.get("name") or str(index)
            records = self.state.setdefault("records", {})
            records[key] = observe(
                records.get(key) or {},
                previous,
                state,
                float(machine.get("watts") or 0),
                datetime.now().astimezone(),
            )
            self.on_save()
            self._paint_savings()

    def refresh_status(self) -> None:
        for index, machine in enumerate(self.config.get("machines") or []):
            state, reason = self.prober(machine)
            self.apply_status(index, state, reason)

    def wake(self, index: int) -> None:
        machine = self.config["machines"][index]
        try:
            self.sender(machine.get("mac") or "", machine.get("broadcast") or "", int(machine.get("wol_port") or 9))
        except Exception as exc:
            QMessageBox.warning(self, "Wake", str(exc))
            return
        self.apply_status(index, "unknown", "Wake packet sent.")

    def _confirm(self, title: str, machine: dict) -> bool:
        answer = QMessageBox.question(self, title, f"{title} {machine.get('name') or 'this computer'}?")
        return answer == QMessageBox.StandardButton.Yes

    def sleep(self, index: int) -> None:
        machine = self.config["machines"][index]
        if (machine.get("os") or "linux").lower() == "windows":
            QMessageBox.information(self, "Sleep", WINDOWS_SLEEP_NOTE)
            return
        if not self._confirm("Sleep", machine):
            return
        self._run(sleep_command(machine, confirm=True))

    def shutdown(self, index: int) -> None:
        machine = self.config["machines"][index]
        if not self._confirm("Shut down", machine):
            return
        self._run(shutdown_command(machine, confirm=True))

    def _run(self, planned_action: tuple) -> None:
        argv, note = planned_action
        if note and not argv:
            QMessageBox.information(self, "Wake & Sleep", note)
            return
        if self.runner is not None:
            self.runner(argv)
            return
        import subprocess
        subprocess.Popen(argv)

    def set_hold(self, index: int, on: bool) -> None:
        self.config["machines"][index]["hold"] = bool(on)
        self.on_save()

    def edit(self, index: int) -> None:
        current = dict(self.config["machines"][index])
        dialog = EditDialog(current, self)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        updated = dialog.machine()
        updated["hold"] = current.get("hold", False)
        self.config["machines"][index] = updated
        self.on_save()
        self.rebuild()

    def add_machine(self) -> None:
        dialog = EditDialog(
            {
                "name": "",
                "mac": "",
                "host": "",
                "broadcast": "192.0.2.255",
                "wol_port": 9,
                "os": "linux",
                "ssh_user": "admin",
                "watts": 40,
            },
            self,
        )
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        self.config.setdefault("machines", []).append(dialog.machine())
        self.on_save()
        self.rebuild()

    def _session_toggled(self, on: bool) -> None:
        self.config["start_with_session"] = bool(on)
        self.on_save()

    def run_schedule(self, now: datetime | None = None) -> None:
        moment = now or datetime.now().astimezone()
        fired = self.state.setdefault("fired", {})
        changed = False
        for index, machine in enumerate(self.config.get("machines") or []):
            key = machine.get("name") or str(index)
            mark = fired.setdefault(key, {})
            status = self.cards[index]["state"] if index < len(self.cards) else "unknown"
            action = planned(machine, status, moment, mark)
            if action == "wake":
                self.wake(index)
                mark["wake"] = moment.date().isoformat()
                changed = True
            elif action == "sleep":
                mark["sleep"] = moment.date().isoformat()
                changed = True
                if self._confirm("Sleep", machine):
                    try:
                        self._run(sleep_command(machine, confirm=True))
                    except Exception as exc:
                        QMessageBox.warning(self, "Sleep", str(exc))
        if changed:
            self.on_save()

    def attach_tray(self) -> bool:
        if not QSystemTrayIcon.isSystemTrayAvailable():
            return False
        self.tray = QSystemTrayIcon(_monitor_icon(), self)
        menu = self.tray.contextMenu() if False else None
        from PySide6.QtWidgets import QMenu
        menu = QMenu()
        show = QAction("Show", self)
        quit_action = QAction("Quit", self)
        show.triggered.connect(self.show_normal)
        quit_action.triggered.connect(self.quit)
        menu.addAction(show)
        menu.addAction(quit_action)
        self.tray.setContextMenu(menu)
        self.tray.activated.connect(self._tray_activated)
        self.tray.show()
        return True

    def _tray_activated(self, reason) -> None:
        if reason == QSystemTrayIcon.ActivationReason.Trigger:
            self.show_normal()

    def show_normal(self) -> None:
        self.show()
        self.raise_()
        self.activateWindow()

    def quit(self) -> None:
        self.quitting = True
        if self.tray is not None:
            self.tray.hide()
        self.close()

    def closeEvent(self, event) -> None:
        if self.tray is not None and not self.quitting:
            event.ignore()
            self.hide()
            return
        event.accept()
