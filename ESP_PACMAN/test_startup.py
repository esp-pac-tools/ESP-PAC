"""PACMAN startup tests, requiring neither a display nor Windows."""
import sys
import unittest
from unittest.mock import Mock, call, patch
import pac_startup as startup


class StartupTests(unittest.TestCase):
    def test_gui_order(self):
        root = Mock()
        events = Mock()
        factory = Mock(return_value="app")
        events.attach_mock(root, "root")
        events.attach_mock(factory, "factory")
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

    def test_source_runs_do_not_import_splash(self):
        splash = Mock()
        with patch.object(sys, "frozen", False, create=True), \
             patch.dict(sys.modules, {"pyi_splash": splash}):
            startup.close_splash()
        splash.close.assert_not_called()

    def test_frozen_splash_closes(self):
        splash = Mock()
        with patch.object(sys, "frozen", True, create=True), \
             patch.dict(sys.modules, {"pyi_splash": splash}):
            startup.close_splash()
        splash.close.assert_called_once_with()


if __name__ == "__main__":
    unittest.main()
