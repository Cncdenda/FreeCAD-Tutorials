# SPDX-License-Identifier: LGPL-2.1-or-later
# SPDX-FileCopyrightText: 2026 Daniel Parr
#
# Creator mode: the buttons to build a tutorial step by step.
# (New tutorial and Delete tutorial are in the list of tutorials at the start: chooser.py.)
#   Record step        from now on clicks and changes are noted (recorder.py)
#   Save step          the step is put in after the step shown, with a suggested check and text; the editor opens
#                      for the text. On step 0 (the introduction or its empty place) it becomes the first step.
#   Discard step       after a question: the step being recorded, or else the last saved one, is gone again,
#                      and the document goes back to how it was before it (a creator misclicks, too)
# Lessons, icon and tags are set in the list of tutorials (chooser_creator.py). "Check tutorial" is in the
# panel's bottom row in creator mode (session.py), see show_problems() below.
import os

from . import step_store
from .i18n import t
from .qt import QtWidgets
from .recorder import Recorder, draft_text, draft_title


class RecordRow(QtWidgets.QWidget):
    def __init__(self, session, open_editor, say):
        super().__init__()
        self.session = session
        self._open_editor = open_editor  # opens the text editor for the current step
        self._say = say                  # a line in the creator row's status
        self.recorder = None
        self.saved = []  # [(step, recorder)], the newest last: discard takes them back
        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        self.record = QtWidgets.QPushButton(t("rec_button"))
        self.record.setToolTip(t("rec_tip"))
        self.record.clicked.connect(self.start)
        self.save = QtWidgets.QPushButton(t("rec_save"))
        self.save.clicked.connect(self.save_step)
        self.discard = QtWidgets.QPushButton(t("rec_discard"))
        self.discard.clicked.connect(self.discard_step)
        row = QtWidgets.QHBoxLayout()
        row.addWidget(self.save)
        row.addWidget(self.discard)
        layout.addWidget(self.record)
        layout.addLayout(row)
        self._buttons()

    def _buttons(self):
        recording = self.recorder is not None
        self.record.setEnabled(not recording)
        self.record.setText(t("rec_running") if recording else t("rec_button"))
        self.save.setEnabled(recording)
        self.discard.setEnabled(recording or bool(self.saved))

    def start(self):
        if self.session.doc is None:
            return
        self.recorder = Recorder(self.session.doc)
        self._buttons()
        middle = self.session.index < len(self.session.tutorial.steps) - 1
        # the model does not go back with Back: recorded in the middle, it is as after the last step
        self._say(t("rec_started") + ("\n" + t("rec_middle") if middle else ""))

    def save_step(self):
        recorder, self.recorder = self.recorder, None
        recorder.stop()
        suggestion = recorder.suggestion()
        tutorial = self.session.tutorial
        key = step_store.free_key(tutorial.folder, suggestion["key"])
        try:
            step = step_store.add_step(tutorial, key, suggestion["check"], draft_title(suggestion), draft_text(suggestion),
                                       after=self.session.index)
        except (OSError, ValueError) as error:
            QtWidgets.QMessageBox.warning(self, t("creator_bar"), str(error))
            self._buttons()
            return
        self.saved.append((step, recorder))
        self._buttons()
        self.session.index = tutorial.steps.index(step)
        self.session.show()
        self._say(t("rec_saved", key=key))
        self._open_editor()

    def discard_step(self):
        answer = QtWidgets.QMessageBox.question(self, t("creator_bar"), t("rec_discard_ask"))
        if answer != QtWidgets.QMessageBox.Yes:
            return
        if self.recorder is not None:
            recorder, self.recorder = self.recorder, None
            recorder.stop()
            recorder.undo()
            self._say(t("rec_discarded"))
        elif self.saved:
            step, recorder = self.saved.pop()
            step_store.remove_step(self.session.tutorial, step)
            recorder.undo()
            self.session.index = max(0, min(self.session.index, len(self.session.tutorial.steps) - 1))
            self.session.show()
            self._say(t("rec_removed", key=step.key))
        self._buttons()


def show_problems(parent, tutorial):
    """"Check tutorial": what is missing or broken, and unused pictures (check_dialog.py). Also used by the list."""
    from . import check_dialog
    try:
        check_dialog.show(parent, tutorial)
    except Exception as error:  # never silent: the message, the report view and error.log in the user data
        import traceback
        import FreeCAD
        text = traceback.format_exc()
        FreeCAD.Console.PrintError("Interactive Tutorials: check: %s\n" % text)
        try:  # developer tool only: error.log
            from . import debug_log
            debug_log.write_error(text, "check %s" % tutorial.id)
        except ImportError:
            pass
        QtWidgets.QMessageBox.warning(parent, t("check_button"), "%s: %s" % (type(error).__name__, error))


def delete_tutorial(parent, tutorial):
    """Ask (with its name; warn if another tutorial includes it), end it if it runs, move its folder into the
    recycle bin. True if it is gone. Also used by the list of tutorials at the start of creator mode."""
    own = len([step for step in tutorial.steps if step.lesson is None and not step.virtual])
    answer = QtWidgets.QMessageBox.question(parent, t("delete_button"), t("delete_ask", title=tutorial.title, n=own))
    if answer != QtWidgets.QMessageBox.Yes:
        return False
    users = step_store.included_by(tutorial.id)
    if users:
        answer = QtWidgets.QMessageBox.warning(
            parent, t("delete_button"), t("delete_used", title=tutorial.title, users=", ".join(users)),
            QtWidgets.QMessageBox.Yes | QtWidgets.QMessageBox.No, QtWidgets.QMessageBox.No)
        if answer != QtWidgets.QMessageBox.Yes:
            return False
    from . import session
    running = session._current
    if running is not None and running.tutorial.folder == tutorial.folder:
        running.panel.close()  # ends the tutorial; its document stays open
    if not step_store.to_recycle_bin(tutorial.folder):
        QtWidgets.QMessageBox.warning(None, t("delete_button"), t("delete_failed", folder=tutorial.folder))
        return False
    return True


def ask_new_tutorial(parent, base):
    """Ask for id and title, make the tutorial in base; returns it loaded, or None.
    Also used by the list of tutorials at the start of creator mode."""
    typed, ok = QtWidgets.QInputDialog.getText(parent, t("new_button"), t("new_id_ask"))
    if not ok or not typed.strip():
        return None
    tutorial_id = step_store.folder_name(typed)
    if not tutorial_id:
        QtWidgets.QMessageBox.warning(parent, t("new_button"), t("new_id_bad"))
        return None
    title, ok = QtWidgets.QInputDialog.getText(parent, t("new_button"), t("new_title_ask"))
    if not ok or not title.strip():
        return None
    try:
        os.makedirs(base, exist_ok=True)
        folder = step_store.new_tutorial(base, tutorial_id.strip(), title.strip())
    except (OSError, ValueError) as error:
        QtWidgets.QMessageBox.warning(parent, t("new_button"), str(error))
        return None
    from . import catalog
    from .tutorial import load
    return load(folder, catalog.find_folder)
