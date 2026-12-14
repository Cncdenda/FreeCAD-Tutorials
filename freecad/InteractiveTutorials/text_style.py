# SPDX-License-Identifier: LGPL-2.1-or-later
# SPDX-FileCopyrightText: 2026 Daniel Parr
#
# Font size and text colour of the addon's windows (the panel and the list of tutorials), one setting for both,
# kept in the preferences:
#   FontPercent   size in percent of FreeCAD's own font (A- / A+); until chosen, suggested from the screen
#   TextColor     "" = as FreeCAD's theme, else a colour like "#ffffff" (the colour button: suggestions,
#                 "More colours ..." = Qt's colour dialog with 48 basic colours and a picker)
#   RecentColors  the last own colours from that dialog, shown in the menu as well
# Set by style sheet: FreeCAD's themes set fonts and colours by style sheet, which would win over setFont().
# Explanations and other quiet texts (object name "tutFaint") get the same colour, a little paler.
import os

import FreeCAD
import FreeCADGui

from .i18n import t
from .qt import QtCore, QtGui, QtWidgets

PARAMS = "User parameter:BaseApp/Preferences/Mod/InteractiveTutorials"
FONTS = (100, 115, 130, 150, 175, 200, 250, 300, 350, 400, 500, 600, 800)  # percent of FreeCAD's own font
BUTTON_MAX = 175  # buttons and fields grow only up to this, so they always fit
# suggestions: the first ones read well on dark themes, the last two on light ones
COLORS = (("", "color_freecad"), ("#ffffff", "color_white"), ("#d9d9d9", "color_grey"),
          ("#fff2b3", "color_yellow"), ("#bfe0ff", "color_blue"), ("#c8f0c0", "color_green"),
          ("#000000", "color_black"), ("#0b2a6f", "color_navy"))
RECENT_MAX = 4  # own colours from the colour dialog, kept in the menu


def _screen():
    window = FreeCADGui.getMainWindow()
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


def font_percent():
    percent = FreeCAD.ParamGet(PARAMS).GetInt("FontPercent", 0)
    return percent if percent in FONTS else min(FONTS, key=lambda f: abs(f - suggested_font()))


def step_font(step, now=None):
    """One size smaller (-1) or bigger (+1) than now (default: the chosen size); returns the new percent."""
    now = now or font_percent()
    below = [f for f in FONTS if f <= now]
    index = min(max(FONTS.index(below[-1] if below else FONTS[0]) + step, 0), len(FONTS) - 1)
    FreeCAD.ParamGet(PARAMS).SetInt("FontPercent", FONTS[index])
    return FONTS[index]


def color():
    """The chosen text colour, or "" for FreeCAD's."""
    return FreeCAD.ParamGet(PARAMS).GetString("TextColor", "")


def set_color(code):
    FreeCAD.ParamGet(PARAMS).SetString("TextColor", code or "")


def base_size():
    size = QtWidgets.QApplication.font().pointSizeF()
    return size if size > 0 else 9.0


def _faint():
    """The quiet texts: the text colour, a little paler."""
    found = QtGui.QColor(color()) if color() else QtWidgets.QApplication.palette().text().color()
    return "rgba(%d,%d,%d,0.72)" % (found.red(), found.green(), found.blue())


def sheet(extra="", percent=None):
    """The style sheet for a window: size and colour of its texts, buttons and fields.
    percent: the font size to use instead of the chosen one (the panel limits it to its width)."""
    percent = percent or font_percent()
    size = base_size() * percent / 100.0
    button = base_size() * min(percent, BUTTON_MAX) / 100.0
    text = "color: %s;" % color() if color() else ""
    return ("QLabel, QTextBrowser, QTextEdit, QPlainTextEdit, QToolTip, QTreeWidget, QListWidget, QTableWidget,"
            " QHeaderView, QCheckBox, QRadioButton, QGroupBox { font-size: %.1fpt; %s }"
            "QPushButton, QLineEdit, QComboBox, QSpinBox { font-size: %.1fpt; %s }"
            "QLabel#tutFaint { color: %s; font-size: %.1fpt; }"
            % (size, text, button, text, _faint(), size * 0.9)) + extra


def recent():
    """The last own colours chosen in the colour dialog, newest first."""
    text = FreeCAD.ParamGet(PARAMS).GetString("RecentColors", "")
    return [code for code in text.split(";") if QtGui.QColor(code).isValid()][:RECENT_MAX]


def _remember(code):
    if code in [known for known, _n in COLORS]:
        return
    codes = [code] + [known for known in recent() if known != code]
    FreeCAD.ParamGet(PARAMS).SetString("RecentColors", ";".join(codes[:RECENT_MAX]))


def _swatch(code):
    picture = QtGui.QPixmap(16, 16)
    picture.fill(QtGui.QColor(code) if code else QtWidgets.QApplication.palette().text().color())
    return QtGui.QIcon(picture)


def apply(window):
    """Size and colour for one of the addon's smaller windows (check, lessons, icon and tags, report): all its
    texts, lists and fields, as in the list of tutorials and the panel."""
    window.setStyleSheet(sheet())


def color_button(on_change):
    """A small button with the colour as a square. Its menu: suggestions, the last own colours and
    "More colours ..." (Qt's colour dialog). on_change() after a choice."""
    from . import PACKAGE
    rainbow = os.path.join(PACKAGE, "resources", "icons", "rainbow.svg")
    button = QtWidgets.QPushButton(QtGui.QIcon(rainbow), ": \u25a0")  # rainbow, then the colour as a square
    button.setIconSize(QtCore.QSize(22, 14))
    button.setToolTip(t("color_tip"))
    menu = QtWidgets.QMenu(button)

    def show_color():
        button.setStyleSheet("QPushButton { color: %s; }" % (color() or _faint()))

    def choose(code):
        set_color(code)
        show_color()
        on_change()

    def more():
        start = QtGui.QColor(color()) if color() else QtWidgets.QApplication.palette().text().color()
        found = QtWidgets.QColorDialog.getColor(start, button.window(), t("color_more"))
        if found.isValid():
            _remember(found.name())
            choose(found.name())

    def fill():
        menu.clear()
        now = color()
        for code, name in COLORS:
            action = menu.addAction(_swatch(code), t(name), lambda code=code: choose(code))
            action.setCheckable(True)
            action.setChecked(code == now)
        own = recent()
        if own:
            menu.addSeparator()
            for code in own:
                action = menu.addAction(_swatch(code), code, lambda code=code: choose(code))
                action.setCheckable(True)
                action.setChecked(code == now)
        menu.addSeparator()
        menu.addAction(t("color_more"), more)
    menu.aboutToShow.connect(fill)
    fill()
    button.setMenu(menu)
    show_color()
    return button
