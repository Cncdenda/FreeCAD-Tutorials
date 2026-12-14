# SPDX-License-Identifier: LGPL-2.1-or-later
# SPDX-FileCopyrightText: 2026 Daniel Parr
#
# How far the user got in each tutorial, for the list: a tick when finished, "7/11" when started.
# Kept in <FreeCAD user data>/InteractiveTutorials/progress.json, only on this computer.
# "Save and exit" (save_resume.py) keeps a saved state here too ("saved"); the list then shows "⏸ 7/11".
# Creator mode does not count: the creator clicks through all the time.
import json
import os

import FreeCAD


def _path():
    return os.path.join(FreeCAD.getUserAppDataDir(), "InteractiveTutorials", "progress.json")


def _read():
    try:
        with open(_path(), encoding="utf-8") as file:
            data = json.load(file)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def _write(data):
    try:
        os.makedirs(os.path.dirname(_path()), exist_ok=True)
        with open(_path(), "w", encoding="utf-8") as file:
            json.dump(data, file, indent=1)
    except OSError as error:
        FreeCAD.Console.PrintWarning("Interactive Tutorials: progress: %s\n" % error)


def step_reached(tutorial_id, index, total):
    """Note the furthest step reached (index from 0)."""
    data = _read()
    entry = data.setdefault(tutorial_id, {})
    if index + 1 > entry.get("step", 0) or entry.get("total") != total:
        entry.update(step=max(index + 1, entry.get("step", 0)), total=total)
        _write(data)


def finished(tutorial_id, total):
    data = _read()
    entry = data.setdefault(tutorial_id, {})
    entry.update(done=True, step=total, total=total)
    entry.pop("saved", None)
    _write(data)


def save_point(tutorial_id, point):
    """Keep the saved state of "Save and exit" (None: forget it)."""
    data = _read()
    entry = data.setdefault(tutorial_id, {})
    if point:
        entry["saved"] = point
    else:
        entry.pop("saved", None)
    _write(data)


def saved(tutorial_id):
    return _read().get(tutorial_id, {}).get("saved")


def state(tutorial_id):
    """"done", (step, total) when started (saved or reached), or None."""
    entry = _read().get(tutorial_id, {})
    point = entry.get("saved")
    if point:
        return point.get("step", 0) + 1, point.get("total", 0)
    if entry.get("done"):
        return "done"
    if entry.get("step", 0) > 1 and entry.get("total"):
        return entry["step"], entry["total"]
    return None


def text(tutorial_id):
    """'⏸ 7/11' saved, '✓' finished, '7/11' started, '' never opened."""
    entry = _read().get(tutorial_id, {})
    point = entry.get("saved")
    if point:
        return "⏸ %d/%d" % (point.get("step", 0) + 1, point.get("total", 0))
    if entry.get("done"):
        return "✓"
    if entry.get("step", 0) > 1 and entry.get("total"):
        return "%d/%d" % (entry["step"], entry["total"])
    return ""


def reset(tutorial_id=None):
    """Forget the progress of one tutorial (None: of all). Saved documents: save_resume.reset()."""
    data = _read()
    if tutorial_id is None:
        data = {}
    else:
        data.pop(tutorial_id, None)
    _write(data)
