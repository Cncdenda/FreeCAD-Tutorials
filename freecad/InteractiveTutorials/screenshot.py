# SPDX-License-Identifier: LGPL-2.1-or-later
# SPDX-FileCopyrightText: 2026 Daniel Parr
#
# Creator mode: the picture of a step, taken from FreeCAD's window.
# The tutorial panel hides first; after a short delay (time to open a menu or a dialog) the area of FreeCAD's
# main window is taken from the screen, so open menus and dialogs on top of it are in the picture too.
# Large pictures are made smaller (MAX_WIDTH) to keep the addon small.
import os

import FreeCADGui

from .qt import QtCore, QtGui, QtWidgets

MAX_WIDTH = 1600
DELAY_MS = 3000


def _cursor_image():
    """The mouse pointer's own picture, if it has one, and where its tip is: (pixmap, hot spot) or None.
    While drawing, the Sketcher shows the suggested constraint (e.g. "point on point" at the centre) as part
    of the pointer. Screen captures always leave the pointer out, so it is painted into the picture."""
    widget = QtWidgets.QApplication.widgetAt(QtGui.QCursor.pos())
    if widget is None:
        return None
    cursor = widget.cursor()
    pixmap = cursor.pixmap()
    if pixmap is None or pixmap.isNull():
        return None  # a standard pointer (arrow, hand, ...): left out, as in any screenshot
    return pixmap, cursor.hotSpot()


def _paint_cursor(pixmap, top_left):
    """Paint the pointer into pixmap; top_left = the global position of the pixmap's corner (logical)."""
    found = _cursor_image()
    if found is None:
        return pixmap
    image, hot = found
    position = QtGui.QCursor.pos() - top_left
    if not QtCore.QRect(QtCore.QPoint(0, 0), pixmap.deviceIndependentSize().toSize()).contains(position):
        return pixmap
    ratio = image.devicePixelRatio() or 1.0
    painter = QtGui.QPainter(pixmap)
    painter.drawPixmap(QtCore.QPointF(position.x() - hot.x() / ratio, position.y() - hot.y() / ratio), image)
    painter.end()
    return pixmap


def grab_window():
    """The screen area of FreeCAD's main window as a QPixmap, with the mouse pointer's picture."""
    window = FreeCADGui.getMainWindow()
    screen = window.screen() or QtGui.QGuiApplication.primaryScreen()
    area = window.frameGeometry()
    origin = screen.geometry().topLeft()
    pixmap = screen.grabWindow(0, area.x() - origin.x(), area.y() - origin.y(), area.width(), area.height())
    return _paint_cursor(pixmap, area.topLeft())


def grab_rendered(leave_out=None):
    """FreeCAD's main window drawn by Qt itself (not taken from the screen), the 3D view included.
    For the creator's key: some things in the 3D view (e.g. the constraint symbols of a sketch) are missing
    from screen captures. The docked panel leave_out is cut off if it sits at the left or right edge.
    Open menus are separate windows and not in this picture (use the button with the delay for those)."""
    window = FreeCADGui.getMainWindow()
    pixmap = _paint_cursor(window.grab(), window.mapToGlobal(QtCore.QPoint(0, 0)))
    if leave_out is None or not leave_out.isVisible() or leave_out.isFloating():
        return pixmap
    ratio = pixmap.devicePixelRatio() or 1.0
    area = leave_out.geometry()  # in the main window
    width, height = window.width(), window.height()
    if area.left() > width / 2:
        keep = QtCore.QRect(0, 0, area.left(), height)
    elif area.right() < width / 2:
        keep = QtCore.QRect(area.right() + 1, 0, width - area.right() - 1, height)
    else:
        return pixmap
    return pixmap.copy(QtCore.QRect(int(keep.x() * ratio), int(keep.y() * ratio),
                                    int(keep.width() * ratio), int(keep.height() * ratio)))


def save(pixmap, path):
    if pixmap.width() > MAX_WIDTH:
        pixmap = pixmap.scaledToWidth(MAX_WIDTH, QtCore.Qt.SmoothTransformation)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    return pixmap.save(path, "PNG")


def take(path, hide, show, done, delay_ms=DELAY_MS):
    """Hide the panel (hide()), wait, take the picture into path, show the panel again; done(ok)."""
    hide()

    def shoot():
        try:
            ok = save(grab_window(), path)
        except Exception:
            ok = False
        show()
        done(ok)

    QtCore.QTimer.singleShot(delay_ms, shoot)
