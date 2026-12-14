# SPDX-License-Identifier: LGPL-2.1-or-later
# SPDX-FileCopyrightText: 2026 Daniel Parr
#
# Creator mode: which workbenches a tutorial is about ("topics") and its tags, for the list's filter and search;
# the tutorial it builds on ("after": the list's tree) and its icon (a command, found with the command search).
# All installed workbenches are offered with a tick; the tags are typed, separated by commas.
import os
import shutil

import FreeCADGui

from . import catalog, step_store, tutorial_filter, tutorial_info
from .cmd_search import CommandSearch
from .i18n import t
from .qt import QtCore, QtGui, QtWidgets


def edit(parent, tutorial):
    """Show the dialog; on OK write tutorial.json and the running tutorial. True if saved."""
    dialog = QtWidgets.QDialog(parent)
    dialog.setWindowTitle(t("meta_button"))
    dialog.resize(420, 520)
    layout = QtWidgets.QVBoxLayout(dialog)
    layout.addWidget(QtWidgets.QLabel(t("meta_topics")))
    benches = QtWidgets.QListWidget()
    names = set(FreeCADGui.listWorkbenches()) | set(tutorial.topics)
    for name in sorted(names, key=lambda n: tutorial_filter.workbench_title(n).lower()):
        if name == "NoneWorkbench":
            continue
        item = QtWidgets.QListWidgetItem(tutorial_filter.workbench_title(name))
        item.setData(QtCore.Qt.UserRole, name)
        item.setFlags(item.flags() | QtCore.Qt.ItemIsUserCheckable)
        item.setCheckState(QtCore.Qt.Checked if name in tutorial.topics else QtCore.Qt.Unchecked)
        benches.addItem(item)
    layout.addWidget(benches, 1)
    layout.addWidget(QtWidgets.QLabel(t("meta_tags")))
    tags = QtWidgets.QLineEdit(", ".join(tutorial.tags))
    tags.setPlaceholderText("beginner, sketch, pad")
    layout.addWidget(tags)

    layout.addWidget(QtWidgets.QLabel(t("meta_after")))
    after = QtWidgets.QComboBox()
    after.addItem(t("meta_after_none"), "")
    others = catalog.tutorials()
    not_allowed = tutorial_filter.descendants(others, tutorial.id) | {tutorial.id}  # no loops
    for other in sorted(others, key=lambda o: o.title.lower()):
        if other.id not in not_allowed:
            after.addItem(tutorial_info.icon(other), other.title, other.id)
    after.setCurrentIndex(max(0, after.findData(tutorial.after)))
    layout.addWidget(after)

    layout.addWidget(QtWidgets.QLabel(t("meta_icon")))
    icon_row = QtWidgets.QHBoxLayout()
    preview = QtWidgets.QLabel()
    icon_name = QtWidgets.QLineEdit(tutorial.icon)
    icon_name.setPlaceholderText(t("meta_icon_placeholder"))

    picked = {}  # {"icon.png": picture chosen outside the folder}: copied into the folder on OK

    def show_icon(*args):
        name = icon_name.text().strip()
        if name in picked:
            preview.setPixmap(QtGui.QIcon(picked[name]).pixmap(32, 32))
            return
        tutorial.icon, old = name, tutorial.icon
        preview.setPixmap(tutorial_info.icon(tutorial).pixmap(32, 32))
        tutorial.icon = old
    icon_name.textChanged.connect(show_icon)

    def pick_picture():
        path, _filter = QtWidgets.QFileDialog.getOpenFileName(
            dialog, t("meta_icon_pick"), tutorial.folder, t("meta_icon_files") + " (*.png *.svg)")
        if not path:
            return
        if os.path.normcase(os.path.dirname(os.path.abspath(path))) == os.path.normcase(tutorial.folder):
            icon_name.setText(os.path.basename(path))  # already in the folder: just use it
        else:
            name = "icon" + os.path.splitext(path)[1].lower()
            picked.clear()
            picked[name] = path
            icon_name.setText(name)
            show_icon()
    pick = QtWidgets.QPushButton(t("meta_icon_pick"))
    pick.clicked.connect(pick_picture)
    icon_row.addWidget(preview)
    icon_row.addWidget(icon_name, 1)
    icon_row.addWidget(pick)
    layout.addLayout(icon_row)
    layout.addWidget(CommandSearch(lambda name: icon_name.setText(name)))
    show_icon()
    buttons = QtWidgets.QDialogButtonBox(QtWidgets.QDialogButtonBox.Ok | QtWidgets.QDialogButtonBox.Cancel)
    buttons.accepted.connect(dialog.accept)
    buttons.rejected.connect(dialog.reject)
    layout.addWidget(buttons)
    from . import window_memory
    window_memory.remember(dialog, "Meta")
    from . import text_style
    text_style.apply(dialog)  # the same font size and colour as the list and the panel
    if dialog.exec() != QtWidgets.QDialog.Accepted:
        return False
    topics = [benches.item(i).data(QtCore.Qt.UserRole) for i in range(benches.count())
              if benches.item(i).checkState() == QtCore.Qt.Checked]
    words = [word.strip().lower() for word in tags.text().split(",") if word.strip()]
    icon = icon_name.text().strip()
    if icon in picked:  # the picture goes along with the tutorial
        try:
            shutil.copyfile(picked[icon], os.path.join(tutorial.folder, icon))
        except OSError as error:
            QtWidgets.QMessageBox.warning(parent, t("meta_button"), str(error))
            return False
    step_store.set_meta(tutorial, topics, words, after.currentData() or "", icon)
    return True
