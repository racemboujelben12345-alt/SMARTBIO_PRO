"""Shared White Balance metadata policy for quantitative workflows."""

LOCKED_WB_VALUES = frozenset({"locked", "manual", "fixed"})


def is_locked_white_balance(value: object) -> bool:
    """Return whether metadata explicitly declares a locked/manual WB mode."""
    return isinstance(value, str) and value.strip().lower() in LOCKED_WB_VALUES
