# SPDX-License-Identifier: LGPL-2.1-or-later
# SPDX-FileCopyrightText: 2026 Daniel Parr
#
# The one command "Tutorials":
#   click       user mode: choose a tutorial and follow it
#   Shift+click creator mode: record and edit tutorials
# Shift (as in Shift+F1 for What's This?) is queried live (queryKeyboardModifiers): it is still held while FreeCAD runs the command.
import FreeCAD

from . import ICONS
from .i18n import tr
from .qt import QtCore, QtWidgets

NAME = "InteractiveTutorials_Open"


def shift_held():
    return bool(QtWidgets.QApplication.queryKeyboardModifiers() & QtCore.Qt.ShiftModifier)


class TutorialsCommand:
    def GetResources(self):
        return {
            "Pixmap": ICONS + "/Tutorials.svg",
            # The part after the tab is shown in the menu's right column, where "Shift+F1" stands for What's This?
            "MenuText": tr("Tutorials\tUmschalt: Ersteller", "Tutorials\tShift: Creator"),
            "StatusTip": tr("Klick: Tutorial wählen. Umschalt+Klick: Ersteller.",
                            "Click: choose a tutorial. Shift+click: creator."),
            "ToolTip": tr("Klick: ein Tutorial wählen und Schritt für Schritt mitmachen.\n"
                          "Umschalt+Klick: Ersteller – Tutorials aufnehmen und bearbeiten.",
                          "Click: choose a tutorial and follow it step by step.\n"
                          "Shift+click: Creator – record and edit tutorials."),
        }

    def IsActive(self):
        return True

    def Activated(self):
        from . import version_check
        version_check.hint_once()
        if shift_held():
            from . import creator_mode
            creator_mode.open()
        else:
            from . import user_mode
            user_mode.open()


def register():
    import FreeCADGui
    FreeCADGui.addCommand(NAME, TutorialsCommand())
    FreeCAD.Console.PrintLog("Interactive Tutorials: command %s added\n" % NAME)
