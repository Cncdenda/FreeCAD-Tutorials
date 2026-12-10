# SPDX-License-Identifier: LGPL-2.1-or-later
# SPDX-FileCopyrightText: 2026 Daniel Parr
#
# Texts that depend on the user's own settings:
#   {nav:name} {nav:turn} {nav:move} {nav:zoom} {nav:note}   the mouse navigation style set in FreeCAD
#                                                            (texts per style in ui/navigation/<code>.json)
#   {key:Std_ViewFitAll}                                     the keyboard shortcut of a command, as set in FreeCAD
# So the tutorial explains the user's own mouse buttons and keys, not someone else's.
import json
import os
import re

import FreeCAD
import FreeCADGui

from . import PACKAGE, cmd_names
from .i18n import chain

FOLDER = os.path.join(PACKAGE, "ui", "navigation")
NAV = re.compile(r"\{nav:(\w+)\}")
KEY = re.compile(r"\{key:([\w]+)\}")
_cache = {}


def style():
    """The navigation style's type name, e.g. 'Gui::BlenderNavigationStyle'."""
    try:
        view = FreeCADGui.activeView()
        if view is not None and hasattr(view, "getNavigationType"):
            return view.getNavigationType()
    except Exception:
        pass
    name = FreeCAD.ParamGet("User parameter:BaseApp/Preferences/View").GetString("NavigationStyle", "")
    return name or "Gui::CADNavigationStyle"


def _texts(code):
    if code not in _cache:
        path = os.path.join(FOLDER, code + ".json")
        try:
            with open(path, encoding="utf-8") as file:
                _cache[code] = json.load(file)
        except (OSError, ValueError):
            _cache[code] = {}
    return _cache[code]


def texts():
    """The texts for the current style, in the best language that has them."""
    current = style()
    for code in chain():
        data = _texts(code)
        if data:
            return dict(data.get("other", {}), **data.get("styles", {}).get(current, {}))
    return {}


def shortcut(command):
    try:
        keys = FreeCADGui.Command.get(command).getShortcut()
    except Exception:
        keys = ""
    return "**%s**" % keys if keys else "**%s**" % cmd_names.menu_text(command)


def fill(text):
    if "{nav:" in text:
        values = texts()
        text = NAV.sub(lambda m: values.get(m.group(1), ""), text)
    return KEY.sub(lambda m: shortcut(m.group(1)), text)
