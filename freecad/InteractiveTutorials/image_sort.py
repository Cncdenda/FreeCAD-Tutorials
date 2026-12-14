# SPDX-License-Identifier: LGPL-2.1-or-later
# SPDX-FileCopyrightText: 2026 Daniel Parr
#
# Creator mode: pictures are moved to the lesson folder they belong to, by their name.
# Searched, in this order:
#   1. the creator's own source folder, if one is chosen (e.g. where the snipping tool saves): a picture
#      named like a step ("first-sketch_workbench.png", "first-sketch_workbench_2.png") is moved to that
#      step's images folder and replaces a picture of the same name there (it was saved again on purpose).
#      If FreeCAD shows another language than the tutorial's pictures ("pictures" in tutorial.json), it goes
#      into images/<code>/ instead: the same steps can be taken in English and in German;
#   2. the images folders of all tutorials: a picture saved into the wrong one is moved where it belongs,
#      but only when that is certain (its own folder has no step with this name, exactly one other folder
#      has, and that folder does not have the picture yet).
# Everything else (e.g. "Screenshot 2026-12-09 ....png") stays put.
import os
import re
import shutil

import FreeCAD

from . import catalog
from .tutorial import other_language

PARAMS = "User parameter:BaseApp/Preferences/Mod/InteractiveTutorials"
NUMBERED = re.compile(r"^(.*)_(\d+)\.png$")


def source():
    """The creator's own source folder, or "" if none is chosen."""
    return FreeCAD.ParamGet(PARAMS).GetString("PictureSource", "")


def set_source(folder):
    FreeCAD.ParamGet(PARAMS).SetString("PictureSource", folder or "")


def _wanted():
    """{images folder: (set of picture names, set of name stems that may get _2, _3 ..., language folder for new
    pictures or "")} over all tutorials."""
    wanted = {}
    for tutorial in catalog.tutorials():
        for step in tutorial.steps:
            if not step.image:
                continue
            folder = os.path.normcase(os.path.dirname(step.image))
            names, stems, _lang = wanted.setdefault(folder, (set(), set(), other_language(step)))
            names.add(os.path.basename(step.image).lower())
            if step.more is None:
                stems.add(os.path.splitext(os.path.basename(step.image))[0].lower())
            else:
                names.update(os.path.basename(path).lower() for path in step.more)
    return wanted


def _fits(low, need):
    names, stems = need[0], need[1]
    if low in names:
        return True
    match = NUMBERED.match(low)
    return bool(match) and int(match.group(2)) >= 2 and match.group(1) in stems


def _move(name, folder, target, moved):
    try:
        os.makedirs(target, exist_ok=True)
        shutil.move(os.path.join(folder, name), os.path.join(target, name))
        moved.append((name, folder, target))
        FreeCAD.Console.PrintMessage("Interactive Tutorials: picture %s moved to %s\n" % (name, target))
    except OSError as error:
        FreeCAD.Console.PrintWarning("Interactive Tutorials: moving %s: %s\n" % (name, error))


def _from_source(folder, wanted, moved):
    for name in os.listdir(folder):
        low = name.lower()
        if not low.endswith(".png") or not os.path.isfile(os.path.join(folder, name)):
            continue
        targets = [other for other, need in wanted.items() if _fits(low, need)]
        if len(targets) != 1:
            continue
        into = os.path.join(targets[0], wanted[targets[0]][2]) if wanted[targets[0]][2] else targets[0]
        target = os.path.join(into, name)
        try:
            for old in os.listdir(into) if os.path.isdir(into) else ():
                if old.lower() == low:
                    os.remove(os.path.join(into, old))  # saved again: the new picture replaces it
        except OSError as error:
            FreeCAD.Console.PrintWarning("Interactive Tutorials: replacing %s: %s\n" % (target, error))
            continue
        _move(name, folder, into, moved)


def _between_lessons(wanted, moved):
    for folder, need in wanted.items():
        if not os.path.isdir(folder):
            continue
        for name in os.listdir(folder):
            low = name.lower()
            if not low.endswith(".png") or _fits(low, need):
                continue
            targets = [other for other, need2 in wanted.items() if other != folder and _fits(low, need2)]
            if len(targets) != 1 or os.path.exists(os.path.join(targets[0], name)):
                continue
            _move(name, folder, targets[0], moved)


def sort():
    """Move pictures to where they belong; returns the list of (name, from folder, to folder) that were moved."""
    moved = []
    try:
        wanted = _wanted()
        own = source()
        if own and os.path.isdir(own) and os.path.normcase(os.path.abspath(own)) not in wanted:
            _from_source(own, wanted, moved)
        _between_lessons(wanted, moved)
    except Exception as error:
        FreeCAD.Console.PrintWarning("Interactive Tutorials: sorting pictures: %s\n" % error)
    return moved
