"""Headless, no-hardware checks: python -m unittest -v test_port_check."""
import importlib
import sys
import tkinter as tk
import types
import unittest
from unittest.mock import Mock, patch

# The worker is never executed in these tests. Stub only hardware dependencies
# while importing the module, so tests also run without hardware or esptool installed.
modules = {}
for name in ("serial", "serial.tools", "serial.tools.list_ports", "esptool",
             "esptool.cmds"):
    modules[name] = types.ModuleType(name)
modules["serial.tools"].list_ports = modules["serial.tools.list_ports"]
modules["serial.tools.list_ports"].comports = Mock()
for name in ("connect_esp","run_stub","attach_flash","write_flash","verify_flash"):
    setattr(modules["esptool.cmds"], name, Mock())
with patch.dict(sys.modules, modules):
    burn = importlib.import_module("esp_pacburn_modular")


class PortCheckTests(unittest.TestCase):
    def setUp(self):
        self.root = tk.Tcl()
        app = self.app = object.__new__(burn.WriterApp)
        app.root = self.root
        app.i18n = burn.LanguageManager()
        app.i18n.language = "en"
        app.busy = False
        app.zip_path = tk.StringVar(master=self.root, value="test.pac")
        app.port = tk.StringVar(master=self.root, value="COM4")
        app.baud = tk.StringVar(master=self.root, value="460800")
        app.erase = tk.BooleanVar(master=self.root, value=False)
        app.restart = tk.BooleanVar(master=self.root, value=False)
        app.flash_override = tk.BooleanVar(master=self.root, value=False)
        app.flash_mode = tk.StringVar(master=self.root, value="dio")
        app.flash_freq = tk.StringVar(master=self.root, value="40m")
        app.progress_value = tk.DoubleVar(master=self.root, value=0)
        app.progress_label = tk.StringVar(master=self.root, value="")
        app.port_box = {}
        for name in ("log","start_button","erase_checkbox","restart_checkbox","override_checkbox",
                     "update_flash_controls","status"):
            setattr(app,name,Mock())
        app.confirm_details = Mock(return_value=True)
        app.worker = Mock()
        for module, attr in ((burn,"centered_popup"), (burn,"load_package"), (burn,"save_settings"),
                             (burn.threading,"Thread"), (burn.list_ports,"comports")):
            p=patch.object(module,attr)
            m=p.start()
            setattr(self,attr,m)
            self.addCleanup(p.stop)
        self.load_package.return_value = (({"target_chip":"esp32"},{},[]),"plain")
        self.centered_popup.return_value = True

    @staticmethod
    def ports(*names):
        return [types.SimpleNamespace(device=n) for n in names]

    def test_missing_selected_port_blocks_before_loading(self):
        self.comports.return_value = self.ports("COM7")
        self.app.start()
        self.assertEqual(self.app.port_box["values"],["COM7"])
        self.assertEqual(self.app.port.get(),"COM4")
        self.load_package.assert_not_called()
        self.Thread.assert_not_called()
        self.centered_popup.assert_called_once()

    def test_no_selection_never_auto_selects(self):
        self.app.port.set("")
        self.comports.return_value = self.ports("COM7")
        self.app.start()
        self.assertEqual(self.app.port.get(),"")
        self.Thread.assert_not_called()
        self.centered_popup.assert_called_once()

    def test_port_unplugged_during_confirmation(self):
        self.comports.side_effect = [self.ports("COM4"), self.ports("COM7")]
        self.app.start()
        self.app.confirm_details.assert_called_once()
        self.Thread.assert_not_called()
        self.save_settings.assert_not_called()
        self.centered_popup.assert_called_once()

    def test_scan_error_blocks(self):
        self.comports.side_effect = OSError("USB error")
        self.app.start()
        self.Thread.assert_not_called()
        self.centered_popup.assert_called_once()

    def test_present_port_proceeds_to_worker(self):
        self.comports.return_value = self.ports("COM4")
        self.app.start()
        self.assertEqual(self.comports.call_count,2)
        self.Thread.return_value.start.assert_called_once()
        self.assertEqual(self.Thread.call_args.kwargs["args"][0],"COM4")


if __name__ == "__main__":
    unittest.main(verbosity=2)
