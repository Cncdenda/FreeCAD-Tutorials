# SPDX-License-Identifier: LGPL-2.1-or-later
# SPDX-FileCopyrightText: 2026 Daniel Parr
#
# User mode: choose a tutorial and follow it in the panel on the right.
import traceback

import FreeCAD

from .i18n import t
from .qt import QtWidgets


def open():
    start(creator=False)


def start(creator):
    """Choose a tutorial and run it (creator: with the creator's extra row in the panel)."""
    from . import catalog, chooser, session
    tutorials = catalog.tutorials()
    if not tutorials:
        QtWidgets.QMessageBox.information(None, t("choose_title"), t("none_found"))
        return
    # Only one tutorial: no list to choose from, start it right away.
    tutorial = tutorials[0] if len(tutorials) == 1 else chooser.choose(tutorials)
    if tutorial is None:
        return
    try:
        session.run(tutorial, creator)
    except Exception as error:
        FreeCAD.Console.PrintError("Interactive Tutorials: %s\n" % traceback.format_exc())
        QtWidgets.QMessageBox.warning(None, t("choose_title"), t("start_failed", error=error))
