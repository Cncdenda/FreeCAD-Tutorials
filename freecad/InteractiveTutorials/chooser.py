# SPDX-License-Identifier: LGPL-2.1-or-later
# SPDX-FileCopyrightText: 2026 Daniel Parr
#
# The list of tutorials to choose from (user mode). Returns the chosen tutorial or None.
import FreeCADGui

from .i18n import t
from .qt import QtCore, QtWidgets


def choose(tutorials):
    dialog = QtWidgets.QDialog(FreeCADGui.getMainWindow())
    dialog.setWindowTitle(t("choose_title"))
    dialog.resize(480, 360)
    layout = QtWidgets.QVBoxLayout(dialog)
    intro = QtWidgets.QLabel(t("choose_text"))
    intro.setWordWrap(True)
    layout.addWidget(intro)

    items = QtWidgets.QListWidget()
    for tutorial in tutorials:
        item = QtWidgets.QListWidgetItem("%s\n%s · FreeCAD %s" % (
            tutorial.title, t("choose_steps", n=len(tutorial.steps)), tutorial.freecad or "?"))
        item.setData(QtCore.Qt.UserRole, tutorial)
        items.addItem(item)
    items.setCurrentRow(0)
    items.itemDoubleClicked.connect(dialog.accept)
    layout.addWidget(items, 1)

    buttons = QtWidgets.QDialogButtonBox()
    buttons.addButton(t("start"), QtWidgets.QDialogButtonBox.AcceptRole)
    buttons.addButton(t("cancel"), QtWidgets.QDialogButtonBox.RejectRole)
    buttons.accepted.connect(dialog.accept)
    buttons.rejected.connect(dialog.reject)
    layout.addWidget(buttons)

    if dialog.exec() != QtWidgets.QDialog.Accepted or items.currentItem() is None:
        return None
    return items.currentItem().data(QtCore.Qt.UserRole)
