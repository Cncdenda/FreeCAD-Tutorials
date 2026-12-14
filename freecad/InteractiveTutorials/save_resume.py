# SPDX-License-Identifier: LGPL-2.1-or-later
# SPDX-FileCopyrightText: 2026 Daniel Parr
#
# "Save and exit": a copy of the tutorial's document goes to <FreeCAD user data>/InteractiveTutorials/saved/
# (the user's own files are not touched), and progress.json notes the step, the view, the workbench and the
# object being edited (an open sketch or feature dialog is not closed, so nothing is lost).
# The next start of that tutorial asks: go on at step 7, or start over. Going on opens a copy of the saved
# document, sets the view and the workbench back, opens the edit again and shows that step.
# A tutorial that changed since (other number of steps, other step there) starts over.
import os
import shutil
import tempfile

import FreeCAD
import FreeCADGui

from . import progress
from .i18n import t
from .qt import QtCore, QtWidgets


def _folder():
    return os.path.join(FreeCAD.getUserAppDataDir(), "InteractiveTutorials", "saved")


def _file(tutorial_id):
    return os.path.join(_folder(), tutorial_id + ".FCStd")


def save(session):
    """Save the session's document and where it stands. True if saved."""
    doc, tutorial = session.doc, session.tutorial
    if doc is None or doc.Name not in FreeCAD.listDocuments():
        QtWidgets.QMessageBox.warning(None, t("save_exit"), t("save_no_doc"))
        return False
    point = {"step": session.index, "key": session.current_step().key, "total": len(tutorial.steps),
             "answered": sorted(session.answered)}
    try:
        gui = FreeCADGui.getDocument(doc.Name)
        edit = gui.getInEdit() if gui else None
        point["edit"] = edit.Object.Name if edit is not None else ""
        view = gui.activeView() if gui else None
        point["camera"] = view.getCamera() if view is not None and hasattr(view, "getCamera") else ""
        point["workbench"] = FreeCADGui.activeWorkbench().name()
    except Exception as error:
        FreeCAD.Console.PrintWarning("Interactive Tutorials: save: %s\n" % error)
    try:
        os.makedirs(_folder(), exist_ok=True)
        doc.saveCopy(_file(tutorial.id))  # the open document stays as it is (name, file, unsaved state)
    except Exception as error:
        QtWidgets.QMessageBox.warning(None, t("save_exit"), t("save_failed", error=error))
        return False
    progress.save_point(tutorial.id, point)
    return True


def forget(tutorial_id):
    progress.save_point(tutorial_id, None)
    try:
        os.remove(_file(tutorial_id))
    except OSError:
        pass


def _fits(tutorial, point):
    return (point.get("total") == len(tutorial.steps) and 0 <= point.get("step", -1) < len(tutorial.steps)
            and tutorial.steps[point["step"]].key == point.get("key"))


def ask(parent, tutorial):
    """At the start of a tutorial with a saved state: the state to go on with, None to start over,
    False if the user cancelled."""
    point = progress.saved(tutorial.id)
    if not point:
        return None
    if not _fits(tutorial, point) or not os.path.exists(_file(tutorial.id)):
        QtWidgets.QMessageBox.information(parent, tutorial.title, t("resume_changed"))
        forget(tutorial.id)
        return None
    box = QtWidgets.QMessageBox(parent)
    box.setWindowTitle(tutorial.title)
    box.setText(t("resume_ask", n=point["step"] + 1, total=point["total"]))
    go_on = box.addButton(t("resume_go_on"), QtWidgets.QMessageBox.AcceptRole)
    over = box.addButton(t("resume_over"), QtWidgets.QMessageBox.DestructiveRole)
    box.addButton(t("cancel"), QtWidgets.QMessageBox.RejectRole)
    box.setDefaultButton(go_on)
    box.exec()
    if box.clickedButton() is go_on:
        return point
    if box.clickedButton() is over:
        forget(tutorial.id)
        return None
    return False


def open_saved(tutorial):
    """Open a copy of the saved document (the saved file stays for the next "Save and exit")."""
    folder = tempfile.mkdtemp(prefix="InteractiveTutorials_")
    copy = os.path.join(folder, os.path.basename(_file(tutorial.id)))
    shutil.copyfile(_file(tutorial.id), copy)
    doc = FreeCAD.openDocument(copy)
    doc.Label = t("doc_label", title=tutorial.title)
    return doc


def restore(doc, point, done):
    """Workbench, view and the edit as they were; then done() (the step's checks start from there)."""
    try:
        if point.get("workbench"):
            FreeCADGui.activateWorkbench(point["workbench"])
    except Exception as error:
        FreeCAD.Console.PrintWarning("Interactive Tutorials: resume workbench: %s\n" % error)

    def later():
        try:
            gui = FreeCADGui.getDocument(doc.Name)
            if point.get("edit") and doc.getObject(point["edit"]) is not None:
                gui.setEdit(point["edit"])
            view = gui.activeView()
            if point.get("camera") and hasattr(view, "setCamera"):
                view.setCamera(point["camera"])
        except Exception as error:
            FreeCAD.Console.PrintWarning("Interactive Tutorials: resume: %s\n" % error)
        done()
    QtCore.QTimer.singleShot(800, later)  # FreeCAD sets its own view while opening


def reset(tutorial_id=None):
    """Creator mode: forget progress and saved state of one tutorial (None: of all), saved documents included."""
    progress.reset(tutorial_id)
    if tutorial_id is not None:
        names = [tutorial_id + ".FCStd"]
    else:
        names = [name for name in os.listdir(_folder()) if name.endswith(".FCStd")] if os.path.isdir(_folder()) else []
    for name in names:
        try:
            os.remove(os.path.join(_folder(), name))
        except OSError:
            pass
