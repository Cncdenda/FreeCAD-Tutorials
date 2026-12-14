# SPDX-License-Identifier: LGPL-2.1-or-later
# SPDX-FileCopyrightText: 2026 Daniel Parr
#
# Creator mode: the extra row in the tutorial panel, for the pictures of the current step.
# The pictures are made elsewhere (e.g. the snipping tool, with a frame or an arrow drawn on it):
#   - the step's pictures as a list (picture_list.py): paste from the clipboard over exactly one, or as the
#     next one; or copy a name to save under it; delete, change the order,
#   - save the picture under that name in the chosen source folder (or straight into the lesson's images folder),
#   - "Refresh": the picture is moved where it belongs (image_sort.py) and shown in the step.
# On top "Edit text": the step's text in the panel (text_edit.py), with the command search inside the editor;
# while it is open the rest of this row is hidden. Icon, tags, lessons, new / delete: in the list (chooser_creator.py).
import os

from . import image_sort, step_store, text_edit
from .record_row import RecordRow
from .i18n import t
from .qt import QtCore, QtGui, QtWidgets
from .tutorial import other_language, pictures


def _short(folder):
    """'.../first-sketch/images/de' -> 'first-sketch/images/de'"""
    parts = os.path.normpath(folder).split(os.sep)
    start = max(i for i, part in enumerate(parts) if part == "images") - 1 if "images" in parts else len(parts) - 2
    return "/".join(parts[max(0, start):])


class CreatorBar(QtWidgets.QFrame):
    def __init__(self, session):
        super().__init__()
        self.session = session
        self.setStyleSheet("QFrame{background:#1f3a52; border-radius:4px;} QLabel{color:#d6e8f7;}")
        layout = QtWidgets.QVBoxLayout(self)
        layout.addWidget(QtWidgets.QLabel(t("creator_bar")))

        self.edit = QtWidgets.QPushButton(t("edit_button"))
        self.edit.setToolTip(t("edit_tip"))
        self.edit.clicked.connect(self.open_editor)
        layout.addWidget(self.edit)
        self.editor = text_edit.TextEditor(self._editor_done)
        session.panel.add_editor(self.editor)
        self.record = RecordRow(session, self.open_editor, lambda text: self.status.setText(text))
        layout.addWidget(self.record)

        from .picture_list import PictureList  # the step's pictures: paste, copy name, delete, order
        pics_head = QtWidgets.QHBoxLayout()
        pics_title = QtWidgets.QLabel(t("pics_title"))
        pics_title.setWordWrap(True)  # large fonts: it wrapped not, and pushed the panel wider (check_panel)
        pics_head.addWidget(pics_title, 1)
        self.text_off = QtWidgets.QPushButton(t("text_off"))  # the step's text hidden, for room (stays per step)
        self.text_off.setCheckable(True)
        self.text_off.setToolTip(t("text_off_tip"))
        self.text_off.toggled.connect(session.panel.hide_text)
        pics_head.addWidget(self.text_off)
        layout.addLayout(pics_head)
        self.pictures = PictureList(session, lambda text: self.status.setText(text))
        layout.addWidget(self.pictures)
        # which language new pictures are for, and a warning when text and FreeCAD languages differ
        self.lang_note = QtWidgets.QLabel()
        self.lang_note.setWordWrap(True)
        layout.addWidget(self.lang_note)

        source_row = QtWidgets.QHBoxLayout()
        self.source = QtWidgets.QLabel()
        self.source.setWordWrap(True)
        choose = QtWidgets.QPushButton(t("source_button"))
        choose.setToolTip(t("source_tip"))
        choose.clicked.connect(self.choose_source)
        source_row.addWidget(self.source, 1)
        source_row.addWidget(choose)
        layout.addLayout(source_row)

        file_row = QtWidgets.QHBoxLayout()
        folder = QtWidgets.QPushButton(t("folder_button"))
        folder.setToolTip(t("folder_tip"))
        folder.clicked.connect(self.open_folder)
        refresh = QtWidgets.QPushButton(t("reload_button"))
        refresh.setToolTip(t("reload_tip"))
        refresh.clicked.connect(lambda: self.session.show(keep_status=True))
        file_row.addWidget(folder)
        file_row.addWidget(refresh)
        layout.addLayout(file_row)

        # the picture's width in the panel, saved for this step: picture symbol with - and + in the panel's top row
        from . import PACKAGE
        picture = QtGui.QIcon(os.path.join(PACKAGE, "resources", "icons", "picture.svg"))
        self.image_buttons = []
        for sign, change in (("\u2212", -10), ("+", 10)):
            button = QtWidgets.QPushButton(picture, sign)
            button.setObjectName("tutSmall")
            button.clicked.connect(lambda checked=False, change=change: self.change_image_width(change))
            self.image_buttons.append(button)
        session.panel.add_top_buttons(self.image_buttons)

        self.status = QtWidgets.QLabel()
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        self._show_source()

    def _path(self):
        """The picture shown now (from images/<code>/ if FreeCAD's language has it), or None."""
        found = pictures(self.session.current_step())
        return found[0] if found else None

    def _show_lang(self):
        """'New pictures: German -> images/de/ (pictures in images/: English)'; yellow when the text being
        written is in another language than FreeCAD shows."""
        from . import i18n
        step = self.session.current_step()
        if not step.image:
            self.lang_note.hide()
            return
        name = lambda code: i18n.OWN_NAMES.get(code, code)
        free = i18n.freecad_language()
        lang = other_language(step)
        text = t("pictures_lang", lang=name(free), folder="images/%s" % (lang + "/" if lang else ""),
                 base=name(step.picture_lang))
        mixed = i18n.language().split("-")[0] != free.split("-")[0]
        if mixed:
            text = t("pictures_mixed", text=name(i18n.language()), freecad=name(free)) + "\n" + text
        self.lang_note.setText(text)
        self.lang_note.setStyleSheet("background:#4a4520; color:#fff6c2; padding:4px; border-radius:4px;"
                                     if mixed else "color:#9fb3c8;")
        self.lang_note.show()

    def update_step(self, keep_status=False):
        """Called for every step shown (and on "Refresh"): first move new pictures where they belong,
        then the names for this step's pictures."""
        if self.editor.isVisible() and self.editor._step is not self.session.current_step():
            self.session.panel.show_editor(self.editor, False)  # another step: its editor closes unsaved
            self.show()
        self.edit.setEnabled(text_edit.text_file(self.session.current_step()) is not None)
        self._show_image_width()
        moved = image_sort.sort()
        self.pictures.refresh()
        self._show_lang()
        if moved:
            self.status.setText(t("pictures_moved_to", names=", ".join(name for name, _a, _b in moved),
                                  folder=", ".join(sorted({_short(to) for _n, _a, to in moved}))))
        elif not keep_status:
            self.status.clear()

    def open_editor(self):
        step = self.session.current_step()
        if text_edit.text_file(step) is None:
            return
        self.text_off.setChecked(False)  # writing the text: it is shown again
        self.editor.open(step)
        self.session.panel.show_editor(self.editor, True)
        self.hide()  # while writing only the editor (with the command search) and Save / Cancel

    def _editor_done(self, saved):
        if saved:
            step_store.renumber(self.session.tutorial)  # the introduction may just have become step 1
        self.session.panel.show_editor(self.editor, False)
        self.show()
        self.session.show(keep_status=True)
        if saved:
            self.status.setText(t("edit_saved", name=os.path.basename(text_edit.text_file(self.session.current_step()))))


    def _show_image_width(self):
        step = self.session.current_step()
        tip = t("image_size", percent=step.image_width or 100) + "\n" + t("image_size_tip")
        for button in self.image_buttons:
            button.setToolTip(tip)

    def change_image_width(self, change):
        step = self.session.current_step()
        percent = max(30, min(100, (step.image_width or 100) + change))
        if step_store.set_image_width(step, percent):
            self.session.panel.image.set_share(percent)
        self._show_image_width()

    def _show_source(self):
        folder = image_sort.source()
        # a path has no spaces to break at: a zero-width space after each "/" lets it wrap in a narrow panel
        shown = (folder or "").replace("\\", "/").replace("/", "/\u200b") or t("source_none")
        self.source.setText(t("source_label", folder=shown))

    def choose_source(self):
        folder = QtWidgets.QFileDialog.getExistingDirectory(self, t("source_button"), image_sort.source())
        if folder:
            image_sort.set_source(folder)
            self._show_source()
            self.session.show(keep_status=True)

    def open_folder(self):
        folder = image_sort.source()
        if not folder or not os.path.isdir(folder):
            path = self._path()
            if path is None:
                return
            folder = os.path.dirname(path)
            os.makedirs(folder, exist_ok=True)
        QtGui.QDesktopServices.openUrl(QtCore.QUrl.fromLocalFile(folder))
