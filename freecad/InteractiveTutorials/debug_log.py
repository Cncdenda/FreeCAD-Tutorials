# SPDX-License-Identifier: LGPL-2.1-or-later
# SPDX-FileCopyrightText: 2026 Daniel Parr
#
# Debug log while a tutorial runs, so a problem can be found without describing it:
#   <FreeCAD user data>/InteractiveTutorials/debug.log   (the run before: debug.1.log)
# It writes
#   - the state a few times a second, but only what changed: step, check result, hint, done steps,
#     open task dialog, edit mode, active body, selection, objects of the tutorial document
#   - events: objects made / deleted / changed, undo, redo, the active document
#   - every menu or toolbar command clicked (FreeCAD's QActions)
# DEVELOPER TOOL ONLY: this file is left out of the public repository (and so of the Addon Manager and the
# ZIP); session.py runs without it. Switch off locally: parameter
# "User parameter:BaseApp/Preferences/Mod/InteractiveTutorials" / DebugLog = false.
# Only the tutorial's document is described; nothing leaves the computer.
import datetime
import os
import traceback

import FreeCAD
import FreeCADGui

from .qt import QtCore, QtGui, QtWidgets

PARAMS = "User parameter:BaseApp/Preferences/Mod/InteractiveTutorials"
INTERVAL_MS = 300
SCAN_MS = 2000


def folder():
    return os.path.join(FreeCAD.getUserAppDataDir(), "InteractiveTutorials")


def enabled():
    return FreeCAD.ParamGet(PARAMS).GetBool("DebugLog", True)


def _safe(function, default="?"):
    try:
        return function()
    except Exception as error:
        return "%s! %s" % (default, error)


class DocEvents:
    """App document observer: what happens to objects, undo and redo."""

    def __init__(self, log):
        self.log = log

    def _ours(self, doc):
        return self.log.session.doc is not None and doc.Name == self.log.session.doc.Name

    def slotCreatedObject(self, obj):
        if self._ours(obj.Document):
            self.log.write("event", "created %s (%s)" % (obj.Name, obj.TypeId))

    def slotDeletedObject(self, obj):
        if self._ours(obj.Document):
            self.log.write("event", "deleted %s (%s)" % (obj.Name, obj.TypeId))

    def slotChangedObject(self, obj, prop):
        if self._ours(obj.Document) and prop in ("AttachmentSupport", "Support", "MapMode", "Constraints",
                                                 "Geometry", "Length", "Group", "Profile"):
            self.log.write("event", "changed %s.%s" % (obj.Name, prop))

    def slotUndoDocument(self, doc):
        if self._ours(doc):
            self.log.write("event", "UNDO")

    def slotRedoDocument(self, doc):
        if self._ours(doc):
            self.log.write("event", "REDO")

    def slotActivateDocument(self, doc):
        self.log.write("event", "active document %s" % doc.Name)


class DebugLog:
    def __init__(self, session):
        self.session = session
        os.makedirs(folder(), exist_ok=True)
        path = os.path.join(folder(), "debug.log")
        if os.path.exists(path):
            os.replace(path, os.path.join(folder(), "debug.1.log"))
        self.path = path
        self.file = open(path, "w", encoding="utf-8")
        try:  # if FreeCAD crashes, Python writes where it was into the log
            import faulthandler
            faulthandler.enable(file=self.file, all_threads=False)
        except Exception:
            pass
        self.last = {}
        self.actions = set()
        self.events = DocEvents(self)
        FreeCAD.addDocumentObserver(self.events)
        self.timer = QtCore.QTimer()
        self.timer.setInterval(INTERVAL_MS)
        self.timer.timeout.connect(self.snapshot)
        self.scan_timer = QtCore.QTimer()
        self.scan_timer.setInterval(SCAN_MS)
        self.scan_timer.timeout.connect(self.scan_actions)
        self.write("start", "tutorial %s, FreeCAD %s, language %s, navigation %s" % (
            session.tutorial.id, ".".join(FreeCAD.Version()[:3]),
            _safe(lambda: FreeCAD.ParamGet("User parameter:BaseApp/Preferences/General").GetString("Language")),
            _safe(lambda: FreeCADGui.activeView().getNavigationType())))
        self.write("start", "steps: " + " ".join("%d:%s" % (i + 1, s.key) for i, s in enumerate(session.tutorial.steps)))
        self.timer.start()
        self.scan_timer.start()
        self.scan_actions()
        FreeCAD.Console.PrintMessage("Interactive Tutorials: debug log %s\n" % path)

    def write(self, kind, text):
        if self.file.closed:
            return
        time = datetime.datetime.now().strftime("%H:%M:%S.%f")[:-3]
        self.file.write("%s %-6s %s\n" % (time, kind, text))
        self.file.flush()

    # --- commands clicked ---------------------------------------------------------------------------
    def scan_actions(self):
        """Connect to every QAction (menus, toolbars); new ones come with a workbench switch."""
        try:
            action_type = getattr(QtGui, "QAction", None) or QtWidgets.QAction  # Qt 6 / Qt 5
            for action in FreeCADGui.getMainWindow().findChildren(action_type):
                key = id(action)
                if key in self.actions:
                    continue
                self.actions.add(key)
                action.triggered.connect(lambda checked=False, a=action: self._triggered(a))
        except Exception as error:
            self.write("error", "scan actions: %s" % error)

    def _triggered(self, action):
        name = _safe(action.objectName, "")
        text = _safe(action.text, "").replace("&", "")
        self.write("cmd", "%s  \"%s\"" % (name, text))

    # --- state ---------------------------------------------------------------------------------------
    def state(self):
        s = self.session
        doc = s.doc
        st = {}
        step = s.current_step()
        st["step"] = "%d/%d %s%s" % (s.index + 1, len(s.tutorial.steps), step.key, " (ask)" if step.ask else "")
        st["check"] = str(step.check) if step.check else "-"
        check = getattr(s, "check", None)
        if check is not None:
            st["result"] = repr(getattr(check, "last", None))
            st["done"] = ",".join(s.tutorial.steps[i].key for i in sorted(check.done))
            st["watch"] = "lost=%s body_count=%s active=%s" % (check.lost, check.body_count, check.active)
        st["active doc"] = _safe(lambda: FreeCAD.ActiveDocument.Name if FreeCAD.ActiveDocument else None)
        st["dialog"] = _safe(lambda: FreeCADGui.Control.activeDialog())
        st["task"] = _safe(lambda: type(FreeCADGui.Control.activeTaskDialog()).__name__)
        if doc is None or doc.Name not in FreeCAD.listDocuments():
            st["doc"] = "closed"
            return st
        gui = FreeCADGui.getDocument(doc.Name)
        st["in edit"] = _safe(lambda: gui.getInEdit().Object.Name if gui.getInEdit() else None)
        view = _safe(lambda: gui.activeView())
        st["active body"] = _safe(lambda: repr(view.getActiveObject("pdbody")))
        st["leave sketch"] = _safe(lambda: FreeCADGui.Command.get("Sketcher_LeaveSketch").isActive())
        st["selection"] = _safe(lambda: ",".join("%s%s" % (x.ObjectName, list(x.SubElementNames) or "")
                                                 for x in FreeCADGui.Selection.getSelectionEx(doc.Name)))
        objects = []
        for obj in doc.Objects:
            text = "%s(%s)" % (obj.Name, obj.TypeId)
            if obj.TypeId == "Sketcher::SketchObject":
                support = getattr(obj, "AttachmentSupport", None) or []
                text += " on=%s geo=%d con=%d" % ([x[0].Name for x in support if x and x[0]],
                                                   len(obj.Geometry), len(obj.Constraints))
            if obj.TypeId == "PartDesign::Body":
                text += " group=%s" % [o.Name for o in obj.Group]
            objects.append(text)
        st["objects"] = " ".join(objects)
        st["camera"] = _safe(lambda: self._camera(doc))
        return st

    def _camera(self, doc):
        """The camera, and for view steps how far it turned / moved / zoomed since the step began."""
        from . import camera
        now = camera.read(doc)
        if now is None:
            return "none"
        text = "type=%s scale=%.1f" % (_safe(lambda: FreeCADGui.getDocument(doc.Name).activeView().getCameraType()),
                                         now["scale"])
        check = getattr(self.session, "check", None)
        start = check.state.get("start") if check is not None else None
        if start:
            text += " turned=%.1fdeg moved=%.2f zoom=%.2f" % (camera.turned(start, now), camera.moved(start, now),
                                                                camera.zoomed(start, now))
        return text

    def snapshot(self):
        if self.session.ended:
            return
        try:
            now = self.state()
        except Exception:
            self.write("error", traceback.format_exc().replace("\n", " | "))
            return
        for key, value in now.items():
            if self.last.get(key) != value:
                self.write("state", "%s = %s" % (key, value))
        self.last = now

    def stop(self):
        self.timer.stop()
        self.scan_timer.stop()
        try:
            FreeCAD.removeDocumentObserver(self.events)
        except Exception:
            pass
        self.write("end", "tutorial ended")
        try:
            import faulthandler
            faulthandler.disable()  # before the file closes
        except Exception:
            pass
        self.file.close()


def start(session):
    """The log for this session, or None (switched off or not possible)."""
    if not enabled():
        return None
    try:
        return DebugLog(session)
    except Exception as error:
        FreeCAD.Console.PrintWarning("Interactive Tutorials: no debug log: %s\n" % error)
        return None


# --- every error of the addon, also outside a tutorial (buttons, menus, dialogs) -----------------------------
# Python errors in a Qt click only go to FreeCAD's report view. This hook (put in at the start of FreeCAD by
# init_gui.py) writes each error whose traceback passes through this addon into
#   <FreeCAD user data>/InteractiveTutorials/error.log   (time, what was running, the whole traceback)
# and into the running tutorial's debug.log; then FreeCAD's own handling goes on as before.
ERROR_LOG_MAX = 500 * 1024  # bigger: the old one becomes error.1.log
_hooked = False


def error_log_path():
    return os.path.join(folder(), "error.log")


def write_error(text, where=""):
    """Append an error to error.log (and to the running tutorial's debug.log)."""
    running = None
    try:
        os.makedirs(folder(), exist_ok=True)
        path = error_log_path()
        if os.path.exists(path) and os.path.getsize(path) > ERROR_LOG_MAX:
            os.replace(path, os.path.join(folder(), "error.1.log"))
        stamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        version = ".".join(str(part) for part in FreeCAD.Version()[:3])
        try:
            from . import session
            running = session._current
            state = "tutorial %s, step %d, %s mode" % (
                running.tutorial.id, running.index + 1, "creator" if running.bar is not None else "user") \
                if running is not None else "no tutorial running"
        except Exception:
            state = "?"
        with open(path, "a", encoding="utf-8") as file:
            file.write("=== %s  FreeCAD %s  %s%s\n%s\n" % (stamp, version, state, "  " + where if where else "",
                                                          text.rstrip()))
        if running is not None and getattr(running, "debug", None):
            running.debug.write("ERROR", text.strip().splitlines()[-1])
    except Exception:
        pass  # the log must never cause an error itself


def install_error_hook():
    """Put the hook in front of sys.excepthook (once). Only errors that pass through this addon are written."""
    global _hooked
    if _hooked or not enabled():
        return
    import sys
    previous = sys.excepthook

    def hook(kind, value, tb):
        text = "".join(traceback.format_exception(kind, value, tb))
        if "InteractiveTutorials" in text:
            write_error(text)
        previous(kind, value, tb)
    sys.excepthook = hook
    _hooked = True
