# SPDX-License-Identifier: LGPL-2.1-or-later
# SPDX-FileCopyrightText: 2026 Daniel Parr
#
# The list of tutorials: filter by workbench, search, order.
#   - workbench: a tutorial's "topics" (else its start workbench); shown by the name FreeCAD gives it
#   - search: every word must be found in the title, short title, intro (the user's language) or the tags;
#     else a command the tutorial uses (in a step text or a check, lessons included) is searched: its name as
#     FreeCAD shows it, its own name, or its shortcut typed without commas ("vf" finds "Fit all (V, F)"),
#     the user's own shortcut as well as FreeCAD's default one (cmd_names.default_shortcut)
#   - order: tutorials to start directly first, then lessons (included somewhere else), each by title
import re

from .i18n import t

ALL = ""
COMMAND = re.compile(r"\{(?:cmd|key):([A-Za-z0-9_]+)\}")


def workbench_title(name):
    """'PartDesignWorkbench' -> 'Part Design' (as FreeCAD shows it), else the name without 'Workbench'."""
    try:
        import FreeCADGui
        return FreeCADGui.getWorkbench(name).MenuText
    except Exception:
        return name[:-len("Workbench")] if name.endswith("Workbench") else name


def lesson_ids(tutorials):
    """Ids of the tutorials that some tutorial includes as a lesson."""
    found = set()
    for tutorial in tutorials:
        for step in tutorial.steps:
            for group in step.groups:
                found.add(group.split("@", 1)[0])
    return found


def workbenches(tutorials):
    """[(name, title)] of all workbenches the tutorials are about, sorted by title."""
    names = {name for tutorial in tutorials for name in tutorial.topics}
    return sorted(((name, workbench_title(name)) for name in names), key=lambda item: item[1].lower())


def matches(tutorial, query, workbench=ALL):
    if workbench and workbench not in tutorial.topics:
        return False
    text = " ".join([tutorial.title, tutorial.short, tutorial.intro, " ".join(tutorial.tags),
                     " ".join(workbench_title(name) for name in tutorial.topics)]).lower()
    return all(word in text for word in query.lower().split())


def _check_commands(check, found):
    """Command names in a check (its "cmd" values, also inside "any" / "avoid" and the like)."""
    if isinstance(check, dict):
        for key, value in check.items():
            if key == "cmd" and isinstance(value, str):
                found.add(value)
            else:
                _check_commands(value, found)
    elif isinstance(check, list):
        for value in check:
            _check_commands(value, found)


def commands_of(tutorial):
    """The command names a tutorial uses, sorted."""
    found = set()
    for step in tutorial.steps:
        found.update(COMMAND.findall(step.text or ""))
        _check_commands(step.check, found)
    return sorted(found)


def command_index(tutorials):
    """{tutorial id: [(command, label, words, keys)]}, read once when the list opens: label as FreeCAD shows
    the command ("Fit all (V, F)", with the default keys too if the user set other ones), words to search in,
    keys = the shortcuts without commas, the user's and the default one ({"vf"})."""
    from . import cmd_names
    index, known = {}, {}
    for tutorial in tutorials:
        entries = []
        for name in commands_of(tutorial):
            if name not in known:
                text = cmd_names.menu_text(name) or name
                other = cmd_names.other_name(name, text)  # e.g. "Fase" while FreeCAD runs in English
                own = cmd_names.shortcut(name) or ""
                default = cmd_names.default_shortcut(name)
                if default and own and own != default:
                    label = text + " (%s)" % t("keys_default_own", default=default, own=own)
                elif default and not own:
                    label = text + " (%s)" % t("keys_default", default=default)
                else:
                    label = text + (" (%s)" % own if own else "")
                if other:
                    label = "%s \u2013 %s" % (label, other)
                compact = {"".join(ch for ch in keys.lower() if ch.isalnum()) for keys in (own, default) if keys}
                every = " ".join(cmd_names.translations(name))  # all languages read in ("Fase")
                known[name] = (name, label, (text + " " + other + " " + every + " " + name).lower(), compact)
            entries.append(known[name])
        index[tutorial.id] = entries
    return index


def command_hit(entries, query):
    """The first command in entries that the query finds, (command, label), or None."""
    words = query.lower().split()
    if not words:
        return None
    compact = "".join(ch for ch in query.lower() if ch.isalnum())
    for name, label, text, keys in entries:
        if compact in keys or all(word in text for word in words):
            from . import cmd_names
            found = cmd_names.matched_name(name, cmd_names.menu_text(name), query)
            return name, label + (" (%s)" % found if found and found.lower() not in label.lower() else "")
    return None


def ordered(tutorials, lessons):
    return sorted(tutorials, key=lambda tutorial: (tutorial.id in lessons, tutorial.title.lower()))


def children(tutorials, tutorial_id):
    """The tutorials that build directly on this one ("after"), by title."""
    return sorted((other for other in tutorials if other.after == tutorial_id and other.id != tutorial_id),
                  key=lambda other: other.title.lower())


def descendants(tutorials, tutorial_id):
    """Ids of all tutorials that build on this one, also further down."""
    found, todo = set(), [tutorial_id]
    while todo:
        for other in children(tutorials, todo.pop()):
            if other.id not in found:
                found.add(other.id)
                todo.append(other.id)
    return found


def tree(tutorials, lessons):
    """[(tutorial, depth)] in list order: each tutorial below the one it builds on, indented one more.
    A tutorial whose "after" is unknown (or a loop) stands at the top."""
    ids = {tutorial.id for tutorial in tutorials}
    result, seen = [], set()

    def add(tutorial, depth):
        if tutorial.id in seen:
            return
        seen.add(tutorial.id)
        result.append((tutorial, depth))
        for child in children(tutorials, tutorial.id):
            add(child, depth + 1)

    for tutorial in ordered(tutorials, lessons):
        if not tutorial.after or tutorial.after not in ids or tutorial.after == tutorial.id:
            add(tutorial, 0)
    for tutorial in ordered(tutorials, lessons):  # left over: part of a loop
        add(tutorial, 0)
    return result


def shown(rows, keep):
    """The rows to show for a filter: [(tutorial, depth, matches)]. A matching tutorial keeps the ones it
    builds on (shown dimmed), so the way to it stays visible."""
    result = []
    for i, (tutorial, depth) in enumerate(rows):
        if keep(tutorial):
            path, need = [], depth
            for before, before_depth in reversed(rows[:i]):
                if before_depth < need:
                    path.insert(0, before)
                    need = before_depth
            for before in path:
                if not any(row[0] is before for row in result):
                    result.append((before, [d for t2, d in rows if t2 is before][0], False))
            result.append((tutorial, depth, True))
    return result
