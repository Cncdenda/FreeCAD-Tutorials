# SPDX-License-Identifier: LGPL-2.1-or-later
# SPDX-FileCopyrightText: 2026 Daniel Parr
#
# Creator mode: find a FreeCAD command to put into a step's text as {cmd:...}.
# Search by its visible name, its own name or its shortcut: "gc" finds "Sketcher: Circle (G, C)".
# The workbench comes first, so the same name in two workbenches can be told apart ("Part: Circle").
# Only commands of workbenches that were loaded at least once are known to FreeCAD.
import re

from . import cmd_icons, cmd_names
from .i18n import t
from .qt import QtCore, QtWidgets

MAX_SHOWN = 40
# the part before "_" of a command's name, as people know the workbench
WORKBENCHES = {"PartDesign": "Part Design", "Std": "FreeCAD", "TechDraw": "TechDraw", "Sketcher": "Sketcher"}


def workbench(name):
    prefix = name.split("_", 1)[0] if "_" in name else "FreeCAD"
    return WORKBENCHES.get(prefix, prefix)


def _keys(shortcut):
    """'G, C' -> 'gc', for typing the shortcut into the search."""
    return "".join(ch for ch in shortcut.lower() if ch.isalnum())


def _words(text):
    """The words of a name: 'Sketcher_CreateCircle' -> ['sketcher', 'create', 'circle']."""
    return [word.lower() for word in re.findall(r"[A-Z]?[a-z]+|[A-Z]+(?![a-z])|\d+", text)] + \
        [word.lower() for word in re.findall(r"\w+", text)]


def entry(name, text, keys, default=""):
    """One command for the search: (name, label shown, names, words, shortcuts without commas).
    Its name in the tutorial language counts as well, if FreeCAD runs in another: "Chamfer (Fase)"."""
    other = cmd_names.other_name(name, text)
    shown = keys or default
    label = "%s: %s" % (workbench(name), text) + (" (%s)" % other if other else "") \
        + (" \u00b7 %s" % shown if shown else "")
    every = cmd_names.translations(name)  # the names in all languages read in: "Fase" also in English
    words = set(_words(text) + _words(name) + [word for each in every for word in _words(each)])
    names = tuple({text.lower(), other.lower()} - {""}) + tuple(each.lower() for each in every)
    return (name, label, names, words, {_keys(k) for k in (keys, default) if k})


def commands():
    """[(name, label, text, words, keys)] of all commands FreeCAD knows now; keys: the user's and the
    default shortcut (cmd_names.default_shortcut), without commas."""
    import FreeCADGui
    found = [entry(name, cmd_names.menu_text(name), cmd_names.shortcut(name), cmd_names.default_shortcut(name))
             for name in FreeCADGui.Command.listAll()]
    found.sort(key=lambda item: item[1].lower())
    return found


def _rank(item, query):
    """Smaller is better; None: no match. Names only match at the start of a word: "gc" must not find
    "Dlg_Customize" or "...drivingConstraint" by letters in the middle."""
    _name, _label, names, words, keys = item
    if _keys(query) in keys:
        return 0
    if query in names:  # the whole name: "kreis" puts "Kreis" before "Kreisbogen"
        return 1
    if any(text.startswith(query) for text in names):
        return 2
    parts = query.split()
    if parts and all(any(word.startswith(part) for word in words) for part in parts):
        return 3
    return None


class CommandSearch(QtWidgets.QWidget):
    """A search field with a list of matching commands. chosen(name) is called on a click."""

    def __init__(self, chosen):
        super().__init__()
        self._chosen = chosen
        self._all = None
        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self.field = QtWidgets.QLineEdit()
        self.field.setPlaceholderText(t("cmd_search_placeholder"))
        self.field.setToolTip(t("cmd_search_tip"))
        self.field.textChanged.connect(self._search)
        self.list = QtWidgets.QListWidget()
        self.list.setMaximumHeight(220)
        self.list.hide()
        self.list.itemClicked.connect(lambda item: self._chosen(item.data(QtCore.Qt.UserRole)))
        layout.addWidget(self.field)
        layout.addWidget(self.list)

    def _search(self, query):
        query = query.strip().lower()
        self.list.clear()
        if not query:
            self.list.hide()
            self._all = None  # read again next time: a workbench loaded meanwhile adds its commands
            return
        if self._all is None:
            self._all = commands()
        ranked = sorted((rank, item) for item in self._all for rank in [_rank(item, query)] if rank is not None)
        for _rank_value, item in ranked[:MAX_SHOWN]:
            entry = QtWidgets.QListWidgetItem(cmd_icons.icon(item[0]), item[1])
            entry.setData(QtCore.Qt.UserRole, item[0])
            entry.setToolTip("{cmd:%s}" % item[0])
            self.list.addItem(entry)
        self.list.setVisible(self.list.count() > 0)
