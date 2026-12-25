"""Test the spec's dependency selection with mocked PE and Windows APIs.

This does not build an EXE or verify the installed Windows DLLs.
"""
import ctypes
from pathlib import Path
import runpy
import sys
import tempfile
from types import ModuleType, SimpleNamespace
import unittest
from unittest.mock import Mock, patch
import contextlib
import io

BASE = Path(__file__).resolve().parent
PACBURN = True
SPEC = BASE / "esp_pacburn_modular.spec"
APP = "pacburn"
ICON = "esp_pacburn.ico"


class SpecTests(unittest.TestCase):
    def execute_spec(self, dll, missing=False, esptool_version="5.7.0", invalid_api=False, expected_error=None):
        with tempfile.TemporaryDirectory() as tmp, contextlib.ExitStack() as stack:
            dll_path = Path(tmp) / dll
            dll_path.touch()
            modules = {key: ModuleType(key) for key in (
                "pefile", "cryptography", "cryptography.hazmat",
                "cryptography.hazmat.bindings", "cryptography.hazmat.bindings._rust",
                "PyInstaller", "PyInstaller.utils", "PyInstaller.utils.hooks")}
            rust = modules["cryptography.hazmat.bindings._rust"]
            rust.__file__ = str(Path(tmp) / "_rust.pyd")
            modules["cryptography.hazmat.bindings"]._rust = rust
            pe = Mock()
            pe.DIRECTORY_ENTRY_IMPORT = [SimpleNamespace(dll=dll.encode()),
                                         SimpleNamespace(dll=b"KERNEL32.dll")]
            modules["pefile"].PE = Mock(return_value=pe)
            modules["pefile"].DIRECTORY_ENTRY = {"IMAGE_DIRECTORY_ENTRY_IMPORT": 1}
            collect = modules["PyInstaller.utils.hooks"].collect_all = Mock(
                side_effect=lambda package: ([(package + "_data", package)],
                                             [(package + "_bin", package)],
                                             [package + ".hidden"]))
            if PACBURN:
                modules["esptool"] = ModuleType("esptool")
                modules["esptool"].__version__ = esptool_version
                cmds = modules["esptool.cmds"] = ModuleType("esptool.cmds")
                modules["esptool"].cmds = cmds
                def connect_esp(*, port, chip, before): raise AssertionError("No hardware operations during build")
                def run_stub(esp): raise AssertionError("No hardware operations during build")
                def attach_flash(esp): raise AssertionError("No hardware operations during build")
                def write_flash(esp, images, *, flash_mode, flash_freq, flash_size): raise AssertionError("No hardware operations during build")
                def verify_flash(esp, images, *, flash_mode, flash_freq, flash_size): raise AssertionError("No hardware operations during build")
                for fn in (connect_esp, run_stub, attach_flash, write_flash, verify_flash):
                    setattr(cmds, fn.__name__, fn)
                if invalid_api:
                    cmds.verify_flash = lambda esp: None
            stack.enter_context(patch.dict(sys.modules, modules))
            kernel = Mock()
            kernel.GetModuleHandleW.return_value = 0 if missing else 123
            def name(handle, buffer, length):
                buffer.value = str(dll_path)
                return len(buffer.value)
            kernel.GetModuleFileNameW.side_effect = name
            stack.enter_context(patch.object(ctypes, "WinDLL", Mock(return_value=kernel), create=True))
            a = SimpleNamespace(pure=[], scripts=[], binaries=["analyzed"], datas=["data"])
            splash = SimpleNamespace(binaries=["splash-binary"])
            analysis = Mock(return_value=a)
            splash_factory = Mock(return_value=splash)
            exe = Mock()
            spec_globals = {"Analysis": analysis, "PYZ": Mock(), "Splash": splash_factory, "EXE": exe,
                            "SPECPATH": str(BASE), "workpath": tmp}
            with contextlib.redirect_stdout(io.StringIO()):
                if expected_error:
                    with self.assertRaisesRegex(RuntimeError, expected_error):
                        runpy.run_path(str(SPEC), init_globals=spec_globals)
                    analysis.assert_not_called()
                    exe.assert_not_called()
                    return
                if missing:
                    with self.assertRaisesRegex(RuntimeError, "Required Stable ABI DLL is not loaded"):
                        runpy.run_path(str(SPEC), init_globals=spec_globals)
                    analysis.assert_not_called()
                    return
                runpy.run_path(str(SPEC), init_globals=spec_globals)
            self.assertIn((str(dll_path), "."), analysis.call_args.kwargs["binaries"])
            self.assertIn((ICON, "."), analysis.call_args.kwargs["datas"])
            self.assertNotIn("pac_crypto", analysis.call_args.kwargs["hiddenimports"])
            self.assertEqual([x.args[0] for x in collect.call_args_list],
                             ["esptool", "cryptography"] if PACBURN else ["cryptography"])
            kernel.GetModuleHandleW.assert_called_once_with(dll)
            pe.close.assert_called_once()
            splash_factory.assert_called_once_with(APP + "_splash.png", binaries=a.binaries,
                                                  datas=a.datas, text_pos=None)
            self.assertIn(splash, exe.call_args.args)
            self.assertIn(splash.binaries, exe.call_args.args)
            self.assertEqual(exe.call_args.kwargs["name"], "esp_" + APP)
            from pac_version import APP_VERSION, APP_TITLE, WINDOWS_VERSION
            resource = Path(exe.call_args.kwargs["version"])
            content = resource.read_text(encoding="utf-8")
            compile(content, str(resource), "eval")
            self.assertIn(f"filevers={WINDOWS_VERSION!r}", content)
            self.assertIn(f"StringStruct('ProductVersion', {APP_VERSION!r})", content)
            self.assertIn(f"StringStruct('FileVersion', {APP_VERSION!r})", content)
            self.assertIn(f"StringStruct('FileDescription', {APP_TITLE!r})", content)
            self.assertFalse(exe.call_args.kwargs["console"])
            self.assertTrue((BASE / (APP + "_splash.png")).is_file())

    def test_build_with_esptool_5_6_0(self):
        self.execute_spec("python3t.dll", esptool_version="5.6.0")

    def test_build_rejects_other_esptool_versions(self):
        self.execute_spec("python3t.dll", esptool_version="5.8.0", expected_error=r"\[PB-005\]")

    def test_build_rejects_incompatible_api(self):
        self.execute_spec("python3t.dll", invalid_api=True, expected_error="Incompatible esptool 5.7.0 API: verify_flash")

    def test_python3t_dll(self):
        self.execute_spec("python3t.dll")

    def test_python3_dll(self):
        self.execute_spec("python3.dll")

    def test_missing_required_dll_fails_at_build(self):
        self.execute_spec("python3t.dll", missing=True)


if __name__ == "__main__":
    unittest.main(verbosity=2)
