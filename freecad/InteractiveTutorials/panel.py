# SPDX-License-Identifier: LGPL-2.1-or-later
# SPDX-FileCopyrightText: 2026 Daniel Parr
#
# The tutorial panel on the right (a dock widget): step, picture, text, hint, Back / Next.
# Its width is S, M or L and its font size A- / A+ (the buttons at the top, both kept in the preferences).
# Until the user chooses, both are suggested from the screen (a 4K screen without scaling gets a larger font).
# The font is set with a style sheet: FreeCAD's themes set fonts by style sheet, which would win over setFont().
# The width does not depend on the font; it is a part of the screen's width, so it fits 4K as well as Full HD.
# If the content does not fit (a very large font), the lines wrap and the panel scrolls up and down, never sideways.
# Buttons and fields grow only up to BUTTON_MAX, so they always fit the width; the reading text has no limit.
# Only the view: what happens on Back, Next and closing is decided by session.py.
import FreeCAD
import FreeCADGui

from .i18n import t
from .image_view import ImageView
from .qt import QtCore, QtWidgets

NAME = "InteractiveTutorialsPanel"
PARAMS = "User parameter:BaseApp/Preferences/Mod/InteractiveTutorials"
SIZES = {"S": 0.17, "M": 0.23, "L": 0.30}  # width as part of the screen (Full HD: about 330 / 440 / 580 px)
BUTTON_MAX = 175  # percent
FONTS = (100, 115, 130, 150, 175, 200, 250, 300, 350, 400, 500, 600, 800)  # font size in percent of FreeCAD's own


def _screen():
    window = FreeCADGui.getMainWindow()
    from .qt import QtGui
    return window.screen() or QtGui.QGuiApplication.primaryScreen()


def suggested_font():
    """Font size for this screen, from its width in logical pixels (after Windows' scaling)."""
    width = _screen().availableGeometry().width()
    if width >= 3400:  # 4K at 100 %
        return 200
    if width >= 2400:  # 4K at 150 %, 1440p at 100 %
        return 150
    if width >= 1900:
        return 115
    return 100


def _size():
    size = FreeCAD.ParamGet(PARAMS).GetString("PanelSize", "M")
    return size if size in SIZES else "M"


def _font():
    percent = FreeCAD.ParamGet(PARAMS).GetInt("FontPercent", 0)
    return percent if percent in FONTS else min(FONTS, key=lambda f: abs(f - suggested_font()))


class Panel(QtWidgets.QDockWidget):
    def __init__(self, on_back, on_next, on_close, on_resume, on_restart):
        super().__init__(t("panel_title"), FreeCADGui.getMainWindow())
        self.setObjectName(NAME)
        self._on_close = on_close
        body = QtWidgets.QWidget()
        self._body = body
        self._base = QtWidgets.QApplication.font().pointSizeF() if QtWidgets.QApplication.font().pointSizeF() > 0 else 9.0
        layout = QtWidgets.QVBoxLayout(body)
        self._layout = layout

        top = QtWidgets.QHBoxLayout()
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
        top.addStretch()
        top.addWidget(self.smaller)
        top.addWidget(self.bigger)
        top.addWidget(self.size)
        layout.addLayout(top)
        layout.addWidget(self.step)

        self.title = QtWidgets.QLabel()
        self.title.setObjectName("tutTitle")
        self.title.setWordWrap(True)
        layout.addWidget(self.title)

        self.pause = self._banner(t("pause_text"), t("pause_button"), on_resume, "#5c4a1a")
        self.closed = self._banner(t("closed_text"), t("restart_button"), on_restart, "#5c2a2a")
        layout.addWidget(self.pause)
        layout.addWidget(self.closed)

        self.image = ImageView()
        layout.addWidget(self.image)

        self.text = QtWidgets.QTextBrowser()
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

        layout.addStretch(1)

        # The buttons stay at the bottom, outside the scrolling part: Next is always at the bottom right.
        # The question before an included lesson puts "Show me" in Next's place (session.py connects them).
        bottom = QtWidgets.QWidget()
        buttons = QtWidgets.QHBoxLayout(bottom)
        self.known = QtWidgets.QPushButton(t("ask_known"))
        self.show_me = QtWidgets.QPushButton(t("ask_show"))
        self.known.hide()
        self.show_me.hide()
        self.back = QtWidgets.QPushButton(t("back"))
        self.next = QtWidgets.QPushButton(t("next"))
        self.next.setDefault(True)
        self.skip = QtWidgets.QPushButton(t("skip"))
        self.skip.setFlat(True)
        self.skip.setToolTip(t("skip_tip"))
        self.skip.hide()
        self.back.clicked.connect(on_back)
        self.next.clicked.connect(on_next)
        self.skip.clicked.connect(on_next)
        buttons.addWidget(self.back)
        buttons.addStretch()
        buttons.addWidget(self.skip)
        buttons.addWidget(self.known)
        buttons.addWidget(self.show_me)
        buttons.addWidget(self.next)

        scroll = QtWidgets.QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QtWidgets.QFrame.NoFrame)
        scroll.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarAlwaysOff)
        scroll.setWidget(body)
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

    def _next_size(self):
        names = list(SIZES)
        size = names[(names.index(_size()) + 1) % len(names)]
        FreeCAD.ParamGet(PARAMS).SetString("PanelSize", size)
        self.size.setText(size)
        self._apply_size()

    def _fit_text(self, *args):
        margins = self.text.contentsMargins()
        height = self.text.document().size().height() + margins.top() + margins.bottom() + 4
        self.text.setFixedHeight(int(height))

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._fit_text()

    def _apply_font(self):
        percent = _font()
        size = self._base * percent / 100.0
        button = self._base * min(percent, BUTTON_MAX) / 100.0
        self._body.setStyleSheet(
            "QLabel, QTextBrowser, QToolTip { font-size: %.1fpt; }"
            "QPushButton, QLineEdit { font-size: %.1fpt; }"
            "QLabel#tutTitle { font-size: %.1fpt; font-weight: bold; }"
            "QLabel#tutHeader { font-size: %.1fpt; font-weight: bold; color: #8fc1ea; }"
            "QPushButton#tutSmall { min-width: 2.5em; max-width: 3.5em; padding: 2px 4px; }"
            % (size, button, size * 1.25, size * 1.1))
        self._fit_text()
        self.smaller.setEnabled(percent > FONTS[0])
        self.bigger.setEnabled(percent < FONTS[-1])

    def _step_font(self, step):
        index = min(max(FONTS.index(_font()) + step, 0), len(FONTS) - 1)
        FreeCAD.ParamGet(PARAMS).SetInt("FontPercent", FONTS[index])
        self._apply_font()

    def show_step(self, header, index, title, text, image, last, ask=False):
        self.step.setText(header)
        self.known.setVisible(ask)
        self.show_me.setVisible(ask)
        self.next.setVisible(not ask)
        self.title.setText(title)
        self.image.show_image(image, title)
        self.text.setMarkdown(text)
        self.back.setEnabled(index > 0)
        self.next.setText(t("finish") if last else t("next"))
        self.set_hint("")

    def add_extra(self, widget, title=None):
        """An extra row above Back / Next (creator mode)."""
        self._layout.insertWidget(self._layout.count() - 1, widget)  # above the stretch
        if title:
            self.setWindowTitle(title)

    STYLES = {
        "hint": "background:#4a4520; color:#fff6c2; padding:8px; border-radius:4px;",
        "done": "background:#1f4a2a; color:#d4f7dc; padding:8px; border-radius:4px;",
    }

    def set_hint(self, text, kind="hint"):
        """A note below the text: kind "hint" (yellow, something to fix) or "done" (green tick)."""
        self.hint.setStyleSheet(self.STYLES.get(kind, self.STYLES["hint"]))
        self.hint.setText(text)
        self.hint.setVisible(bool(text))

    def set_waiting(self, waiting):
        """Waiting for the step to be done: Next is off, only the small "Skip" is there."""
        self.next.setEnabled(not waiting and not self.closed.isVisible())
        self.skip.setVisible(waiting)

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
