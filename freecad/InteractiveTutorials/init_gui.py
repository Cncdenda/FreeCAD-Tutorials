# SPDX-License-Identifier: LGPL-2.1-or-later
# SPDX-FileCopyrightText: 2026 Daniel Parr
#
# FreeCAD imports freecad.<Name>.init_gui at the start of the GUI (namespaced addon, <other/> content).
# Kept light: only the command and its place are registered; everything else is imported on first use.
from . import place

place.install()

try:  # developer tool only (not in the public repository): every error of the addon into error.log
    from . import debug_log
    debug_log.install_error_hook()
except ImportError:
    pass
