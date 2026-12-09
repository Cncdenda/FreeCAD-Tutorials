# SPDX-License-Identifier: LGPL-2.1-or-later
# SPDX-FileCopyrightText: 2026 Daniel Parr
#
# Where the command "Tutorials" appears: one entry in the Help menu, right after "What's This?"
# (Std_WhatsThis), in every workbench. A workbench manipulator only adds to the menu shown; if the
# target entry is not found, nothing is added. FreeCAD itself and other addons are not changed.
import FreeCAD
import FreeCADGui

from . import ICONS
from .command import NAME, register


class Place:
    def modifyMenuBar(self):
        return [{"insert": NAME, "menuItem": "Std_WhatsThis", "after": ""}]


_place = None


def install():
    global _place
    try:
        FreeCADGui.addIconPath(ICONS)
        register()
        _place = Place()
        FreeCADGui.addWorkbenchManipulator(_place)
    except Exception as error:  # never break FreeCAD's start because of this addon
        FreeCAD.Console.PrintError("Interactive Tutorials: %s\n" % error)
