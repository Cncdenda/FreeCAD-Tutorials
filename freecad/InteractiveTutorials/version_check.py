# SPDX-License-Identifier: LGPL-2.1-or-later
# SPDX-FileCopyrightText: 2026 Daniel Parr
#
# The tutorials are made with FreeCAD 26.3: texts and pictures match that version.
# An older version still works, but gets a friendly hint once per session; nothing is blocked.
import FreeCAD

from .i18n import t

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
    return t("version_text", made="%d.%d" % MADE_WITH, have="%d.%d" % have)


def hint_once():
    global _shown
    hint = text()
    if _shown or not hint:
        return
    _shown = True
    from .qt import QtWidgets
    QtWidgets.QMessageBox.information(None, t("version_title"), hint)
