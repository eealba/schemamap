"""Oracle-compliant SQL constraint / index name generator.

Public surface:

* :func:`generate_fk_constraint_name`    -> ``FK_<TABLE>_<NN>``
* :func:`generate_index_name`            -> ``IX_<TABLE>_<NN>``

Both functions share the same shape: a 2-3 character prefix, the
source table upper-cased and truncated to 23 characters, and a
1-based, zero-padded, 2-digit positional index of the object
inside the source table's array. The result never exceeds the
Oracle 30-character limit.

The module is UI-agnostic: no tkinter import, no I/O, no globals.
"""
from typing import List


_FK_PREFIX = "FK_"
_INDEX_PREFIX = "IX_"
_TABLE_CAP = 23
_HARD_CEILING = 30


def _positional_name(prefix: str, source_table: str, existing_count: int) -> str:
    if existing_count < 0:
        raise ValueError("existing_count must be >= 0")
    if not prefix or len(prefix) < 2 or not prefix.endswith("_"):
        raise ValueError("prefix must end with '_' and be at least 2 chars")

    clean_table = source_table.upper().strip()
    short_table = clean_table[:_TABLE_CAP].rstrip("_")
    if not short_table:
        raise ValueError("source_table must contain at least one alphanumeric character")

    name = "{}{}_{:02d}".format(prefix, short_table, existing_count + 1)
    if len(name) > _HARD_CEILING:
        name = name[:_HARD_CEILING].rstrip("_")
    return name


def generate_fk_constraint_name(source_table: str, existing_fks_count: int) -> str:
    """Return the next FK constraint name for ``source_table``.

    ``existing_fks_count`` is the number of FKs already on the
    source table *before* the new one is added (0-based position
    of the new FK). For append-style insertion pass the array
    length; for edit / replace pass the index.

    Raises :class:`ValueError` if ``source_table`` is empty after
    sanitisation or if ``existing_fks_count`` is negative.
    """
    return _positional_name(_FK_PREFIX, source_table, existing_fks_count)


def generate_index_name(source_table: str, existing_indexes_count: int) -> str:
    """Return the next index name for ``source_table``.

    Same contract as :func:`generate_fk_constraint_name` but
    produces ``IX_<TABLE>_<NN>``.
    """
    return _positional_name(_INDEX_PREFIX, source_table, existing_indexes_count)


def all_fk_names_for(source_table: str, fk_count: int) -> List[str]:
    """Return the FK names ``fk_count`` FKs would produce on ``source_table``."""
    return [generate_fk_constraint_name(source_table, i) for i in range(fk_count)]


def all_index_names_for(source_table: str, idx_count: int) -> List[str]:
    """Return the index names ``idx_count`` indexes would produce on ``source_table``."""
    return [generate_index_name(source_table, i) for i in range(idx_count)]


if __name__ == "__main__":
    # ── FK naming ────────────────────────────────────────────────
    assert generate_fk_constraint_name("cliente", 0) == "FK_CLIENTE_01"
    assert generate_fk_constraint_name("entidad", 2) == "FK_ENTIDAD_03"
    assert generate_fk_constraint_name("transferencias", 0) == "FK_TRANSFERENCIAS_01"
    assert generate_fk_constraint_name("a" * 25, 0) == "FK_" + ("A" * 23) + "_01"
    assert len(generate_fk_constraint_name("a" * 25, 99)) == 30
    assert len(generate_fk_constraint_name("a" * 23, 5)) == 29

    # ── Index naming ─────────────────────────────────────────────
    assert generate_index_name("cliente", 0) == "IX_CLIENTE_01"
    assert generate_index_name("entidad", 2) == "IX_ENTIDAD_03"
    assert generate_index_name("a" * 25, 0) == "IX_" + ("A" * 23) + "_01"
    assert len(generate_index_name("a" * 25, 99)) == 30

    # ── Shared edge cases ────────────────────────────────────────
    for fn in (generate_fk_constraint_name, generate_index_name):
        try:
            fn("", 0)
        except ValueError:
            pass
        else:
            raise AssertionError("empty source_table should raise")
        try:
            fn("___", 0)
        except ValueError:
            pass
        else:
            raise AssertionError("pure-underscore source_table should raise")
        try:
            fn("ok", -1)
        except ValueError:
            pass
        else:
            raise AssertionError("negative existing_count should raise")

    print("core.fk_naming: self-check OK")
