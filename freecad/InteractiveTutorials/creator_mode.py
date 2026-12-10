# SPDX-License-Identifier: LGPL-2.1-or-later
# SPDX-FileCopyrightText: 2026 Daniel Parr
#
# Creator mode (Shift+click on "Tutorials"): the same panel with an extra row for the creator.
# For now it takes the picture of each step; recording and editing the steps come later.
from . import user_mode


def open():
    user_mode.start(creator=True)
