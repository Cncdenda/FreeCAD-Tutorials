"""Buttons in one row while they fit, the rest in the next row (large fonts, a narrow panel)."""


def _clear(row):
    while row.count():
        row.takeAt(0)  # widgets stay alive, they are added again


def _snug(widget):
    """A button only as wide as its text (and icon) needs. Qt's own buttons are at least 80 pixels wide
    (more on a scaled screen), "Back" and "Next" got far more room than they need."""
    from .qt import QtWidgets
    if not isinstance(widget, QtWidgets.QPushButton) or widget.isHidden():
        return
    metrics = widget.fontMetrics()
    width = metrics.horizontalAdvance(widget.text()) + int(metrics.height() * 1.3)
    if not widget.icon().isNull():
        width += widget.iconSize().width() + 4
    if widget.menu() is not None:  # the small arrow of a button with a menu (the colour button)
        width += metrics.height()
    widget.setFixedWidth(width)


def _width(widget):
    """The width the layout will really give it: at least its minimum (a style sheet may raise that above
    the fixed width, the log showed min 80 / max 51), else its wish up to its maximum."""
    if widget.isHidden():
        return 0
    return max(widget.minimumWidth(), min(widget.sizeHint().width(), widget.maximumWidth()))


def arrange(rows, widgets, room, stretch_before=None):
    """Puts widgets in their order into rows (QHBoxLayouts); a row that is full continues in the next.
    Hidden widgets take no room. A stretch goes before stretch_before (right-aligned from there on); rows
    before the one holding it are left-aligned, rows after it right-aligned."""
    for widget in widgets:
        widget.ensurePolished()  # the panel's font size from its style sheet, else the width is too small
        _snug(widget)
    spacing = max(rows[0].spacing(), 6)
    placed = [[] for _ in rows]
    index, used = 0, 0
    for widget in widgets:
        need = _width(widget)
        if need and used and used + spacing + need > room and index < len(rows) - 1:
            index, used = index + 1, 0
        placed[index].append(widget)
        if need:
            used += need + (spacing if used else 0)
    holder = next((i for i, items in enumerate(placed) if stretch_before in items), len(placed))
    for number, (row, items) in enumerate(zip(rows, placed)):
        _clear(row)
        if number > holder:  # after the row with stretch_before: right-aligned like the right group
            row.addStretch()
        for widget in items:
            if widget is stretch_before:
                row.addStretch()
            row.addWidget(widget)
        if number < holder:  # before it: left-aligned like the left group
            row.addStretch()
