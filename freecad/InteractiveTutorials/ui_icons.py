# SPDX-License-Identifier: LGPL-2.1-or-later
# SPDX-FileCopyrightText: 2026 Daniel Parr
#
# Small pictures for the addon's own buttons: FreeCAD's own command icons where one fits (they follow the
# user's icon theme), else built-in pictures by name, else the addon's own (resources/icons).
# Flags for the languages: resources/flags (flag-icons, MIT), by language code.
import os

import FreeCAD

from . import PACKAGE, cmd_icons
from .qt import QtCore, QtGui, QtWidgets

ICONS = os.path.join(PACKAGE, "resources", "icons")
FLAGS = os.path.join(PACKAGE, "resources", "flags")
# language code -> flag file (a language is not a country: English gets the British flag)
FLAG_OF = {"de": "de", "en": "gb", "fr": "fr", "es": "es", "it": "it", "pt": "pt", "pt-BR": "br", "ru": "ru",
           "pl": "pl", "nl": "nl", "cs": "cz", "tr": "tr", "ja": "jp", "zh-CN": "cn"}
# what the addon calls a picture -> FreeCAD commands, then built-in picture names, then own file
WANTED = {
    "new": (["Std_New"], ["document-new"], None),
    "meta": (["Std_DlgPreferences"], ["preferences-system"], None),
    "lessons": (["Std_LinkMake"], ["Link"], None),
    "check": ([], ["edit_OK", "button_valid"], None),
    "reset": (["Std_Undo"], ["edit-undo"], None),
    "delete": (["Std_Delete"], ["edit-delete"], None),
    "cancel": ([], ["edit_Cancel", "button_invalid"], None),
    "start": ([], ["media-playback-start"], None),
    "workbench": ([], [], "hammer.svg"),
    "freecad": ([], ["freecad"], None),
}


def get(name):
    """The picture called name (see WANTED), or an empty QIcon."""
    commands, pictures, own = WANTED.get(name, ([], [], None))
    for command in commands:
        found = cmd_icons.icon(command)
        if not found.isNull():
            return found
    for picture in pictures:
        try:
            for path in (":/icons/%s.svg" % picture, ":/icons/%s.png" % picture, cmd_icons._built_in(picture)):
                if path and QtCore.QFile.exists(path):
                    return QtGui.QIcon(path)
        except Exception:
            pass
    if own and os.path.exists(os.path.join(ICONS, own)):
        return QtGui.QIcon(os.path.join(ICONS, own))
    return QtGui.QIcon()


def flag(code):
    """The flag of a language code ('de', 'pt-BR'), or an empty QIcon."""
    name = FLAG_OF.get(code) or FLAG_OF.get(code.split("-")[0])
    path = os.path.join(FLAGS, name + ".svg") if name else ""
    return QtGui.QIcon(path) if path and os.path.exists(path) else QtGui.QIcon()


def flag_path(code):
    """The flag file of a language code, or ""."""
    name = FLAG_OF.get(code) or FLAG_OF.get(code.split("-")[0])
    path = os.path.join(FLAGS, name + ".svg") if name else ""
    return path if path and os.path.exists(path) else ""


def html_icon(icon, name, height):
    """An <img> of a QIcon (e.g. a command's), drawn once as PNG into the cache like html_image."""
    if icon is None or icon.isNull():
        return ""
    folder = os.path.join(FreeCAD.getUserAppDataDir(), "InteractiveTutorials", "cache")
    path = os.path.join(folder, "cmd_%s_%d.png" % (name, height * 2))
    if not os.path.exists(path):
        os.makedirs(folder, exist_ok=True)
        icon.pixmap(height * 2, height * 2).save(path, "PNG")
    return '<img src="%s" width="%d" height="%d">' % (QtCore.QUrl.fromLocalFile(path).toString(), height, height)


def html_image(svg, height):
    """An <img> for rich text (QLabel), height in pixels: the SVG drawn once as a sharp PNG into
    <FreeCAD user data>/InteractiveTutorials/cache (rich text does not draw SVG files reliably)."""
    if not svg:
        return ""
    ratio = 2
    try:
        ratio = max(2, int(round(QtWidgets.QApplication.primaryScreen().devicePixelRatio() * 2)))
    except Exception:
        pass
    folder = os.path.join(FreeCAD.getUserAppDataDir(), "InteractiveTutorials", "cache")
    name = "%s_%d.png" % (os.path.splitext(os.path.basename(svg))[0], height * ratio)
    path = os.path.join(folder, name)
    if not os.path.exists(path) or os.path.getmtime(path) < os.path.getmtime(svg):
        os.makedirs(folder, exist_ok=True)
        icon = QtGui.QIcon(svg)
        size = icon.actualSize(QtCore.QSize(1000, height * ratio))
        icon.pixmap(size).save(path, "PNG")
    drawn = QtGui.QImage(path)
    width = int(round(height * drawn.width() / drawn.height())) if not drawn.isNull() and drawn.height() else height
    return '<img src="%s" width="%d" height="%d">' % (QtCore.QUrl.fromLocalFile(path).toString(), width, height)
