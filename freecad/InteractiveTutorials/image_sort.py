# SPDX-License-Identifier: LGPL-2.1-or-later
# SPDX-FileCopyrightText: 2026 Daniel Parr
#
# Creator mode: a picture saved into the wrong tutorial's images folder is moved to where it belongs.
# Example: "view-navigation_fit.png" saved in first-sketch/images: it belongs to the lesson view-navigation.
# A file is moved only when that is certain:
#   - its own folder has no step with this name,
#   - exactly one other folder has a step with this name, and that folder does not have the picture yet.
# Everything else (e.g. "Screenshot 2026-12-09 ....png") stays put.
import os
import shutil

import FreeCAD

from . import catalog


def _wanted():
    """{images folder: set of picture names its steps use}, over all tutorials and their lessons."""
    wanted = {}
    for tutorial in catalog.tutorials():
        for step in tutorial.steps:
            if step.image:
                folder = os.path.normcase(os.path.dirname(step.image))
                wanted.setdefault(folder, set()).add(os.path.basename(step.image).lower())
    return wanted


def sort():
    """Move misplaced pictures; returns the list of (name, from folder, to folder) that were moved."""
    moved = []
    try:
        wanted = _wanted()
    except Exception as error:
        FreeCAD.Console.PrintWarning("Interactive Tutorials: sorting pictures: %s\n" % error)
        return moved
    for folder, names in wanted.items():
        if not os.path.isdir(folder):
            continue
        for name in os.listdir(folder):
            low = name.lower()
            if not low.endswith(".png") or low in names:
                continue
            targets = [other for other, need in wanted.items() if other != folder and low in need]
            if len(targets) != 1 or os.path.exists(os.path.join(targets[0], name)):
                continue
            try:
                os.makedirs(targets[0], exist_ok=True)
                shutil.move(os.path.join(folder, name), os.path.join(targets[0], name))
                moved.append((name, folder, targets[0]))
                FreeCAD.Console.PrintMessage("Interactive Tutorials: picture %s moved to %s\n" % (name, targets[0]))
            except OSError as error:
                FreeCAD.Console.PrintWarning("Interactive Tutorials: moving %s: %s\n" % (name, error))
    return moved
