# SPDX-License-Identifier: LGPL-2.1-or-later
# SPDX-FileCopyrightText: 2026 Daniel Parr
#
# The wider search of the list, used only when the normal search (tutorial_filter.py) finds nothing:
#   1. full text: the step titles and texts of a tutorial and its lessons, in every language it has
#      ("Kreis" finds the sketch tutorial also when FreeCAD is English)
#   2. similar words: one letter more, less or different, for words of 4 letters and more ("Skech", "Kreiss")
# Each hit comes with the place it was found: (step title, a short piece of text around the word).
# The texts are read once when the list opens (index()).
import html
import os
import re

from .tutorial import parse_texts

MARKUP = re.compile(r"\{(?:cmd|key|nav):[A-Za-z0-9_]+\}|[*_`#>\[\]()!]")
WORD = re.compile(r"\w+", re.UNICODE)
MIN_SIMILAR = 4  # shorter words only match exactly: else almost everything would be "similar"
AROUND = 40      # letters of text shown before and after the word found


def _plain(text):
    return " ".join(MARKUP.sub(" ", text).split())


def index(tutorials):
    """{tutorial id: [(step title, plain text)]} of every language file of the tutorial and its lessons."""
    result = {}
    for tutorial in tutorials:
        folders = {tutorial.folder} | {step.folder for step in tutorial.steps if step.folder}
        entries = []
        for folder in sorted(folders):
            texts = os.path.join(folder, "texts")
            for name in sorted(os.listdir(texts)) if os.path.isdir(texts) else ():
                if not name.endswith(".md"):
                    continue
                try:
                    title, intro, steps = parse_texts(os.path.join(texts, name))
                except (OSError, UnicodeDecodeError):
                    continue
                entries.append((title, _plain(intro)))
                entries += [(step_title, _plain(text)) for step_title, text in steps.values()]
        result[tutorial.id] = entries
    return result


def _piece(title, text, start, end):
    """'Step title: … text with the <b>word</b> …' as rich text."""
    left = max(0, start - AROUND)
    right = min(len(text), end + AROUND)
    piece = ("…" if left else "") + html.escape(text[left:start]) + "<b>" + html.escape(text[start:end]) \
        + "</b>" + html.escape(text[end:right]) + ("…" if right < len(text) else "")
    return "„%s“: %s" % (html.escape(title), piece)


def full_text(entries, query):
    """The place of the first word of the query, if every word begins a word somewhere in the tutorial's texts
    (any language; "kreis" finds "Kreis" and "Kreisbogen", "ab" does not find "Aufgabe"); else None."""
    patterns = [re.compile(r"\b" + re.escape(word), re.IGNORECASE) for word in query.split()]
    if not patterns:
        return None
    every = " ".join(title + " " + text for title, text in entries)
    if not all(pattern.search(every) for pattern in patterns):
        return None
    for title, text in entries:
        match = patterns[0].search(text)
        if match:
            return _piece(title, text, match.start(), match.end())
        if patterns[0].search(title):
            return "\u201e%s\u201c" % html.escape(title)
    return None


def _close(a, b):
    """True if a and b differ by at most one letter (one more, less or different)."""
    if a == b:
        return True
    if abs(len(a) - len(b)) > 1:
        return False
    if len(a) > len(b):
        a, b = b, a
    i = 0
    while i < len(a) and a[i] == b[i]:
        i += 1
    return a[i + (len(a) == len(b)):] == b[i + 1:]


def similar(entries, query):
    """Like full_text, but each word of the query may be a word of the texts with one letter wrong."""
    words = [word.lower() for word in query.split()]
    if not words or any(len(word) < MIN_SIMILAR for word in words):
        return None
    found = []
    for word in words:
        place = None
        for title, text in entries:
            for match in WORD.finditer(text):
                if _close(word, match.group().lower()):
                    place = (title, text, match.start(), match.end())
                    break
            if place:
                break
        if place is None:
            return None
        found.append(place)
    return _piece(*found[0])
