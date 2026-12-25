"""Test PACMAN build specification without running Windows PyInstaller."""
import runpy
import tempfile
from pathlib import Path
import unittest
from unittest.mock import Mock
from types import SimpleNamespace

BASE = Path(__file__).resolve().parent

class SpecTests(unittest.TestCase):
    def test_plain_only_spec(self):
        with tempfile.TemporaryDirectory() as tmp:
            analysis = Mock(return_value=SimpleNamespace(pure=[], scripts=[], binaries=[], datas=[]))
            splash = SimpleNamespace(binaries=[])
            factory = Mock(return_value=splash)
            exe = Mock()
            runpy.run_path(str(BASE / "esp_pacman.spec"), init_globals={
                "Analysis": analysis, "PYZ": Mock(), "Splash": factory, "EXE": exe,
                "SPECPATH": str(BASE), "workpath": tmp})
            self.assertEqual(analysis.call_args.args[0], ["esp_pacman.py"])
            self.assertEqual(analysis.call_args.kwargs["hiddenimports"], [])
            self.assertEqual(analysis.call_args.kwargs["binaries"], [])
            self.assertEqual(analysis.call_args.kwargs["datas"], [("esp_pacman.ico", ".")])
            factory.assert_called_once()
            self.assertEqual(exe.call_args.kwargs["name"], "esp_pacman")
            self.assertFalse(exe.call_args.kwargs["console"])
            resource = Path(exe.call_args.kwargs["version"]).read_text(encoding="utf-8")
            compile(resource, "version", "eval")
            self.assertIn("1.0.0", resource)
