# SPDX-License-Identifier: LGPL-2.1-or-later
# SPDX-FileCopyrightText: 2026 Daniel Parr
#
# The icon of a FreeCAD command, taken from the user's own FreeCAD at run time (so it matches their icon theme;
# nothing is downloaded or shipped). In a step's text every {cmd:...} gets its icon in front, in line height,
# and every {key:...} (a keyboard shortcut, navigation.py) gets it behind: "V, F [icon]".
# A command FreeCAD does not know (e.g. its workbench is missing) simply has no icon.
import re

from .qt import QtCore, QtGui, QtWidgets

PATTERN = re.compile(r"\{cmd:([A-Za-z0-9_]+)\}")
KEY = re.compile(r"\{key:([A-Za-z0-9_]+)\}")
SCHEME = "cmdicon"
_resources = None  # {file name without extension: path} of FreeCAD's built-in pictures, read once


def _built_in(pixmap):
    """The path of a built-in picture by its name, also in subfolders (Sketcher keeps its own in
    ":/icons/geometry/..."), or ""."""
    global _resources
    if _resources is None:
        _resources = {}
        found = QtCore.QDirIterator(":/icons", QtCore.QDirIterator.Subdirectories)
        while found.hasNext():
            path = found.next()
            stem, dot, ext = path.rpartition("/")[2].rpartition(".")
            if dot and ext.lower() in ("svg", "png", "xpm"):
                _resources.setdefault(stem, path)
    return _resources.get(pixmap, "")


def icon(name):
    """The command's icon, or an empty QIcon."""
    try:
        import FreeCADGui
        command = FreeCADGui.Command.get(name)
        if command is None:
            return QtGui.QIcon()
        actions = command.getAction()
        if actions and not actions[0].icon().isNull():
            return actions[0].icon()
        pixmap = command.getInfo().get("pixmap", "")
        for path in (pixmap, ":/icons/%s.svg" % pixmap, ":/icons/%s.png" % pixmap, _built_in(pixmap)):
            if pixmap and path and QtCore.QFile.exists(path):  # QFile also knows FreeCAD's built-in ":/icons/..."
                return QtGui.QIcon(path)
    except Exception:
        pass
    return QtGui.QIcon()


def mark(text):
    """The text with a picture link in front of every {cmd:...} whose icon is known (IconText draws it)."""
    def with_icon(match):
        if icon(match.group(1)).isNull():
            return match.group(0)
        return "![](%s:%s) %s" % (SCHEME, match.group(1), match.group(0))

    def key_icon(match):
        if icon(match.group(1)).isNull():
            return match.group(0)
        return "%s ![](%s:%s)" % (match.group(0), SCHEME, match.group(1))
    return KEY.sub(key_icon, PATTERN.sub(with_icon, text))


def report(text, browser):
    """For the debug log: each icon the text asks for, whether FreeCAD has it, whether the text got it."""
    parts = []
    names = set(IMAGE.findall(text))
    for name in sorted(set(PATTERN.findall(text)) | set(KEY.findall(text)) | names):
        found = icon(name)
        stored = browser.document().resource(QtGui.QTextDocument.ImageResource, QtCore.QUrl("%s:%s" % (SCHEME, name)))
        parts.append("%s: icon=%s marked=%s stored=%s" % (
            name, "null" if found.isNull() else "ok %s" % [s.width() for s in found.availableSizes()][:3],
            name in names, type(stored).__name__ if stored is not None else None))
    html = browser.toHtml()
    parts.append("img in html: %d %s" % (html.count("<img"), re.findall(r'<img[^>]*>', html)[:2]))
    return " | ".join(parts)


IMAGE = re.compile(r"\]\(%s:([A-Za-z0-9_]+)\)" % SCHEME)


MARK = "\u00a7\u00a7"  # placeholder around a command name while the markdown is read: "§§Name§§"


class IconText(QtWidgets.QTextBrowser):
    """The step text: draws the command icons that mark() put in, as high as a line of text.
    Qt's markdown reader makes no picture of "![](cmdicon:...)" (seen in FreeCAD 26.3), so the mark becomes a
    placeholder "§§Name§§" while the markdown is read, and the icon is then put in its place with a text cursor."""

    def _image(self, name):
        height = max(12, int(self.fontMetrics().height() * 0.95))
        ratio = self.devicePixelRatioF() or 1.0
        pixmap = icon(name).pixmap(QtCore.QSize(int(height * ratio), int(height * ratio)))
        if pixmap.isNull():
            return None
        image = pixmap.toImage().scaled(int(height * ratio), int(height * ratio),
                                        QtCore.Qt.KeepAspectRatio, QtCore.Qt.SmoothTransformation)
        image.setDevicePixelRatio(ratio)
        return image

    def setMarkdown(self, text):
        text = re.sub(r"!\[\]\(%s:([A-Za-z0-9_]+)\)" % SCHEME, lambda m: MARK + m.group(1) + MARK, text)
        super().setMarkdown(text)
        document = self.document()
        pattern = QtCore.QRegularExpression("%s([A-Za-z0-9_]+)%s" % (MARK, MARK))
        cursor = document.find(pattern)
        while not cursor.isNull():
            name = cursor.selectedText()[len(MARK):-len(MARK)]
            image = self._image(name)
            cursor.removeSelectedText()
            if image is not None:
                url = "%s:%s" % (SCHEME, name)
                document.addResource(QtGui.QTextDocument.ImageResource, QtCore.QUrl(url), image)
                picture = QtGui.QTextImageFormat()
                picture.setName(url)
                ratio = image.devicePixelRatio() or 1.0
                picture.setWidth(image.width() / ratio)
                picture.setHeight(image.height() / ratio)
                picture.setVerticalAlignment(QtGui.QTextCharFormat.AlignMiddle)
                cursor.insertImage(picture)
            cursor = document.find(pattern, cursor)

    def loadResource(self, kind, url):
        if url.scheme() == SCHEME:
            image = self._image(url.path())
            if image is not None:
                return image
        return super().loadResource(kind, url)
