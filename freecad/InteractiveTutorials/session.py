# SPDX-License-Identifier: LGPL-2.1-or-later
# SPDX-FileCopyrightText: 2026 Daniel Parr
#
# One running tutorial: its new document, the panel and the current step.
# Back / Next always work, also when a step is not done. Closing the panel (or Finish) ends the tutorial;
# the document stays open and unsaved – saving it is the user's choice, as with any new file.
# Only one tutorial runs at a time: starting another one ends the first.
# In creator mode (Shift+click) the panel has an extra row for the creator (creator_bar.py).
# "Save and exit" keeps the document and the step; the next start can go on there (save_resume.py).
from . import cmd_icons, cmd_names, navigation, panel, start_doc
from .tutorial import pictures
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
        self.panel.set_creator(creator)
        self.bar = None
        if creator:
            from . import step_store
            step_store.intro_slot(tutorial)  # step 0: the introduction, or its empty place
            from .creator_bar import CreatorBar
            from .i18n import t
            self.bar = CreatorBar(self)
            self.panel.add_extra(self.bar, t("panel_title_creator"))
        self.check = StepCheck(self)
        self.panel.show_me.clicked.connect(self.next)
        self.panel.report.clicked.connect(self.report)
        if creator:  # the creator's "Check tutorial" in the place of "Save and exit" (only for users)
            from .i18n import t
            from .record_row import show_problems
            from . import ui_icons
            self.panel.save_exit.setText(t("check_button"))
            self.panel.save_exit.setIcon(ui_icons.get("check"))  # not the disk and exit sign of users
            self.panel.apply_font()  # icon size for a button with text
            self.panel.save_exit.setToolTip(t("check_tip"))
            self.panel.save_exit.clicked.connect(lambda: show_problems(self.panel, self.tutorial))
        else:
            self.panel.save_exit.clicked.connect(self.save_and_exit)
        self.panel.known.clicked.connect(self.skip_lesson)
        self.answered = set()  # questions before a lesson already answered: not asked twice

    def _start_view_ready(self):
        self.check.hold = False
        self.check.step_shown()  # compare with the prepared view from now on

    def start(self, point=None):
        """point: a saved state to go on with (save_resume.py), else a new start."""
        if point:
            from . import save_resume
            self._open_doc(save_resume.open_saved(self.tutorial))
            self.index = point["step"]
            self.answered = set(point.get("answered", []))
            self.check.hold = True  # the view and the edit are set back first: that is no step done
            save_resume.restore(self.doc, point, self._start_view_ready)
        else:
            self._open_doc()
        self.debug = None
        try:
            from . import debug_log  # developer tool only: not in the public repository, so not shipped
        except ImportError:
            debug_log = None
        if debug_log is not None:
            self.debug = debug_log.start(self)
            self.panel.debug = self.debug  # the panel writes its widths (layout problems)
        from . import tutorial_info
        self.panel.set_icon(tutorial_info.icon(self.tutorial))
        panel.show(self.panel)
        self.show()

    def _open_doc(self, doc=None):
        if self.watch:
            self.watch.stop()
        self.doc = doc or start_doc.open_new(self.tutorial)
        if self.tutorial.start_view and doc is None:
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
        text = navigation.fill(cmd_names.fill(cmd_icons.mark(step.text)))
        self.panel.show_step(self.header(step), self.index, step.title, text, pictures(step), last, step.ask,
                             step.image_width)
        if getattr(self, "debug", None) and ("{cmd:" in step.text or "{key:" in step.text):
            try:
                self.debug.write("icons", cmd_icons.report(text, self.panel.text))
            except Exception as error:
                self.debug.write("icons", "report failed: %s" % error)
        self._progress_and_following(last)
        if not keep_status:
            # Next waits for the step's check; creator mode can always go on.
            self.panel.set_waiting(bool(step.check) and self.bar is None)
            self.check.step_shown()
        if step.ask:
            self._lesson_note(step)

    def _progress_and_following(self, last):
        """Note how far the user got (not in creator mode); at the last step offer what builds on this one."""
        from . import catalog, progress, tutorial_filter, tutorial_info
        if self.bar is None:
            progress.step_reached(self.tutorial.id, self.index, len(self.tutorial.steps))
            step = self.current_step()
            if step.lesson_pos and step.groups and not step.ask:  # an included lesson counts on its own, too
                i, n = step.lesson_pos
                progress.step_reached(_lesson_id(step), i - 1, n)
        entries = []
        if last:
            for other in tutorial_filter.children(catalog.tutorials(), self.tutorial.id):
                entries.append((other.title, tutorial_info.icon(other),
                                lambda checked=False, other=other: self.start_other(other)))
        self.panel.set_following(entries)

    def _lesson_note(self, step):
        """On the question before a lesson: how far the user got in it before (finished / step 3 of 5)."""
        from . import progress
        from .i18n import t
        state = progress.state(_lesson_id(step))
        if state == "done":
            self.panel.set_hint(t("ask_lesson_done"), "done")
        elif state:
            self.panel.set_hint(t("ask_lesson_started", n=state[0], total=state[1]), "info")

    def start_other(self, other):
        self._finished()
        run(other, self.bar is not None)  # ends this one; the document stays open

    def _finished(self):
        if self.bar is None:
            from . import progress, save_resume
            progress.finished(self.tutorial.id, len(self.tutorial.steps))
            save_resume.forget(self.tutorial.id)

    def save_and_exit(self):
        from . import save_resume
        if save_resume.save(self):
            self.panel.close()  # ends the tutorial; the document stays open

    def report(self):
        from . import report_dialog
        report_dialog.show(self.tutorial, self.current_step(), self.index)  # the user posts it in the forum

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
        step = self.current_step()
        if self.bar is None and step.lesson_pos and step.groups and not step.ask \
                and step.lesson_pos[0] == step.lesson_pos[1]:  # the lesson's last step: the lesson is done
            from . import progress
            progress.finished(_lesson_id(step), step.lesson_pos[1])
        if self.index < len(self.tutorial.steps) - 1:
            if self.current_step().ask:
                self.answered.add(self.index)
            self.index += 1
            step = self.current_step()
            if step.ask and self.index in self.answered and step.skip_to is not None and step.skip_to < len(self.tutorial.steps):
                self.index = step.skip_to  # gone back and forward again: the lesson was already answered
            self.show()
        else:
            self._finished()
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


def _lesson_id(step):
    """The id of the innermost included lesson the step belongs to (groups are "id@place", outer first)."""
    return step.groups[-1].split("@", 1)[0]


def run(tutorial, creator=False, point=None):
    global _current
    if not tutorial.steps and not creator:  # a new tutorial nobody has recorded steps for yet
        from .i18n import t
        from .qt import QtWidgets
        QtWidgets.QMessageBox.information(None, tutorial.title, t("no_steps"))
        return
    if _current is not None:
        _current.panel.close()
    _current = Session(tutorial, creator)
    _current.start(point)
