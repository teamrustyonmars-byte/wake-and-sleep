# -*- mode: python ; coding: utf-8 -*-
# One windowed executable. PyInstaller does not cross-compile, so this runs on Windows.
from pathlib import Path

root = Path(SPEC).resolve().parent.parent

a = Analysis(
    [str(root / "run.py")],
    pathex=[],
    binaries=[],
    datas=[],
    hiddenimports=[],
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)
pyz = PYZ(a.pure)
exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.datas,
    [],
    name="WakeAndSleep",
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=False,
    console=False,
    disable_windowed_traceback=False,
)
