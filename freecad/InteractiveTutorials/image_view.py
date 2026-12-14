# SPDX-License-Identifier: LGPL-2.1-or-later
# SPDX-FileCopyrightText: 2026 Daniel Parr
#
# The picture of a step: fitted to the panel's width; a click shows it large, another click makes it small again.
# A missing picture gets a placeholder with the step's title (pictures are recorded later).
# Several pictures (e.g. the closed list, then the open one) are shown one below the other, with an arrow between.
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


ARROW = 90  # height of the arrow between two pictures, in pixels of the joined picture


def joined(pixmaps):
    """One picture from several: each in its own size (they come from the same screen), centred, one below
    the other, an arrow between. A narrow one (an open list) is not blown up to the width of a wide one."""
    if len(pixmaps) == 1:
        return pixmaps[0]
    width = max(pixmap.width() for pixmap in pixmaps)
    scaled = pixmaps
    result = QtGui.QPixmap(width, sum(p.height() for p in scaled) + ARROW * (len(scaled) - 1))
    result.fill(QtCore.Qt.transparent)
    painter = QtGui.QPainter(result)
    painter.setRenderHint(QtGui.QPainter.Antialiasing)
    y = 0
    for i, pixmap in enumerate(scaled):
        painter.drawPixmap((width - pixmap.width()) // 2, y, pixmap)
        y += pixmap.height()
        if i < len(scaled) - 1:
            _arrow(painter, width / 2, y + ARROW * 0.15, y + ARROW * 0.85)
            y += ARROW
    painter.end()
    return result


def _arrow(painter, x, top, bottom):
    color = QtGui.QColor("#f0382f")  # the red of the frames in the pictures
    head = (bottom - top) * 0.5
    pen = QtGui.QPen(color, head * 0.35, QtCore.Qt.SolidLine, QtCore.Qt.RoundCap)
    painter.setPen(pen)
    painter.drawLine(QtCore.QPointF(x, top), QtCore.QPointF(x, bottom - head * 0.6))
    painter.setPen(QtCore.Qt.NoPen)
    painter.setBrush(color)
    painter.drawPolygon(QtGui.QPolygonF([QtCore.QPointF(x - head * 0.8, bottom - head),
                                         QtCore.QPointF(x + head * 0.8, bottom - head),
                                         QtCore.QPointF(x, bottom)]))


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
        self._share = 1.0  # the part of the panel's width the picture takes ("image_width" of the step)
        self.setAlignment(QtCore.Qt.AlignCenter)
        self.setCursor(QtCore.Qt.PointingHandCursor)
        self.setToolTip(t("image_tip"))
        self.setSizePolicy(QtWidgets.QSizePolicy.Ignored, QtWidgets.QSizePolicy.Fixed)

    def set_share(self, percent):
        """The picture's width in percent of the panel (30-100; None: 100)."""
        self._share = max(30, min(100, int(percent or 100))) / 100.0
        self._fit()

    def show_image(self, paths, title):
        """paths: the step's pictures in order (one path is fine, too), or None: the step has no picture."""
        self.setVisible(paths is not None)
        if paths is None:
            self._pixmap = None
            return
        if isinstance(paths, str):
            paths = [paths]
        pixmaps = []
        for path in paths:
            pixmap = QtGui.QPixmap(path) if path and os.path.exists(path) else QtGui.QPixmap()
            pixmaps.append(placeholder(title) if pixmap.isNull() else pixmap)
        self._count = len(pixmaps)
        self._pixmap = joined(pixmaps)
        self._fit()

    def _fit(self):
        if not self._pixmap:
            return
        full = max(100, self.width())
        width = int(full * self._share)
        # a tall picture would push the text far down: at most 3/4 of the width high (more for several pictures)
        high = 0.75 if getattr(self, "_count", 1) == 1 else 1.4
        shown = self._pixmap.scaled(width, int(full * high), QtCore.Qt.KeepAspectRatio, QtCore.Qt.SmoothTransformation)
        self._fitted = full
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
