# SPDX-License-Identifier: LGPL-2.1-or-later
# SPDX-FileCopyrightText: 2026 Daniel Parr
#
# Creator mode: the window of "Check tutorial" (validate.py).
#   - the problems (missing pictures or texts, unknown commands, broken references), or "No problems found"
#   - "Languages": each language without all its texts or pictures (a note: the tutorial still runs)
#   - below, as a note: pictures in images/ that no step uses (e.g. raw screenshots). They do no harm, but they
#     would be passed on with the tutorial. "Open folder" shows them, "Move to recycle bin" removes them after
#     a question (into the recycle bin, nothing is deleted for good).
import os

from . import validate
from .i18n import t
from .qt import QtCore, QtGui, QtWidgets

SHOWN = 10  # unused pictures listed by name; the rest is counted


def show(parent, tutorial):
    found, spare, notes = validate.check(tutorial)
    images = os.path.join(tutorial.folder, "images")
    dialog = QtWidgets.QDialog(parent)
    dialog.setWindowTitle(t("check_button") + ": " + tutorial.title)
    dialog.setMinimumWidth(520)
    layout = QtWidgets.QVBoxLayout(dialog)

    head = QtWidgets.QLabel(t("check_found", n=len(found)) if found else t("check_fine"))
    head.setStyleSheet("font-weight:bold; color:%s;" % ("#f0b040" if found else "#6fcf7f"))
    layout.addWidget(head)
    if found:
        problems = QtWidgets.QLabel("\n\n".join("• " + text for text in found))
        problems.setWordWrap(True)
        problems.setTextInteractionFlags(QtCore.Qt.TextSelectableByMouse)
        layout.addWidget(problems)

    if notes:
        langs = QtWidgets.QFrame()
        langs.setStyleSheet("QFrame{background:#24384a; border-radius:4px;} QLabel{color:#d6e8f7;}")
        lang_box = QtWidgets.QVBoxLayout(langs)
        title = QtWidgets.QLabel("<b>%s</b>" % t("check_lang_head"))
        lang_box.addWidget(title)
        text = QtWidgets.QLabel("\n\n".join("\u2022 " + note for note in notes))
        text.setWordWrap(True)
        text.setTextInteractionFlags(QtCore.Qt.TextSelectableByMouse)
        lang_box.addWidget(text)
        layout.addWidget(langs)

    unused = QtWidgets.QFrame()
    unused.setStyleSheet("QFrame{background:#24384a; border-radius:4px;} QLabel{color:#d6e8f7;}")
    box = QtWidgets.QVBoxLayout(unused)
    note = QtWidgets.QLabel()
    note.setWordWrap(True)
    box.addWidget(note)
    row = QtWidgets.QHBoxLayout()
    open_folder = QtWidgets.QPushButton(t("folder_button"))
    open_folder.clicked.connect(lambda: QtGui.QDesktopServices.openUrl(QtCore.QUrl.fromLocalFile(images)))
    trash = QtWidgets.QPushButton(t("check_unused_trash"))
    row.addWidget(open_folder)
    row.addStretch()
    row.addWidget(trash)
    box.addLayout(row)
    layout.addWidget(unused)

    def show_unused():
        names = spare[:SHOWN]
        more = len(spare) - len(names)
        text = t("check_unused_head", n=len(spare)) + "\n" + "\n".join("   " + name for name in names)
        if more:
            text += "\n   " + t("check_unused_more", n=more)
        note.setText(text + "\n\n" + t("check_unused_why"))
        unused.setVisible(bool(spare))
    show_unused()

    def to_trash():
        from .step_store import to_recycle_bin
        if QtWidgets.QMessageBox.question(dialog, t("check_button"), t("check_unused_ask", n=len(spare))) \
                != QtWidgets.QMessageBox.Yes:
            return
        failed = [name for name in spare if not to_recycle_bin(os.path.join(images, *name.split("/")))]
        spare[:] = failed
        show_unused()
        if failed:
            QtWidgets.QMessageBox.warning(dialog, t("check_button"), t("check_unused_failed", names=", ".join(failed)))
    trash.clicked.connect(to_trash)

    buttons = QtWidgets.QDialogButtonBox(QtWidgets.QDialogButtonBox.Ok)
    buttons.accepted.connect(dialog.accept)
    layout.addWidget(buttons)
    from . import window_memory
    window_memory.remember(dialog, "Check")
    from . import text_style
    text_style.apply(dialog)  # the same font size and colour as the list and the panel
    dialog.exec()
