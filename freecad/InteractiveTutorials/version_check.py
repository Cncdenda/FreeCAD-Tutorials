# SPDX-License-Identifier: LGPL-2.1-or-later
# SPDX-FileCopyrightText: 2026 Daniel Parr
#
# The tutorials are made with FreeCAD 26.3: texts and pictures match that version.
# An older version still works, but gets a friendly hint once per session; nothing is blocked.
import FreeCAD

from .i18n import tr

MADE_WITH = (26, 3)
_shown = False


def version():
    """(major, minor) of the running FreeCAD, e.g. (26, 3)."""
    parts = FreeCAD.Version()
    try:
        return int(parts[0]), int(parts[1])
    except (IndexError, ValueError):
        return 0, 0


def text():
    """The hint for this FreeCAD, or "" for 26.3 and newer."""
    have = version()
    if have >= MADE_WITH:
        return ""
    return tr(
        "Die Tutorials sind mit FreeCAD 26.3 gemacht. Du hast FreeCAD %d.%d.\n\n"
        "Du kannst es trotzdem versuchen. Wenn etwas nicht klappt oder anders aussieht, "
        "installiere bitte FreeCAD 26.3 – gerade wer neu lernt, fängt am besten mit der aktuellen Version an." % have,
        "The tutorials are made with FreeCAD 26.3. You have FreeCAD %d.%d.\n\n"
        "You can try anyway. If something does not work or looks different, please install FreeCAD 26.3 – "
        "especially when you are new, the current version is the best start." % have)


def hint_once():
    global _shown
    hint = text()
    if _shown or not hint:
        return
    _shown = True
    from .qt import QtWidgets
    QtWidgets.QMessageBox.information(None, tr("Hinweis zur Version", "About the version"), hint)
