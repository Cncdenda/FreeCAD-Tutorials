# SPDX-License-Identifier: LGPL-2.1-or-later
# SPDX-FileCopyrightText: 2026 Daniel Parr
#
# Creator mode (Shift+click on "Tutorials"): the same panel with an extra row for the creator.
# There a tutorial is made: new tutorial, record / save / discard steps, edit texts, find commands, pictures.
from . import user_mode


def open():
    user_mode.start(creator=True)
