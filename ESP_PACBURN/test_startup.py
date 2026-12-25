"""Unit tests for startup helpers (Windows API calls mocked)."""
import sys
import unittest
from unittest.mock import Mock, patch

import pac_startup as startup


class StartupTests(unittest.TestCase):
    def test_first_instance_retains_handle(self):
        kernel = Mock()
        kernel.CreateMutexW.return_value = 123
        clear_error = Mock()
        result = startup._try_windows_mutex(kernel, lambda: 0, clear_error)
        self.assertEqual(result, 123)
        clear_error.assert_called_once_with(0)
        kernel.CreateMutexW.assert_called_once_with(None, False, startup.MUTEX_NAME)
        kernel.CloseHandle.assert_not_called()

    def test_duplicate_closes_its_handle(self):
        kernel = Mock()
        kernel.CreateMutexW.return_value = 123
        self.assertIsNone(startup._try_windows_mutex(kernel, lambda: 183, Mock()))
        kernel.CloseHandle.assert_called_once_with(123)

    def test_mutex_failure_is_not_duplicate(self):
        kernel = Mock()
        kernel.CreateMutexW.return_value = None
        with self.assertRaises(OSError):
            startup._try_windows_mutex(kernel, lambda: 5, Mock())
        kernel.CloseHandle.assert_not_called()

    def test_release_handle_once(self):
        kernel = Mock()
        with patch.object(startup, "_mutex_handle", 123):
            startup._release_mutex(kernel)
            startup._release_mutex(kernel)
            self.assertIsNone(startup._mutex_handle)
        kernel.CloseHandle.assert_called_once_with(123)

    def test_non_windows_unchanged(self):
        with patch.object(sys, "platform", "linux"):
            self.assertTrue(startup.acquire_single_instance())

    def test_gui_order(self):
        root = Mock()
        events = Mock()
        factory = Mock(return_value="app")
        events.attach_mock(root, "root")
        events.attach_mock(factory, "factory")
        from unittest.mock import call
        with patch.object(startup, "close_splash", Mock()) as close:
            events.attach_mock(close, "close")
            self.assertEqual(startup.run_main_window(root, factory), "app")
        self.assertEqual(events.mock_calls, [
            call.root.withdraw(), call.factory(root), call.root.update_idletasks(),
            call.root.deiconify(), call.root.update_idletasks(), call.close(),
            call.root.mainloop(), call.close(),
        ])

    def test_gui_error_closes_splash(self):
        root = Mock()
        with patch.object(startup, "close_splash") as close:
            with self.assertRaises(RuntimeError):
                startup.run_main_window(root, Mock(side_effect=RuntimeError))
        close.assert_called_once_with()
        root.deiconify.assert_not_called()
        root.mainloop.assert_not_called()

    def test_frozen_splash_closes(self):
        splash = Mock()
        with patch.object(sys, "frozen", True, create=True):
            with patch.dict(sys.modules, {"pyi_splash": splash}):
                startup.close_splash()
        splash.close.assert_called_once_with()


if __name__ == "__main__":
    unittest.main()
