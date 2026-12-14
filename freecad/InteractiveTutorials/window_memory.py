# SPDX-License-Identifier: LGPL-2.1-or-later
# SPDX-FileCopyrightText: 2026 Daniel Parr
#
# Every window of the addon keeps its size and place, however it is closed (OK, Cancel, X):
# kept in the preferences, "User parameter:BaseApp/Preferences/Mod/InteractiveTutorials/Windows" / <name>.
# If the screen changed since, Qt moves the window back onto a visible screen.
import FreeCAD

from .qt import QtCore

PARAMS = "User parameter:BaseApp/Preferences/Mod/InteractiveTutorials/Windows"


def remember(window, name):
    """Give the window (a QDialog) its last size and place, and keep them when it closes."""
    params = FreeCAD.ParamGet(PARAMS)
    saved = params.GetString(name, "")
    if saved:
        try:
            window.restoreGeometry(QtCore.QByteArray.fromBase64(saved.encode("ascii")))
        except Exception:
            pass

    def keep(*args):
        params.SetString(name, bytes(window.saveGeometry().toBase64()).decode("ascii"))
    window.finished.connect(keep)
