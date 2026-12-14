# SPDX-License-Identifier: LGPL-2.1-or-later
# SPDX-FileCopyrightText: 2026 Daniel Parr
#
# Creator mode: the pictures of the current step as a list, one row each:
#   preview, file name and folder, "Paste" (the picture on the clipboard replaces exactly this one),
#   "Name" (copy the name, to save over it from another program), delete (recycle bin, the later ones move up),
#   up / down (the order, by renaming the files).
# Below: "+ New picture" (paste from the clipboard as the next one) and its name to copy.
# Everything works in the folder new pictures go to (images/ or images/<code>/, tutorial.new_picture_folder).
import os

from .i18n import t
from .qt import QtCore, QtGui, QtWidgets
from .tutorial import new_picture_folder, numbered, pictures

THUMB = 48  # height of the previews in pixels


def _files(step):
    """[(file in the folder new pictures go to, file shown now)] of the step's pictures, in order."""
    shown = pictures(step) or []
    folder = new_picture_folder(step)
    return [(os.path.join(folder, os.path.basename(path)), path) for path in shown]


def _next(step):
    """The name for one more picture in the folder new pictures go to."""
    if not step.image:
        return None
    first = os.path.join(new_picture_folder(step), os.path.basename(step.image))
    if not os.path.exists(first):
        return first
    number = 2
    while os.path.exists(numbered(first, number)):
        number += 1
    return numbered(first, number)


def _trash(path):
    result = QtCore.QFile.moveToTrash(path)
    ok = result[0] if isinstance(result, tuple) else bool(result)
    return ok and not os.path.exists(path)


class PictureList(QtWidgets.QWidget):
    def __init__(self, session, say):
        super().__init__()
        self.session = session
        self.say = say  # say(text): the status line of the creator row
        self._layout = QtWidgets.QVBoxLayout(self)
        self._layout.setContentsMargins(0, 0, 0, 0)

    def _step(self):
        return self.session.current_step()

    def refresh(self):
        while self._layout.count():
            item = self._layout.takeAt(0)
            widget = item.widget()
            if widget is not None:
                widget.deleteLater()
            elif item.layout() is not None:
                self._clear(item.layout())
        step = self._step()
        if not step.image:  # "image": false: this step has no picture
            self._layout.addWidget(QtWidgets.QLabel(t("pics_none")))
            return
        files = _files(step)
        named = step.more is not None  # names given in tutorial.json: no renumbering
        for i, (target, shown) in enumerate(files):
            self._row(i, target, shown, len(files), named)
        add = QtWidgets.QHBoxLayout()
        following = _next(step)
        paste = QtWidgets.QPushButton(t("pics_add"))
        paste.setToolTip(t("pics_add_tip"))
        paste.clicked.connect(lambda: self.paste(following))
        paste.setSizePolicy(QtWidgets.QSizePolicy.Ignored, QtWidgets.QSizePolicy.Fixed)
        name = QtWidgets.QPushButton(t("pics_name"))
        name.setToolTip(t("pics_name_tip") + "\n" + os.path.basename(following))
        name.clicked.connect(lambda: self.copy(following))
        paste.setEnabled(not named)
        name.setEnabled(not named)
        name.setSizePolicy(QtWidgets.QSizePolicy.Ignored, QtWidgets.QSizePolicy.Fixed)
        add.addWidget(paste, 3)
        add.addWidget(name, 1)
        self._layout.addLayout(add)

    def _clear(self, layout):
        while layout.count():
            item = layout.takeAt(0)
            if item.widget() is not None:
                item.widget().deleteLater()
            elif item.layout() is not None:
                self._clear(item.layout())

    def _row(self, i, target, shown, count, named):
        """Preview and name in one line, the buttons in the next: fits a narrow panel and a large font."""
        head = QtWidgets.QHBoxLayout()
        thumb = QtWidgets.QLabel()
        pixmap = QtGui.QPixmap(shown) if os.path.exists(shown) else QtGui.QPixmap()
        if not pixmap.isNull():
            thumb.setPixmap(pixmap.scaled(THUMB * 2, THUMB, QtCore.Qt.KeepAspectRatio,
                                          QtCore.Qt.SmoothTransformation))
        head.addWidget(thumb)
        own = os.path.exists(target)
        note = "" if own else " " + t("pics_from_base") if os.path.exists(shown) else " " + t("pics_missing")
        label = QtWidgets.QLabel("%d. %s%s" % (i + 1, os.path.basename(target), note))
        label.setWordWrap(True)
        label.setToolTip(target)
        label.setSizePolicy(QtWidgets.QSizePolicy.Ignored, QtWidgets.QSizePolicy.Preferred)
        head.addWidget(label, 1)
        self._layout.addLayout(head)
        line = QtWidgets.QHBoxLayout()
        buttons = (
            (t("pics_paste"), t("pics_paste_tip"), lambda: self.paste(target), True),
            (t("pics_name"), t("pics_name_tip"), lambda: self.copy(target), True),
            ("\u2191", t("pics_up_tip"), lambda: self.swap(i - 1, i), own and not named and i > 0),
            ("\u2193", t("pics_down_tip"), lambda: self.swap(i, i + 1), own and not named and i < count - 1),
            ("\u2715", t("pics_delete_tip"), lambda: self.delete(i), own and not named),
        )
        for text, tip, action, enabled in buttons:
            button = QtWidgets.QPushButton(text)
            button.setToolTip(tip)
            button.setEnabled(enabled)
            button.clicked.connect(lambda checked=False, action=action: action())
            button.setSizePolicy(QtWidgets.QSizePolicy.Ignored, QtWidgets.QSizePolicy.Fixed)
            line.addWidget(button, 2 if len(text) > 1 else 1)
        self._layout.addLayout(line)

    def _done(self, text):
        self.session.show(keep_status=True)
        self.say(text)

    def copy(self, path):
        QtWidgets.QApplication.clipboard().setText(os.path.basename(path))
        self.say(t("copied", name=os.path.basename(path)))

    def paste(self, path):
        image = QtWidgets.QApplication.clipboard().image()
        if image.isNull():
            self.say(t("pics_clip_empty"))
            return
        os.makedirs(os.path.dirname(path), exist_ok=True)
        if image.save(path, "PNG"):
            self._done(t("pics_saved", name=os.path.basename(path)))
        else:
            self.say(t("pics_failed", name=os.path.basename(path)))

    def _own(self):
        """The step's pictures that are in the folder new pictures go to, in order (stops at the first gap)."""
        found = []
        for target, _shown in _files(self._step()):
            if not os.path.exists(target):
                break
            found.append(target)
        return found

    def delete(self, index):
        files = self._own()
        if index >= len(files):
            return
        name = os.path.basename(files[index])
        if not _trash(files[index]):
            self.say(t("pics_failed", name=name))
            return
        for before, after in zip(files[index:], files[index + 1:]):  # the later ones move up
            os.replace(after, before)
        self._done(t("pics_deleted", name=name))

    def swap(self, first, second):
        files = self._own()
        if first < 0 or second >= len(files):
            return
        a, b = files[first], files[second]
        spare = a + ".swap"
        os.replace(a, spare)
        os.replace(b, a)
        os.replace(spare, b)
        self._done(t("pics_moved"))
