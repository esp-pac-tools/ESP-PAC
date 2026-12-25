"""Run: python -m unittest -v test_language_release"""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import pac_i18n as lang


class LanguageTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.base = Path(temp.name)
        self.languages = self.base / "languages"
        self.languages.mkdir()
        self.settings = self.base / "settings.json"
        for key, value in (("LANG_DIR", self.languages), ("SETTINGS_PATH", self.settings),
                           ("_LEGACY_SETTINGS_PATH", self.base / "legacy.json")):
            p = patch.object(lang, key, value)
            p.start()
            self.addCleanup(p.stop)

    def write(self, filename, code, application=None, **values):
        data = {"application": application or lang.APPLICATION, "language_code": code,
                "language_name": code, **values}
        (self.languages / filename).write_text(json.dumps(data), encoding="utf-8")

    def test_no_external_folder_english_always_available(self):
        self.languages.rmdir()
        lm = lang.LanguageManager()
        self.assertEqual(lm.available(), ["en"])
        self.assertEqual(lm.language, "en")
        self.assertEqual(lm.name("en"), "English")

    def test_filter_metadata_not_filename_and_prefer_canonical(self):
        other = "pacman" if lang.APPLICATION == "pacburn" else "pacburn"
        self.write(f"{lang.APPLICATION}_xx.json", "xx", other, language_name="Wrong app")
        self.write("arbitrary_filename.json", "ja", language_name="Japanese")
        self.write("noncanonical.json", "de", language_name="German duplicate")
        self.write(f"{lang.APPLICATION}_de.json", "de", language_name="Deutsch")
        (self.languages / "broken.json").write_text("{", encoding="utf-8")
        (self.languages / "array.json").write_text("[]", encoding="utf-8")
        (self.languages / "missing.json").write_text('{"language_name":"Missing metadata"}')
        lm = lang.LanguageManager()
        self.assertEqual(lm.available(), ["de", "en", "ja"])
        self.assertEqual(lm.name("de"), "Deutsch")

    def test_missing_and_invalid_translation_fall_back(self):
        key = "burn_details_target" if lang.APPLICATION == "pacburn" else "confirm_project"
        kwargs = {"chip": "esp32", "port":"COM3", "name":"test"}
        expected = lang.ENGLISH[key].format(**kwargs)
        self.write("external.json", "ja", **{key:"{invalid}"})
        self.write("external_en.json", "en", **{key:"{"})
        lm = lang.LanguageManager()
        lm.set_language("ja")
        self.assertEqual(lm.tr(key, **kwargs), expected)
        missing = "burn_choose" if lang.APPLICATION == "pacburn" else "select_bin"
        self.assertEqual(lm.tr(missing),lang.ENGLISH[missing])

    def test_locale_and_saved_selection(self):
        self.write("ja.json", "ja")
        self.write("fr.json", "fr")
        with patch.object(lang.locale, "getlocale", return_value=("ja_JP","UTF-8")):
            lm = lang.LanguageManager()
            self.assertEqual(lm.language,"ja")
            lm.set_language("fr")
            self.assertEqual(lang.LanguageManager().language,"fr")
        (self.languages / "fr.json").unlink()
        self.assertEqual(lang.LanguageManager().language,"en")
        self.settings.write_text("[]", encoding="utf-8")
        with patch.object(lang.locale, "getlocale", return_value=("ja_JP","UTF-8")):
            self.assertEqual(lang.LanguageManager().language,"ja")

    def test_all_distributed_packs_match_application(self):
        base = Path(lang.__file__).parent / "languages"
        for file in base.glob("*.json"):
            data=json.loads(file.read_text(encoding="utf-8"))
            self.assertEqual(data["application"],lang.APPLICATION)
            self.assertEqual(file.name, f"{lang.APPLICATION}_{data['language_code']}.json")
            self.assertTrue(set(lang.ENGLISH).issubset(data))


if __name__ == "__main__":
    unittest.main(verbosity=2)
