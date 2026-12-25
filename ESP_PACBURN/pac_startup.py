"""PACBURN startup helpers (no registration, installer, or persistent lock file)."""
import atexit
import ctypes
from ctypes import wintypes
import sys

# Stable across release versions and drive/folder names, local Windows session.
MUTEX_NAME = r"Local\ESP_PACBURN_Application_7C9B4E5A"
ERROR_ALREADY_EXISTS = 183
_mutex_handle = None


def _try_windows_mutex(kernel32, get_last_error, set_last_error):
    """Return a retained mutex handle, or None when another instance exists."""
    create = kernel32.CreateMutexW
    create.argtypes = (wintypes.LPVOID, wintypes.BOOL, wintypes.LPCWSTR)
    create.restype = wintypes.HANDLE
    close = kernel32.CloseHandle
    close.argtypes = (wintypes.HANDLE,)
    close.restype = wintypes.BOOL
    set_last_error(0)
    # No ownership is requested. Keeping the object handle open is the guard.
    handle = create(None, False, MUTEX_NAME)
    error = get_last_error()
    if not handle:
        raise OSError(error, "Could not initialize the PACBURN single-instance guard.")
    if error == ERROR_ALREADY_EXISTS:
        close(handle)
        return None
    return handle


def acquire_single_instance():
    """Reject additional PACBURN processes on Windows, before GUI creation."""
    global _mutex_handle
    if sys.platform != "win32":
        # The Windows EXE receives this guard; other OS behavior is unchanged.
        return True
    if _mutex_handle is not None:
        return True
    kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
    handle = _try_windows_mutex(
        kernel32, ctypes.get_last_error, ctypes.set_last_error
    )
    if handle is None:
        return False
    _mutex_handle = handle
    atexit.register(_release_mutex, kernel32)
    return True


def _release_mutex(kernel32):
    global _mutex_handle
    if _mutex_handle is not None:
        kernel32.CloseHandle(_mutex_handle)
        _mutex_handle = None


def close_splash():
    """Close PyInstaller's bootloader splash, if available; source runs are safe."""
    if not getattr(sys, "frozen", False):
        return
    try:
        import pyi_splash
        pyi_splash.close()
    except Exception:
        # Splash is optional, or already closed; the app is still usable.
        pass



# Main window dimensions describe the Tk client area (excluding title/borders).
MAIN_WIDTH = 800
MAIN_HEIGHT = 680


class _MonitorInfo(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.DWORD),
        ("rcMonitor", wintypes.RECT),
        ("rcWork", wintypes.RECT),
        ("dwFlags", wintypes.DWORD),
    ]


def _windows_work_area(screen_width, screen_height):
    """Read the primary monitor's work area in Tk screen coordinates."""
    user32 = ctypes.WinDLL("user32", use_last_error=True)
    monitor_from_point = user32.MonitorFromPoint
    monitor_from_point.argtypes = (wintypes.POINT, wintypes.DWORD)
    monitor_from_point.restype = wintypes.HANDLE
    get_monitor_info = user32.GetMonitorInfoW
    get_monitor_info.argtypes = (wintypes.HANDLE, ctypes.POINTER(_MonitorInfo))
    get_monitor_info.restype = wintypes.BOOL

    monitor = monitor_from_point(wintypes.POINT(0, 0), 1)
    info = _MonitorInfo()
    info.cbSize = ctypes.sizeof(info)
    if not monitor or not get_monitor_info(monitor, ctypes.byref(info)):
        raise OSError(ctypes.get_last_error(), "Could not read monitor work area.")

    m, w = info.rcMonitor, info.rcWork
    mw, mh = m.right - m.left, m.bottom - m.top
    if mw <= 0 or mh <= 0:
        raise ValueError("Invalid monitor dimensions.")
    # Convert to Tk's coordinate scale if Windows reports a different DPI scale.
    left = max(0, ((w.left - m.left) * screen_width + mw - 1) // mw)
    top = max(0, ((w.top - m.top) * screen_height + mh - 1) // mh)
    right = min(screen_width, (w.right - m.left) * screen_width // mw)
    bottom = min(screen_height, (w.bottom - m.top) * screen_height // mh)
    if right <= left or bottom <= top:
        raise ValueError("Invalid monitor work area.")
    return left, top, right, bottom


def _fit_geometry(work_area, decoration_height=56):
    """Keep the width unchanged and fit the height inside the usable area."""
    left, top, right, bottom = work_area
    # Allow for the title bar, window borders and a small safety margin.
    height = max(1, min(MAIN_HEIGHT, bottom - top - decoration_height))
    x = left + max(0, (right - left - MAIN_WIDTH) // 2)
    y = top + max(0, (bottom - top - height - decoration_height) // 2)
    return f"{MAIN_WIDTH}x{height}+{x}+{y}"


def set_main_geometry(root):
    """Set the initial size/position; leave normal window resizing enabled."""
    screen_width = root.winfo_screenwidth()
    screen_height = root.winfo_screenheight()
    # Use the Tk DPI value to reserve space for the non-client window area.
    reserve = max(56, int(56 * root.winfo_fpixels("1i") / 96 + 0.999))
    if sys.platform == "win32":
        try:
            work_area = _windows_work_area(screen_width, screen_height)
        except (OSError, ValueError, AttributeError):
            # Conservative fallback if the Windows API is unavailable.
            work_area = (0, 0, screen_width, max(1, screen_height - reserve))
    else:
        work_area = (0, 0, screen_width, screen_height)
    root.geometry(_fit_geometry(work_area, reserve))


def run_main_window(root, app_factory):
    """Build the real GUI while hidden to avoid an empty Tk root flashing."""
    try:
        root.withdraw()
        app = app_factory(root)
        root.update_idletasks()
        root.deiconify()
        root.update_idletasks()
        close_splash()
        root.mainloop()
        return app
    finally:
        close_splash()
