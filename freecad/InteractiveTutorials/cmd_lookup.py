# SPDX-License-Identifier: LGPL-2.1-or-later
# SPDX-FileCopyrightText: 2026 Daniel Parr
#
# The list of tutorials, when no tutorial fits the search: the FreeCAD commands that fit it, so the search
# still answers ("radius" -> "Constrain radius · Sketcher · K, R"). Same matching as the command search of
# the text editor (cmd_search.py): the name in FreeCAD's language, the own name, the shortcut.
# Commands of workbenches not loaded in this session are known only from resources/default_shortcuts.json,
# by their own name. A command is only shown, never run from the list.
from . import cmd_icons, cmd_names, cmd_search
from .i18n import t
from .qt import QtCore, QtWidgets

MAX_SHOWN = 20


def find(query):
    """[(command, label)] of the commands that fit the query, best first, at most MAX_SHOWN."""
    query = query.strip().lower()
    if not query:
        return []
    known = cmd_search.commands()
    names = {item[0] for item in known}
    for name, keys in sorted(cmd_names._defaults_all().items()):
        if name not in names:  # its workbench was not loaded yet: only its own name and default keys
            known.append(cmd_search.entry(name, name, "", keys))  # other_name adds the translated one
    ranked = []
    for item in known:
        rank = cmd_search._rank(item, query)
        if rank is not None:
            ranked.append((rank, item[1].lower(), item[0], item[1]))
    ranked.sort()
    result = []
    for _rank, _sort, name, label in ranked[:MAX_SHOWN]:
        found = cmd_names.matched_name(name, cmd_names.menu_text(name), query)
        if found and found.lower() not in label.lower():  # found in another language: show that word
            head, dot, keys = label.partition(" \u00b7 ")  # right after the name, before the shortcut
            label = "%s (%s)%s%s" % (head, found, dot, keys)
        result.append((name, label))
    return result


def show(parent, name):
    """A small window about the command: its name, workbench, shortcut and FreeCAD's description."""
    try:
        import FreeCADGui
        command = FreeCADGui.Command.get(name)
        info = command.getInfo() if command is not None else {}
    except Exception:
        info = {}
    own = cmd_names.shortcut(name)
    default = cmd_names.default_shortcut(name)
    keys = own or default
    if own and default and own != default:
        keys = t("keys_default_own", default=default, own=own)
    tip = (info.get("toolTip") or info.get("statusTip") or "").strip()
    lines = ["<b>%s</b>" % cmd_names.menu_text(name),
             "%s: %s" % (t("cmd_workbench"), cmd_search.workbench(name)),
             "%s: %s" % (t("cmd_keys"), keys or "–"),
             "<span style='color:gray'>%s</span>" % name]
    if tip:
        lines.append("<br>" + tip)
    box = QtWidgets.QMessageBox(parent)
    box.setWindowTitle(t("cmd_info_title"))
    box.setTextFormat(QtCore.Qt.RichText)
    box.setText("<br>".join(lines))
    icon = cmd_icons.icon(name)
    if not icon.isNull():
        box.setIconPixmap(icon.pixmap(48, 48))
    box.exec()
