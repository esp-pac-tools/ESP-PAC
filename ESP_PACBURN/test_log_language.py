"""Headless tests of translated write logs and errors; no actual serial hardware."""
import json
from pathlib import Path
import queue
import re
import tempfile
import unittest
from unittest.mock import MagicMock, Mock, patch
import zipfile

# Reuse the import-time hardware stubs from the port tests.
from test_port_check import burn

PACK = ({"target_chip": "esp32", "idf_version": "Arduino"},
        {"flash_settings": {"flash_mode": "qio", "flash_freq": "80m"}},
        [(0x1000, "test.bin", b"test")])
JAPANESE = re.compile(r"[\u3040-\u30ff\u3400-\u9fff]")


class LogLanguageTests(unittest.TestCase):
    def setUp(self):
        self.app = object.__new__(burn.WriterApp)
        self.app.i18n = burn.LanguageManager()
        self.app.messages = queue.Queue()

    def run_worker(self, lang, erase=False, override=False, restart=False, restart_fails=False, version="5.6.0"):
        self.app.i18n.language = lang
        esp = MagicMock()
        connect = MagicMock()
        connect.return_value.__enter__.return_value = esp
        if restart_fails:
            esp.hard_reset.side_effect = RuntimeError("reset unavailable")
        with patch.object(burn.esptool, "__version__", version, create=True), \
             patch.object(burn, "connect_esp", connect), \
             patch.object(burn, "run_stub", return_value=esp), \
             patch.object(burn, "attach_flash"), \
             patch.object(burn, "write_flash") as write, \
             patch.object(burn, "verify_flash") as verify, \
             patch.object(burn, "install_ram_progress"):
            self.app.worker("COM4", "115200", erase, PACK, self.app.t("worker_done"),
                            override, "qio", "80m", restart)
            # Verify the original settings and write/verification calls are unchanged.
            connect.assert_called_once_with(port="COM4", chip="esp32", before="default-reset")
            opts = {"flash_mode": "qio", "flash_freq": "80m"} if override else {"flash_mode": "dio", "flash_freq": "40m"}
            write.assert_called_once_with(esp, [(0x1000, b"test")], **opts)
            verify.assert_called_once_with(esp, [(0x1000, b"test")], **opts)
            self.assertEqual(esp.erase_flash.call_count, int(erase))
            self.assertEqual(esp.hard_reset.call_count, int(restart))
        entries = []
        while not self.app.messages.empty():
            entries.append(self.app.messages.get_nowait())
        self.assertEqual(entries[-1], ("done", self.app.t("worker_done")))
        return [value for kind, value in entries if kind == "log"]

    def test_four_languages_all_normal_and_optional_log_paths(self):
        for lang in ("en", "ja", "zh_CN", "zh_TW"):
            with self.subTest(language=lang):
                basic = self.run_worker(lang)
                self.assertIn(burn.log_text("log_verify_start"), basic)
                self.assertIn(burn.log_text("log_verify_done"), basic)
                self.assertIn(burn.log_text("log_no_restart"), basic)
                self.assertIn(burn.log_text("log_no_erase"), basic)
                optional = self.run_worker(lang, True, True, True)
                self.assertIn(burn.log_text("log_erase_start"), optional)
                self.assertIn(burn.log_text("log_erase_done"), optional)
                self.assertIn(burn.log_text("log_header_warning"), optional)
                self.assertIn(burn.log_text("log_restart_sent"), optional)
                failure = self.run_worker(lang, restart=True, restart_fails=True)
                self.assertIn(burn.error_text(self.app.t, RuntimeError("reset unavailable"), "log_restart_failed"), failure)
                self.assertIsNone(JAPANESE.search("\n".join(basic + optional + failure)))
                if lang == "en":
                    baseline = (basic, optional, failure)
                else:
                    self.assertEqual((basic, optional, failure), baseline)

    def test_esptool_5_7_0_keeps_write_and_verify(self):
        self.assertEqual(self.run_worker("en", True, True, True, version="5.6.0"),
                         self.run_worker("en", True, True, True, version="5.7.0"))

    def test_version_in_title_all_languages(self):
        from pac_version import APP_TITLE, window_title
        for language in ("en", "ja", "zh_CN", "zh_TW"):
            self.app.i18n.language = language
            self.assertTrue(window_title(self.app.t("window")).startswith(APP_TITLE))
        self.assertEqual(APP_TITLE, "ESP PACBURN 1.0.0")

    def test_startup_title_and_version_logs(self):
        from pac_version import APP_TITLE
        root = Mock()
        with patch.object(burn.esptool, "__version__", "5.7.0", create=True), \
             patch.object(burn, "set_app_icon"), patch.object(burn, "set_main_geometry"), \
             patch.object(burn, "read_settings", return_value={}), \
             patch.object(burn.tk, "StringVar"), patch.object(burn.tk, "BooleanVar"), \
             patch.object(burn.tk, "DoubleVar"), \
             patch.object(burn.WriterApp, "build_ui"), \
             patch.object(burn.WriterApp, "refresh_ports_for_ui"), \
             patch.object(burn.WriterApp, "log") as log:
            app = burn.WriterApp(root)
            self.assertTrue(root.title.call_args.args[0].startswith(APP_TITLE))
            self.assertEqual([entry.args[0] for entry in log.call_args_list],
                             [APP_TITLE, "esptool version: 5.7.0"])
        # 言語の切換え後もバージョン表示が消えない。
        app.i18n.language = "en"
        app.language_codes = {"Japanese": "ja"}
        app.language_choice = Mock()
        app.language_choice.get.return_value = "Japanese"
        app.log_widget = Mock()
        app.log_widget.get.return_value = "ESP PACBURN 1.0.0\n"
        app.main_frame = Mock()
        with patch.object(app.i18n, "set_language", side_effect=lambda lang: setattr(app.i18n, "language", lang)), \
             patch.object(app, "build_ui"):
            app.change_language()
        self.assertTrue(root.title.call_args.args[0].startswith(APP_TITLE))

    def test_english_worker_without_external_language_files(self):
        with tempfile.TemporaryDirectory() as folder, \
             patch.dict(burn.LanguageManager._load_external.__globals__, {"LANG_DIR": Path(folder)}):
            self.app.i18n = burn.LanguageManager()
            self.assertEqual(self.app.i18n.available(), ["en"])
            logs = self.run_worker("en", True, True, True)
            self.assertIsNone(JAPANESE.search("\n".join(logs)))
            self.assertIn("Written data verification completed (match).", logs)

    def test_numbered_validation_and_worker_version_error(self):
        for lang in ("en", "ja", "zh_CN", "zh_TW"):
            self.app.i18n.language = lang
            with self.assertRaises(ValueError) as error:
                burn.safe_zip_name("../bad.bin")
            self.assertEqual(burn.error_text(self.app.t, error.exception),
                             burn.error_message("error_zip_unsafe", name="../bad.bin"))
            with patch.object(burn.esptool, "__version__", "0.0", create=True), \
                 patch.object(burn, "connect_esp") as connect:
                self.app.worker("COM4", "115200", False, PACK, "",
                                False, "dio", "40m", False)
                connect.assert_not_called()
            messages = []
            while not self.app.messages.empty():
                messages.append(self.app.messages.get_nowait())
            self.assertEqual(messages[-1], ("error", burn.error_message("esptool_version", version="0.0")))
            # Original local-language diagnostics are separate from the fixed English message.
            report = burn.error_text(self.app.t, OSError(5, "USB接続エラー"), "flash_failed")
            self.assertIn("[PB-903]", report)
            self.assertIn("errno=5", report)
            self.assertIsNone(JAPANESE.search(report))
            self.assertIn("USB接続エラー", report.details)


    def test_unsupported_extension_and_encrypted_archive_are_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            original = Path(folder) / "old.pacx"
            with zipfile.ZipFile(original, "w") as zf:
                zf.writestr("manifest.json", json.dumps(PACK[0]))
                zf.writestr("rsc.bin", b"salt")
                zf.writestr("fw.dat", b"payload")
            disguised = original.rename(original.with_suffix(".pac"))
            for reader in (burn.read_overview, burn.load_package):
                with self.assertRaises(ValueError):
                    reader(disguised)
                with self.assertRaises(ValueError):
                    reader(original)

    def test_completion_log_is_english_while_popup_is_localized(self):
        app = self.app
        for name in ("root", "progress_value", "progress_label", "start_button",
                     "erase_checkbox", "restart_checkbox", "override_checkbox",
                     "update_flash_controls", "status", "log"):
            setattr(app, name, Mock())
        for lang in ("en", "ja", "zh_CN", "zh_TW"):
            app.i18n.language = lang
            localized = app.t("worker_done")
            app.messages.put(("done", localized))
            with patch.object(burn, "centered_popup") as popup:
                app.poll_messages()
            popup.assert_called_once_with(app.root, app.t("done_title"), localized)
            app.log.assert_called_with("Complete: Write completed (including esptool verification).")
            app.status.config.assert_called_with(text=localized)

    def test_package_selected_log_is_english(self):
        app = self.app
        for name in ("root", "zip_path", "overview_label", "show_overview", "status", "log"):
            setattr(app, name, Mock())
        for lang in ("en", "ja", "zh_CN", "zh_TW"):
            app.i18n.language = lang
            with patch.object(burn.filedialog, "askopenfilename", return_value="test.pac"), \
                 patch.object(burn, "read_overview", return_value=(PACK[0], None)):
                app.choose_zip()
            app.log.assert_called_with("Package selected: test.pac")
            app.status.config.assert_called_with(text=app.t("ready"))

    def test_readme_preserved_and_absence_localized(self):
        self.app.i18n.language = "en"
        self.app.overview_label = Mock()
        self.app.readme_widget = Mock()
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "test.pac"
            with zipfile.ZipFile(path, "w") as zf:
                zf.writestr("manifest.json", json.dumps(PACK[0]))
            self.app.show_overview(*burn.read_overview(path))
            self.app.readme_widget.insert.assert_called_with("1.0", "(No README)")
            self.assertIn("Unknown", self.app.overview_label.config.call_args.kwargs["text"])
            with zipfile.ZipFile(path, "a") as zf:
                zf.writestr("readme.txt", "日本語の説明書")
            self.app.show_overview(*burn.read_overview(path))
            self.app.readme_widget.insert.assert_called_with("1.0", "日本語の説明書")


if __name__ == "__main__":
    unittest.main(verbosity=2)
