#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""No-op editor stub for headless Ren'Py (RENPY_EDIT_PY).

Ren'Py calls edit(filename, lineno) when it wants to open a traceback in an
editor. Inside the devcontainer there is no desktop editor and no xdg-open,
so the hook silently ignores the request.
"""


def edit(filename, lineno):
    """Do not open *filename*; headless SDK must not block on an editor."""
    return None
