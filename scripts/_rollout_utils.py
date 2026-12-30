#!/usr/bin/env python3
"""Shared rollout-gate scaffolding for the warning-first CI gate scripts.

The five warning-first baseline gates (``check-workflow-timeouts.py``,
``check-dependency-cooldown.py``, ``check-gitignore-denylist.py``,
``check-public-registry.py`` and ``check-secrets-patterns-excluded.py``)
used to each hardcode the same fleet rollout date and duplicate the identical
warning-first ``main()`` scaffold.  Changing the date required editing five
files by hand and nothing enforced they stayed in sync.  This module is the
single source of truth for the rollout gate: the date constant and the
level-flip logic live here once and are imported by all five gates, so they
cannot drift.

The leading underscore marks this as an internal helper shared by sibling
scripts, not a public API.
"""

from __future__ import annotations

import datetime as _dt

# The single fleet-wide rollout date.  Before it the warning-first gates emit
# ``::warning::`` annotations and exit 0; on/after it they emit ``::error::``
# and exit 1.  Change it here once — never in the individual gate scripts.
BLOCKING_FROM = _dt.date(2027, 1, 31)


def rollout_level(today: _dt.date | None = None) -> str:
    """Return the annotation level for a finding reported on *today*.

    Before ``BLOCKING_FROM`` gates are warning-first (``"warning"``); from
    that date they flip to blocking (``"error"``).  *today* defaults to the
    wall clock; tests pass an explicit date to exercise both sides of the
    flip.
    """
    today = today or _dt.date.today()
    return "error" if today >= BLOCKING_FROM else "warning"