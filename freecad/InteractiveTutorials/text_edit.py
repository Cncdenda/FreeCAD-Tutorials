# SPDX-License-Identifier: LGPL-2.1-or-later
# SPDX-FileCopyrightText: 2026 Daniel Parr
#
# Creator mode: edit a step's title and text right in the panel.
# Saved into texts/<language>.md of the tutorial or lesson the step belongs to (FreeCAD's language), and only
# the step's own section "## key | Title" is rewritten; the rest of the file stays as it is (line endings, too).
# A step missing in that file (its text came from another language) gets a new section, after the step before it.
import json
import os

from .i18n import language, t
from .qt import QtWidgets
from .tutorial import parse_texts


def text_file(step):
    """The language file a step's text is saved to, or None (no folder, or the question before a lesson)."""
    if step.folder is None or step.ask:
        return None
    return os.path.join(step.folder, "texts", language() + ".md")


def _order(folder):
    """The step keys of a tutorial.json in order (included lessons left out)."""
    try:
        with open(os.path.join(folder, "tutorial.json"), encoding="utf-8") as file:
            return [item["key"] for item in json.load(file).get("steps", []) if "key" in item]
    except (OSError, ValueError, KeyError):
        return []


def read(step):
    """(title, text) as written in the step's language file; the text shown now if the file lacks it."""
    path = text_file(step)
    if path and os.path.exists(path):
        found = parse_texts(path)[2].get(step.key)
        if found:
            return found
    return step.title, step.text


def _key_of(line):
    return line[3:].partition("|")[0].strip() if line.startswith("## ") else None


def write(step, title, text):
    """Write the step's section; returns the file's path."""
    path = text_file(step)
    raw = ""
    if os.path.exists(path):
        with open(path, encoding="utf-8", newline="") as file:
            raw = file.read()
    nl = "\r\n" if "\r\n" in raw else "\n"
    lines = raw.replace("\r\n", "\n").split("\n")
    section = ["## %s | %s" % (step.key, title.strip())] + text.strip().split("\n") + [""]

    heads = [i for i, line in enumerate(lines) if _key_of(line)]
    own = [i for i in heads if _key_of(lines[i]) == step.key]
    if own:
        start = own[0]
        end = next((i for i in heads if i > start), len(lines))
    else:
        order = _order(step.folder)
        before = order[:order.index(step.key)] if step.key in order else order
        place = None
        for key in reversed(before):  # after the closest earlier step that is in the file
            found = [i for i in heads if _key_of(lines[i]) == key]
            if found:
                place = next((i for i in heads if i > found[0]), len(lines))
                break
        if place is None:  # no earlier step in the file: before its first step, or at the end
            place = heads[0] if heads else len(lines)
        start = end = place
        if start == len(lines) and lines and lines[-1].strip():
            section = [""] + section
    if end == len(lines):
        while section and section[-1] == "":
            section.pop()  # the file ends after this section: one line end, as before
        section.append("")
    lines[start:end] = section
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8", newline="") as file:
        file.write(nl.join(lines))
    return path


def remove(step):
    """Take the step's section out of its language file (nothing happens if it is not there)."""
    path = text_file(step)
    if not path or not os.path.exists(path):
        return
    with open(path, encoding="utf-8", newline="") as file:
        raw = file.read()
    nl = "\r\n" if "\r\n" in raw else "\n"
    lines = raw.replace("\r\n", "\n").split("\n")
    heads = [i for i, line in enumerate(lines) if _key_of(line)]
    own = [i for i in heads if _key_of(lines[i]) == step.key]
    if not own:
        return
    start = own[0]
    end = next((i for i in heads if i > start), len(lines))
    if end == len(lines):  # the last section: the blank line before it goes, too; the file keeps its line end
        while start > 0 and not lines[start - 1].strip():
            start -= 1
        lines[start:end] = [""]
    else:
        del lines[start:end]
    with open(path, "w", encoding="utf-8", newline="") as file:
        file.write(nl.join(lines))


class TextEditor(QtWidgets.QFrame):
    """Title and text of a step as plain text (with **bold** and {cmd:...}), the command search to put a command
    into the text (explained right there), Save / Cancel. While it is open, the rest of the creator row is hidden."""

    def __init__(self, on_done):
        super().__init__()
        self._on_done = on_done
        self._step = None
        self.setStyleSheet("QFrame{background:#1f3a52; border-radius:4px;} QLabel{color:#d6e8f7;}")
        layout = QtWidgets.QVBoxLayout(self)
        self.file = QtWidgets.QLabel()
        self.file.setWordWrap(True)
        self.title = QtWidgets.QLineEdit()
        self.title.setToolTip(t("edit_title_tip"))
        self.body = QtWidgets.QPlainTextEdit()
        self.body.setMinimumHeight(260)
        self.body.setToolTip(t("edit_body_tip"))
        # Insert a command: {cmd:Name} at the cursor; shown as icon, FreeCAD's own name and shortcut
        from .cmd_search import CommandSearch
        insert_label = QtWidgets.QLabel("<b>%s</b>" % t("edit_cmd_title"))
        explain = QtWidgets.QLabel(t("edit_cmd_explain"))
        explain.setWordWrap(True)
        self.key_only = QtWidgets.QCheckBox(t("edit_cmd_key_only"))
        self.key_only.setToolTip(t("edit_cmd_key_only_tip"))
        self.search = CommandSearch(self._command_chosen)
        buttons = QtWidgets.QHBoxLayout()
        save = QtWidgets.QPushButton(t("edit_save"))
        save.clicked.connect(self.save)
        cancel = QtWidgets.QPushButton(t("edit_cancel"))
        cancel.clicked.connect(lambda: self._on_done(False))
        buttons.addStretch()
        buttons.addWidget(cancel)
        buttons.addWidget(save)
        layout.addWidget(self.file)
        layout.addWidget(self.title)
        layout.addWidget(self.body)
        layout.addWidget(insert_label)
        layout.addWidget(explain)
        layout.addWidget(self.search)
        layout.addWidget(self.key_only)
        layout.addLayout(buttons)
        self.hide()

    def open(self, step):
        self._step = step
        title, text = (step.title, "") if step.virtual else read(step)  # the empty introduction: no hint text
        self.title.setText(title)
        self.body.setPlainText(text)
        relative = os.path.relpath(text_file(step), step.folder).replace("\\", "/")
        self.file.setText(t("edit_file", name="%s/%s" % (os.path.basename(step.folder), relative)))
        self.body.setFocus()

    def insert(self, snippet):
        self.body.insertPlainText(snippet)  # at the cursor (it stays where it was while the search is used)
        self.body.setFocus()

    def _command_chosen(self, name):
        self.insert("{%s:%s}" % ("key" if self.key_only.isChecked() else "cmd", name))

    def save(self):
        title, text = self.title.text().strip() or self._step.key, self.body.toPlainText().strip()
        if self._step.virtual and not text:
            self._on_done(False)  # no text: still no introduction
            return
        try:
            if self._step.virtual:
                from . import step_store
                step_store.make_intro(self._step)  # first into tutorial.json: the text goes before the other steps
            write(self._step, title, text)
        except OSError as error:
            QtWidgets.QMessageBox.warning(self, t("creator_bar"), str(error))
            return
        self._step.title, self._step.text = title, text  # shown at once, without loading the tutorial again
        self._on_done(True)
