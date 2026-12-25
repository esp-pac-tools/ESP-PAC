"""External UTF-8 translations with an always-available English fallback."""
import json
import locale
import os
import re
import sys
from pathlib import Path

from pac_language_data import APPLICATION, ENGLISH

BASE = Path(sys.executable).resolve().parent if getattr(sys, "frozen", False) else Path(__file__).resolve().parent
LANG_DIR = BASE / "languages"
_LEGACY_SETTINGS_PATH = Path.home() / ".esp_pacman" / "settings.json"
# PACBURN keeps its own preference alongside its existing writer settings.
SETTINGS_PATH = (_LEGACY_SETTINGS_PATH if APPLICATION == "pacman" else
                 Path(os.environ.get("LOCALAPPDATA") or (Path.home() / ".pacman_writer")) /
                 "pacman_writer" / "language_settings.json")
_CODE = re.compile(r"[A-Za-z]{2,8}(?:[_-][A-Za-z0-9]{1,8})*")


class LanguageManager:
    def __init__(self):
        self._cache = {}
        self._load_external()
        self.language = self._initial_language()

    def _load_external(self):
        # Inspect all JSON files; application and language code are authoritative.
        # Canonical names win duplicate language codes. Otherwise sorted order wins.
        selected = {}
        try:
            paths = sorted(LANG_DIR.glob("*.json"))
        except OSError:
            paths = []
        for path in paths:
            try:
                data = json.loads(path.read_text(encoding="utf-8-sig"))
                if not isinstance(data, dict) or data.get("application") != APPLICATION:
                    continue
                code, name = data.get("language_code"), data.get("language_name")
                if not isinstance(code, str) or not _CODE.fullmatch(code):
                    continue
                if not isinstance(name, str) or not name.strip():
                    continue
                priority = int(path.name == f"{APPLICATION}_{code}.json")
                if code not in selected or priority > selected[code][0]:
                    selected[code] = (priority, {k: v for k, v in data.items() if isinstance(v, str)})
            except (OSError, ValueError, RecursionError):
                continue
        self._cache = {code: data for code, (_, data) in selected.items()}
        self._cache["en"] = {**ENGLISH, **self._cache.get("en", {})}

    def available(self):
        return sorted(self._cache)

    def _read(self, code):
        return self._cache.get(code, {})

    def name(self, code):
        name = self._read(code).get("language_name", code)
        # Disambiguate identical language names in the selection menu.
        if sum(d.get("language_name") == name for d in self._cache.values()) > 1:
            return f"{name} ({code})"
        return name

    def _initial_language(self):
        path = SETTINGS_PATH
        # Existing PACBURN versions shared PACMAN's language setting.
        # Read it only as an initial migration hint; never write back to it.
        if APPLICATION == "pacburn" and not path.exists():
            path = _LEGACY_SETTINGS_PATH
        try:
            chosen = json.loads(path.read_text(encoding="utf-8")).get("language")
            if isinstance(chosen, str):
                return chosen if chosen in self._cache else "en"
        except (OSError, ValueError, TypeError, AttributeError):
            pass
        try:
            lang = (locale.getlocale()[0] or "").replace("-", "_")
        except (ValueError, TypeError):
            lang = ""
        if lang.lower().startswith("zh"):
            preferred = "zh_TW" if any(x in lang.upper() for x in ("TW", "HK", "MO", "HANT")) else "zh_CN"
        else:
            preferred = lang.split("_")[0].lower()
        for candidate in (lang, preferred):
            for code in self._cache:
                if code.replace("-", "_").casefold() == candidate.casefold():
                    return code
        return "en"

    def set_language(self, code):
        if code not in self._cache:
            raise ValueError("Unknown language: " + code)
        self.language = code
        try:
            SETTINGS_PATH.parent.mkdir(parents=True, exist_ok=True)
            SETTINGS_PATH.write_text(json.dumps({"language": code}, ensure_ascii=False, indent=2), encoding="utf-8")
        except OSError:
            # A read-only settings location must not prevent switching languages.
            pass

    def tr(self, key, **kwargs):
        # A missing or malformed translation falls back to English.
        for data in (self._read(self.language), self._read("en"), ENGLISH):
            value = data.get(key)
            if isinstance(value, str):
                try:
                    return value.format(**kwargs)
                except (KeyError, ValueError, IndexError, AttributeError, TypeError):
                    continue
        return key
