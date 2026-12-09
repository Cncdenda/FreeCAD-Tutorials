# SPDX-License-Identifier: LGPL-2.1-or-later
# SPDX-FileCopyrightText: 2026 Daniel Parr
#
# User mode: choose a tutorial and follow it. The panel comes in the next step; until then a short note.
from .i18n import tr
from .qt import QtWidgets


def open():
    QtWidgets.QMessageBox.information(
        None, "Tutorials",
        tr("Anwendermodus – das Tutorial-Fenster folgt in Kürze.",
           "User mode – the tutorial panel is coming soon."))
