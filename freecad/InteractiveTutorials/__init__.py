# SPDX-License-Identifier: LGPL-2.1-or-later
# SPDX-FileCopyrightText: 2026 Daniel Parr
#
# Interactive tutorials inside FreeCAD.
# One command "Tutorials": a click opens the user mode (choose a tutorial and follow it),
# Shift+click opens the creator mode (record and edit tutorials).
# Every file in this package does one thing (command, version check, language, ...).
import os

PACKAGE = os.path.dirname(os.path.abspath(__file__))
ICONS = os.path.join(PACKAGE, "resources", "icons")
