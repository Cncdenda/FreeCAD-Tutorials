# SPDX-License-Identifier: LGPL-2.1-or-later
# SPDX-FileCopyrightText: 2026 Daniel Parr
#
# A tutorial is a folder (see FORMAT.md):
#   tutorial.json     id, FreeCAD version, workbench, optional start file, the steps (key, image, check)
#   texts/<code>.md   per language: "# Title | Short title", an optional intro, then "## key | Step title" and text
#                     (the short title heads the panel: "Sketch 11/16")
#   images/           the pictures of the steps
# No code in a tutorial: what a step waits for is data, checked by the addon.
#
# A step can include another tutorial (a lesson): {"include": "view-navigation", "ask": true}.
# Its steps are put in at that place, with their own texts, pictures and checks. With "ask", a question
# comes first: "Show me" / "I know this" – the second one skips the whole lesson.
# Steps marked "alone": true only appear when the lesson runs by itself (e.g. its closing step).
import json
import os

from .i18n import chain

FORMAT = 1
MAX_DEPTH = 3


class Step:
    def __init__(self, key, image, check, lesson=None):
        self.key = key
        self.image = image  # full path, or None for a step without a picture
        self.check = check  # dict or None
        self.title = key
        self.text = ""
        self.lesson = lesson  # short title of the included lesson the step belongs to, or None
        self.lesson_pos = None  # (i, n) of the step inside that lesson
        self.groups = ()      # ids of the included lessons it is part of
        self.ask = False      # the question before an included lesson
        self.skip_to = None   # for ask: index of the first step after the lesson


class Tutorial:
    def __init__(self, folder, data, find=None, depth=0, seen=()):
        self.folder = folder
        self.id = data.get("id") or os.path.basename(folder)
        self.freecad = data.get("freecad", "")
        self.workbench = data.get("workbench", "")
        self.start_view = data.get("start_view")  # e.g. {"zoom": 8}: the view starts that close (see start_doc)
        start = data.get("start") or ""
        self.start = os.path.join(folder, start) if start else ""
        self.title = self.id
        self.short = self.id
        self.intro = ""
        texts = self._read_texts()
        self.steps = []
        for item in data.get("steps", []):
            if "include" in item:
                self.steps += self._include(item, find, depth, seen + (self.id,))
                continue
            if item.get("alone") and depth > 0:
                continue
            # "<tutorial id>_<step key>.png", unique over all tutorials (creator mode saves under it, too)
            image = item.get("image", "") or "images/%s_%s.png" % (self.id, item["key"])
            if item.get("image") is False:
                image = None  # "image": false = this step has no picture (e.g. it differs per mouse setting)
            step = Step(item["key"], os.path.join(folder, *image.split("/")) if image else None, item.get("check"))
            step.title, step.text = texts.get(item["key"], (item["key"], ""))
            self.steps.append(step)
        if depth == 0:
            self._link_questions()
            own = [step for step in self.steps if step.lesson is None]
            for i, step in enumerate(own):
                step.lesson_pos = (i + 1, len(own))

    def _read_texts(self):
        """Title, intro and step texts: each in the best language that has it."""
        found = {}
        for code in reversed(chain()):  # worst first, the best overwrites
            path = os.path.join(self.folder, "texts", code + ".md")
            if os.path.exists(path):
                title, intro, steps = parse_texts(path)
                if title:
                    found["#title"] = title
                if intro:
                    found["#intro"] = intro
                found.update(steps)
        self.title = found.pop("#title", self.id)
        title, _, short = self.title.partition("|")
        self.title, self.short = title.strip(), short.strip() or title.strip()
        self.intro = found.pop("#intro", "")
        return found

    def _include(self, item, find, depth, seen):
        """The steps of the included lesson (or none: unknown, too deep, or including itself)."""
        name = item["include"]
        folder = find(name) if find else None
        if not folder or name in seen or depth + 1 > MAX_DEPTH:
            import FreeCAD
            FreeCAD.Console.PrintWarning("Interactive Tutorials: cannot include %s in %s\n" % (name, self.id))
            return []
        lesson = load(folder, find, depth + 1, seen)
        if lesson is None:
            return []
        group = "%s@%d" % (name, id(lesson))
        steps = []
        if item.get("ask"):
            from .i18n import t
            ask = Step("intro", os.path.join(folder, "images", "%s_intro.png" % lesson.id), None, lesson.short)
            ask.title = lesson.title
            ask.text = (lesson.intro + "\n\n" if lesson.intro else "") + t("include_ask")
            ask.ask = True
            ask.groups = (group,)
            steps.append(ask)
        own = steps + [step for step in lesson.steps if step.lesson is None]  # the question counts as step 1
        for i, step in enumerate(own):
            step.lesson, step.lesson_pos = lesson.short, (i + 1, len(own))
        for step in lesson.steps:
            step.groups = (group,) + step.groups
            steps.append(step)
        return steps

    def _link_questions(self):
        for index, step in enumerate(self.steps):
            if step.ask:
                group = step.groups[0]
                last = max(i for i, s in enumerate(self.steps) if group in s.groups)
                step.skip_to = last + 1


def parse_texts(path):
    """('Tutorial title', 'intro', {key: (step title, text)}) from one language file."""
    title, intro, steps = "", [], {}
    head, lines = None, []  # head: (key, step title) of the step being read

    with open(path, encoding="utf-8") as file:
        for line in file.read().splitlines() + ["## "]:  # the last line closes the last step
            if line.startswith("## "):
                if head:
                    steps[head[0]] = (head[1], "\n".join(lines).strip())
                name, _, step_title = line[3:].partition("|")
                head = (name.strip(), step_title.strip() or name.strip()) if name.strip() else None
                lines = []
            elif line.startswith("# ") and not title and head is None:
                title = line[2:].strip()
            elif head:
                lines.append(line)
            elif title:
                intro.append(line)
    return title, "\n".join(intro).strip(), steps


def load(folder, find=None, depth=0, seen=()):
    """The tutorial in folder, or None if it is not one (or of a newer format)."""
    path = os.path.join(folder, "tutorial.json")
    try:
        with open(path, encoding="utf-8") as file:
            data = json.load(file)
    except (OSError, ValueError):
        return None
    if data.get("format", 1) > FORMAT or not data.get("steps"):
        return None
    return Tutorial(folder, data, find, depth, seen)
