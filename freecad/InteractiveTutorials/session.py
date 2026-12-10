# SPDX-License-Identifier: LGPL-2.1-or-later
# SPDX-FileCopyrightText: 2026 Daniel Parr
#
# One running tutorial: its new document, the panel and the current step.
# Back / Next always work, also when a step is not done. Closing the panel (or Finish) ends the tutorial;
# the document stays open and unsaved – saving it is the user's choice, as with any new file.
# Only one tutorial runs at a time: starting another one ends the first.
# In creator mode (Shift+click) the panel has an extra row for the creator (creator_bar.py).
from . import cmd_names, navigation, panel, start_doc
from .doc_watch import DocWatch
from .step_check import StepCheck

_current = None


class Session:
    def __init__(self, tutorial, creator=False):
        self.tutorial = tutorial
        self.index = 0
        self.doc = None
        self.watch = None
        self.ended = False
        self.panel = panel.Panel(self.back, self.next, self.end, self.resume, self.restart)
        self.bar = None
        if creator:
            from .creator_bar import CreatorBar
            from .i18n import t
            self.bar = CreatorBar(self)
            self.panel.add_extra(self.bar, t("panel_title_creator"))
        self.check = StepCheck(self)
        self.panel.show_me.clicked.connect(self.next)
        self.panel.known.clicked.connect(self.skip_lesson)
        self.answered = set()  # questions before a lesson already answered: not asked twice

    def _start_view_ready(self):
        self.check.hold = False
        self.check.step_shown()  # compare with the prepared view from now on

    def start(self):
        self._open_doc()
        self.debug = None
        try:
            from . import debug_log  # developer tool only: not in the public repository, so not shipped
        except ImportError:
            debug_log = None
        if debug_log is not None:
            self.debug = debug_log.start(self)
        panel.show(self.panel)
        self.show()

    def _open_doc(self):
        if self.watch:
            self.watch.stop()
        self.doc = start_doc.open_new(self.tutorial)
        if self.tutorial.start_view:
            self.check.hold = True  # the tutorial is still setting the start view: no step counts as done
            start_doc.set_start_view(self.doc, self.tutorial.start_view, self._start_view_ready)
        self.watch = DocWatch(self.doc.Name, self.on_active, self.on_closed)
        self.panel.set_paused(False)
        self.panel.set_closed(False)
        self.check.set_active(True)
        self.check.done.clear()

    def current_step(self):
        return self.tutorial.steps[self.index]

    def show(self, keep_status=False):
        step = self.current_step()
        if self.bar:
            self.bar.update_step(keep_status)
        last = self.index == len(self.tutorial.steps) - 1
        text = navigation.fill(cmd_names.fill(step.text))
        self.panel.show_step(self.header(step), self.index, step.title, text, step.image, last, step.ask)
        if not keep_status:
            # Next waits for the step's check; creator mode can always go on.
            self.panel.set_waiting(bool(step.check) and self.bar is None)
            self.check.step_shown()

    def header(self, step):
        """Where am I: "Sketch 5/11"; inside an included lesson only that lesson, "Controls 2/6".
        Each lesson counts its own steps."""
        name = step.lesson or self.tutorial.short
        i, n = step.lesson_pos or (self.index + 1, len(self.tutorial.steps))
        return "%s %d/%d" % (name, i, n)

    def back(self):
        if self.index > 0:
            self.index -= 1
            self.show()

    def next(self):
        if self.index < len(self.tutorial.steps) - 1:
            if self.current_step().ask:
                self.answered.add(self.index)
            self.index += 1
            step = self.current_step()
            if step.ask and self.index in self.answered and step.skip_to is not None and step.skip_to < len(self.tutorial.steps):
                self.index = step.skip_to  # gone back and forward again: the lesson was already answered
            self.show()
        else:
            self.panel.close()  # Finish (closeEvent ends the session)

    def skip_lesson(self):
        """'I know this': on to the first step after the included lesson."""
        step = self.current_step()
        self.answered.add(self.index)
        if step.skip_to is None or step.skip_to >= len(self.tutorial.steps):
            self.panel.close()
            return
        self.index = step.skip_to
        self.show()

    def on_active(self, is_tutorial_doc):
        self.panel.set_paused(not is_tutorial_doc)
        self.check.set_active(is_tutorial_doc)

    def on_closed(self):
        self.check.set_active(False)
        self.panel.set_paused(False)
        self.panel.set_closed(True)

    def resume(self):
        start_doc.bring_to_front(self.doc.Name)

    def restart(self):
        self.index = 0
        self._open_doc()
        self.show()

    def end(self):
        global _current
        if self.ended:
            return
        self.ended = True
        self.check.stop()
        if getattr(self, "debug", None):
            self.debug.stop()
        if self.watch:
            self.watch.stop()
        if _current is self:
            _current = None


def run(tutorial, creator=False):
    global _current
    if _current is not None:
        _current.panel.close()
    _current = Session(tutorial, creator)
    _current.start()
