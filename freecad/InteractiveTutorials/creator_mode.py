# SPDX-License-Identifier: LGPL-2.1-or-later
# SPDX-FileCopyrightText: 2026 Daniel Parr
#
# Creator mode (Shift+click on "Tutorials"): record and edit tutorials. Until it is built, a short note.
from .i18n import tr
from .qt import QtWidgets


def open():
    QtWidgets.QMessageBox.information(
        None, "Tutorials",
        tr("Erstellermodus – Aufnehmen und Bearbeiten folgen in Kürze.",
           "Creator mode – recording and editing are coming soon."))
