# SPDX-License-Identifier: LGPL-2.1-or-later
# SPDX-FileCopyrightText: 2026 Daniel Parr
#
# The camera of the tutorial document's 3D view, for the checks "turn / move / zoom the view".
# Read from the view's camera description (Open Inventor text), so no pivy is needed.
import math
import re

import FreeCAD
import FreeCADGui

NUMBER = r"(-?[\d.]+(?:[eE][-+]?\d+)?)"


def _values(text, name, count):
    match = re.search(r"\b%s\s+%s" % (name, r"\s+".join([NUMBER] * count)), text)
    return [float(v) for v in match.groups()] if match else None


def read(doc):
    """{rotation, direction, position, scale} of the document's view, or None."""
    gui = FreeCADGui.getDocument(doc.Name)
    view = gui.activeView() if gui else None
    if view is None or not hasattr(view, "getCamera"):
        return None
    text = view.getCamera()
    position = _values(text, "position", 3)
    orientation = _values(text, "orientation", 4)
    if not position or not orientation:
        return None
    axis = FreeCAD.Vector(*orientation[:3])
    if axis.Length < 1e-9:
        axis = FreeCAD.Vector(0, 0, 1)
    rotation = FreeCAD.Rotation(axis, math.degrees(orientation[3]))
    height = _values(text, "height", 1)          # orthographic camera
    focal = _values(text, "focalDistance", 1)    # perspective camera: distance to what is looked at
    scale = height[0] if height else (focal[0] if focal else 1.0)
    return {
        "rotation": rotation,
        "direction": rotation.multVec(FreeCAD.Vector(0, 0, -1)),
        "position": FreeCAD.Vector(*position),
        "scale": max(scale, 1e-9),
    }


def turned(a, b):
    """Angle in degrees between two camera rotations."""
    return math.degrees(a["rotation"].inverted().multiply(b["rotation"]).Angle)


def zoomed(a, b):
    """Zoom factor between two cameras (1 = same)."""
    return b["scale"] / a["scale"]


def moved(a, b):
    """Sideways move of the camera, in parts of the visible size."""
    shift = b["position"] - a["position"]
    along = a["direction"] * shift.dot(a["direction"])
    return (shift - along).Length / a["scale"]


def standard(camera):
    """True if the camera looks along an axis (front, top, ...) or isometric."""
    d = camera["direction"]
    parts = sorted(abs(v) for v in (d.x, d.y, d.z))
    return parts[2] > 0.999 or all(abs(p - 0.57735) < 0.01 for p in parts)
