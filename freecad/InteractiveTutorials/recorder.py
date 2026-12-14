# SPDX-License-Identifier: LGPL-2.1-or-later
# SPDX-FileCopyrightText: 2026 Daniel Parr
#
# Creator mode: record one step. "Record step" notes how things are (document, workbench, open dialogs)
# and which commands are clicked from then on; "Save step" compares and suggests the step:
# its check, key, title and text. What changed decides, the most telling first:
#   a new feature (Pad, Pocket ...)  -> "feature" with its value (Length ...), checked after OK
#   a new sketch                     -> "sketch_plane" once it is placed on a plane, else "sketch_started"
#   a new dimension in a sketch      -> "constraint" with its value
#   a new element in a sketch        -> "geometry" (with "on_origin" if its centre sits on the origin)
#   the sketch was left              -> "sketch_closed"
#   another new object (a body ...)  -> "object"
#   another workbench                -> "workbench"
#   only a click                     -> no check: the step waits for Next
# "Discard" undoes everything done in the document since "Record step".
import re

import FreeCAD
import FreeCADGui

from . import checks, cmd_names
from .i18n import t
from .qt import QtGui, QtWidgets

VALUE_PROPERTIES = ("Length", "Depth", "Height", "Radius", "Angle")
DIMENSIONS = ("Diameter", "Radius", "Distance", "DistanceX", "DistanceY")
SKETCH = "Sketcher::SketchObject"


def _workbench():
    try:
        return FreeCADGui.activeWorkbench().name()
    except Exception:
        return ""


def _editing(doc):
    gui = FreeCADGui.getDocument(doc.Name)
    edit = gui.getInEdit() if gui else None
    return edit.Object if edit is not None else None


def _sketch_state(sketch):
    geometry = [(geo.TypeId, sketch.getConstruction(i)) for i, geo in enumerate(sketch.Geometry)]
    constraints = [(con.Type, checks._mm(con.Value)) for con in sketch.Constraints]
    return geometry, constraints


def _plane(sketch):
    for item in checks._support(sketch) or []:
        if item and item[0] is not None:
            return re.sub(r"\d+$", "", checks._support_name(item))
    return ""


class Snapshot:
    """How the document and FreeCAD are at the start of a step."""

    def __init__(self, doc):
        self.undo = doc.UndoCount
        self.workbench = _workbench()
        self.objects = {obj.Name: obj.TypeId for obj in doc.Objects}
        self.sketches = {obj.Name: _sketch_state(obj) for obj in doc.Objects if obj.TypeId == SKETCH}
        editing = _editing(doc)
        self.editing_sketch = editing is not None and editing.TypeId == SKETCH


class Recorder:
    """One recording: Snapshot at the start, the commands clicked, and the suggestion at the end."""

    def __init__(self, doc):
        self.doc = doc
        self.start = Snapshot(doc)
        self.clicked = []  # command names, in the order they were clicked (menus, toolbars, shortcuts)
        self._actions = []
        action_class = getattr(QtGui, "QAction", None) or QtWidgets.QAction
        for action in FreeCADGui.getMainWindow().findChildren(action_class):
            name = action.objectName()
            if name and FreeCADGui.Command.get(name) is not None:
                slot = (lambda checked=False, name=name: self.clicked.append(name))
                action.triggered.connect(slot)
                self._actions.append((action, slot))

    def stop(self):
        for action, slot in self._actions:
            try:
                action.triggered.disconnect(slot)
            except (RuntimeError, TypeError):
                pass
        self._actions = []

    def suggestion(self):
        """{"check": dict or None, "key": str, "cmd": str or None, "kind": str, "value": ...} for the new step."""
        doc, start = self.doc, self.start
        new = [obj for obj in doc.Objects if obj.Name not in start.objects and obj.TypeId not in checks.HELPERS]
        cmd = self.clicked[-1] if self.clicked else None

        for obj in reversed(new):  # a feature: the newest one
            if obj.TypeId in (SKETCH, "PartDesign::Body") or not hasattr(obj, "Shape"):
                continue
            check = {"type": "feature", "typeid": obj.TypeId, "cmd": cmd or _cmd_for(obj.TypeId)}
            for prop in VALUE_PROPERTIES:
                if hasattr(obj, prop):
                    check.update(property=prop, value=round(checks._mm(getattr(obj, prop)), 3))
                    break
            return self._done(check, obj.TypeId.split("::")[-1], check["cmd"], check.get("value"))

        sketches = [obj for obj in new if obj.TypeId == SKETCH]
        if sketches:
            plane = _plane(sketches[-1])
            if plane:
                return self._done({"type": "sketch_plane", "plane": plane}, "plane", cmd, plane)
            return self._done({"type": "sketch_started", "cmd": cmd or "PartDesign_NewSketch"}, "sketch",
                              cmd or "PartDesign_NewSketch", None)

        for name, (geometry, constraints) in start.sketches.items():
            sketch = doc.getObject(name)
            if sketch is None:
                continue
            now_geo, now_con = _sketch_state(sketch)
            added = [(kind, value) for kind, value in now_con[len(constraints):] if kind in DIMENSIONS]
            if added:
                kind, value = added[-1]
                check = {"type": "constraint", "kind": kind, "value": round(value, 3),
                         "cmd": cmd or "Sketcher_Dimension"}
                return self._done(check, kind.lower(), check["cmd"], check["value"])
            if len(now_geo) > len(geometry):
                index = max(i for i, (kind, construction) in enumerate(now_geo) if not construction)
                kind = now_geo[index][0].replace("Part::Geom", "")
                check = {"type": "geometry", "kind": kind, "cmd": cmd or "Sketcher_Create%s" % kind}
                if checks._centre_on_origin(sketch, index):
                    check["on_origin"] = True
                return self._done(check, kind.lower(), check["cmd"], None)

        editing = _editing(doc)
        if start.editing_sketch and not (editing is not None and editing.TypeId == SKETCH):
            return self._done({"type": "sketch_closed"}, "close", cmd or "Sketcher_LeaveSketch", None)

        if new:
            obj = new[-1]
            check = {"type": "object", "typeid": obj.TypeId, "cmd": cmd or _cmd_for(obj.TypeId)}
            return self._done(check, obj.TypeId.split("::")[-1], check["cmd"], None)

        workbench = _workbench()
        if workbench and workbench != start.workbench:
            return self._done({"type": "workbench", "name": workbench}, "workbench", None, workbench)

        return self._done(None, cmd.split("_", 1)[-1] if cmd else "step", cmd, None)

    def _done(self, check, key, cmd, value):
        return {"check": check, "key": re.sub(r"[^a-z0-9]+", "-", key.lower()).strip("-") or "step",
                "cmd": cmd, "value": value}

    def undo(self):
        """Back to how it was at "Record step": open dialogs and the sketch closed, then undo."""
        try:
            if checks._dialog_open():
                FreeCADGui.Control.closeDialog()
            gui = FreeCADGui.getDocument(self.doc.Name)
            if gui is not None and gui.getInEdit() is not None:
                gui.resetEdit()
        except Exception as error:
            FreeCAD.Console.PrintWarning("Interactive Tutorials: closing before undo: %s\n" % error)
        guard = 200
        while self.doc.UndoCount > self.start.undo and guard:
            self.doc.undo()
            guard -= 1
        self.doc.recompute()
        if self.start.workbench and _workbench() != self.start.workbench:
            try:
                FreeCADGui.activateWorkbench(self.start.workbench)
            except Exception:
                pass


def _cmd_for(typeid):
    """A guess when no click was seen: PartDesign::Pad -> PartDesign_Pad (if FreeCAD knows it)."""
    name = typeid.replace("::", "_")
    try:
        return name if FreeCADGui.Command.get(name) is not None else None
    except Exception:
        return None


def draft_text(suggestion):
    """A first text for the step, in FreeCAD's language; the creator changes it in the editor."""
    check, cmd, value = suggestion["check"], suggestion["cmd"], suggestion["value"]
    kind = check["type"] if check else None
    if kind == "workbench":
        return t("rec_text_workbench", name=checks._workbench_title(value))
    if kind == "sketch_plane":
        return t("rec_text_plane", name=value)
    if kind in ("constraint", "feature") and value is not None:
        return t("rec_text_value", cmd="{cmd:%s}" % cmd if cmd else "", value=checks._fmt(value))
    if cmd:
        return t("rec_text_cmd", cmd="{cmd:%s}" % cmd)
    return t("rec_text_plain")


def draft_title(suggestion):
    if suggestion["cmd"]:
        return cmd_names.menu_text(suggestion["cmd"])
    if suggestion["check"] and suggestion["check"]["type"] == "workbench":
        return checks._workbench_title(suggestion["value"])
    return suggestion["key"]
