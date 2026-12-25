"""Technical messages do not depend on translation files."""
import json
import re
from pathlib import Path
from string import Formatter
import unittest
from unittest.mock import patch

from pac_i18n import LanguageManager
from pac_language_data import APPLICATION, ENGLISH
from pac_messages import ERROR_MESSAGES, LOG_MESSAGES, error_message, log_text, error_text


class MessagePolicyTests(unittest.TestCase):
    def test_codes_unique_and_documented(self):
        prefix = "PM-" if APPLICATION == "pacman" else "PB-"
        codes = [code for code, _ in ERROR_MESSAGES.values()]
        self.assertEqual(len(codes), len(set(codes)))
        doc = Path(__file__).with_name("ERROR_REFERENCE.md").read_text(encoding="utf-8")
        self.assertEqual(set(re.findall(r"\| (" + prefix + r"\d{3}) \|", doc)), set(codes))
        for code in codes:
            self.assertRegex(code, "^" + prefix + r"\d{3}$")

    def test_packs_have_only_ui_keys_and_valid_placeholders(self):
        field_set = lambda s: sorted((k, f, c or "") for _, k, f, c in Formatter().parse(s) if k is not None)
        for pack in Path(__file__).with_name("languages").glob("*.json"):
            data = json.loads(pack.read_text(encoding="utf-8"))
            self.assertEqual(set(data), set(ENGLISH))
            for key, value in data.items():
                self.assertEqual(field_set(value), field_set(ENGLISH[key]), key)

    def test_external_language_cannot_change_error_or_log(self):
        key = "ready" if APPLICATION == "pacman" else "overview_ok"
        kwargs = {} if APPLICATION == "pacman" else {"name":"sample.pac"}
        lm = LanguageManager()
        expected = log_text(key, **kwargs)
        baseline = error_message("unexpected_error")
        for language in ("en", "ja", "zh_CN", "zh_TW"):
            lm.language = language
            with patch.object(lm, "tr", side_effect=AssertionError("Translation must not be accessed")):
                self.assertEqual(log_text(key, **kwargs), expected)
                self.assertEqual(error_message("unexpected_error"), baseline)
                report = error_text(lm.tr, OSError(2, "ファイルがありません"))
                self.assertIn(str(baseline), report)
                self.assertNotIn("ファイルがありません", report)
                self.assertIn("ファイルがありません", report.details)


if __name__ == "__main__":
    unittest.main()
