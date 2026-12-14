# SPDX-License-Identifier: LGPL-2.1-or-later
# SPDX-FileCopyrightText: 2026 Daniel Parr
#
# The tutorial panel on the right (a dock widget): step, picture, text, hint, Back / Next.
# Its width is S, M or L, its font size A- / A+ and its text colour (the buttons at the top, kept in the
# preferences; size and colour are shared with the list of tutorials, text_style.py).
# Until the user chooses, both are suggested from the screen (a 4K screen without scaling gets a larger font).
# The font is set with a style sheet: FreeCAD's themes set fonts by style sheet, which would win over setFont().
# The width does not depend on the font; it is a part of the screen's width, so it fits 4K as well as Full HD.
# If the content does not fit (a very large font), the lines wrap and the panel scrolls up and down, never sideways.
# Buttons and fields grow only up to text_style.BUTTON_MAX, so they always fit the width; the reading text has no limit.
# Only the view: what happens on Back, Next and closing is decided by session.py.
import FreeCAD
import FreeCADGui

from . import text_style
from .cmd_icons import IconText
from .i18n import t
from .image_view import ImageView
from .qt import QtCore, QtGui, QtWidgets

NAME = "InteractiveTutorialsPanel"
PARAMS = "User parameter:BaseApp/Preferences/Mod/InteractiveTutorials"
SIZES = {"S": 0.17, "M": 0.23, "L": 0.30}  # width as part of the screen (Full HD: about 330 / 440 / 580 px)
FONTS = text_style.FONTS


def _screen():
    return text_style._screen()


_SIZE_KEY = ["PanelSize", "M"]  # creator mode: its own setting, starting with L (more rows to show)


def _size():
    key, default = _SIZE_KEY
    size = FreeCAD.ParamGet(PARAMS).GetString(key, default)
    return size if size in SIZES else default


def _icon(name):
    """back / next / finish from resources/icons."""
    import os
    from . import ICONS
    return QtGui.QIcon(os.path.join(ICONS, name + ".svg"))


class _WrapButton(QtWidgets.QPushButton):
    """A button whose text wraps: a long tutorial title made the panel wider than its side of the screen."""

    def __init__(self, icon, title, action):
        super().__init__()
        self.clicked.connect(action)
        row = QtWidgets.QHBoxLayout(self)
        row.setContentsMargins(8, 4, 8, 4)
        picture = QtWidgets.QLabel()
        size = self.fontMetrics().height() + 6
        picture.setPixmap(icon.pixmap(size, size))
        label = QtWidgets.QLabel(title)
        label.setWordWrap(True)
        for part in (picture, label):
            part.setAttribute(QtCore.Qt.WA_TransparentForMouseEvents)
        row.addWidget(picture)
        row.addWidget(label, 1)
        policy = QtWidgets.QSizePolicy(QtWidgets.QSizePolicy.Ignored, QtWidgets.QSizePolicy.Preferred)
        policy.setHeightForWidth(True)
        self.setSizePolicy(policy)

    def hasHeightForWidth(self):
        return True

    def heightForWidth(self, width):
        return self.layout().totalHeightForWidth(width)

    def sizeHint(self):
        return self.layout().totalSizeHint()

    def minimumSizeHint(self):
        return QtCore.QSize(0, self.layout().totalMinimumSize().height())


def _wrap_button(icon, title, action):
    return _WrapButton(icon, title, action)


class Panel(QtWidgets.QDockWidget):
    def __init__(self, on_back, on_next, on_close, on_resume, on_restart):
        super().__init__(t("panel_title"), FreeCADGui.getMainWindow())
        self.setObjectName(NAME)
        self._on_close = on_close
        body = QtWidgets.QWidget()
        self._body = body
        layout = QtWidgets.QVBoxLayout(body)
        self._layout = layout

        top = QtWidgets.QHBoxLayout()
        self.icon = QtWidgets.QLabel()  # the tutorial's icon (tutorial_info.py)
        top.addWidget(self.icon)
        self.report = QtWidgets.QPushButton("\u2691")
        self.report.setObjectName("tutSmall")
        self.report.setToolTip(t("report_tip"))  # session.py connects it
        self.step = QtWidgets.QLabel()
        self.step.setObjectName("tutHeader")
        self.step.setWordWrap(True)
        self.size = QtWidgets.QPushButton(_size())
        self.size.setObjectName("tutSmall")
        self.size.setToolTip(t("size_tip"))
        self.size.clicked.connect(self._next_size)
        self.smaller = QtWidgets.QPushButton("A−")
        self.bigger = QtWidgets.QPushButton("A+")
        for button, step in ((self.smaller, -1), (self.bigger, 1)):
            button.setObjectName("tutSmall")
            button.setToolTip(t("font_tip"))
            button.clicked.connect(lambda checked=False, step=step: self._step_font(step))
        self.color = text_style.color_button(self._apply_font)
        top2 = QtWidgets.QHBoxLayout()  # the buttons that do not fit next to the icon (row_fit.py)
        top3 = QtWidgets.QHBoxLayout()  # creator mode has two more, with a large font a third row
        self._top = ([top, top2, top3], [self.icon, self.size, self.smaller, self.bigger, self.report, self.color])
        # S/M/L, A- and A+ first, at the left: with a very large font the others go to the next rows, the way
        # back (smaller font, wider panel) stays in view
        layout.addLayout(top)
        layout.addLayout(top2)
        layout.addLayout(top3)
        layout.addWidget(self.step)

        self.title = QtWidgets.QLabel()  # kept for its text; shown in the step line (one line saves room)
        self.title.setObjectName("tutTitle")
        self.title.setWordWrap(True)
        self.title.hide()
        layout.addWidget(self.title)
        self.step.setTextFormat(QtCore.Qt.RichText)

        self.pause = self._banner(t("pause_text"), t("pause_button"), on_resume, "#5c4a1a")
        self.closed = self._banner(t("closed_text"), t("restart_button"), on_restart, "#5c2a2a")
        layout.addWidget(self.pause)
        layout.addWidget(self.closed)

        self.image = ImageView()
        layout.addWidget(self.image)

        self.text = IconText()  # draws the command icons in the text
        self.text.setOpenExternalLinks(False)
        # The text is as high as it needs; the whole panel scrolls instead of a small box inside it.
        self.text.setVerticalScrollBarPolicy(QtCore.Qt.ScrollBarAlwaysOff)
        self.text.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarAlwaysOff)
        self.text.setSizePolicy(QtWidgets.QSizePolicy.Ignored, QtWidgets.QSizePolicy.Fixed)
        self.text.document().documentLayout().documentSizeChanged.connect(self._fit_text)
        layout.addWidget(self.text)

        self.hint = QtWidgets.QLabel()
        self.hint.setWordWrap(True)
        self.hint.setTextFormat(QtCore.Qt.MarkdownText)
        self.hint.setStyleSheet("background:#4a4520; color:#fff6c2; padding:8px; border-radius:4px;")
        self.hint.hide()
        layout.addWidget(self.hint)

        # at the last step: the tutorials that build on this one, to go on with
        self.following = QtWidgets.QFrame()
        self.following.setStyleSheet("QFrame{background:#24384a; border-radius:4px;} QLabel{color:#d6e8f7;}")
        self._following = QtWidgets.QVBoxLayout(self.following)
        self.following.hide()
        layout.addWidget(self.following)

        layout.addStretch(1)

        # The buttons stay at the bottom, outside the scrolling part: Next is always at the bottom right.
        # The question before an included lesson puts "Show me" in Next's place (session.py connects them).
        bottom = QtWidgets.QWidget()
        bottom_rows = QtWidgets.QVBoxLayout(bottom)
        buttons = QtWidgets.QHBoxLayout()
        buttons2 = QtWidgets.QHBoxLayout()  # what does not fit in one row (large fonts)
        bottom_rows.addLayout(buttons)
        bottom_rows.addLayout(buttons2)
        self.known = QtWidgets.QPushButton(t("ask_known"))
        self.show_me = QtWidgets.QPushButton(t("ask_show"))
        self.known.hide()
        self.show_me.hide()
        self.back = QtWidgets.QPushButton(_icon("back"), "")  # large arrows instead of words: they fit
        self.back.setToolTip(t("back"))
        self.save_exit = QtWidgets.QPushButton(_icon("save_exit"), "")  # session.py connects it (user mode only)
        self.save_exit.setToolTip(t("save_exit") + "\n" + t("save_exit_tip"))  # a symbol: no long word to fit
        self.next = QtWidgets.QPushButton(_icon("next"), "")
        self.next.setToolTip(t("next"))
        self.next.setDefault(True)
        self.skip = QtWidgets.QPushButton(_icon("skip"), "")  # the music player's "skip" symbol
        self.skip.setFlat(True)
        self.skip.setToolTip(t("skip") + "\n" + t("skip_tip"))
        self.skip.hide()
        self.back.clicked.connect(on_back)
        self.next.clicked.connect(on_next)
        self.skip.clicked.connect(on_next)
        self._bottom = ([buttons, buttons2], [self.back, self.save_exit, self.skip, self.known, self.show_me,
                                              self.next], bottom_rows)

        scroll = QtWidgets.QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QtWidgets.QFrame.NoFrame)
        scroll.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarAlwaysOff)  # users: everything fits the width
        scroll.setWidget(body)
        self._scroll = scroll
        # the vertical scrollbar comes and goes with the text's length: the rows were laid out for the other width
        scroll.verticalScrollBar().installEventFilter(self)
        outer = QtWidgets.QWidget()
        outer_layout = QtWidgets.QVBoxLayout(outer)
        outer_layout.setContentsMargins(0, 0, 0, 0)
        outer_layout.setSpacing(0)
        outer_layout.addWidget(scroll, 1)
        outer_layout.addWidget(bottom)
        self._body = outer  # the font style sheet covers the bottom buttons, too
        self.setWidget(outer)
        self._apply_size()
        self._apply_font()
        self._fit_rows()

    def add_top_buttons(self, buttons):
        """Creator mode: further buttons in the top row, left of the others (the picture's width)."""
        rows, widgets = self._top
        widgets[4:4] = buttons  # after S/M/L, A- and A+
        self._fit_rows()
        QtCore.QTimer.singleShot(0, self._fit_rows)  # once more when the panel is shown with its fonts

    def _inner(self):
        """The dock's inner width now. The children still have their old sizes while the dock is being
        resized: measured from them, rows were laid out for a wider panel and got cut off on the right."""
        return self.contentsRect().width() - 2

    def _room(self):
        """The width inside the scroll area: the dock's minus the vertical scrollbar when it is there."""
        bar = self._scroll.verticalScrollBar()
        return self._inner() - (bar.sizeHint().width() if bar.isVisible() else 0) - 2 * self._scroll.frameWidth()

    def _fit_rows(self):
        """The top and bottom buttons in one row each while they fit the panel, else in two."""
        from . import row_fit
        margins = self._layout.contentsMargins()
        room = self._room() - margins.left() - margins.right()
        rows, widgets = self._top
        for _again in range(2):  # new buttons get the panel's font only once they are in it: measure again
            row_fit.arrange(rows, widgets, room, stretch_before=self.report)  # S/M/L A- A+ left, the rest right
        rows, widgets, frame = self._bottom
        margins = frame.contentsMargins()
        room = self._inner() - margins.left() - margins.right()
        for _again in range(2):
            row_fit.arrange(rows, widgets, room, stretch_before=self.skip)
        if getattr(self, "debug", None):
            QtCore.QTimer.singleShot(50, self._log_widths)

    def _log_widths(self):
        """Developer log: why something does not fit (the widths after the layout settled)."""
        try:
            def one(widget):
                return "%s[hint %d min %d max %s now %d%s]" % (
                    widget.objectName() or widget.text() if hasattr(widget, "text") else type(widget).__name__,
                    widget.sizeHint().width(), widget.minimumWidth(),
                    widget.maximumWidth() if widget.maximumWidth() < 100000 else "-", widget.width(),
                    " hidden" if widget.isHidden() else "")
            body = self._scroll.widget()
            text = "dock %d inner %d room %d | viewport %d body %d bodymin %d | outer %d outermin %d" % (
                self.width(), self._inner(), self._room(), self._scroll.viewport().width(), body.width(),
                body.minimumSizeHint().width(), self.widget().width(), self.widget().minimumSizeHint().width())
            rows = " / ".join(",".join(one(item.widget()) for item in
                                       (row.itemAt(i) for i in range(row.count())) if item.widget())
                              for row in self._top[0])
            wide = sorted(((child.minimumSizeHint().width(), type(child).__name__, child.objectName())
                           for child in body.findChildren(QtWidgets.QWidget) if child.isVisibleTo(body)),
                          reverse=True)[:6]
            self.debug.write("layout", text + "\n    top: " + rows + "\n    widest: " + str(wide))
        except Exception as error:
            self.debug.write("layout", "failed: %s" % error)

    def _banner(self, text, button_text, action, color):
        frame = QtWidgets.QFrame()
        frame.setStyleSheet("QFrame{background:%s; border-radius:4px;} QLabel{color:white;}" % color)
        layout = QtWidgets.QVBoxLayout(frame)
        label = QtWidgets.QLabel(text)
        label.setWordWrap(True)
        button = QtWidgets.QPushButton(button_text)
        button.clicked.connect(action)
        layout.addWidget(label)
        layout.addWidget(button)
        frame.hide()
        return frame

    def _apply_size(self):
        screen = _screen().availableGeometry().width()
        width = int(screen * SIZES[_size()])
        self.setMinimumWidth(width)
        self.setMaximumWidth(width)

    def set_creator(self, creator):
        """Creator mode remembers its own size, L at first; users keep theirs (M at first)."""
        _SIZE_KEY[:] = ["PanelSizeCreator", "L"] if creator else ["PanelSize", "M"]
        # only the creator's many rows may still be too wide: a scrollbar there, never for users
        self._scroll.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarAsNeeded if creator
                                                  else QtCore.Qt.ScrollBarAlwaysOff)
        self.size.setText(_size())
        self._apply_size()

    def _next_size(self):
        names = list(SIZES)
        size = names[(names.index(_size()) + 1) % len(names)]
        FreeCAD.ParamGet(PARAMS).SetString(_SIZE_KEY[0], size)
        self.size.setText(size)
        self._apply_size()

    def _fit_text(self, *args):
        margins = self.text.contentsMargins()
        height = self.text.document().size().height() + margins.top() + margins.bottom() + 4
        self.text.setFixedHeight(int(height))

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._refit()
        QtCore.QTimer.singleShot(0, self._refit)  # again once the children have their new sizes

    def eventFilter(self, watched, event):
        if watched is self._scroll.verticalScrollBar() and event.type() in (QtCore.QEvent.Show, QtCore.QEvent.Hide):
            QtCore.QTimer.singleShot(0, self._refit)  # later: never inside the scroll area's own layout
        return super().eventFilter(watched, event)

    def _refit(self):
        if getattr(self, "_applied", None) and self._percent() != self._applied:
            self._apply_font()  # another width allows another font size
        self._fit_text()
        self._fit_rows()
        if getattr(self, "_header", None):  # one line or two, as the new width allows
            self.step.setText(self._step_line(*self._header))

    def apply_font(self):
        self._apply_font()

    MIN_CHARS = 20  # the font grows only as long as about this many characters fit in a line of the panel

    def _font_cap(self):
        """The largest font size (of text_style.FONTS) with which MIN_CHARS characters fit the panel's width."""
        margins = self._layout.contentsMargins()
        room = self._room() - margins.left() - margins.right() - 16
        if room <= 50:
            return FONTS[-1]  # not laid out yet
        allowed = FONTS[0]
        for percent in FONTS:
            font = QtGui.QFont(QtWidgets.QApplication.font())
            font.setPointSizeF(text_style.base_size() * percent / 100.0)
            if QtGui.QFontMetricsF(font).averageCharWidth() * self.MIN_CHARS <= room:
                allowed = percent
        return allowed

    def _percent(self):
        """The font size used: the chosen one, but at most what the panel's width allows."""
        return min(text_style.font_percent(), self._font_cap())

    def _apply_font(self):
        percent = self._percent()
        self._applied = percent
        button = min(percent, text_style.BUTTON_MAX)  # the symbols grow like the buttons, not without end
        arrow = int(text_style.base_size() * button / 100.0 * 2.4)  # pt -> about px, large
        for button in (self.back, self.next, self.skip):
            button.setIconSize(QtCore.QSize(arrow, arrow))
        if self.save_exit.text():  # creator mode: "Check tutorial" with its small symbol
            self.save_exit.setIconSize(QtCore.QSize(int(arrow * 0.6), int(arrow * 0.6)))
        else:  # users: disk and exit sign side by side
            self.save_exit.setIconSize(QtCore.QSize(int(arrow * 2.05), arrow))
        size = text_style.base_size() * percent / 100.0
        self._body.setStyleSheet(text_style.sheet(percent=percent, extra=
            "QLabel#tutTitle { font-size: %.1fpt; font-weight: bold; }"
            "QLabel#tutHeader { font-size: %.1fpt; font-weight: bold; color: #8fc1ea; }"
            # FreeCAD's theme gives every button a min-width (80-90 px in the log); it came back after
            # row_fit had set a narrow width, so the rows were measured too small and stuck out on the right
            "QPushButton { min-width: 0px; }"
            "QPushButton#tutSmall { padding: 2px 4px; }"
            % (size * 1.25, size * 1.1)))
        self._fit_text()
        if getattr(self, "_header", None):  # the title's size and colour are inside the line's text
            self.step.setText(self._step_line(*self._header))
        if hasattr(self, "_bottom"):  # the buttons grew or shrank: rows again once Qt knows the new sizes
            QtCore.QTimer.singleShot(0, self._fit_rows)
        self.smaller.setEnabled(percent > FONTS[0])
        self.bigger.setEnabled(percent < self._font_cap())

    def _step_font(self, step):
        text_style.step_font(step, self._percent())  # from the size shown, not from a larger one chosen before
        self._apply_font()

    def _step_line(self, header, title):
        """'Lesson 5/6  Fixed views' in one line: the place in blue, the step's title larger and bold.
        If both do not fit the width (a large font), the title goes whole into the next line instead of
        being broken somewhere in the middle."""
        from html import escape
        from .qt import QtGui
        size = text_style.base_size() * self._percent() / 100.0 * 1.25
        color = text_style.color() or QtWidgets.QApplication.palette().text().color().name()
        head_font = QtGui.QFont(self.step.font())
        head_font.setBold(True)
        title_font = QtGui.QFont(head_font)
        title_font.setPointSizeF(size)
        need = QtGui.QFontMetrics(head_font).horizontalAdvance(header + "   ") + \
            QtGui.QFontMetrics(title_font).horizontalAdvance(title)
        margins = self._layout.contentsMargins()
        room = self._room() - margins.left() - margins.right()
        gap = "&nbsp;&nbsp; " if need <= room else "<br>"
        return '%s%s<span style="font-size:%.1fpt; color:%s;">%s</span>' % (
            escape(header), gap, size, color, escape(title))

    def show_step(self, header, index, title, text, image, last, ask=False, image_width=None):
        self._header = (header, title)
        self.step.setText(self._step_line(header, title))
        self.known.setVisible(ask)
        self.show_me.setVisible(ask)
        self.next.setVisible(not ask)
        self.title.setText(title)
        self.image.show_image(image, title)
        self.image.set_share(image_width)
        self.text.setMarkdown(text)
        self.back.setEnabled(index > 0)
        self.next.setIcon(_icon("finish" if last else "next"))
        self.next.setToolTip(t("finish") if last else t("next"))
        self.set_hint("")
        self._fit_rows()  # other buttons shown now

    def set_icon(self, icon):
        size = max(16, int(self.step.fontMetrics().height() * 1.6))
        self.icon.setPixmap(icon.pixmap(size, size))

    def set_following(self, entries):
        """entries: [(title, icon, start)] of the tutorials to go on with; [] hides the box."""
        while self._following.count():
            widget = self._following.takeAt(0).widget()
            if widget is not None:
                widget.deleteLater()
        if entries:
            self._following.addWidget(QtWidgets.QLabel(t("following")))
            for title, icon, start in entries:
                self._following.addWidget(_wrap_button(icon, title, start))
        self.following.setVisible(bool(entries))

    def add_editor(self, editor):
        """Creator mode: the text editor, in the place of the step text while it is open."""
        self._layout.insertWidget(self._layout.indexOf(self.text) + 1, editor)

    def show_editor(self, editor, shown):
        editor.setVisible(shown)
        self.text.setVisible(not shown and not getattr(self, "_text_off", False))

    def hide_text(self, off):
        """Creator mode: the step's text out of the way while working on the pictures."""
        self._text_off = off
        self.text.setVisible(not off)

    def add_extra(self, widget, title=None):
        """An extra row above Back / Next (creator mode)."""
        self._layout.insertWidget(self._layout.count() - 1, widget)  # above the stretch
        if title:
            self.setWindowTitle(title)

    STYLES = {
        "hint": "background:#4a4520; color:#fff6c2; padding:8px; border-radius:4px;",
        "done": "background:#1f4a2a; color:#d4f7dc; padding:8px; border-radius:4px;",
        "info": "background:#24384a; color:#d6e8f7; padding:8px; border-radius:4px;",
    }

    def set_hint(self, text, kind="hint"):
        """A note below the text: kind "hint" (yellow, something to fix), "done" (green tick) or "info" (blue)."""
        self.hint.setStyleSheet(self.STYLES.get(kind, self.STYLES["hint"]))
        self.hint.setText(text)
        self.hint.setVisible(bool(text))

    def set_waiting(self, waiting):
        """Waiting for the step to be done: Next is off, only the small "Skip" is there."""
        self.next.setEnabled(not waiting and not self.closed.isVisible())
        if self.skip.isHidden() == waiting:  # Skip comes or goes: the bottom buttons need a new layout
            self.skip.setVisible(waiting)
            self._fit_rows()

    def set_paused(self, paused):
        self.pause.setVisible(paused)

    def set_closed(self, closed):
        self.closed.setVisible(closed)
        self.next.setEnabled(not closed)

    def closeEvent(self, event):
        super().closeEvent(event)
        self._on_close()


def show(panel):
    window = FreeCADGui.getMainWindow()
    old = window.findChild(QtWidgets.QDockWidget, NAME)
    if old is not None and old is not panel:
        old.setParent(None)
        old.deleteLater()
    window.addDockWidget(QtCore.Qt.RightDockWidgetArea, panel)
    panel.show()
    panel.raise_()
