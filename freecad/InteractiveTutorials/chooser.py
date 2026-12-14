# SPDX-License-Identifier: LGPL-2.1-or-later
# SPDX-FileCopyrightText: 2026 Daniel Parr
#
# The list of tutorials to choose from. Returns the chosen tutorial or None.
# At the top a workbench filter (remembered) and a search field (tutorial_filter.py); lessons come last.
# A tree: a tutorial stands below the one it builds on ("after"), with its icon, progress, time, level, languages.
# Creator mode: a column beside the list with the creator's actions for the selected tutorial (chooser_creator.py).
import os
from html import escape

import FreeCAD
import FreeCADGui

from . import i18n, progress, text_style, tutorial_filter, tutorial_info, tutorial_search, ui_icons
from .i18n import t
from .qt import QtCore, QtGui, QtWidgets

PARAMS = "User parameter:BaseApp/Preferences/Mod/InteractiveTutorials"


def _running_version():
    """FreeCAD's version as the tutorials name it, e.g. "26.3"."""
    return ".".join(str(part) for part in FreeCAD.Version()[:2])


def _languages_html(tutorial, height):
    """Speech bubble with the flags of the texts, picture symbol with the flags of the pictures;
    an unfinished language with its count."""
    texts, pictures = tutorial_info.language_groups(tutorial)
    parts = []
    for symbol, group in (("text.svg", texts), ("picture.svg", pictures)):
        if not group:
            continue
        flags = []
        for code, have, total in group:
            flag = ui_icons.html_image(ui_icons.flag_path(code), height) or code.upper()
            flags.append(flag if have == total else "%s&nbsp;%d/%d" % (flag, have, total))
        parts.append(ui_icons.html_image(os.path.join(ui_icons.ICONS, symbol), height) + "&nbsp;"
                     + "&nbsp;".join(flags))
    return "&nbsp;&nbsp;/&nbsp;&nbsp;".join(parts)  # "/": texts and pictures belong together, apart from the "\u00b7" list


def _label(tutorial, lessons, height, faint=False, hit=None, place=None):
    """The two lines of a tutorial in the list, as rich text: title (lesson, progress), then time, level,
    workbenches, languages; the FreeCAD version only if it is not the running one (the window title has it).
    The tags are not shown: the search finds them."""
    title = escape(tutorial.title) + (" \u00b7 " + escape(t("choose_lesson")) if tutorial.id in lessons else "")
    done = progress.text(tutorial.id)
    if done:
        title += "&nbsp;&nbsp;&nbsp;" + escape(done)
    details = [t("choose_minutes", n=tutorial_info.minutes(tutorial))]
    details += [tutorial_info.level(tutorial)] if tutorial_info.level(tutorial) else []
    details += [", ".join(tutorial_filter.workbench_title(name) for name in tutorial.topics)] if tutorial.topics else []
    details = [escape(detail) for detail in details]
    langs = _languages_html(tutorial, height)
    details += [langs] if langs else []
    if tutorial.freecad and tutorial.freecad != _running_version():
        details += ['<span style="color:#f0b040">FreeCAD %s</span>' % escape(tutorial.freecad)]
    if hit:  # found only by a command it uses: that command, so it is clear why the tutorial is shown
        from . import cmd_icons
        name, label = hit
        details += [ui_icons.html_icon(cmd_icons.icon(name), name, height) + "&nbsp;" + escape(label)]
    text = "%s<br>%s" % (title, " \u00b7 ".join(details))
    if place:  # found by the wider search: where (already rich text, the word in bold)
        text += "<br><i>%s</i>" % place
    return '<span style="color:#888888">%s</span>' % text if faint else text


def choose(tutorials, creator=False):
    """Show the list; a change of language opens it again in that language (tutorials read anew)."""
    while True:
        result = _choose(tutorials, creator)
        if result is not _RELANG:
            return result
        from . import catalog
        tutorials = catalog.tutorials()


_RELANG = object()  # "the language changed": open the list again


def _choose(tutorials, creator):
    tutorials = list(tutorials)
    lessons = tutorial_filter.lesson_ids(tutorials)
    commands = tutorial_filter.command_index(tutorials)  # for the search by command or shortcut
    texts = tutorial_search.index(tutorials)  # all texts of every language, for the wider search
    dialog = QtWidgets.QDialog(FreeCADGui.getMainWindow())
    dialog.setWindowTitle(t("choose_title_version", version=_running_version()))
    dialog.resize(940 if creator else 600, 480)
    outer = QtWidgets.QVBoxLayout(dialog)
    columns = QtWidgets.QHBoxLayout()  # the list; in creator mode the creator's column beside it
    outer.addLayout(columns, 1)
    left = QtWidgets.QWidget()
    layout = QtWidgets.QVBoxLayout(left)
    layout.setContentsMargins(0, 0, 0, 0)
    columns.addWidget(left, 1)
    intro = QtWidgets.QLabel(t("choose_text"))
    intro.setWordWrap(True)
    intro.setObjectName("chooseIntro")  # a band as heading (restyle)

    filters = QtWidgets.QHBoxLayout()
    bench = QtWidgets.QComboBox()
    bench.addItem(ui_icons.get("workbench"), t("choose_all_workbenches"), tutorial_filter.ALL)
    for name, title in tutorial_filter.workbenches(tutorials):
        bench.addItem(tutorial_info.workbench_icon(name), title, name)
    last = FreeCAD.ParamGet(PARAMS).GetString("ChooserWorkbench", "")
    bench.setCurrentIndex(max(0, bench.findData(last)))
    search = QtWidgets.QLineEdit()
    search.setPlaceholderText(t("choose_search"))
    search.setClearButtonEnabled(True)
    filters.addWidget(bench)
    filters.addWidget(search, 1)
    lang = QtWidgets.QComboBox()
    lang.setToolTip(t("lang_tip"))
    own = i18n.freecad_language()
    lang.addItem(ui_icons.flag(own), t("lang_freecad", name=i18n.OWN_NAMES.get(own, own)), "")
    for code, name in i18n.available():
        lang.addItem(ui_icons.flag(code), name, code)
    lang.setCurrentIndex(max(0, lang.findData(i18n.chosen())))
    relang = []

    def language_changed(*args):
        i18n.choose(lang.currentData() or "")
        relang.append(True)
        dialog.reject()
    lang.currentIndexChanged.connect(language_changed)
    filters.addWidget(lang)
    # font size and text colour, shared with the panel (text_style.py)
    smaller = QtWidgets.QPushButton("A\u2212")
    bigger = QtWidgets.QPushButton("A+")

    def restyle():
        percent = text_style.font_percent()
        dialog.setStyleSheet(text_style.sheet(
            "QPushButton#tutSmall { min-width: 2.5em; max-width: 3.5em; padding: 2px 4px; }"
            # a light blue band, see-through, so it suits dark and light themes and any text colour
            "QLabel#chooseIntro { background: rgba(58,120,184,0.30); border-left: 4px solid #3a78b8;"
            " border-radius: 4px; padding: 6px 10px; font-weight: bold; }"))
        size = int(32 * max(1.0, percent / 115.0))
        items.setIconSize(QtCore.QSize(size, size))
        smaller.setEnabled(percent > text_style.FONTS[0])
        bigger.setEnabled(percent < text_style.FONTS[-1])
        grow = max(1.0, percent / 115.0)
        for column in side:  # the creator's column grows with the font, so its texts do not wrap to bits
            column.setMinimumWidth(int(330 * grow))
            column.setMaximumWidth(int(400 * grow))
        if items.topLevelItemCount():
            fill()  # the lines are labels: new size and colour, new flag height
    for button, step in ((smaller, -1), (bigger, 1)):
        button.setObjectName("tutSmall")
        button.setToolTip(t("font_tip"))
        button.clicked.connect(lambda checked=False, step=step: (text_style.step_font(step), restyle()))
        filters.addWidget(button)
    filters.addWidget(text_style.color_button(restyle))
    # the filter row first, over the whole width (list and creator column): it stays in place when a large
    # font wraps the intro or the creator's heading
    outer.insertLayout(0, filters)
    layout.addWidget(intro)

    items = QtWidgets.QTreeWidget()
    items.setHeaderHidden(True)
    items.setUniformRowHeights(False)
    items.setIndentation(28)

    def start(*args):
        """Start: a tutorial closes the list; a command (shown when no tutorial fits) gets its small window."""
        current = items.currentItem()
        data = current.data(0, QtCore.Qt.UserRole) if current is not None else None
        if isinstance(data, str):
            from . import cmd_lookup
            cmd_lookup.show(dialog, data)
        elif data is not None:
            dialog.accept()
    items.itemDoubleClicked.connect(start)
    note = QtWidgets.QLabel()  # the wider search: why these are shown, or that nothing was found
    note.setWordWrap(True)
    note.setStyleSheet("background:#4a4520; color:#fff6c2; padding:6px; border-radius:4px;")
    note.hide()
    layout.addWidget(note)
    layout.addWidget(items, 1)

    def line_height():
        """Height of the flags: about that of a capital letter in the list's font."""
        points = text_style.base_size() * text_style.font_percent() / 100.0  # the size the style sheet sets
        return max(12, int(points * items.logicalDpiY() / 72.0 * 1.1))

    def fill():
        workbench = bench.currentData() or tutorial_filter.ALL
        FreeCAD.ParamGet(PARAMS).SetString("ChooserWorkbench", workbench)
        items.clear()
        rows = tutorial_filter.tree(tutorials, lessons)
        hits = {}    # tutorial id -> the command that found it (only when its words did not)
        places = {}  # tutorial id -> where the wider search found it
        query = search.text()

        def keep(tutorial):
            if tutorial_filter.matches(tutorial, query, workbench):
                return True
            if workbench and workbench not in tutorial.topics:
                return False
            hit = tutorial_filter.command_hit(commands.get(tutorial.id, ()), query)
            if hit:
                hits[tutorial.id] = hit
            return hit is not None

        def wider(find):
            def keep_wider(tutorial):
                if workbench and workbench not in tutorial.topics:
                    return False
                place = find(texts.get(tutorial.id, ()), query)
                if place:
                    places[tutorial.id] = place
                return place is not None
            return keep_wider

        # nothing found: the texts of every language, then similar words (tutorial_search.py)
        # nothing found directly: the texts of every language, then similar words (tutorial_search.py);
        # and always the FreeCAD commands that fit, below ("fase" is close to "base", but means the chamfer)
        found = tutorial_filter.shown(rows, keep)
        note.hide()
        fitting = []
        if query.strip() and not any(match for _t, _d, match in found):
            say = "search_none"
            from . import cmd_lookup
            fitting = cmd_lookup.find(query)
            stages = [(tutorial_search.full_text, "search_wider")]
            if not fitting:  # similar words only when no command has the word itself ("fase" is not "fast")
                stages.append((tutorial_search.similar, "search_similar"))
            found = []
            for find, wider_say in stages:
                found = tutorial_filter.shown(rows, wider(find))
                if any(match for _t, _d, match in found):
                    say = wider_say
                    break
            if fitting and say == "search_none":
                say = "search_commands"
            text = t(say)
            if fitting and say != "search_commands":  # both: say so, a long list would hide the commands
                text += "\n" + t("search_plus_commands", n=len(fitting))
            note.setText(text)
            note.show()
        parents = []  # the last item of each depth, to hang the next deeper one below
        first = None
        for tutorial, depth, match in found:
            item = QtWidgets.QTreeWidgetItem([""])
            item.setIcon(0, tutorial_info.icon(tutorial))
            item.setData(0, QtCore.Qt.UserRole, tutorial)
            item.setToolTip(0, tutorial_info.languages_text(tutorial))
            parents = parents[:depth]
            (parents[-1].addChild(item) if parents else items.addTopLevelItem(item))
            # the lines as rich text (flags in them); grey: only on the way to a match
            label = QtWidgets.QLabel(_label(tutorial, lessons, line_height(), faint=not match,
                                            hit=hits.get(tutorial.id) if match else None,
                                            place=places.get(tutorial.id) if match else None))
            label.setTextFormat(QtCore.Qt.RichText)
            label.setAttribute(QtCore.Qt.WA_TransparentForMouseEvents)
            label.setToolTip(tutorial_info.languages_text(tutorial))
            items.setItemWidget(item, 0, label)
            item.setSizeHint(0, QtCore.QSize(label.sizeHint().width() + items.iconSize().width() + 8,
                                             max(label.sizeHint().height(), items.iconSize().height()) + 6))
            parents.append(item)
            if match and first is None:
                first = item
        if fitting:  # the commands, under a line of their own when tutorials stand above them
            from . import cmd_icons
            if found:
                head = QtWidgets.QTreeWidgetItem([t("search_commands_head")])
                head.setFlags(QtCore.Qt.NoItemFlags)
                font = head.font(0)
                font.setBold(True)
                head.setFont(0, font)
                items.addTopLevelItem(head)
            for name, text in fitting:
                item = QtWidgets.QTreeWidgetItem([text])
                item.setIcon(0, cmd_icons.icon(name))
                item.setData(0, QtCore.Qt.UserRole, name)  # a str: a command, not a tutorial
                item.setToolTip(0, t("cmd_info_tip"))
                items.addTopLevelItem(item)
                if first is None:
                    first = item
        items.expandAll()
        if first is not None:
            items.setCurrentItem(first)
    bench.currentIndexChanged.connect(lambda *args: fill())
    search.textChanged.connect(lambda *args: fill())
    side = []  # the creator's column, if any (restyle sets its width)
    restyle()
    fill()

    buttons = QtWidgets.QDialogButtonBox()
    buttons.addButton(t("start"), QtWidgets.QDialogButtonBox.AcceptRole).setIcon(ui_icons.get("start"))
    buttons.addButton(t("cancel"), QtWidgets.QDialogButtonBox.RejectRole).setIcon(ui_icons.get("cancel"))
    buttons.accepted.connect(start)
    buttons.rejected.connect(dialog.reject)
    made = []
    bottom = QtWidgets.QHBoxLayout()  # creator mode: New and Delete at the left, Start and Cancel at the right
    if creator:  # a column beside the list: new, icon and tags, lessons, check, reset progress, delete

        def reload():
            from . import catalog
            tutorials[:] = catalog.tutorials()
            lessons.clear()
            lessons.update(tutorial_filter.lesson_ids(tutorials))
            commands.clear()
            commands.update(tutorial_filter.command_index(tutorials))
            texts.clear()
            texts.update(tutorial_search.index(tutorials))
            fill()
        from . import chooser_creator
        side.append(chooser_creator.column(dialog, items, tutorials, fill, reload, made, bottom))
        columns.addWidget(side[-1])
        restyle()
    bottom.addStretch(1)
    bottom.addWidget(buttons)
    outer.addLayout(bottom)
    search.setFocus()

    # size and place of the window are kept, however it is closed (Start, Cancel, X, a change of language);
    # creator mode apart, its window is wider
    from . import window_memory
    window_memory.remember(dialog, "ChooserCreator" if creator else "Chooser")
    if dialog.exec() != QtWidgets.QDialog.Accepted:
        return _RELANG if relang else None
    if made:
        return made[0]
    chosen = items.currentItem().data(0, QtCore.Qt.UserRole) if items.currentItem() is not None else None
    return None if isinstance(chosen, str) else chosen
