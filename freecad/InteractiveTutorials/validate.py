# SPDX-License-Identifier: LGPL-2.1-or-later
# SPDX-FileCopyrightText: 2026 Daniel Parr
#
# Creator mode: "Check tutorial" lists what is missing or broken, before someone else finds it:
#   a step without its picture, a language file without a step, a {cmd:...} FreeCAD does not know,
#   a picture no step uses, an included lesson or "after" tutorial that cannot be found, an unknown icon.
# Only the tutorial's own files (an included lesson is checked on its own).
import json
import os
import re

from .i18n import t
from .tutorial import numbered, parse_texts

CMD = re.compile(r"\{(?:cmd|key):([A-Za-z0-9_]+)\}")
NUMBERED = re.compile(r"^(.*)_(\d+)\.png$")


def _known(name):
    try:
        import FreeCADGui
        return FreeCADGui.Command.get(name) is not None
    except Exception:
        return True  # cannot ask FreeCAD: do not complain


def problems(tutorial):
    """[text] of the problems found, in the user's language; empty if all is fine."""
    return check(tutorial)[0]


def language_notes(tutorial):
    """[text] per language that is not complete (texts and pictures in that language, tutorial_info.py).
    Notes, not problems: the tutorial still runs (missing texts come from English, pictures from images/)."""
    from .tutorial_info import language_state
    notes = []
    for state in language_state(tutorial):
        if state["status"] == "full":
            continue
        code = state["code"]
        folder = "images/" if code.lower() == (tutorial.pictures_lang or "en").lower() else "images/%s/" % code
        parts = []
        if state["texts_missing"]:
            parts.append(t("check_lang_texts", file="texts/%s.md" % code, keys=", ".join(state["texts_missing"])))
        if state["pictures_missing"]:
            names = state["pictures_missing"]
            listed = ", ".join(names[:5]) + (" …" if len(names) > 5 else "")
            parts.append(t("check_lang_pictures_en" if state["status"] == "fallback" else "check_lang_pictures",
                           n=len(names), folder=folder, names=listed))
        notes.append("%s: %s" % (code.upper(), " ".join(parts)))
    return notes


def check(tutorial):
    """([problem text], [unused picture, relative to images/, e.g. "de/x.png"], [note per incomplete language]).
    Unused pictures are no problem of the tutorial (it works), but they would be passed on with it: the check
    window offers to remove them. A language without all its texts or pictures is a note (language_notes)."""
    from . import catalog
    found = []
    own = [step for step in tutorial.steps if step.folder == tutorial.folder and not step.ask and not step.virtual]
    keys = [step.key for step in own]

    used = set()
    for step in own:
        if step.image is None:
            continue
        used.add(os.path.basename(step.image).lower())
        number = 2
        while os.path.exists(numbered(step.image, number)):
            used.add(os.path.basename(numbered(step.image, number)).lower())
            number += 1
        for path in [step.image] + (step.more or []):
            used.add(os.path.basename(path).lower())
            if not os.path.exists(path):
                found.append(t("check_no_picture", key=step.key, name=os.path.basename(path)))

    texts = os.path.join(tutorial.folder, "texts")
    files = sorted(name for name in os.listdir(texts) if name.endswith(".md")) if os.path.isdir(texts) else []
    if not files:
        found.append(t("check_no_texts"))
    unknown = set()
    anywhere = set()
    for name in files:
        steps = parse_texts(os.path.join(texts, name))[2]
        anywhere.update(steps)
        for _title, text in steps.values():
            unknown.update(cmd for cmd in CMD.findall(text) if not _known(cmd))
    missing = [key for key in keys if key not in anywhere]  # a step without a text in any language
    if files and missing:
        found.append(t("check_no_text_any", keys=", ".join(missing)))
    if unknown:
        found.append(t("check_unknown_cmd", names=", ".join(sorted(unknown))))

    images = os.path.join(tutorial.folder, "images")
    stems = {os.path.splitext(name)[0] for name in used}

    def is_used(low):
        match = NUMBERED.match(low)
        return (low in used or low.endswith("_intro.png")  # the picture of the question before the lesson
                or (in_lang and (os.path.splitext(low)[0] in stems or (match and match.group(1) in stems))))
    spare = []
    for sub in [""] + (sorted(name for name in os.listdir(images) if os.path.isdir(os.path.join(images, name)))
                       if os.path.isdir(images) else []):
        in_lang = bool(sub)  # images/<code>/: a language folder may have more _2, _3 ... than images/
        folder = os.path.join(images, sub)
        for name in sorted(os.listdir(folder)) if os.path.isdir(folder) else ():
            if name.lower().endswith(".png") and not is_used(name.lower()):
                spare.append(sub + "/" + name if sub else name)

    try:
        with open(os.path.join(tutorial.folder, "tutorial.json"), encoding="utf-8") as file:
            data = json.load(file)
    except (OSError, ValueError):
        data = {}
    for item in data.get("steps", []):
        if "include" in item and not catalog.find_folder(item["include"]):
            found.append(t("check_no_lesson", id=item["include"]))
    if tutorial.after and not catalog.find_folder(tutorial.after):
        found.append(t("check_no_after", id=tutorial.after))
    if tutorial.icon:
        if os.path.splitext(tutorial.icon)[1].lower() in (".png", ".svg"):
            if not os.path.exists(os.path.join(tutorial.folder, tutorial.icon)):
                found.append(t("check_no_icon", name=tutorial.icon))
        elif not _known(tutorial.icon):
            found.append(t("check_no_icon", name=tutorial.icon))
    return found, spare, language_notes(tutorial)
