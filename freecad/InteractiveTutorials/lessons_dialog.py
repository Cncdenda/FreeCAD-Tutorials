# SPDX-License-Identifier: LGPL-2.1-or-later
# SPDX-FileCopyrightText: 2026 Daniel Parr
#
# Creator mode, list of tutorials: "Lessons ..." of the selected tutorial. All other tutorials with a tick;
# the included ones are ticked. A new tick includes that lesson at the end ({"include": id}), a removed tick
# takes it out. The second column: ask "Show me / I know this" before the lesson ({"ask": true}).
# Not offered: the tutorial itself and every tutorial that includes it (a lesson cannot contain its tutorial).
from . import catalog, step_store, tutorial_info
from .i18n import t
from .qt import QtCore, QtWidgets


def edit(parent, tutorial):
    """Show the dialog; on OK write the changes into tutorial.json. True if something changed."""
    before = step_store.direct_includes(tutorial.folder)
    others = [other for other in catalog.tutorials()
              if other.id != tutorial.id and not step_store.includes(other.folder, tutorial.id)]
    dialog = QtWidgets.QDialog(parent)
    dialog.setWindowTitle(t("lessons_title", title=tutorial.title))
    dialog.resize(520, 420)
    layout = QtWidgets.QVBoxLayout(dialog)
    intro = QtWidgets.QLabel(t("lessons_intro"))
    intro.setWordWrap(True)
    layout.addWidget(intro)
    rows = QtWidgets.QTreeWidget()
    rows.setColumnCount(2)
    rows.setHeaderLabels([t("lessons_col_lesson"), t("lessons_col_ask")])
    rows.setRootIsDecorated(False)
    for other in sorted(others, key=lambda o: o.title.lower()):
        row = QtWidgets.QTreeWidgetItem([other.title, ""])
        row.setIcon(0, tutorial_info.icon(other))
        row.setData(0, QtCore.Qt.UserRole, other.id)
        row.setFlags(row.flags() | QtCore.Qt.ItemIsUserCheckable)
        row.setCheckState(0, QtCore.Qt.Checked if other.id in before else QtCore.Qt.Unchecked)
        row.setCheckState(1, QtCore.Qt.Checked if before.get(other.id, True) else QtCore.Qt.Unchecked)
        rows.addTopLevelItem(row)
    rows.resizeColumnToContents(0)
    layout.addWidget(rows, 1)
    if not others:
        layout.addWidget(QtWidgets.QLabel(t("include_none")))
    buttons = QtWidgets.QDialogButtonBox(QtWidgets.QDialogButtonBox.Ok | QtWidgets.QDialogButtonBox.Cancel)
    buttons.accepted.connect(dialog.accept)
    buttons.rejected.connect(dialog.reject)
    layout.addWidget(buttons)
    from . import window_memory
    window_memory.remember(dialog, "Lessons")
    from . import text_style
    text_style.apply(dialog)  # the same font size and colour as the list and the panel
    if dialog.exec() != QtWidgets.QDialog.Accepted:
        return False
    changed = False
    try:
        for i in range(rows.topLevelItemCount()):
            row = rows.topLevelItem(i)
            lesson_id = row.data(0, QtCore.Qt.UserRole)
            wanted = row.checkState(0) == QtCore.Qt.Checked
            ask = row.checkState(1) == QtCore.Qt.Checked
            if wanted and lesson_id not in before:
                step_store.add_include(tutorial, lesson_id, ask)
                changed = True
            elif not wanted and lesson_id in before:
                step_store.remove_include(tutorial, lesson_id)
                changed = True
            elif wanted and before[lesson_id] != ask:
                step_store.set_ask(tutorial, lesson_id, ask)
                changed = True
    except (OSError, ValueError) as error:
        QtWidgets.QMessageBox.warning(parent, t("lessons_button"), str(error))
    return changed
