# Third-party licences

Wake & Sleep is MIT. It is used with these libraries. Qt is used under the LGPL, unchanged, so you can rebuild the app against another Qt build.

## Runtime (`requirements.txt`)

| Package | Version | Licence |
| --- | --- | --- |
| PySide6 | 6.12.1 | LGPL-3.0-only, or GPL-2.0-only, or GPL-3.0-only. This app uses LGPL-3.0-only. |
| shiboken6 | 6.12.1 | LGPL-3.0-only, or GPL-2.0-only, or GPL-3.0-only. This app uses LGPL-3.0-only. |
| Qt (shipped inside the PySide6 wheels) | 6.12 | LGPL-3.0. Not modified. |

The window and the system-tray icon both come from Qt. There is no separate tray library.

## Tests and the Windows build (`requirements-dev.txt`)

| Package | Version | Licence |
| --- | --- | --- |
| pytest | 9.2.0 | MIT |
| PyInstaller | 6.22.3 | GPL-2.0-or-later with an exception that allows the bootloader to be used to build executables under other licences, including MIT. |

PyInstaller is a build tool. The Windows workflow runs it on `windows-latest` and uploads `WakeAndSleep.exe` as a build artifact. The executable is not signed.

Python itself is the PSF licence.
