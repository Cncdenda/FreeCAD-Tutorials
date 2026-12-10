# SPDX-License-Identifier: LGPL-2.1-or-later
# SPDX-FileCopyrightText: 2026 Daniel Parr
#
# Looks at the current step's check a few times a second and moves on by itself when the step is done.
#   - A step is only "done" when it changes from not done to done while it is shown: going Back to a step
#     that is already done shows a tick, but does not jump forward again.
#   - A hint shows only when it stays the same for a moment (not while the user is still typing a value).
#   - Paused (another document active) or closed: nothing is checked.
#   - Creator mode: shows the tick, but does not move on – there is time to take the picture.
#   - Until a step is done, Next is off (user mode); a small "Skip" stays, in case a check does not see it.
#   - Steps that were done stay watched: if one is lost again (the body deleted, the sketch cancelled),
#     the tutorial goes back to that step with a note. Skipped steps and view steps are not watched.
# Polling instead of observers: it also sees what observers do not report (edit mode, open task dialogs),
# and it costs nothing worth mentioning (a few objects of one small document).
import FreeCAD

from . import checks
from .i18n import t
from .qt import QtCore

INTERVAL_MS = 400
ADVANCE_MS = 900   # time to see the tick before the next step
HINT_POLLS = 4     # a hint must stay this many polls (about 1.5 s)
BACK_POLLS = 3     # a done step must be lost this many polls before going back (not for a moment's recompute)


class StepCheck:
    def __init__(self, session):
        self.session = session
        self.timer = QtCore.QTimer()
        self.timer.setInterval(INTERVAL_MS)
        self.timer.timeout.connect(self.poll)
        self.active = True
        self.done = set()   # indexes of steps that were done in this session
        self.last = None    # (done, hint) of the last check, for the debug log
        self.body_count = 0
        self.carry = None   # object names when the last step was done, for the next step
        self.lost = (None, 0)
        self.hold = False   # True while the tutorial itself sets the start view: nothing counts then
        self.shown_at = 0   # counts step_shown calls, so an advance planned before a reset is dropped
        self._reset()

    def _reset(self):
        self.first = True
        self.armed = False
        self.hint = ""
        self.hint_count = 0
        self.reported = False
        self.state = {}
        if self.carry is not None:
            # objects as they were when the step before was done: something wrong made in the moment
            # between "Done!" and this step appearing still counts as made in this step
            self.state["before"] = self.carry
            self.carry = None
        self.sticky = ""  # a note that stays until the step is done (went back)

    def step_shown(self):
        self.shown_at += 1
        self._reset()
        self.timer.start()
        self.poll()

    def set_active(self, active):
        self.active = active

    def stop(self):
        self.timer.stop()

    def _lost_step(self):
        """The first done step before the current one that is no longer true, or None."""
        s = self.session
        for index in sorted(self.done):
            if index >= s.index:
                break
            check = s.tutorial.steps[index].check
            if not check or check.get("type", "").startswith("view_"):
                continue
            ok, _ = checks.evaluate(check, s.doc, {"relaxed": True})
            if not ok:
                return index
        return None

    def _go_back(self):
        """True if the tutorial went back to a lost step."""
        try:
            index = self._lost_step()
        except Exception as error:
            if not self.reported:
                self.reported = True
                FreeCAD.Console.PrintWarning("Interactive Tutorials: watching done steps: %s\n" % error)
            return False
        if index is not None and index != self.lost[0]:
            FreeCAD.Console.PrintMessage("Interactive Tutorials: step %d no longer done\n" % (index + 1))
        count = self.lost[1] + 1 if index is not None and index == self.lost[0] else 1
        self.lost = (index, count)
        if index is None or count < BACK_POLLS:
            return False
        s = self.session
        self.done = {i for i in self.done if i < index}
        self.lost = (None, 0)
        s.index = index
        s.show()
        self.sticky = t("went_back")
        s.panel.set_hint(self.sticky, "hint")
        return True

    def _renew_body(self, body_step):
        """An empty body FreeCAD cannot use (inactive, or after a cancelled wrong command): remove it and go back to
        the step that makes the body, so the new one is active. Only in the tutorial's own document."""
        s = self.session
        body = checks.body_to_renew(s.doc, self.state)
        self.body_count = self.body_count + 1 if body is not None else 0
        if body is None or self.body_count < BACK_POLLS:
            return False
        self.body_count = 0
        s.doc.openTransaction("Tutorial: remove inactive body")
        body.removeObjectsFromDocument()
        s.doc.removeObject(body.Name)
        s.doc.commitTransaction()
        s.doc.recompute()
        keys = [step.key for step in s.tutorial.steps]
        index = keys.index(body_step) if body_step in keys else s.index
        self.done = {i for i in self.done if i < index}
        self.lost = (None, 0)
        s.index = index
        s.show()
        self.sticky = t("body_renewed")
        s.panel.set_hint(self.sticky, "hint")
        return True

    def poll(self):
        s = self.session
        if not self.active or self.hold or s.doc is None or s.ended:
            return
        if self._go_back():
            return
        step = s.current_step()
        if not step.check:
            return
        if step.check.get("inactive_body") and self._renew_body(step.check["inactive_body"]):
            return
        try:
            done, hint = checks.evaluate(step.check, s.doc, self.state)
            self.last = (done, hint[:60])
        except Exception as error:
            if not self.reported:
                self.reported = True
                FreeCAD.Console.PrintWarning("Interactive Tutorials: check of step %s: %s\n" % (step.key, error))
            return
        if self.first:
            self.first = False
            self.armed = not done
            if done:
                self.done.add(s.index)
                s.panel.set_waiting(False)
                s.panel.set_hint(t("check_already"), "done")
                return
        if done:
            if self.armed:
                self.armed = False
                self._reached()
            return
        self.armed = True  # undone again (Ctrl+Z): doing it once more moves on
        self._show_hint(hint)

    def _show_hint(self, hint):
        if hint == self.hint:
            self.hint_count += 1
        else:
            self.hint, self.hint_count = hint, 1
        if not hint:
            if self.sticky:
                self.session.panel.set_hint(self.sticky, "hint")
            else:
                self.session.panel.set_hint("")
        elif self.hint_count == HINT_POLLS:
            self.session.panel.set_hint(hint, "hint")

    def _reached(self):
        s = self.session
        self.done.add(s.index)
        self.carry = {obj.Name for obj in s.doc.Objects}
        self.sticky = ""
        s.panel.set_waiting(False)
        if s.bar is not None:
            s.panel.set_hint(t("check_done_creator"), "done")
            return
        s.panel.set_hint(t("check_done"), "done")
        index, shown = s.index, self.shown_at
        QtCore.QTimer.singleShot(ADVANCE_MS, lambda: index == s.index and shown == self.shown_at
                                 and not self.hold and not s.ended and s.next())
