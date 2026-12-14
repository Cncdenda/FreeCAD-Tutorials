# SPDX-License-Identifier: LGPL-2.1-or-later
# SPDX-FileCopyrightText: 2026 Daniel Parr
#
# Creator mode: write recorded steps into a tutorial's files, take the last one out again, start a new tutorial,
# include another tutorial as a lesson, delete a tutorial (into the recycle bin).
#   tutorial.json       the step is added after the step shown (key and check); taking it out removes it there
#   step 0              the introduction, or in creator mode its empty place (intro_slot) until it gets a text
#   texts/<code>.md     its title and text in FreeCAD's language (text_edit.py), removed again with it
# The files keep their line endings; tutorial.json is written with an indent of 2, as the built-in ones.
import json
import os
import re

from . import text_edit
from .i18n import language, t
from .tutorial import Step

ID = re.compile(r"^[a-z0-9][a-z0-9-]*$")
INTRO_KEY = "welcome"  # the introduction: always the first step, and it may be left out


def _read_json(folder):
    path = os.path.join(folder, "tutorial.json")
    with open(path, encoding="utf-8", newline="") as file:
        raw = file.read()
    return path, json.loads(raw), "\r\n" if "\r\n" in raw else "\n"


def _write_json(path, data, nl="\n"):
    text = json.dumps(data, ensure_ascii=False, indent=2) + "\n"
    with open(path, "w", encoding="utf-8", newline="") as file:
        file.write(text.replace("\n", nl))


def set_image_width(step, percent):
    """Store the picture's width (percent of the panel) for the step in its tutorial.json; 100 removes it."""
    path, data, nl = _read_json(step.folder)
    for item in data.get("steps", []):
        if item.get("key") == step.key:
            if percent >= 100:
                item.pop("image_width", None)
            else:
                item["image_width"] = percent
            break
    else:
        return False
    _write_json(path, data, nl)
    step.image_width = percent if percent < 100 else None
    return True


def free_key(folder, key):
    """key, or key-2, key-3 ... if the tutorial has it already."""
    _path, data, _nl = _read_json(folder)
    used = {item.get("key") for item in data.get("steps", [])}
    if key not in used:
        return key
    number = 2
    while "%s-%d" % (key, number) in used:
        number += 1
    return "%s-%d" % (key, number)


def renumber(tutorial):
    """The tutorial's own steps count 1..n ("Sketch 3/7"); the empty place for the introduction is 0/n."""
    own = [s for s in tutorial.steps if s.lesson is None and not s.virtual]
    for i, s in enumerate(own):
        s.lesson_pos = (i + 1, len(own))
    for s in tutorial.steps:
        if s.virtual:
            s.lesson_pos = (0, len(own))


def intro_slot(tutorial):
    """Creator mode: step 0 is always the introduction's place. A tutorial without one gets an empty step there,
    only in the running tutorial (not in its files); writing a text for it makes it a real step (make_intro)."""
    if any(s.lesson is None and not s.ask and s.key == INTRO_KEY for s in tutorial.steps[:1]):
        return
    key = free_key(tutorial.folder, INTRO_KEY)
    step = Step(key, os.path.join(tutorial.folder, "images", "%s_%s.png" % (tutorial.id, key)), None)
    step.folder = tutorial.folder
    step.picture_lang = tutorial.pictures_lang
    step.title, step.text = t("intro_title"), t("intro_empty")
    step.virtual = True
    tutorial.steps.insert(0, step)
    renumber(tutorial)


def make_intro(step):
    """The empty introduction got a text: it goes into tutorial.json as the first step."""
    path, data, nl = _read_json(step.folder)
    data.setdefault("steps", []).insert(0, {"key": step.key})
    _write_json(path, data, nl)
    step.virtual = False


def _insert_place(tutorial, data, after):
    """(place in tutorial.steps, place in tutorial.json's steps) right after the step shown at index after;
    inside an included lesson: after the whole lesson."""
    steps = tutorial.steps
    pos = after + 1
    if 0 <= after < len(steps) and steps[after].groups:
        group = steps[after].groups[0]
        while pos < len(steps) and steps[pos].groups[:1] == (group,):
            pos += 1
    # walk tutorial.json and the loaded steps side by side up to pos
    i, place = 0, 0
    while i < pos and i < len(steps) and steps[i].virtual:
        i += 1
    for item in data.get("steps", []):
        if i >= pos:
            break
        place += 1
        if "include" in item:
            if i < len(steps) and steps[i].groups and steps[i].groups[0].split("@", 1)[0] == item["include"]:
                group = steps[i].groups[0]
                while i < len(steps) and steps[i].groups[:1] == (group,):
                    i += 1
        else:
            i += 1
    return min(pos, len(steps)), place


def add_step(tutorial, key, check, title, text, after=None):
    """Add a step after the step at index after (None: at the end), in the files and the running tutorial;
    returns the new Step."""
    path, data, nl = _read_json(tutorial.folder)
    item = {"key": key}
    if check:
        item["check"] = check
    items = data.setdefault("steps", [])
    if after is None:
        pos, place = len(tutorial.steps), len(items)
    else:
        pos, place = _insert_place(tutorial, data, after)
    items.insert(place, item)
    _write_json(path, data, nl)
    step = Step(key, os.path.join(tutorial.folder, "images", "%s_%s.png" % (tutorial.id, key)), check)
    step.folder = tutorial.folder
    step.picture_lang = tutorial.pictures_lang
    step.title, step.text = title, text
    text_edit.write(step, title, text)  # placed after the step before it in tutorial.json
    tutorial.steps.insert(pos, step)
    renumber(tutorial)
    return step


def remove_step(tutorial, step):
    """Take a step out again (tutorial.json, the language file, the running tutorial)."""
    path, data, nl = _read_json(tutorial.folder)
    data["steps"] = [item for item in data.get("steps", []) if item.get("key") != step.key]
    _write_json(path, data, nl)
    text_edit.remove(step)
    # by key, too: after the tutorial was loaded again (an inclusion), it is another Step object
    tutorial.steps[:] = [s for s in tutorial.steps
                         if s is not step and not (s.key == step.key and s.folder == step.folder)]
    renumber(tutorial)


def add_include(tutorial, lesson_id, ask):
    """Include another tutorial as a lesson at the end: {"include": id, "ask": true}."""
    path, data, nl = _read_json(tutorial.folder)
    item = {"include": lesson_id}
    if ask:
        item["ask"] = True
    data.setdefault("steps", []).append(item)
    _write_json(path, data, nl)


def remove_include(tutorial, lesson_id):
    """Take the last inclusion of that lesson out again."""
    path, data, nl = _read_json(tutorial.folder)
    steps = data.get("steps", [])
    for i in range(len(steps) - 1, -1, -1):
        if steps[i].get("include") == lesson_id:
            del steps[i]
            break
    _write_json(path, data, nl)


def includes(folder, tutorial_id):
    """True if the tutorial in folder includes tutorial_id, also through its own lessons."""
    from .catalog import find_folder
    seen, todo = set(), [folder]
    while todo:
        current = todo.pop()
        if current in seen:
            continue
        seen.add(current)
        try:
            _path, data, _nl = _read_json(current)
        except (OSError, ValueError):
            continue
        for item in data.get("steps", []):
            if "include" in item:
                if item["include"] == tutorial_id:
                    return True
                found = find_folder(item["include"])
                if found:
                    todo.append(found)
    return False


def included_by(tutorial_id):
    """Titles of the other tutorials that include this one as a lesson."""
    from . import catalog
    return [other.title for other in catalog.tutorials()
            if other.id != tutorial_id and includes(other.folder, tutorial_id)]


def to_recycle_bin(folder):
    """Move a tutorial's folder into the recycle bin; True if it is gone. Nothing is deleted for good."""
    from .qt import QtCore
    result = QtCore.QFile.moveToTrash(folder)
    ok = result[0] if isinstance(result, tuple) else bool(result)
    return ok and not os.path.exists(folder)


META = ("topics", "tags", "after", "icon")


def set_meta(tutorial, topics, tags, after=None, icon=None):
    """Write "topics", "tags", "after" and "icon" into tutorial.json (after "workbench"; left out when empty).
    after / icon None: keep what is there."""
    path, data, nl = _read_json(tutorial.folder)
    after = data.get("after", "") if after is None else after
    icon = data.get("icon", "") if icon is None else icon
    values = {"topics": list(topics), "tags": list(tags), "after": after, "icon": icon}
    result = {}
    for key, value in data.items():
        if key in META:
            continue
        result[key] = value
        if key == "workbench":
            result.update({name: values[name] for name in META if values[name]})
    if "workbench" not in data:
        result.update({name: values[name] for name in META if values[name]})
    _write_json(path, result, nl)
    tutorial.topics = list(topics) or ([tutorial.workbench] if tutorial.workbench else [])
    tutorial.tags, tutorial.after, tutorial.icon = list(tags), after, icon


def _active_workbench():
    try:
        import FreeCADGui
        name = FreeCADGui.activeWorkbench().name()
        return "" if name in ("NoneWorkbench", "StartWorkbench") else name
    except Exception:
        return ""


def folder_name(text):
    """A folder name from what the user typed: "Zweite Skizze!" -> "zweite-skizze"; "" when nothing usable is left."""
    import unicodedata
    text = text.lower()
    for old, new in (("ä", "ae"), ("ö", "oe"), ("ü", "ue"), ("ß", "ss")):
        text = text.replace(old, new)
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")  # é -> e
    return re.sub(r"[^a-z0-9]+", "-", text).strip("-")


def new_tutorial(base, tutorial_id, title):
    """A new tutorial folder in base with a first step; returns its folder. Raises ValueError for a bad id."""
    if not ID.match(tutorial_id):
        raise ValueError(t("new_id_bad"))
    folder = os.path.join(base, tutorial_id)
    if os.path.exists(folder):
        raise ValueError(t("new_id_taken", id=tutorial_id))
    import FreeCAD
    version = "%s.%s" % tuple(FreeCAD.Version()[:2])
    os.makedirs(os.path.join(folder, "texts"))
    os.makedirs(os.path.join(folder, "images"))
    bench = _active_workbench()  # the workbench open now is the first guess for what the tutorial is about
    from .i18n import freecad_language
    # the pictures will show FreeCAD as it is set now
    data = {"format": 1, "id": tutorial_id, "freecad": version, "pictures": freecad_language(), "workbench": bench}
    if bench:
        data["topics"] = [bench]
    data.update({"start": None, "steps": []})  # creator mode shows the empty introduction first (intro_slot)
    _write_json(os.path.join(folder, "tutorial.json"), data)
    codes = [language()] + [code for code in ("en", "de") if code != language()]
    for code in codes:
        with open(os.path.join(folder, "texts", code + ".md"), "w", encoding="utf-8", newline="") as file:
            file.write("# %s\n" % title)
    return folder


def direct_includes(folder):
    """{lesson id: ask} of the lessons the tutorial in folder includes itself (not those of its lessons)."""
    _path, data, _nl = _read_json(folder)
    return {item["include"]: bool(item.get("ask")) for item in data.get("steps", []) if "include" in item}


def set_ask(tutorial, lesson_id, ask):
    """Switch the question "I know this" before an included lesson on or off."""
    path, data, nl = _read_json(tutorial.folder)
    for item in data.get("steps", []):
        if item.get("include") == lesson_id:
            if ask:
                item["ask"] = True
            else:
                item.pop("ask", None)
    _write_json(path, data, nl)
