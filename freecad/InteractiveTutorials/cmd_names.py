# SPDX-License-Identifier: LGPL-2.1-or-later
# SPDX-FileCopyrightText: 2026 Daniel Parr
#
# {cmd:PartDesign_NewSketch} in a step's text becomes the name FreeCAD shows for that command, in FreeCAD's
# own language (e.g. "New Sketch" / "Neue Skizze"). So button names always match the user's FreeCAD and
# translators do not have to translate them.
import re

PATTERN = re.compile(r"\{cmd:([A-Za-z0-9_]+)\}")


def menu_text(name):
    """The visible name of a FreeCAD command, or the command's own name if it is unknown."""
    try:
        import FreeCADGui
        command = FreeCADGui.Command.get(name)
        if command is None:
            return name
        actions = command.getAction()  # translated, once the command's workbench is loaded
        if actions:
            text = actions[0].text()
        else:
            text = command.getInfo().get("menuText", "")
        text = text.split("\t")[0].replace("&&", "\0").replace("&", "").replace("\0", "&")
        return text.rstrip(".…").strip() or name
    except Exception:
        return name


def shortcut(name):
    """The command's keyboard shortcut as the user has it set (e.g. "G, C"), or ""."""
    try:
        import FreeCADGui
        command = FreeCADGui.Command.get(name)
        return (command.getShortcut() or "").strip() if command is not None else ""
    except Exception:
        return ""


def fill(text):
    """The text with every {cmd:...} replaced by the command's visible name in bold, followed by its
    shortcut if it has one: "**Circle** (**G, C**)". Beginners learn the keys along the way."""
    return PATTERN.sub(lambda match: label(match.group(1)), text)


def label(name):
    """**Name** (**keys**) for texts and hints."""
    keys = shortcut(name)
    text = "**%s**" % menu_text(name)
    return "%s (**%s**)" % (text, keys) if keys else text
