"""Unit tests for the shared rollout gate (scripts/_rollout_utils.py).

Covers the warning-first level-flip logic itself and — the point of the
refactor — that every date-gated CI gate imports ``rollout_level`` /
``BLOCKING_FROM`` from ``_rollout_utils`` instead of hardcoding its own copy
(which used to let the five gates drift whenever the fleet rollout date
changed).
"""

from __future__ import annotations

import datetime as dt
import importlib.util
import sys
from pathlib import Path

import pytest

import _rollout_utils

SCRIPTS_DIR = Path(__file__).resolve().parent.parent / "scripts"

# The five warning-first baseline gates that must share the rollout gate.
GATE_SCRIPTS = [
    ("check-workflow-timeouts.py", "check_workflow_timeouts"),
    ("check-dependency-cooldown.py", "check_dependency_cooldown"),
    ("check-gitignore-denylist.py", "check_gitignore_denylist"),
    ("check-public-registry.py", "check_public_registry"),
    ("check-secrets-patterns-excluded.py", "check_secrets_patterns_excluded"),
]


def _load_script(filename: str, module_name: str):
    path = SCRIPTS_DIR / filename
    spec = importlib.util.spec_from_file_location(module_name, path)
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    # Register in sys.modules before exec_module (mirrors conftest.py) —
    # dataclasses resolves string annotations via cls.__module__.
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module


def test_blocking_from_is_2027_01_31() -> None:
    assert _rollout_utils.BLOCKING_FROM == dt.date(2027, 1, 31)


def test_rollout_level_warning_before_blocking() -> None:
    before = _rollout_utils.BLOCKING_FROM - dt.timedelta(days=1)
    assert _rollout_utils.rollout_level(before) == "warning"


def test_rollout_level_error_from_blocking_date() -> None:
    on = _rollout_utils.BLOCKING_FROM
    assert _rollout_utils.rollout_level(on) == "error"
    after = on + dt.timedelta(days=1)
    assert _rollout_utils.rollout_level(after) == "error"


def test_rollout_level_defaults_to_today() -> None:
    # Without an explicit date it should still resolve to a valid level.
    assert _rollout_utils.rollout_level() in ("warning", "error")


@pytest.mark.parametrize("filename,module_name", GATE_SCRIPTS)
def test_gate_uses_shared_rollout(filename: str, module_name: str) -> None:
    """Each date-gated check shares the rollout gate rather than a copy."""
    module = _load_script(filename, module_name)
    # The gate re-exports the shared objects by identity, not a new copy.
    assert module.BLOCKING_FROM is _rollout_utils.BLOCKING_FROM
    assert module.rollout_level is _rollout_utils.rollout_level
    # The gate must not redefine the date or the level-flip scaffold inline.
    source = (SCRIPTS_DIR / filename).read_text()
    assert "BLOCKING_FROM = _dt.date(" not in source
    assert "today >= BLOCKING_FROM" not in source