# SPDX-License-Identifier: LGPL-2.1-or-later
# SPDX-FileCopyrightText: 2026 Daniel Parr
#
# Creator mode, list of tutorials: a column beside the list with the creator's actions, each with its picture,
# its name and a short explanation that names the selected tutorial:
#   Icon, workbenches, tags      meta_dialog.py
#   Lessons                      lessons_dialog.py
#   Check tutorial               what is missing or broken (validate.py, check_dialog.py)
#   Reset progress: this / all   to see the list and the questions as a new user does
# In the bottom row at the left, without explanation:
#   New tutorial                 made next to the selected one (or in the user's folder) and started
#   Delete tutorial              after a question with its name, into the recycle bin
import os

from .i18n import t
from . import ui_icons
from .qt import QtCore, QtWidgets


def column(dialog, items, tutorials, fill, reload, made, bottom):
    """The creator's column. fill() shows the list again, reload() reads the tutorials again (after a change of
    their files), made: a new tutorial is put in it and the list closes. bottom: the row of Start and Cancel;
    "New tutorial" and "Delete tutorial" go there, at the left (they need no explanation)."""
    box = QtWidgets.QFrame()  # its width follows the font size (chooser.py, restyle)
    layout = QtWidgets.QVBoxLayout(box)
    layout.setContentsMargins(8, 0, 0, 0)
    head = QtWidgets.QLabel(t("creator_column"))
    head.setObjectName("chooseIntro")  # the same band as the list's heading (chooser.py)
    layout.addWidget(head)

    def selected():
        current = items.currentItem()
        data = current.data(0, QtCore.Qt.UserRole) if current is not None else None
        return None if isinstance(data, str) else data  # a str is a command (no tutorial fits the search)

    def select(tutorial_id):
        """Select the tutorial again after the list was filled anew (it may have moved in the tree)."""
        for i in range(items.topLevelItemCount()):
            stack = [items.topLevelItem(i)]
            while stack:
                item = stack.pop()
                if getattr(item.data(0, QtCore.Qt.UserRole), "id", None) == tutorial_id:
                    items.setCurrentItem(item)
                    return
                stack.extend(item.child(n) for n in range(item.childCount()))

    def new():
        from . import catalog
        from .record_row import ask_new_tutorial
        chosen = selected()
        tutorial = ask_new_tutorial(dialog, os.path.dirname(chosen.folder) if chosen else catalog.user_folder())
        if tutorial is not None:
            made.append(tutorial)
            dialog.accept()

    def meta():
        from . import meta_dialog
        chosen = selected()
        if chosen is not None and meta_dialog.edit(dialog, chosen):
            fill()
            select(chosen.id)

    def lessons():
        from . import lessons_dialog
        chosen = selected()
        if chosen is not None and lessons_dialog.edit(dialog, chosen):
            reload()
            select(chosen.id)

    def check():
        from .record_row import show_problems
        chosen = selected()
        if chosen is not None:
            show_problems(dialog, chosen)

    def reset_one():
        from . import save_resume
        chosen = selected()
        if chosen is None or QtWidgets.QMessageBox.question(
                dialog, t("reset_button"), t("reset_one_ask", title=chosen.title)) != QtWidgets.QMessageBox.Yes:
            return
        for tutorial_id in {chosen.id} | {group.split("@", 1)[0] for step in chosen.steps for group in step.groups}:
            save_resume.reset(tutorial_id)
        fill()
        select(chosen.id)

    def reset_all():
        from . import save_resume
        if QtWidgets.QMessageBox.question(dialog, t("reset_button"), t("reset_all_ask")) != QtWidgets.QMessageBox.Yes:
            return
        save_resume.reset()
        fill()

    def delete():
        from .record_row import delete_tutorial
        chosen = selected()
        if chosen is not None and delete_tutorial(dialog, chosen):
            tutorials.remove(chosen)
            fill()

    explained = []  # (label, text name, needs a tutorial) to fill in the selected tutorial's name

    def entry(picture, title, action, explain, needs=True):
        layout.addStretch(1)  # the entries spread over the column's height
        button = QtWidgets.QPushButton(ui_icons.get(picture), " " + title)
        button.setIconSize(QtCore.QSize(22, 22))
        button.setStyleSheet("text-align:left; font-weight:bold; padding:4px 8px;")
        button.clicked.connect(action)
        label = QtWidgets.QLabel()
        label.setWordWrap(True)
        label.setObjectName("tutFaint")  # paler text colour (text_style.py)
        label.setContentsMargins(34, 0, 0, 6)
        layout.addWidget(button)
        layout.addWidget(label)
        explained.append((button, label, explain, needs))
        return button

    for picture, title, action, needs in (("new", t("new_button"), new, False),
                                          ("delete", t("delete_button"), delete, True)):
        button = QtWidgets.QPushButton(ui_icons.get(picture), " " + title)
        button.clicked.connect(action)
        bottom.addWidget(button)
        explained.append((button, None, "", needs))
    entry("meta", t("meta_button"), meta, "creator_meta_explain")
    entry("lessons", t("lessons_button"), lessons, "creator_lessons_explain")
    entry("check", t("check_button"), check, "creator_check_explain")

    # the title on its own line, the two buttons below it: nothing is cut off with a large font
    layout.addStretch(1)
    reset_head = QtWidgets.QHBoxLayout()
    reset_title = QtWidgets.QLabel(t("reset_title"))
    reset_title.setStyleSheet("font-weight:bold; padding-left:8px;")
    picture = QtWidgets.QLabel()
    picture.setPixmap(ui_icons.get("reset").pixmap(22, 22))
    reset_head.addWidget(picture)
    reset_head.addWidget(reset_title, 1)
    layout.addLayout(reset_head)
    reset_row = QtWidgets.QHBoxLayout()
    reset_row.setContentsMargins(34, 0, 0, 0)
    this_one = QtWidgets.QPushButton(t("reset_this"))
    this_one.clicked.connect(reset_one)
    every = QtWidgets.QPushButton(t("reset_every"))
    every.clicked.connect(reset_all)
    reset_row.addWidget(this_one)
    reset_row.addWidget(every)
    layout.addLayout(reset_row)
    reset_label = QtWidgets.QLabel()
    reset_label.setWordWrap(True)
    reset_label.setObjectName("tutFaint")
    reset_label.setContentsMargins(34, 0, 0, 6)
    layout.addWidget(reset_label)
    explained.append((this_one, reset_label, "creator_reset_explain", True))

    layout.addStretch(1)

    def update(*args):
        chosen = selected()
        title = chosen.title if chosen is not None else "-"
        for button, label, explain, needs in explained:
            button.setEnabled(chosen is not None or not needs)
            if label is not None:
                label.setText(t(explain, title=title))
    items.currentItemChanged.connect(update)
    update()
    return box
