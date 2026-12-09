# SPDX-License-Identifier: LGPL-2.1-or-later
# SPDX-FileCopyrightText: 2026 Daniel Parr
#
# German or English, like FreeCAD itself (Edit > Preferences > General > Language).
# tr(de, en) for the few texts of the code; the steps of a tutorial have their own text files per language.
import FreeCAD


def language():
    """'de' or 'en'."""
    name = FreeCAD.ParamGet("User parameter:BaseApp/Preferences/General").GetString("Language", "")
    if not name:  # "" = the system's language
        try:
            from .qt import QtCore
            name = QtCore.QLocale.system().name()
        except Exception:
            name = ""
    return "de" if name.lower().startswith(("german", "deutsch", "de")) else "en"


def tr(de, en):
    return de if language() == "de" else en
