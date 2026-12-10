# SPDX-License-Identifier: LGPL-2.1-or-later
# SPDX-FileCopyrightText: 2026 Daniel Parr
#
# Creator mode: the extra row in the tutorial panel, for the picture of the current step.
#   - take it from FreeCAD's window (button with a delay, or F12 at once): saved under the step's own name (images/<tutorial id>_<key>.png)
#   - or make it elsewhere (a cut-out, an arrow drawn on it): open the folder, copy the file name,
#     save the picture there under that name, then "Reload"
import os

from . import screenshot
from .i18n import t
from .qt import QtCore, QtGui, QtWidgets


SHOT_KEY = "F12"  # Ctrl+Shift+P is FreeCAD's "Send to Python console"


class CreatorBar(QtWidgets.QFrame):
    def __init__(self, session):
        super().__init__()
        self.session = session
        self.setStyleSheet("QFrame{background:#1f3a52; border-radius:4px;} QLabel{color:#d6e8f7;}")
        layout = QtWidgets.QVBoxLayout(self)
        layout.addWidget(QtWidgets.QLabel(t("creator_bar")))

        self.shot = QtWidgets.QPushButton(t("shot_button"))
        self.shot.setToolTip(t("shot_tip"))
        self.shot.clicked.connect(self.take)
        layout.addWidget(self.shot)

        name_row = QtWidgets.QHBoxLayout()
        self.name = QtWidgets.QLineEdit()
        self.name.setReadOnly(True)
        self.name.setToolTip(t("name_tip"))
        copy = QtWidgets.QPushButton(t("copy_button"))
        copy.setToolTip(t("copy_tip"))
        copy.clicked.connect(self.copy_name)
        name_row.addWidget(self.name, 1)
        name_row.addWidget(copy)
        layout.addLayout(name_row)

        file_row = QtWidgets.QHBoxLayout()
        folder = QtWidgets.QPushButton(t("folder_button"))
        folder.setToolTip(t("folder_tip"))
        folder.clicked.connect(self.open_folder)
        reload = QtWidgets.QPushButton(t("reload_button"))
        reload.setToolTip(t("reload_tip"))
        reload.clicked.connect(lambda: self.session.show(keep_status=True))
        file_row.addWidget(folder)
        file_row.addWidget(reload)
        layout.addLayout(file_row)

        self.status = QtWidgets.QLabel()
        self.status.setWordWrap(True)
        layout.addWidget(self.status)

        # the key: a picture at once, drawn by FreeCAD itself (keeps e.g. a sketch's constraint symbols)
        import FreeCADGui
        self.key = QtGui.QShortcut(QtGui.QKeySequence(SHOT_KEY), FreeCADGui.getMainWindow())
        self.key.setContext(QtCore.Qt.ApplicationShortcut)
        self.key.activated.connect(self.take_now)
        self.key.activatedAmbiguously.connect(lambda: self.status.setText(t("shot_key_taken", keys=SHOT_KEY)))
        self.destroyed.connect(self.key.deleteLater)
        self.shot.setToolTip(t("shot_tip") + "\n" + t("shot_key_tip", keys=SHOT_KEY))

    def _path(self):
        return self.session.current_step().image

    def update_step(self, keep_status=False):
        """Called for every step shown (and on "reload picture"): first put pictures saved into the wrong
        tutorial's folder where they belong, then the file name of this step's picture."""
        from . import image_sort
        moved = image_sort.sort()
        path = self._path()
        self.setEnabled(path is not None)  # "image": false in tutorial.json: this step has no picture
        self.name.setText(os.path.basename(path) if path else "–")
        if moved:
            self.status.setText(t("pictures_moved", names=", ".join(name for name, _a, _b in moved)))
        elif not keep_status:
            self.status.clear()

    def copy_name(self):
        if self._path() is None:
            return
        QtWidgets.QApplication.clipboard().setText(self.name.text())
        self.status.setText(t("copied", name=self.name.text()))

    def open_folder(self):
        folder = os.path.dirname(self._path())
        os.makedirs(folder, exist_ok=True)
        QtGui.QDesktopServices.openUrl(QtCore.QUrl.fromLocalFile(folder))

    def take(self):
        if self._path() is None:
            return
        path = self._path()
        if os.path.exists(path):
            answer = QtWidgets.QMessageBox.question(self, t("creator_bar"), t("shot_replace", name=os.path.basename(path)))
            if answer != QtWidgets.QMessageBox.Yes:
                return
        self.status.setText(t("shot_wait", seconds=screenshot.DELAY_MS // 1000))
        panel = self.session.panel
        screenshot.take(path, panel.hide, panel.show, lambda ok: self._done(ok, path))

    def take_now(self):
        """The key: the picture first (nothing may change before), then ask about replacing, then save it
        under the current step's own name in its own lesson's images folder (like the button)."""
        path = self._path()
        if path is None or not self.isVisible():
            return
        pixmap = screenshot.grab_rendered(self.session.panel)
        if os.path.exists(path):
            answer = QtWidgets.QMessageBox.question(self, t("creator_bar"), t("shot_replace", name=os.path.basename(path)))
            if answer != QtWidgets.QMessageBox.Yes:
                return
        try:
            ok = screenshot.save(pixmap, path)
        except Exception:
            ok = False
        self._done(ok, path)

    def _done(self, ok, path):
        relative = os.path.relpath(path, self.session.tutorial.folder).replace("\\", "/")
        self.status.setText(t("shot_saved", name=relative) if ok else t("shot_failed", name=relative))
        if ok:
            self.session.show(keep_status=True)  # reload the step with its new picture
