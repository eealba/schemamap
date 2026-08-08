"""
Pure identifier-routing helpers for foreign keys.

ADR-002 prescribes that cross-module foreign keys should point at
the public UUID (or, when unavailable, the business key) of the
target table rather than at the internal NUMBER surrogate. This
module encapsulates that rule so the workspace layer and the
relations view can both ask "given this FK and that target, which
column does the FK actually resolve to?" without duplicating the
decision.

The function is intentionally pure and tkinter-free. It takes a
target `TableData` (or any object with the same shape) and a list
of declared `target_columns` and returns the column name on the
target that the FK should be considered to point to.
"""
from typing import Iterable, List, Optional


def _normalize_target_columns(declared: Optional[Iterable[str]]) -> List[str]:
    if not declared:
        return []
    return [str(c) for c in declared if c]


def resolve_fk_target_column(target_table, declared_target_columns) -> Optional[str]:
    """Return the column on `target_table` the FK should resolve to.

    Resolution order:
      1. A declared column that matches the target's `public_id`.
      2. A declared column that matches any of the target's
         `business_key` columns (semantic names are ignored).
      3. The first declared column as a fallback.

    Returns `None` when the FK declares no target columns.
    """
    declared = _normalize_target_columns(declared_target_columns)
    if not declared:
        return None

    identifiers = getattr(target_table, "identifiers", None) or {}

    public_id = identifiers.get("public_id")
    if public_id and public_id in declared:
        return public_id

    business_key = identifiers.get("business_key") or {}
    bk_columns = set()
    if isinstance(business_key, dict):
        bk_columns = {str(v) for v in business_key.values() if v}
    for col in declared:
        if col in bk_columns:
            return col

    return declared[0]


def matched_identifier_kind(target_table, resolved_column: Optional[str]) -> Optional[str]:
    """Return 'public_id', 'business_key', or None for the kind of column
    `resolved_column` represents on `target_table`. None when no
    identifiers block is declared or the column is not part of it.
    """
    if not resolved_column:
        return None
    identifiers = getattr(target_table, "identifiers", None) or {}
    if identifiers.get("public_id") == resolved_column:
        return "public_id"
    bk = identifiers.get("business_key") or {}
    if isinstance(bk, dict) and resolved_column in {str(v) for v in bk.values() if v}:
        return "business_key"
    return None
