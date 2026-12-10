# SPDX-License-Identifier: LGPL-2.1-or-later
# SPDX-FileCopyrightText: 2026 Daniel Parr
#
# The picture of a step: fitted to the panel's width; a click shows it large, another click makes it small again.
# A missing picture gets a placeholder with the step's title (pictures are recorded later).
import os

from .i18n import t
from .qt import QtCore, QtGui, QtWidgets


def placeholder(title):
    pixmap = QtGui.QPixmap(800, 450)
    pixmap.fill(QtGui.QColor("#3a3f47"))
    painter = QtGui.QPainter(pixmap)
    painter.setPen(QtGui.QColor("#c8ccd2"))
    font = painter.font()
    font.setPixelSize(40)
    painter.setFont(font)
    painter.drawText(pixmap.rect(), QtCore.Qt.AlignCenter | QtCore.Qt.TextWordWrap,
                     "%s\n\n%s" % (t("image_missing"), title))
    painter.end()
    return pixmap


class Large(QtWidgets.QDialog):
    """The picture large; a click anywhere closes it."""

    def __init__(self, pixmap, parent):
        super().__init__(parent, QtCore.Qt.FramelessWindowHint | QtCore.Qt.Dialog)
        screen = (parent.screen() if parent else QtWidgets.QApplication.primaryScreen()).availableGeometry()
        shown = pixmap.scaled(int(screen.width() * 0.9), int(screen.height() * 0.9),
                              QtCore.Qt.KeepAspectRatio, QtCore.Qt.SmoothTransformation)
        label = QtWidgets.QLabel()
        label.setPixmap(shown)
        label.setToolTip(t("image_close_tip"))
        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(label)
        self.resize(shown.size())

    def mousePressEvent(self, event):
        self.accept()


class ImageView(QtWidgets.QLabel):
    def __init__(self):
        super().__init__()
        self._pixmap = None
        self.setAlignment(QtCore.Qt.AlignCenter)
        self.setCursor(QtCore.Qt.PointingHandCursor)
        self.setToolTip(t("image_tip"))
        self.setSizePolicy(QtWidgets.QSizePolicy.Ignored, QtWidgets.QSizePolicy.Fixed)

    def show_image(self, path, title):
        self.setVisible(path is not None)  # None: the step has no picture at all
        if path is None:
            self._pixmap = None
            return
        self._pixmap = QtGui.QPixmap(path) if path and os.path.exists(path) else QtGui.QPixmap()
        if self._pixmap.isNull():
            self._pixmap = placeholder(title)
        self._fit()

    def _fit(self):
        if not self._pixmap:
            return
        width = max(100, self.width())
        # a tall picture would push the text far down: at most 3/4 of the width high
        shown = self._pixmap.scaled(width, int(width * 0.75), QtCore.Qt.KeepAspectRatio, QtCore.Qt.SmoothTransformation)
        self._fitted = width
        self.setPixmap(shown)
        self.setFixedHeight(shown.height())

    def resizeEvent(self, event):
        super().resizeEvent(event)
        # Refit only for a real change of width. A small one may come from the panel's scrollbar, which
        # appears and disappears because of the picture's own height: refitting for it never ends
        # (that crashed FreeCAD). Later, outside this event, so it can never call itself.
        if abs(event.size().width() - getattr(self, "_fitted", 0)) > 40:
            QtCore.QTimer.singleShot(0, self._fit)

    def mousePressEvent(self, event):
        if self._pixmap:
            Large(self._pixmap, self.window()).exec()
