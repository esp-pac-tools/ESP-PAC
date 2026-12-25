"""Main-window size / work-area tests, without a physical display."""
import ctypes
import unittest
from unittest.mock import Mock, patch

import pac_startup as startup


class WindowGeometryTests(unittest.TestCase):
    def test_1366x768_with_40px_taskbar(self):
        self.assertEqual(startup._fit_geometry((0, 0, 1366, 728)), "800x672+283+0")

    def test_large_screen_uses_smaller_default_height(self):
        self.assertEqual(startup._fit_geometry((0, 0, 1920, 1040)), "800x680+560+152")

    def test_taskbar_at_top(self):
        self.assertEqual(startup._fit_geometry((0, 40, 1366, 768)), "800x672+283+40")

    def test_taller_taskbar_and_high_dpi(self):
        self.assertEqual(startup._fit_geometry((0, 0, 1366, 688), 70), "800x618+283+0")

    def test_work_area_windows_coordinates_converted_to_tk(self):
        user32 = Mock()
        user32.MonitorFromPoint.return_value = 123
        def fill_info(handle, ptr):
            info = ctypes.cast(ptr, ctypes.POINTER(startup._MonitorInfo)).contents
            info.rcMonitor.right = 1920
            info.rcMonitor.bottom = 1080
            info.rcWork.right = 1920
            info.rcWork.bottom = 1030
            return 1
        user32.GetMonitorInfoW.side_effect = fill_info
        with patch.object(startup.ctypes, "WinDLL", return_value=user32, create=True):
            self.assertEqual(startup._windows_work_area(1536, 864), (0, 0, 1536, 824))

    def test_initial_geometry_uses_work_area(self):
        root = Mock()
        root.winfo_screenwidth.return_value = 1366
        root.winfo_screenheight.return_value = 768
        root.winfo_fpixels.return_value = 96
        with patch.object(startup.sys, "platform", "win32"):
            with patch.object(startup, "_windows_work_area", return_value=(0, 0, 1366, 728)):
                startup.set_main_geometry(root)
        root.geometry.assert_called_once_with("800x672+283+0")

    def test_failed_windows_query_uses_safe_fallback(self):
        root = Mock()
        root.winfo_screenwidth.return_value = 1366
        root.winfo_screenheight.return_value = 768
        root.winfo_fpixels.return_value = 96
        with patch.object(startup.sys, "platform", "win32"):
            with patch.object(startup, "_windows_work_area", side_effect=OSError):
                startup.set_main_geometry(root)
        root.geometry.assert_called_once_with("800x656+283+0")


if __name__ == "__main__":
    unittest.main()
