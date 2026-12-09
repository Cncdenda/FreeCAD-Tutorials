# SPDX-License-Identifier: LGPL-2.1-or-later
# SPDX-FileCopyrightText: 2026 Daniel Parr
#
# FreeCAD imports freecad.<Name>.init_gui at the start of the GUI (namespaced addon, <other/> content).
# Kept light: only the command and its place are registered; everything else is imported on first use.
from . import place

place.install()
