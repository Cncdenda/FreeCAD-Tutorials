# SPDX-License-Identifier: LGPL-2.1-or-later
# SPDX-FileCopyrightText: 2026 Daniel Parr
#
# The language: the one chosen in the list of tutorials (parameter "TutorialLanguage"), else FreeCAD's
# (Edit > Preferences > General > Language). It is for the tutorial texts and the addon's own texts alike.
# Texts of the addon itself are in ui/<code>.json; a missing text falls back to English, then German.
# Tutorials have their own text files per language (see tutorial.py).
# Command names in the texts still come from FreeCAD in FreeCAD's language: they match the screen.
import json
import os

import FreeCAD

from . import PACKAGE

UI = os.path.join(PACKAGE, "ui")
PARAMS = "User parameter:BaseApp/Preferences/Mod/InteractiveTutorials"
# how each language calls itself, for the choice in the list
OWN_NAMES = {
    "de": "Deutsch", "en": "English", "fr": "Français", "es": "Español", "it": "Italiano", "pt": "Português",
    "pt-BR": "Português (Brasil)", "ru": "Русский", "pl": "Polski", "nl": "Nederlands", "cs": "Čeština",
    "tr": "Türkçe", "ja": "日本語", "zh-CN": "中文",
}
# FreeCAD stores the language by its English name
NAMES = {
    "german": "de", "english": "en", "french": "fr", "spanish": "es", "italian": "it",
    "portuguese": "pt", "portuguese, brazilian": "pt-BR", "russian": "ru", "polish": "pl",
    "dutch": "nl", "czech": "cs", "turkish": "tr", "japanese": "ja", "chinese simplified": "zh-CN",
}
_cache = {}


def chosen():
    """The language chosen for the tutorials, or "" (as FreeCAD)."""
    return FreeCAD.ParamGet(PARAMS).GetString("TutorialLanguage", "")


def choose(code):
    FreeCAD.ParamGet(PARAMS).SetString("TutorialLanguage", code or "")


def available():
    """[(code, own name)] of the languages the addon has texts for."""
    codes = sorted(name[:-5] for name in os.listdir(UI) if name.endswith(".json")) if os.path.isdir(UI) else []
    return [(code, OWN_NAMES.get(code, code)) for code in codes]


def language():
    """The code of the language to use, e.g. 'de' or 'en': the chosen one, else FreeCAD's."""
    return chosen() or freecad_language()


def freecad_language():
    """The code of FreeCAD's language."""
    name = FreeCAD.ParamGet("User parameter:BaseApp/Preferences/General").GetString("Language", "")
    code = NAMES.get(name.strip().lower())
    if code:
        return code
    try:  # "" = the system's language
        from .qt import QtCore
        return QtCore.QLocale.system().name().split("_")[0] or "en"
    except Exception:
        return "en"


def chain():
    """The languages to try, best first: FreeCAD's language, English, German."""
    result = []
    for code in (language(), language().split("-")[0], "en", "de"):
        if code not in result:
            result.append(code)
    return result


def _texts(code):
    if code not in _cache:
        path = os.path.join(UI, code + ".json")
        try:
            with open(path, encoding="utf-8") as file:
                _cache[code] = json.load(file)
        except (OSError, ValueError):
            _cache[code] = {}
    return _cache[code]


def t(name, /, **values):
    """The text called name in the chosen language; {part}s are filled from values (also one called {key}:
    name is positional only, so it never clashes with a value)."""
    for code in chain():
        text = _texts(code).get(name)
        if text is not None:
            return text.format(**values) if values else text
    return name
