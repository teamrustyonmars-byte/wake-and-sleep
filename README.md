# Wake & Sleep

A desktop app to wake, check, and sleep the computers on a home network. The same Python code runs on Linux and Windows. Windows users get one `.exe`.

Author: Jason Richardson (teamrustyonmars-byte)

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)

## Screenshot

Wide window:

![Wake and Sleep on a wide window](docs/screenshot-desktop.png)

Narrow window:

![Wake and Sleep narrowed](docs/screenshot-narrow.png)

## What it does

- Keeps a list of machines: name, MAC address, IP or hostname, and broadcast address.
- **Wake** sends a wake-on-LAN magic packet to that machine's broadcast address and port.
- **Status** pings the machine, and can also check one TCP port.
- **Sleep** and **Shut down** always ask you to confirm first.
- A **never off** flag disables sleep and shut down for that machine.
- A **hold** flag skips the scheduled sleep. You can still sleep it by hand, after the confirm.
- Optional wake and sleep times, once each day.
- A savings tally: hours this app saw the machine off, times the watts you typed. It is an estimate, not a meter.

Nothing runs at login until you tick **Start when I sign in**. There is no telemetry.

## Install on Linux

One command, from this folder:

```sh
./install.sh
```

Then:

```sh
.venv/bin/python -m wake_sleep
```

To click around the sample list first (documentation addresses only, nothing on your network):

```sh
.venv/bin/python -m wake_sleep --config config.example.json
```

On Debian or Ubuntu, if `python3 -m venv` fails, install `python3-venv`, or install [uv](https://docs.astral.sh/uv/) and run `./install.sh` again.

Your real list is saved under `$XDG_CONFIG_HOME/wake-and-sleep/machines.json` (or `~/.config/wake-and-sleep/machines.json`). The sample file stays in the folder you cloned.

## Windows

PyInstaller cannot build a Windows `.exe` from Linux. The workflow `.github/workflows/windows-exe.yml` runs on `windows-latest`, runs `WakeAndSleep.exe --selftest`, and uploads `WakeAndSleep.exe` as a build artifact. It does not publish a release by itself.

`--selftest` loads `config.example.json`, builds one magic packet, opens and closes the window off-screen, and exits 0. It does not send a packet.

The `.exe` is not signed.

### SmartScreen

Windows shows a SmartScreen warning for an unsigned program. If you trust the file you built, or the artifact you checked, choose **More info**, then **Run anyway**. If you do not trust the file, close the warning and do not run it.

## What each power button needs

| Button | Linux | macOS | Windows |
| --- | --- | --- | --- |
| Wake | Wake-on-LAN enabled on that computer, and the right broadcast address | Same | Same |
| Sleep | SSH as the user you set, and passwordless `sudo` for `systemctl suspend` | SSH and passwordless `sudo` for `pmset sleepnow` | Not available through `shutdown /m`. The button explains that. Shut down still works. |
| Shut down | SSH and passwordless `sudo` for `systemctl poweroff` | SSH and passwordless `sudo` for `shutdown -h now` | Permission to run `shutdown /m` against that computer |

Every sleep and every shut down asks you to confirm in the app. The command is refused if you have not confirmed, and it is refused when the machine is marked never off. Scheduled sleep asks in the same way, once that day. If you say no, it stays on.

Wake-on-LAN has to be turned on in that computer's own firmware and operating system. This app only sends the packet.

## Config

`config.example.json` uses the names `nas` and `media-pc`, MAC addresses `AA:BB:CC:DD:EE:FF` and `11:22:33:44:55:66`, and addresses in `192.0.2.0/24` (TEST-NET-1). Replace them with your own. Do not commit your real list.

`check_port` is optional. When it is set, the machine counts as up only if ping works and that port is open. If the local ping tool cannot run or reports a probe error, status is **unknown** and the scheduler skips that machine.

## FAQ

**Why is the savings number small?**  
It only counts time this app itself watched a machine go from up to down and back. It does not read a power meter.

**Does it start when I sign in?**  
No, until you tick the box. Untick it to remove the login entry.

**The tray icon is missing.**  
The app uses the Qt system tray. If this desktop has no tray, closing the window quits.

**Can I run the checks without installing Qt?**  
The window is the app. The tests cover the packet, the confirm rules, and the savings maths without opening a real network.

## Develop

```sh
./install.sh
uv pip install --python .venv/bin/python -r requirements-dev.txt
QT_QPA_PLATFORM=offscreen .venv/bin/python -m pytest -q
```

## Licence

MIT for this app. Qt and PySide6 are LGPL. See [LICENSE](LICENSE) and [THIRD-PARTY.md](THIRD-PARTY.md).
