# SPDX-License-Identifier: LGPL-2.1-or-later
# SPDX-FileCopyrightText: 2026 Daniel Parr
#
# What a step waits for, as data in tutorial.json ("check"), never as code in a tutorial.
# evaluate(check, doc) -> (done, hint): done = the step is reached; hint = a friendly note when something
# is not quite right (wrong plane, other value, Pocket instead of Pad), or "".
# Only the tutorial's own document is looked at. Values are tolerant ("tolerance", default 0.5 mm).
#
# Types:
#   {"type": "workbench", "name": "PartDesignWorkbench"}                that workbench is active (hint for another one)
#   {"type": "object", "typeid": "PartDesign::Body", "cmd": "PartDesign_Body"}   such an object exists
#   {"type": "dialog_or_object", "typeid": "Sketcher::SketchObject"}    a task dialog is open, or the object exists
# "object" and "feature" also notice a wrong object made during the step (e.g. Boolean instead of New sketch)
# and give a hint; the step is only done with the right one. "cmd" names the right command in that hint.
#   {"type": "sketch_started", "cmd": "PartDesign_NewSketch"}          a sketch is being placed (attachment dialog open)
#                                                                        or placed; a cancelled, unplaced one does not count
#   {"type": "sketch_plane", "plane": "XY_Plane"}                       a sketch lies on that plane
#   {"type": "geometry", "kind": "Circle", "on_origin": true}  ... and its centre fixed on the origin
#   {"type": "geometry", "kind": "Circle"}                              the sketch has such a (non-construction) element
#   {"type": "constraint", "kind": "Diameter", "value": 50}             a diameter (or radius x 2) of that size
#   {"type": "sketch_closed"}                                           a sketch exists and is no longer being edited
#   {"type": "feature", "typeid": "PartDesign::Pad", "property": "Length", "value": 30,
#    "cmd": "PartDesign_Pad", "avoid": {"typeid": "PartDesign::Pocket", "cmd": "PartDesign_Pocket"}}
#   {"type": "view_turn"} / "view_move" / "view_zoom" / "view_changed"   the 3D view was turned / moved / zoomed
#   {"type": "view_standard"}                                           the view jumped to front, top, ... or isometric
import FreeCADGui

from . import cmd_names
from .i18n import t

TOLERANCE = 0.5


def _mm(value):
    return float(getattr(value, "Value", value))


def _fmt(value):
    return ("%.2f" % value).rstrip("0").rstrip(".") + " mm"


def _of_type(doc, typeid):
    return [o for o in doc.Objects if o.TypeId == typeid]


def _sketch(doc):
    """The sketch being edited, else the newest one."""
    gui = FreeCADGui.getDocument(doc.Name)
    editing = gui.getInEdit() if gui else None
    if editing is not None and editing.Object.TypeId == "Sketcher::SketchObject":
        return editing.Object
    sketches = _of_type(doc, "Sketcher::SketchObject")
    return sketches[-1] if sketches else None


def _dialog_open():
    try:
        return bool(FreeCADGui.Control.activeDialog())
    except Exception:
        return False


def _plane_name(obj):
    return getattr(obj, "Role", "") or obj.Label or obj.Name


def _support_name(item):
    """Name of what a sketch is attached to. FreeCAD 26.3 attaches to a plane of the origin as
    (Origin, ('XY_Plane',)): then the sub-element names the plane, not the origin."""
    obj = item[0]
    subs = item[1] if len(item) > 1 else ()
    if isinstance(subs, str):
        subs = (subs,)
    if obj.TypeId == "App::Origin":
        for sub in subs or ():
            last = sub.rstrip(".").split(".")[-1]
            for child in getattr(obj, "OriginFeatures", []) or []:
                if last in (child.Name, child.Label, getattr(child, "Role", "")):
                    return _plane_name(child)
            if last:
                return last
    return _plane_name(obj)


def _name(cmd):
    return cmd_names.label(cmd) if cmd else ""


# Made together with the right objects, never "wrong": a body's origin, its axes and planes.
HELPERS = {"App::Origin", "App::Line", "App::Plane", "App::Point", "PartDesign::Line", "PartDesign::Plane",
           "PartDesign::Point"}


def _stray(doc, c, state):
    """An object made during the step that is not what the step asks for, or None."""
    names = {o.Name for o in doc.Objects}
    if "before" not in state:
        state["before"] = names
        return None
    allowed = HELPERS | {c.get("typeid")} | set(c.get("allow", []))
    for obj in doc.Objects:
        if obj.Name not in state["before"] and obj.TypeId not in allowed:
            return obj
    return None


def _stray_hint(doc, c, state):
    obj = _stray(doc, c, state)
    if obj is None:
        return ""
    return t("hint_wrong_object", have=obj.Label, want=_name(c.get("cmd")) or c.get("typeid", ""))


def _workbench_title(name):
    try:
        return FreeCADGui.getWorkbench(name).MenuText
    except Exception:
        return name


def check_workbench(doc, c, state):
    if state.get("relaxed"):
        return True, ""  # editing a sketch switches to the Sketcher by itself: not a reason to go back
    try:
        current = FreeCADGui.activeWorkbench().name()
    except Exception:
        return False, ""
    if current == c["name"]:
        return True, ""
    state.setdefault("start_workbench", current)
    if current != state["start_workbench"]:  # chose another one during this step
        return False, t("hint_workbench", have=_workbench_title(current), want=_workbench_title(c["name"]))
    return False, ""


def check_object(doc, c, state):
    if _of_type(doc, c["typeid"]):
        return True, ""
    return False, _stray_hint(doc, c, state)


def check_dialog_or_object(doc, c, state):
    return _dialog_open() or bool(_of_type(doc, c["typeid"])), ""


def sketcher_editing():
    """The Sketcher's own edit mode is on (after OK in the attachment dialog), not the attachment dialog."""
    try:
        return bool(FreeCADGui.Command.get("Sketcher_LeaveSketch").isActive())
    except Exception:
        return not _dialog_open()


def _support(sketch):
    return getattr(sketch, "AttachmentSupport", None) or getattr(sketch, "Support", None) or []


def check_sketch_started(doc, c, state):
    # FreeCAD 26.3 makes the sketch at once and opens the attachment dialog. Cancel there may leave an
    # unplaced sketch behind (or none): that is not a started sketch, so the tutorial goes back here.
    sketches = _of_type(doc, "Sketcher::SketchObject")
    if any(_support(s) for s in sketches):
        return True, ""
    if sketches and _dialog_open():
        return True, ""
    hint = _stray_hint(doc, dict(c, typeid="Sketcher::SketchObject"), state)
    if hint:
        state["had_stray"] = True  # a wrong command was used in this step (see body_to_renew)
    else:
        hint = _inactive_body_hint(doc, c)
    return False, hint


def _active_body(doc):
    gui = FreeCADGui.getDocument(doc.Name)
    view = gui.activeView() if gui else None
    try:
        return view.getActiveObject("pdbody") if view is not None else None
    except Exception:
        return None


def _empty_body(doc):
    bodies = _of_type(doc, "PartDesign::Body")
    if not bodies or any(obj.TypeId not in HELPERS for obj in bodies[-1].Group):
        return None
    return bodies[-1]


def inactive_empty_body(doc):
    """The body, if there is one but it is not active and still empty (only its origin)."""
    body = _empty_body(doc)
    return body if body is not None and _active_body(doc) is None else None


def body_to_renew(doc, state):
    """The empty body to remove (and make again), or None. FreeCAD may leave the body in a state where
    "New sketch" does not work, and a beginner cannot see why:
      - the body is not active, or
      - a wrong command was used in this step and cancelled again (e.g. Boolean): seen in FreeCAD 26.3,
        the body still counts as active, but the task panel offers "New Body" again.
    step_check.py removes it and goes back to "Create a body" (check option "inactive_body")."""
    body = _empty_body(doc)
    if body is None or _dialog_open():
        return None
    if _active_body(doc) is None:
        return body
    if state.get("had_stray") and _stray(doc, {"typeid": "Sketcher::SketchObject"}, state) is None:
        return body
    return None


def _inactive_body_hint(doc, c):
    """A body that is not active but not empty either: it is not removed, the user is told."""
    bodies = _of_type(doc, "PartDesign::Body")
    if not bodies or _active_body(doc) is not None or inactive_empty_body(doc) is not None:
        return ""
    return t("hint_body_inactive", name=bodies[-1].Label, want=_name(c.get("cmd")))


def check_sketch_plane(doc, c, state):
    # FreeCAD 26.3: "New sketch" creates the sketch at once and opens the attachment dialog ("Not attached");
    # the plane is set while the dialog is open, the step is done after OK (the Sketcher opens).
    sketch = _sketch(doc)
    if sketch is None:
        return False, ""
    support = _support(sketch)
    planes = [_support_name(item) for item in support if item and item[0] is not None]
    editing = True if state.get("relaxed") else sketcher_editing()  # relaxed: is it still true later on
    if any(p.startswith(c["plane"]) for p in planes):
        return editing, ""
    if not planes:
        return False, ""  # nothing chosen yet: no hint
    return False, t("hint_plane_after" if editing else "hint_plane", have=planes[0], want=c["plane"])


def check_geometry(doc, c, state):
    sketch = _sketch(doc)
    if sketch is None:
        return False, ""
    kind = "Part::Geom" + c["kind"]
    others = 0
    off_centre = False
    for i, geo in enumerate(sketch.Geometry):
        if sketch.getConstruction(i):
            continue
        if geo.TypeId == kind:
            if not c.get("on_origin") or _centre_on_origin(sketch, i):
                return True, ""
            off_centre = True
            continue
        others += 1
    if off_centre:
        return False, t("hint_off_centre")
    state.setdefault("others", others)
    if others > state["others"]:  # drawn something else during this step (a line instead of a circle)
        return False, t("hint_wrong_drawn", want=_name(c.get("cmd")))
    return False, ""


def _centre_on_origin(sketch, index):
    """True if the centre of geometry index is fixed on the sketch's origin: a "point on point" constraint
    with the origin (what the symbol at the mouse pointer makes when clicking there).
    A circle only placed near the middle does not count."""
    for con in sketch.Constraints:
        if con.Type != "Coincident":
            continue
        pair = {(con.First, con.FirstPos), (con.Second, con.SecondPos)}
        if pair == {(index, 3), (-1, 1)}:  # 3 = centre of a circle, (-1, 1) = the origin
            return True
    return False


def check_constraint(doc, c, state):
    sketch = _sketch(doc)
    if sketch is None:
        return False, ""
    want = float(c["value"])
    tol = float(c.get("tolerance", TOLERANCE))
    have = None
    state.setdefault("count", len(sketch.Constraints))
    for con in sketch.Constraints:
        if con.Type == c["kind"]:
            value = _mm(con.Value)
        elif c["kind"] == "Diameter" and con.Type == "Radius":
            value = 2 * _mm(con.Value)
        else:
            continue
        if abs(value - want) <= tol:
            return True, ""
        have = value
    if have is None:
        if len(sketch.Constraints) > state["count"]:  # another kind of constraint was set during this step
            return False, t("hint_wrong_constraint", want=_name(c.get("cmd")))
        return False, ""
    return False, t("hint_value", have=_fmt(have), want=_fmt(want))


def check_sketch_closed(doc, c, state):
    if not _of_type(doc, "Sketcher::SketchObject"):
        return False, ""
    # closed = no sketch is being edited. Another dialog (e.g. Pad) may be open later on: that is fine.
    gui = FreeCADGui.getDocument(doc.Name)
    if gui is None:
        return False, ""
    edit = gui.getInEdit()
    editing = edit is not None and getattr(edit.Object, "TypeId", "") == "Sketcher::SketchObject"
    return not editing, ""


def check_feature(doc, c, state):
    features = _of_type(doc, c["typeid"])
    avoid = c.get("avoid")
    if not features:
        if avoid and _of_type(doc, avoid["typeid"]):
            return False, t("hint_wrong", have=_name(avoid.get("cmd")), want=_name(c.get("cmd")))
        return False, _stray_hint(doc, c, state)
    if _dialog_open() and not state.get("relaxed"):
        return False, ""  # still typing in the task panel; done after OK
    if "property" not in c:
        return True, ""
    want = float(c["value"])
    tol = float(c.get("tolerance", TOLERANCE))
    values = [_mm(getattr(f, c["property"])) for f in features]
    if any(abs(v - want) <= tol for v in values):
        return True, ""
    return False, t("hint_feature", have=_fmt(values[-1]), want=_fmt(want), name=features[-1].Label)


def _camera_step(doc, state, done):
    """Compare the view with how it was when the step was shown (kept in state)."""
    from . import camera
    now = camera.read(doc)
    if now is None:
        return False, ""
    if "start" not in state:
        state["start"] = now
        return False, ""
    return bool(done(state["start"], now)), ""


def check_view_turn(doc, c, state):
    from . import camera
    return _camera_step(doc, state, lambda a, b: camera.turned(a, b) > float(c.get("degrees", 20)))


def check_view_move(doc, c, state):
    from . import camera
    # sideways by a tenth of the view, at about the same zoom. Zooming in at one place and out at another
    # (FreeCAD zooms at the mouse) also moves the view: the step text offers that as a second way.
    return _camera_step(doc, state, lambda a, b: camera.moved(a, b) > 0.1
                        and abs(camera.zoomed(a, b) - 1) < 0.2 and camera.turned(a, b) < 10)


def check_view_zoom(doc, c, state):
    from . import camera
    return _camera_step(doc, state, lambda a, b: abs(camera.zoomed(a, b) - 1) > 0.25)


def check_view_changed(doc, c, state):
    from . import camera
    return _camera_step(doc, state, lambda a, b: camera.turned(a, b) > 3 or camera.moved(a, b) > 0.05
                        or abs(camera.zoomed(a, b) - 1) > 0.05)


def check_view_standard(doc, c, state):
    from . import camera
    return _camera_step(doc, state, lambda a, b: camera.standard(b) and camera.turned(a, b) > 3)


CHECKS = {
    "workbench": check_workbench,
    "view_turn": check_view_turn,
    "view_move": check_view_move,
    "view_zoom": check_view_zoom,
    "view_changed": check_view_changed,
    "view_standard": check_view_standard,
    "object": check_object,
    "dialog_or_object": check_dialog_or_object,
    "sketch_started": check_sketch_started,
    "sketch_plane": check_sketch_plane,
    "geometry": check_geometry,
    "constraint": check_constraint,
    "sketch_closed": check_sketch_closed,
    "feature": check_feature,
}


def evaluate(check, doc, state=None):
    """(done, hint) for a step's check; (False, "") for an unknown type.
    state: a dict kept while the step is shown (the view checks remember the camera at the start)."""
    function = CHECKS.get(check.get("type"))
    if function is None:
        return False, ""
    return function(doc, check, {} if state is None else state)
