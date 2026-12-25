# -*- mode: python ; coding: utf-8 -*-
# ESP PACMAN 1.0.0 / Windows x64 / CPython 3.15
# Build: python -m PyInstaller --clean --noconfirm esp_pacman.spec
# Keep languages/ next to the executable, not inside the executable.
from pathlib import Path
import runpy


# Generate the version resource from the same source used by the GUI.
release = runpy.run_path(str(Path(SPECPATH) / "pac_version.py"))
version_resource = release["write_version_resource"](
    Path(workpath) / "esp_pacman_version.txt"
)
print(release["APP_TITLE"])

data = [('esp_pacman.ico', '.')]
binaries = []
hiddenimports = []

a = Analysis(
    ['esp_pacman.py'],
    pathex=[],
    binaries=binaries,
    datas=data,
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
    optimize=0,
)

pyz = PYZ(a.pure)
splash = Splash(
    'pacman_splash.png',
    binaries=a.binaries,
    datas=a.datas,
    text_pos=None,
)

exe = EXE(
    pyz,
    a.scripts,
    splash,
    splash.binaries,
    a.binaries,
    a.datas,
    [],
    name='esp_pacman',
    version=version_resource,
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=False,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
    icon=['esp_pacman.ico'],
)
