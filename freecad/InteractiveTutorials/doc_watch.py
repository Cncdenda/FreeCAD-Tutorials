# SPDX-License-Identifier: LGPL-2.1-or-later
# SPDX-FileCopyrightText: 2026 Daniel Parr
#
# Watches the tutorial's document: is it the active one (otherwise the tutorial pauses), and is it still open.
# Only this document counts; what the user does in their own files does nothing here.
import FreeCAD


class DocWatch:
    def __init__(self, name, on_active, on_closed):
        self.name = name
        self.on_active = on_active  # (bool) the tutorial's document is the active one
        self.on_closed = on_closed
        FreeCAD.addDocumentObserver(self)

    def slotActivateDocument(self, doc):
        self.on_active(doc.Name == self.name)

    def slotDeletedDocument(self, doc):
        if doc.Name == self.name:
            self.on_closed()

    def stop(self):
        try:
            FreeCAD.removeDocumentObserver(self)
        except Exception:
            pass
