# SPDX-License-Identifier: LGPL-2.1-or-later
# SPDX-FileCopyrightText: 2026 Daniel Parr
#
# What the list and the panel show about a tutorial besides its title:
#   icon      "icon" in tutorial.json: a command's name (its icon from the user's FreeCAD) or a picture file in
#             the tutorial's folder; else the icon of its first workbench; else the addon's own icon
#   minutes   "minutes", else estimated: 1 per step with a check, 1/2 per step without
#   level     the tags beginner / intermediate / advanced
#   languages per language file: how many of the tutorial's own steps it has
import math
import os

from . import ICONS, cmd_icons
from .i18n import t
from .qt import QtCore, QtGui

LEVELS = ("beginner", "intermediate", "advanced")


def _file_icon(path):
    return QtGui.QIcon(path) if path and QtCore.QFile.exists(path) else QtGui.QIcon()


def workbench_icon(name):
    try:
        import FreeCADGui
        icon = FreeCADGui.getWorkbench(name).Icon
    except Exception:
        return QtGui.QIcon()
    if isinstance(icon, str) and "\n" not in icon:
        return _file_icon(icon)
    return QtGui.QIcon()


def icon(tutorial):
    """The tutorial's icon (never empty: the addon's own icon at last)."""
    found = QtGui.QIcon()
    if tutorial.icon:
        if os.path.splitext(tutorial.icon)[1].lower() in (".png", ".svg"):
            found = _file_icon(os.path.join(tutorial.folder, tutorial.icon))
        else:
            found = cmd_icons.icon(tutorial.icon)
    for name in tutorial.topics:
        if found.isNull():
            found = workbench_icon(name)
    if found.isNull():
        found = _file_icon(os.path.join(ICONS, "Tutorials.svg"))
    return found


def own_steps(tutorial):
    """The tutorial's own steps (not those of included lessons, not the question before one)."""
    return [step for step in tutorial.steps if step.lesson is None and not step.ask]


def minutes(tutorial):
    if tutorial.minutes:
        return int(tutorial.minutes)
    return max(1, math.ceil(sum(1 if step.check else 0.5 for step in tutorial.steps)))


def level(tutorial):
    """The level's name in the user's language, or ""."""
    for name in LEVELS:
        if name in tutorial.tags:
            return t("level_" + name)
    return ""


def _base_pictures(step):
    """The pictures of a step in images/ (the language of "pictures"): the first, then those named in
    tutorial.json or else the _2, _3 ... that exist there."""
    from .tutorial import numbered
    if step.more is not None:
        return [step.image] + step.more
    found, number = [step.image], 2
    while os.path.exists(numbered(step.image, number)):
        found.append(numbered(step.image, number))
        number += 1
    return found


def language_state(tutorial):
    """One entry per language that has a text file or a picture folder, sorted by code:
    {"code", "status", "have", "total", "texts_missing": [keys], "pictures_missing": [names]}.
    status "full": every own step has its text and all its pictures in that language
    (images/ for the language of "pictures", else images/<code>/);
    "fallback": the text is complete, pictures are missing there, and the pictures in images/ are English:
    usable, they are shown instead (the user sees English menus in the pictures);
    "partial": else. have = steps with text and all pictures in that language."""
    from .tutorial import in_language, parse_texts
    steps = own_steps(tutorial)
    base = (tutorial.pictures_lang or "en").lower()
    texts = os.path.join(tutorial.folder, "texts")
    images = os.path.join(tutorial.folder, "images")
    codes = {name[:-3] for name in os.listdir(texts) if name.endswith(".md")} if os.path.isdir(texts) else set()
    codes |= {name for name in os.listdir(images) if os.path.isdir(os.path.join(images, name))} \
        if os.path.isdir(images) else set()
    codes.add(base)
    result = []
    for code in sorted(codes):
        path = os.path.join(texts, code + ".md")
        have_text = set(parse_texts(path)[2]) if os.path.exists(path) else set()
        texts_missing, pictures_missing, have = [], [], 0
        picture_steps, pictures_have = 0, 0  # steps with pictures; of them those with all in this language
        for step in steps:
            text_ok = step.key in have_text
            if not text_ok:
                texts_missing.append(step.key)
            wanted = _base_pictures(step) if step.image else []
            local = [path if code.lower() == base else in_language(path, code) for path in wanted]
            gone = [os.path.basename(path) for path in local if not os.path.exists(path)]
            pictures_missing += gone
            have += bool(text_ok and not gone)
            if wanted:
                picture_steps += 1
                pictures_have += not gone
        if not texts_missing and not pictures_missing:
            status = "full"
        elif not texts_missing and base == "en" and code.lower() != base:
            status = "fallback"
        else:
            status = "partial"
        result.append({"code": code, "status": status, "have": have, "total": len(steps),
                       "texts_missing": texts_missing, "pictures_missing": pictures_missing,
                       "picture_steps": picture_steps, "pictures_have": pictures_have})
    return result


def language_groups(tutorial):
    """For the list, texts and pictures apart: ([(code, have, total)] texts, [(code, have, total)] pictures),
    complete ones first. A language without any text (or picture) there is left out of that group."""
    texts, pictures = [], []
    for state in language_state(tutorial):
        have_text = state["total"] - len(state["texts_missing"])
        if have_text:
            texts.append((state["code"], have_text, state["total"]))
        if state["pictures_have"]:
            pictures.append((state["code"], state["pictures_have"], state["picture_steps"]))
    order = lambda entry: (entry[1] != entry[2], entry[0])
    return sorted(texts, key=order), sorted(pictures, key=order)


def languages_text(tutorial):
    """In words: 'text EN, DE · pictures EN, FR 3/11' (tooltip of the list, check window)."""
    texts, pictures = language_groups(tutorial)
    word = lambda group: ", ".join(code.upper() if have == total else "%s %d/%d" % (code.upper(), have, total)
                                   for code, have, total in group)
    parts = [t("lang_texts_word", langs=word(texts))] if texts else []
    parts += [t("lang_pictures_word", langs=word(pictures))] if pictures else []
    return " \u00b7 ".join(parts)
