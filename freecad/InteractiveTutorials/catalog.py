# SPDX-License-Identifier: LGPL-2.1-or-later
# SPDX-FileCopyrightText: 2026 Daniel Parr
#
# Where tutorials are found: the ones that come with the addon, and the user's own
# (<FreeCAD user data>/InteractiveTutorials/tutorials, recorded or shared ones).
# find_folder(id) lets a tutorial include another one (a lesson) by its id.
import json
import os

import FreeCAD

from . import PACKAGE
from .tutorial import load

BUILT_IN = os.path.join(PACKAGE, "tutorials")


def user_folder():
    return os.path.join(FreeCAD.getUserAppDataDir(), "InteractiveTutorials", "tutorials")


def _bases():
    return [base for base in (user_folder(), BUILT_IN) if os.path.isdir(base)]  # the user's own first


def find_folder(tutorial_id):
    """The folder of the tutorial with that id: a folder of that name, else the one whose tutorial.json says so."""
    for base in _bases():
        folder = os.path.join(base, tutorial_id)
        if os.path.isfile(os.path.join(folder, "tutorial.json")):
            return folder
    for base in _bases():
        for name in os.listdir(base):
            path = os.path.join(base, name, "tutorial.json")
            try:
                with open(path, encoding="utf-8") as file:
                    if json.load(file).get("id") == tutorial_id:
                        return os.path.dirname(path)
            except (OSError, ValueError):
                continue
    return None


def tutorials():
    """All tutorials, the built-in ones first, each sorted by title."""
    result = []
    for base in (BUILT_IN, user_folder()):
        found = []
        if os.path.isdir(base):
            for name in os.listdir(base):
                tutorial = load(os.path.join(base, name), find_folder)
                if tutorial:
                    found.append(tutorial)
        result += sorted(found, key=lambda item: item.title.lower())
    return result
