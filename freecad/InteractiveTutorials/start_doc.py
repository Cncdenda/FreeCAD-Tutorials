# SPDX-License-Identifier: LGPL-2.1-or-later
# SPDX-FileCopyrightText: 2026 Daniel Parr
#
# Every tutorial starts the same way, in a NEW document: empty, or a copy of the tutorial's start file.
# The user's open documents are not touched, and the start file itself is never changed (only its copy is opened).
import os
import shutil
import tempfile

import FreeCAD
import FreeCADGui

from .i18n import t


def open_new(tutorial):
    """Open the tutorial's new document and its workbench; returns the document."""
    label = t("doc_label", title=tutorial.title)
    if tutorial.start and os.path.exists(tutorial.start):
        folder = tempfile.mkdtemp(prefix="InteractiveTutorials_")
        copy = os.path.join(folder, os.path.basename(tutorial.start))
        shutil.copyfile(tutorial.start, copy)
        doc = FreeCAD.openDocument(copy)
    else:
        doc = FreeCAD.newDocument("Tutorial")
    doc.Label = label
    if tutorial.workbench:
        try:
            FreeCADGui.activateWorkbench(tutorial.workbench)
        except Exception as error:
            FreeCAD.Console.PrintWarning("Interactive Tutorials: workbench %s: %s\n" % (tutorial.workbench, error))
    return doc


def set_start_view(doc, start_view, done=None):
    """Start with a "wrong" view, e.g. {"zoom": 8}: that much closer than the opened view and a little off
    to the side, so "fit all" has something to do. FreeCAD sets its own view while opening (with animation),
    so this waits a moment and tries again until the view really is that close."""
    if not start_view:
        return
    import re
    from . import camera
    from .qt import QtCore
    factor = float(start_view.get("zoom", 8))
    tries = [0]
    target = {}

    def apply():
        tries[0] += 1
        try:
            view = FreeCADGui.getDocument(doc.Name).activeView()
            now = camera.read(doc)
            if now is not None and target and now["scale"] <= target["scale"] * 1.05:
                if done is not None:
                    done()  # the step's checks compare with this view, not the one before
                return
            text = view.getCamera()
            side = now["rotation"].multVec(FreeCAD.Vector(1, 0, 0))
            shift = side * (now["scale"] * float(start_view.get("shift", 0.15)))
            position = now["position"] + shift
            text = re.sub(r"\bposition\s+\S+\s+\S+\s+\S+",
                          "position %g %g %g" % (position.x, position.y, position.z), text, count=1)
            text, ortho = re.subn(r"\bheight\s+(\S+)", lambda m: "height %g" % (float(m.group(1)) / factor),
                                  text, count=1)
            if not ortho:  # perspective: go closer instead
                closer = position + now["direction"] * (now["scale"] * (1 - 1 / factor))
                text = re.sub(r"\bposition\s+\S+\s+\S+\s+\S+",
                              "position %g %g %g" % (closer.x, closer.y, closer.z), text, count=1)
                text = re.sub(r"\bfocalDistance\s+(\S+)",
                              lambda m: "focalDistance %g" % (float(m.group(1)) / factor), text, count=1)
            target["scale"] = now["scale"] / factor
            view.setCamera(text)
        except Exception as error:
            FreeCAD.Console.PrintWarning("Interactive Tutorials: start view: %s\n" % error)
            if done is not None:
                done()  # never leave the tutorial waiting
            return
        if tries[0] < 6:
            QtCore.QTimer.singleShot(400, apply)  # check again: FreeCAD may still be setting its own view
        elif done is not None:
            done()
    QtCore.QTimer.singleShot(800, apply)


def bring_to_front(name):
    """Make the document's 3D view the active window again."""
    doc = FreeCAD.getDocument(name) if name in FreeCAD.listDocuments() else None
    if doc is None:
        return
    from .qt import QtWidgets
    area = FreeCADGui.getMainWindow().findChild(QtWidgets.QMdiArea)
    if area is not None:
        for window in area.subWindowList():
            if window.windowTitle().startswith(doc.Label):
                area.setActiveSubWindow(window)
                return
    FreeCAD.setActiveDocument(name)
