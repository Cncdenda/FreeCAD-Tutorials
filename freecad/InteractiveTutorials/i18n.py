# SPDX-License-Identifier: LGPL-2.1-or-later
# SPDX-FileCopyrightText: 2026 Daniel Parr
#
# The language follows FreeCAD (Edit > Preferences > General > Language).
# Texts of the addon itself are in ui/<code>.json; a missing text falls back to English, then German.
# Tutorials have their own text files per language (see tutorial.py).
import json
import os

import FreeCAD

from . import PACKAGE

UI = os.path.join(PACKAGE, "ui")
# FreeCAD stores the language by its English name
NAMES = {
    "german": "de", "english": "en", "french": "fr", "spanish": "es", "italian": "it",
    "portuguese": "pt", "portuguese, brazilian": "pt-BR", "russian": "ru", "polish": "pl",
    "dutch": "nl", "czech": "cs", "turkish": "tr", "japanese": "ja", "chinese simplified": "zh-CN",
}
_cache = {}


def language():
    """The code of FreeCAD's language, e.g. 'de' or 'en'."""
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


def t(key, **values):
    """The text for key in FreeCAD's language; {name} parts are filled from values."""
    for code in chain():
        text = _texts(code).get(key)
        if text is not None:
            return text.format(**values) if values else text
    return key
