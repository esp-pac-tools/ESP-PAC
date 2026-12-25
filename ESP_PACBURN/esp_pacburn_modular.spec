# -*- mode: python ; coding: utf-8 -*-
# ESP PACBURN 1.0.0 / Windows one-file build
# Build: python -m PyInstaller --clean --noconfirm esp_pacburn_modular.spec
import ctypes
from ctypes import wintypes
from pathlib import Path
import runpy

import pefile
import esptool
from esptool import cmds as esptool_cmds
from cryptography.hazmat.bindings import _rust
from PyInstaller.utils.hooks import collect_all

# Generate the version resource from the same source used by the GUI.
release = runpy.run_path(str(Path(SPECPATH) / "pac_version.py"))
version_resource = release["write_version_resource"](
    Path(workpath) / "esp_pacburn_version.txt"
)
print(release["APP_TITLE"])

# Check the installed esptool version and the API calls before packaging.
support = runpy.run_path(str(Path(SPECPATH) / "pac_esptool_support.py"))
esptool_version = support["check_build_api"](esptool, esptool_cmds)
print(f"ESP PACBURN: esptool {esptool_version}")

data = [('esp_pacburn.ico', '.')]
binaries = []
hiddenimports = []

for package in ('esptool', 'cryptography'):
    pkg_data, pkg_binaries, pkg_hidden = collect_all(package)
    data += pkg_data
    binaries += pkg_binaries
    hiddenimports += pkg_hidden


# RC7: the cryptography build used for evaluation imports python3t.dll
# (ABI3T), which was absent in the frozen RC6 executable. Inspect the actual
# extension rather than assuming which Stable ABI DLL this wheel uses.
def stable_abi_imports(extension_path):
    pe = pefile.PE(str(extension_path), fast_load=True)
    try:
        pe.parse_data_directories(
            directories=[pefile.DIRECTORY_ENTRY["IMAGE_DIRECTORY_ENTRY_IMPORT"]]
        )
        return sorted({
            entry.dll.decode("ascii").lower()
            for entry in pe.DIRECTORY_ENTRY_IMPORT
            if entry.dll.decode("ascii").lower() in ("python3.dll", "python3t.dll")
        })
    finally:
        pe.close()


def loaded_dll_path(name):
    """Resolve the exact DLL already loaded by the build interpreter."""
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    get_handle = kernel32.GetModuleHandleW
    get_handle.argtypes = (wintypes.LPCWSTR,)
    get_handle.restype = wintypes.HMODULE
    get_filename = kernel32.GetModuleFileNameW
    get_filename.argtypes = (wintypes.HMODULE, wintypes.LPWSTR, wintypes.DWORD)
    get_filename.restype = wintypes.DWORD

    handle = get_handle(name)
    if not handle:
        raise RuntimeError(f"Required Stable ABI DLL is not loaded: {name}")
    buffer = ctypes.create_unicode_buffer(32768)
    count = get_filename(handle, buffer, len(buffer))
    if not count or count >= len(buffer):
        raise RuntimeError(f"Could not resolve loaded DLL path: {name}")
    path = Path(buffer.value)
    if not path.is_file() or path.name.lower() != name.lower():
        raise RuntimeError(f"Invalid Stable ABI DLL path: {path}")
    return str(path)


# _rust was imported successfully above, so its actual dependency is
# already loaded. Do not download or copy arbitrary DLLs from elsewhere.
for dll_name in stable_abi_imports(_rust.__file__):
    dll_path = loaded_dll_path(dll_name)
    binaries.append((dll_path, '.'))
    print(f"ESP PACBURN: explicitly collecting {dll_name}: {dll_path}")


a = Analysis(
    ['esp_pacburn_modular.py'],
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
    'pacburn_splash.png',
    binaries=a.binaries,
    datas=a.datas,
    text_pos=None,
)
exe = EXE(
    pyz, a.scripts, splash, splash.binaries, a.binaries, a.datas, [],
    name='esp_pacburn',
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
    icon=['esp_pacburn.ico'],
)
