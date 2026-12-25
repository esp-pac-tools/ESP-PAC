"""Normal-package regression checks. Run: python -m unittest -v test_packaging

A GUI session is needed only for the widget-layout test. All filesystem tests
use temporary folders and synthetic firmware; do not flash these packages.
"""
from pac_messages import error_message
import ctypes
import hashlib
import json
import os
from pathlib import Path
import tempfile
import tkinter as tk
from tkinter import ttk
import unittest
from unittest.mock import Mock, patch
import uuid
import zipfile

import esp_pacman as pac
import pac_paths
import pac_common
import pac_idf
import pac_arduino
import pac_micropython
import pac_i18n
import io
import sys
from types import SimpleNamespace
from contextlib import ExitStack


class DocumentsTests(unittest.TestCase):
    def test_known_folder_redirect_and_free(self):
        destination = str(Path.home() / "OneDrive" / "Documents")
        buffer = ctypes.create_unicode_buffer(destination)
        get_path = Mock()
        free = Mock()

        def lookup(guid, flags, token, output):
            self.assertEqual(bytes(guid._obj), uuid.UUID(
                "FDD39AD0-238F-46AF-ADB4-6C85480369C7").bytes_le)
            self.assertEqual(flags, 0x4000)
            self.assertIsNone(token)
            output._obj.value = ctypes.addressof(buffer)
            return 0

        get_path.side_effect = lookup
        dlls = {"shell32": Mock(SHGetKnownFolderPath=get_path),
                "ole32": Mock(CoTaskMemFree=free)}
        with patch.object(pac_paths.sys, "platform", "win32"), \
             patch.object(ctypes, "WinDLL", side_effect=dlls.__getitem__, create=True):
            self.assertEqual(pac_paths.documents_folder(), Path(destination))
        free.assert_called_once()
        self.assertEqual(free.call_args.args[0].value, ctypes.addressof(buffer))

    def test_api_failure_falls_back(self):
        dlls = {"shell32": Mock(SHGetKnownFolderPath=Mock(return_value=-1)),
                "ole32": Mock(CoTaskMemFree=Mock())}
        with patch.object(pac_paths.sys, "platform", "win32"), \
             patch.object(ctypes, "WinDLL", side_effect=dlls.__getitem__, create=True):
            self.assertEqual(pac_paths.documents_folder(), Path.home() / "Documents")
        dlls["ole32"].CoTaskMemFree.assert_not_called()

    def test_non_windows_falls_back(self):
        with patch.object(pac_paths.sys, "platform", "linux"):
            self.assertEqual(pac_paths.documents_folder(), Path.home() / "Documents")


class FakeWidget:
    """Small headless Tk test double. Tk variables themselves are real Tcl variables."""
    def __init__(self, master=None, **kwargs):
        self.master = master
        self.options = kwargs.copy()
        self.children = []
        self.packed = []
        self.text = ""
        self.selection = -1
        self.modified = False
        self.visible = True
        self.tk = master.tk if master is not None else tk.Tcl().tk
        if master is not None:
            master.children.append(self)

    def _root(self):
        return self.master._root() if self.master is not None else self

    def pack(self, **kwargs):
        self.pack_options = kwargs
        self.master.packed.append(self)

    def pack_slaves(self): return list(self.packed)
    def winfo_children(self): return list(self.children)
    def configure(self, **kwargs): self.options.update(kwargs)
    def cget(self, name): return self.options.get(name, "")
    def geometry(self, value): self.geometry_value = value
    def title(self, value): self.title_value = value
    def minsize(self, *args): pass
    def bind(self, *args): pass
    def protocol(self, *args): pass
    def transient(self, *args): pass
    def resizable(self, *args): pass
    def grab_set(self): pass
    def destroy(self): self.visible = False
    def iconbitmap(self, *args): pass
    def focus_set(self): pass
    def lift(self): pass
    def update_idletasks(self): pass
    def withdraw(self): self.visible = False
    def deiconify(self): self.visible = True
    def winfo_screenwidth(self): return 1920
    def winfo_screenheight(self): return 1080
    def winfo_width(self): return 800
    def winfo_height(self): return 690
    def winfo_reqwidth(self): return 780
    def winfo_reqheight(self): return 660
    def winfo_rootx(self): return 200
    def winfo_rooty(self): return 100
    def insert(self, index, text): self.text += text
    def delete(self, *args): self.text = ""
    def get(self, *args): return self.text
    def see(self, *args): pass
    def current(self, index=None):
        if index is None:
            return self.selection
        self.selection = index
    def edit_modified(self, value=None):
        if value is None:
            return self.modified
        self.modified = value


class FakeLabelFrame(FakeWidget):
    pass


class HeadlessAppTests(unittest.TestCase):
    def setUp(self):
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        self.base = Path(self.stack.enter_context(tempfile.TemporaryDirectory()))
        self.tcl = tk.Tcl()
        self.root = FakeWidget()
        self.root.tk = self.tcl.tk
        self.stack.enter_context(patch.object(tk, "Toplevel", FakeWidget))
        for name in ("Frame", "Label", "Entry", "Button", "Checkbutton", "Radiobutton", "Combobox"):
            self.stack.enter_context(patch.object(ttk, name, FakeWidget))
        self.stack.enter_context(patch.object(ttk, "LabelFrame", FakeLabelFrame))
        self.stack.enter_context(patch.object(pac, "ScrolledText", FakeWidget))
        self.stack.enter_context(patch.object(pac_common, "ScrolledText", FakeWidget))
        self.stack.enter_context(patch.object(pac_common, "README_SETTINGS", self.base / "readme.json"))
        self.stack.enter_context(patch.object(pac_i18n, "SETTINGS_PATH", self.base / "language.json"))
        self.stack.enter_context(patch.object(pac_micropython, "documents_folder", return_value=self.base / "Documents"))
        self.popups = {}
        for mod in (pac, pac_common):
            self.popups[mod] = self.stack.enter_context(patch.object(mod, "app_popup"))
        self.app = pac.PacmanApp(self.root)
        self.idf = self.app.target_windows["idf"]
        self.arduino = self.app.target_windows["arduino"]
        self.mp = self.app.target_windows["micropython"]
        for target in self.app.target_windows.values():
            target.confirm_build = Mock(return_value=True)

    def check_layout(self, app, label_frame_type):
        for lang in ("ja", "en", "zh_CN", "zh_TW"):
            app.i18n.language = lang
            app._update_language()
            for kind, target in app.target_windows.items():
                with self.subTest(lang=lang, kind=kind):
                    body = target.window.winfo_children()[0]
                    frames = [w for w in body.pack_slaves() if isinstance(w,label_frame_type)]
                    self.assertEqual([w.cget("text")[:2] for w in frames], ["1.","2.","3."])
                    self.assertIs(target.run_btn.master,frames[2])
                    self.assertIs(target.review_btn.master,frames[2])
                    self.assertIs(target.output_frame,frames[2])
                    self.assertFalse(hasattr(target, "mode_frame"))

    def test_main_build_and_all_windows_in_four_languages(self):
        self.check_layout(self.app, FakeLabelFrame)
        self.assertIs(self.mp.offset_label.master.master,self.mp.bin_frame)
        self.assertEqual(self.mp.offset.get(),"0x1000")
        self.assertEqual(list(self.app.target_buttons),["idf","arduino","micropython"])
        self.assertFalse(hasattr(self.idf, "rb_enc"))
        self.assertFalse(hasattr(self.app, "license_frame"))

    def test_no_language_files_full_english_ui(self):
        # Simulate the reported EXE with no external languages, and an old
        # saved Japanese preference. Tk widgets are test doubles.
        self.base.joinpath("language.json").write_text('{"language":"ja"}')
        with patch.object(pac_i18n, "LANG_DIR", self.base / "not-present"), \
             patch.object(pac_i18n.locale, "getlocale", return_value=("ja_JP", "UTF-8")):
            app = pac.PacmanApp(FakeWidget())
        self.assertEqual(app.i18n.available(), ["en"])
        self.assertEqual(app.root.title_value, "ESP PACMAN 1.0.0")
        self.assertIn("ESP PACMAN 1.0.0", app.log_text.get())
        self.assertIn("Ready to create a package.", app.log_text.get())
        self.assertNotIn("ESP-IDF project folder", app.log_text.get())
        def check(widget):
            for text in (widget.cget("text"), widget.text, getattr(widget, "title_value", "")):
                self.assertFalse(any("\u3040" <= c <= "\u9fff" for c in str(text)), text)
            for child in widget.children:
                check(child)
        check(app.root)
        self.assertFalse(hasattr(app, "license_frame"))




    def test_arduino_errors_are_numbered_english(self):
        self.arduino.source.set(str(self.base / "missing-sketch-folder"))
        for lang in ("en", "ja", "zh_CN", "zh_TW"):
            self.app.i18n.language = lang
            self.arduino.start_packaging()
            self.assertEqual(self.popups[pac_common].call_args.args[2], error_message("arduino_missing_folder"))

    def test_micropython_invalid_offset_is_numbered_english(self):
        self.prepare_firmware()
        self.mp.offset.set("bad-number")
        for lang in ("en", "ja", "zh_CN", "zh_TW"):
            self.app.i18n.language = lang
            self.mp.start_packaging()
            self.assertEqual(self.popups[pac_common].call_args.args[2], error_message("mp_invalid_offset"))

    def test_independent_window_selection_and_state(self):
        for kind, target in self.app.target_windows.items():
            self.assertFalse(target.window.visible)
            self.app.target_choice.set(kind)
            self.app.open_target_window()
            self.assertTrue(target.window.visible)
            target.window.withdraw()
        self.idf.readme_enabled.set(False)
        self.idf.output.set("one")
        self.assertTrue(self.arduino.readme_enabled.get())
        self.assertTrue(self.mp.readme_enabled.get())
        self.assertNotEqual(self.arduino.output.get(),"one")

    def test_default_paths_and_reset_on_selection(self):
        self.prepare_firmware()
        project = Path(self.idf.source.get())
        sketch = Path(self.arduino.source.get())
        for target, source, choose, dialog in (
            (self.idf,project,self.idf.select_folder,"askdirectory"),
            (self.arduino,sketch,self.arduino.select_folder,"askdirectory"),
            (self.mp,self.base/"ESP32_GENERIC-test.bin",self.mp.select_bin,"askopenfilename"),
        ):
            with self.subTest(target=type(target).__name__), patch.object(pac_common.filedialog,dialog,return_value=str(source)):
                target.output.set(str(self.base/"other"))
                choose()
                expected = self.base/"Documents"/"pacman"/"MicroPython" if target is self.mp else source/".pacman"/"packages"
                self.assertEqual(Path(target.output.get()),expected)
                self.assertFalse(expected.exists())
                target.output.set("custom")
                target.reset_output()
                self.assertEqual(Path(target.output.get()),expected)

    def test_browse_and_cancel(self):
        self.mp.output.set(str(self.base/"old"))
        selected = self.base/"選択先"
        with patch.object(pac_common.filedialog,"askdirectory",return_value=str(selected)):
            self.mp.choose_output()
        with patch.object(pac_common.filedialog,"askdirectory",return_value=""):
            self.mp.choose_output()
        self.assertEqual(Path(self.mp.output.get()),selected)
        self.assertFalse(selected.exists())

    def test_all_readmes_start_checked_without_settings(self):
        self.assertTrue(all(w.readme_enabled.get() for w in self.app.target_windows.values()))

    def test_saved_text_preserved_and_legacy_unchecked_ignored(self):
        for filename in ("readme.json","arduino_readme.json","micropython_readme.json"):
            (self.base/filename).write_text(json.dumps({"enabled":False,"saved_text":filename}),encoding="utf-8")
        app = pac.PacmanApp(FakeWidget())
        for w in app.target_windows.values():
            self.assertTrue(w.readme_enabled.get())
            self.assertEqual(w.saved_readme,w.readme_filename)
            w.show_saved_readme()
            self.assertEqual(w.readme_text.get(),w.readme_filename)
            w.readme_text.delete("1.0","end")
            w.readme_text.insert("1.0","New custom text")
            w.save_custom_readme()
            self.assertEqual(json.loads(w.readme_path().read_text(encoding="utf-8"))["saved_text"],"New custom text")

    def test_shared_default_readme_in_four_languages(self):
        for lang in ("en", "ja", "zh_CN", "zh_TW"):
            self.app.i18n.language = lang
            common = self.app.tr("readme_common")
            for kind, target in self.app.target_windows.items():
                text = target.default_readme()
                self.assertIn(common, text)
                self.assertIn("https://esp32.web.fc2.com/", text)
                self.assertTrue(text.startswith(self.app.tr(target.readme_default_key)))
                warning = self.app.tr("readme_micropython_warning")
                self.assertEqual(warning in text, kind == "micropython")
                self.assertNotIn("[Add official URL", text)

    def test_english_log_and_error_for_all_languages(self):
        from pac_messages import error_text, LocalizedError
        for lang in ("en", "ja", "zh_CN", "zh_TW"):
            self.app.i18n.language = lang
            self.idf.show_error("build_error", LocalizedError("build_review_required"))
            self.assertIn("[PM-017]", self.app.log_text.get())
            self.assertIn("Review the package contents", self.app.log_text.get())
            err = error_text(self.app.tr, OSError(5, "アクセス拒否"), "inspection_failed")
            self.assertIn("[PM-901]", err)
            self.assertNotIn("アクセス拒否", err)
            self.assertIn("アクセス拒否", err.details)
            self.assertIn("errno=5", err)

    def test_language_change_preserves_custom_readme(self):
        self.idf.readme_source = "saved"
        self.idf.set_readme("Custom IDF text")
        self.app.i18n.language = "ja"
        self.app._update_language()
        self.app.lang_combo.current(self.app.lang_codes.index("en"))
        self.app._on_language_changed()
        self.assertEqual(self.idf.readme_text.get(),"Custom IDF text")
        self.assertEqual(self.app.i18n.language,"en")
        self.assertEqual(self.mp.run_btn.cget("text"),"Create package")

    def prepare_firmware(self):
        project = self.base/"idf"
        build=project/"build"
        build.mkdir(parents=True)
        (build/"demo.bin").write_bytes(b"synthetic")
        (build/"project_description.json").write_text(json.dumps({"project_name":"demo","target":"esp32","idf_version":"test"}))
        idf_files={"0x10000":"demo.bin"}
        (build/"flasher_args.json").write_text(json.dumps({"flash_files":idf_files}))
        self.idf.select_source(str(project))
        self.idf.output.set(str(self.base/"out"/"idf"))
        sketch=self.base/"Blink"
        sketch.mkdir()
        (sketch/"Blink.ino").touch()
        local=self.base/"Local"
        build=local/"arduino"/"sketches"/hashlib.md5(str(sketch.resolve()).encode("utf-8")).hexdigest().upper()
        build.mkdir(parents=True)
        arduino_files={"0x1000":"Blink.ino.bootloader.bin","0x8000":"Blink.ino.partitions.bin",
                       "0xe000":"boot_app0.bin","0x10000":"Blink.ino.bin"}
        for name in arduino_files.values():
            (build/name).write_bytes(bytes([0xe9,0,2,0x20])+b"synthetic")
        self.stack.enter_context(patch.dict(os.environ,{"LOCALAPPDATA":str(local)}))
        self.arduino.select_source(str(sketch))
        self.arduino.output.set(str(self.base/"out"/"arduino"))
        source=self.base/"ESP32_GENERIC-test.bin"
        source.write_bytes(b"\xe9synthetic")
        self.mp.offset.set("0x2000")
        self.mp.select_source(str(source))
        self.mp.output.set(str(self.base/"out"/"mp"))
        for target in self.app.target_windows.values():
            target.set_readme("テスト")
        return ((self.idf,"demo",idf_files), (self.arduino,"Blink",arduino_files),
                (self.mp,source.stem,{"0x2000":source.name}))

    def test_initial_and_selected_actions_all_targets(self):
        for target in self.app.target_windows.values():
            self.assertEqual(target.review_btn.cget("state"), "disabled")
            self.assertEqual(target.run_btn.cget("state"), "disabled")
        for target, _, _ in self.prepare_firmware():
            target.confirm_build.assert_called_once()
            self.assertEqual(target.review_btn.cget("state"), "normal")
            self.assertEqual(target.run_btn.cget("state"), "normal")
            target.review_build()
            self.assertEqual(target.confirm_build.call_count, 2)
            target.start_packaging()
            self.assertEqual(target.confirm_build.call_count, 2)

    def test_selection_cancel_and_invalid_keep_last_confirmed(self):
        for target, _, _ in self.prepare_firmware():
            source, output = target.source.get(), target.output.get()
            target.confirm_build.return_value = False
            target.select_source(source)
            self.assertEqual(target.source.get(), source)
            self.assertEqual(target.output.get(), output)
            self.assertEqual(target.run_btn.cget("state"), "normal")
            target.select_source(str(self.base / "missing"))
            self.assertEqual(target.source.get(), source)
            self.assertEqual(target.run_btn.cget("state"), "normal")

    def test_unconfirmed_first_selection_and_invalid_input(self):
        for target in self.app.target_windows.values():
            target.select_source(str(self.base / "missing"))
            target.confirm_build.assert_not_called()
            self.assertEqual(target.source.get(), "")
            self.assertEqual(target.run_btn.cget("state"), "disabled")
        for target in self.app.target_windows.values():
            target.confirm_build.return_value = False
        self.prepare_firmware()
        for target in self.app.target_windows.values():
            self.assertEqual(target.source.get(), "")
            self.assertEqual(target.review_btn.cget("state"), "disabled")
            self.assertEqual(target.run_btn.cget("state"), "disabled")

    def test_output_validation_all_targets(self):
        not_dir = self.base / "file"
        not_dir.touch()
        for target, _, _ in self.prepare_firmware():
            original = target.output.get()
            for invalid in ("", str(not_dir), str(not_dir / "child")):
                target.output.set(invalid)
                self.assertEqual(target.review_btn.cget("state"), "disabled")
                self.assertEqual(target.run_btn.cget("state"), "disabled")
            target.output.set(original)
            self.assertEqual(target.review_btn.cget("state"), "normal")
            self.assertEqual(target.run_btn.cget("state"), "normal")

    def test_changed_micropython_offset_requires_review(self):
        self.prepare_firmware()
        self.mp.offset.set("0x2001")
        self.assertEqual(self.mp.review_btn.cget("state"), "disabled")
        self.assertEqual(self.mp.run_btn.cget("state"), "disabled")
        self.mp.offset.set("0x3000")
        self.assertEqual(self.mp.review_btn.cget("state"), "normal")
        self.assertEqual(self.mp.run_btn.cget("state"), "disabled")
        self.mp.confirm_build.return_value = False
        self.mp.review_build()
        self.assertEqual(self.mp.run_btn.cget("state"), "disabled")
        self.mp.confirm_build.return_value = True
        self.mp.review_build()
        self.assertEqual(self.mp.confirm_build.call_args.args[2][0][2], 0x3000)
        self.assertEqual(self.mp.run_btn.cget("state"), "normal")

    def test_changed_or_missing_build_requires_review(self):
        for target, name, _ in self.prepare_firmware():
            info = target.inspect_source(target.source.get())
            binary = Path(target.build_files(info)[-1])
            binary.write_bytes(binary.read_bytes() + b"new")
            target.start_packaging()
            self.assertEqual(self.popups[pac_common].call_args.args[2],
                             error_message("build_review_required"))
            self.assertEqual(target.review_btn.cget("state"), "normal")
            self.assertEqual(target.run_btn.cget("state"), "disabled")
            self.assertFalse((Path(target.output.get()) / f"{name}_01.pac").exists())
            target.review_build()
            self.assertEqual(target.run_btn.cget("state"), "normal")
            binary.unlink()
            target.start_packaging()
            self.assertEqual(target.review_btn.cget("state"), "disabled")
            self.assertEqual(target.run_btn.cget("state"), "disabled")

    def test_plain_all_targets_output_and_sequence(self):
        for target, name, files in self.prepare_firmware():
            with self.subTest(target=type(target).__name__):
                for seq in (1,2):
                    target.start_packaging()
                    path = Path(target.output.get()) / f"{name}_{seq:02d}.pac"
                    self.assertTrue(path.is_file(),path)
                    self.assertEqual(self.popups[pac_common].call_args.args,
                        (target.window, self.app.tr("done_title"), self.app.tr("done_message", filename=path.name)))
                    with zipfile.ZipFile(path) as archive:
                        self.assertIsNone(archive.testzip())
                        self.assertEqual(json.loads(archive.read("flasher_args.json"))["flash_files"], files)
                        self.assertEqual(archive.read("readme.txt").decode("utf-8"),"テスト")
                        self.assertTrue(set(files.values()).issubset(archive.namelist()))
                target.readme_enabled.set(False)
                target.start_packaging()
                with zipfile.ZipFile(Path(target.output.get())/f"{name}_03.pac") as archive:
                    self.assertNotIn("readme.txt",archive.namelist())



class LayoutTests(unittest.TestCase):
    def test_real_tk_layout_and_language_switch(self):
        try:
            root = tk.Tk()
        except tk.TclError as exc:
            self.skipTest(f"GUI display unavailable: {exc}")
        self.addCleanup(root.destroy)
        with tempfile.TemporaryDirectory() as folder, \
             patch.object(pac_common,"README_SETTINGS",Path(folder)/"readme.json"):
            app=pac.PacmanApp(root)
            for lang in ("ja","en","zh_CN","zh_TW"):
                app.i18n.language=lang
                app._update_language()
                for kind,target in app.target_windows.items():
                    with self.subTest(lang=lang,kind=kind):
                        body=target.window.winfo_children()[0]
                        frames=[w for w in body.pack_slaves() if isinstance(w,ttk.LabelFrame)]
                        self.assertEqual([w.cget("text")[:2] for w in frames],["1.","2.","3."])
                        self.assertIs(target.run_btn.master,frames[2])
                        self.assertIs(target.review_btn.master,frames[2])
                        self.assertFalse(hasattr(target, "mode_frame"))
                        target.open()
                        target.window.update_idletasks()
                        self.assertTrue(target.run_btn.winfo_ismapped())
                        self.assertTrue(target.review_btn.winfo_ismapped())
                        target.window.withdraw()


if __name__ == "__main__":
    unittest.main(verbosity=2)
