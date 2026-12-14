# SPDX-License-Identifier: LGPL-2.1-or-later
# SPDX-FileCopyrightText: 2026 Daniel Parr
#
# "Report a problem": a window with a text to fill in and copy (tutorial, step, FreeCAD version, system are
# already in it; nothing personal). "Open forum" opens the reply page of the tutorial's forum thread in the
# browser; the window stays open, so the text can be copied again after signing in.
# What the user wrote is kept while FreeCAD runs (closing and opening the window again keeps it).
# Nothing is sent by the addon: the user posts it.
import platform

import FreeCAD
import FreeCADGui

from .i18n import t
from .qt import QtCore, QtGui, QtWidgets

FORUM_THREAD = "108911"  # "Interactive FreeCAD Tutorials" on forum.freecad.org
REPLY = "https://forum.freecad.org/posting.php?mode=reply&t=%s"

_texts = {}      # tutorial id -> what the user wrote, while FreeCAD runs
_window = None


def reply_url(tutorial):
    """The forum page to answer on: the tutorial's own "contact" (a thread id or an address) or the addon's."""
    contact = str(getattr(tutorial, "contact", "") or "").strip()
    if contact.startswith("http"):
        return contact
    return REPLY % (contact if contact.isdigit() else FORUM_THREAD)


def _start_text(tutorial, step, index):
    version = ".".join(str(part) for part in FreeCAD.Version()[:3])
    system = "%s %s" % (platform.system(), platform.release())
    where = "%s (%d/%d)" % (step.key, index + 1, len(tutorial.steps)) if step is not None else "-"
    return t("report_template", tutorial=tutorial.id, step=where, freecad=version, system=system)


class ReportWindow(QtWidgets.QDialog):
    def __init__(self, tutorial, step, index):
        super().__init__(FreeCADGui.getMainWindow())
        self.tutorial = tutorial
        self.setWindowTitle(t("report_title"))
        self.setModal(False)  # FreeCAD and the browser stay usable
        self.resize(520, 420)
        from . import window_memory
        window_memory.remember(self, "Report")
        from . import text_style
        text_style.apply(self)  # the same font size and colour as the list and the panel
        layout = QtWidgets.QVBoxLayout(self)
        intro = QtWidgets.QLabel(t("report_intro"))
        intro.setWordWrap(True)
        layout.addWidget(intro)
        self.text = QtWidgets.QPlainTextEdit(_texts.get(tutorial.id) or _start_text(tutorial, step, index))
        self.text.textChanged.connect(lambda: _texts.__setitem__(tutorial.id, self.text.toPlainText()))
        layout.addWidget(self.text, 1)
        self.note = QtWidgets.QLabel()
        layout.addWidget(self.note)
        buttons = QtWidgets.QHBoxLayout()
        copy = QtWidgets.QPushButton(t("report_copy"))
        copy.clicked.connect(self.copy)
        forum = QtWidgets.QPushButton(t("report_forum"))
        forum.clicked.connect(self.open_forum)
        close = QtWidgets.QPushButton(t("close"))
        close.clicked.connect(self.close)
        buttons.addWidget(copy)
        buttons.addWidget(forum)
        buttons.addStretch()
        buttons.addWidget(close)
        layout.addLayout(buttons)

    def copy(self):
        QtWidgets.QApplication.clipboard().setText(self.text.toPlainText())
        self.note.setText(t("report_copied"))

    def open_forum(self):
        self.copy()
        QtGui.QDesktopServices.openUrl(QtCore.QUrl(reply_url(self.tutorial)))


def show(tutorial, step, index):
    """Open the window (or bring the open one to the front for this tutorial)."""
    global _window
    if _window is not None and _window.isVisible() and _window.tutorial is tutorial:
        _window.raise_()
        _window.activateWindow()
        return
    if _window is not None:
        _window.close()
    _window = ReportWindow(tutorial, step, index)
    _window.show()
