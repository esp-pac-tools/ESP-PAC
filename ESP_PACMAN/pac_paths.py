"""PACMAN default output paths; do not create directories during lookup."""
import ctypes
import sys
import uuid
from pathlib import Path


class _GUID(ctypes.Structure):
    _fields_ = [
        ("Data1", ctypes.c_uint32),
        ("Data2", ctypes.c_uint16),
        ("Data3", ctypes.c_uint16),
        ("Data4", ctypes.c_ubyte * 8),
    ]


def documents_folder() -> Path:
    """Return the current user's Documents known folder, including redirection."""
    if sys.platform == "win32":
        # FOLDERID_Documents (Explorer's Documents / shell:Personal).
        folder_id = _GUID.from_buffer_copy(
            uuid.UUID("FDD39AD0-238F-46AF-ADB4-6C85480369C7").bytes_le
        )
        result = ctypes.c_void_p()
        try:
            get_path = ctypes.WinDLL("shell32").SHGetKnownFolderPath
            get_path.argtypes = (
                ctypes.POINTER(_GUID), ctypes.c_uint32, ctypes.c_void_p,
                ctypes.POINTER(ctypes.c_void_p),
            )
            get_path.restype = ctypes.c_int32  # HRESULT
            free = ctypes.WinDLL("ole32").CoTaskMemFree
            free.argtypes = (ctypes.c_void_p,)
            free.restype = None
            try:
                # KF_FLAG_DONT_VERIFY: obtain the configured path without
                # creating it or requiring it to be currently accessible.
                hr = get_path(ctypes.byref(folder_id), 0x4000, None, ctypes.byref(result))
                if hr >= 0 and result.value:
                    value = ctypes.wstring_at(result.value)
                    if value:
                        return Path(value)
            finally:
                if result.value:
                    free(result)
        except (OSError, AttributeError, ValueError):
            pass
    return Path.home() / "Documents"
