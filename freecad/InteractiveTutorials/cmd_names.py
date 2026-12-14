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
    """The command's keyboard shortcut as the user has it set (e.g. "G, C"), or "".
    Before its workbench was loaded once, FreeCAD does not know it yet (getShortcut is empty): then the
    user's own setting from the preferences, else FreeCAD's default (resources/default_shortcuts.json)."""
    try:
        import FreeCADGui
        command = FreeCADGui.Command.get(name)
        keys = (command.getShortcut() or "").strip() if command is not None else ""
        if keys or (command is not None and command.getAction()):
            return keys  # loaded: what FreeCAD says is right, also "none"
    except Exception:
        pass
    try:
        import FreeCAD
        group = FreeCAD.ParamGet("User parameter:BaseApp/Preferences/Shortcut")
        if name in group.GetStrings():
            return group.GetString(name).strip()  # set by the user (empty: removed)
    except Exception:
        pass
    return default_shortcut(name)


_defaults = None  # {command: shortcut} of an unchanged FreeCAD, read once


def default_shortcut(name):
    """The shortcut FreeCAD gives the command when nobody changed it (resources/default_shortcuts.json,
    read from FreeCAD 26.3 with all its workbenches), or "". For the search: people know the keys from
    videos and guides even when they set their own."""
    return _defaults_all().get(name, "")


def _defaults_all():
    """{command: default shortcut} of all commands in resources/default_shortcuts.json."""
    global _defaults
    if _defaults is None:
        import json
        import os
        from . import PACKAGE
        try:
            with open(os.path.join(PACKAGE, "resources", "default_shortcuts.json"), encoding="utf-8") as file:
                _defaults = json.load(file).get("shortcuts", {})
        except (OSError, ValueError):
            _defaults = {}
    return _defaults


_names = {}  # {language code: {command: name}}, read once per language
_codes = None  # the languages in resources/command_names/


def name_in(name, code):
    """The command's name as FreeCAD shows it in another language (resources/command_names/<code>.json,
    read from FreeCAD itself), or "". For the search: "Fase" finds the chamfer although FreeCAD runs in
    English."""
    if code not in _names:
        import json
        import os
        from . import PACKAGE
        found = {}
        for each in (code, code.split("-")[0]):
            try:
                with open(os.path.join(PACKAGE, "resources", "command_names", each + ".json"),
                          encoding="utf-8") as file:
                    found = json.load(file).get("names", {})
                break
            except (OSError, ValueError):
                continue
        _names[code] = found
    return _names[code].get(name, "")


def translations(name):
    """The command's names in every language read into resources/command_names/ (for the search: the
    words people know, whatever language FreeCAD or the tutorials are set to)."""
    global _codes
    if _codes is None:
        import os
        from . import PACKAGE
        folder = os.path.join(PACKAGE, "resources", "command_names")
        _codes = sorted(file[:-5] for file in os.listdir(folder) if file.endswith(".json")) \
            if os.path.isdir(folder) else []
    found = []
    for code in _codes:
        text = name_in(name, code)
        if text and text not in found:
            found.append(text)
    return found


def matched_name(name, text, query):
    """The name in another language that the query found ("fase" -> "Fase" for "Chamfer"), or ""."""
    query = query.strip().lower()
    for other in translations(name):
        lower = other.lower()
        if other.lower() != text.lower() and query and (
                lower.startswith(query) or any(word.startswith(query) for word in lower.split())):
            return other
    return ""


def other_name(name, text):
    """The command's name in the tutorial language if FreeCAD shows another one (text), else ""."""
    from . import i18n
    other = name_in(name, i18n.language())
    return other if other and other.lower() != text.lower() else ""


def fill(text):
    """The text with every {cmd:...} replaced by the command's visible name in bold, followed by its
    shortcut if it has one: "**Circle** (**G, C**)". Beginners learn the keys along the way."""
    return PATTERN.sub(lambda match: label(match.group(1)), text)


def label(name):
    """**Name** (**keys**) for texts and hints."""
    keys = shortcut(name)
    text = "**%s**" % menu_text(name)
    return "%s (**%s**)" % (text, keys) if keys else text
