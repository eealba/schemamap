## 1. Core generator

- [x] 1.1 Create `core/fk_naming.py` with `generate_fk_constraint_name(source_table, existing_fks_count)` returning `FK_<TABLE>_<NN>` (29-char max, 1-based positional).
- [x] 1.2 Re-export `generate_fk_constraint_name` (and `all_fk_names_for` helper) from `core/__init__.py`.
- [x] 1.3 Add a self-check at the bottom of `core/fk_naming.py` covering the basic case, the 23-char cap, the 30-char ceiling, the empty / pure-underscore / negative-count `ValueError` paths; guarded by `if __name__ == "__main__"`.
- [x] 1.4 Add `generate_index_name(source_table, existing_indexes_count)` (mirror of FK, `IX_` prefix) and a shared `_positional_name(prefix, ...)` helper. Cover the index path in the self-check.

## 2. Bulk-regen scripts

- [x] 2.1 `scripts/regenerate_fk_names.py` with `--workspace PATH` and `--dry-run`; iterates `foreign_keys` in order and assigns `generate_fk_constraint_name(local_table, pos)`; idempotent; preserves JSON formatting.
- [x] 2.2 `scripts/regenerate_index_names.py` with the same flags, iterating `indexes` and assigning `generate_index_name(local_table, pos)`; idempotent; preserves JSON formatting.

## 3. UI editor changes (FK)

- [x] 3.1 `ui/foreign_key_editor.py`: drop the read-only "Generated Name" preview row entirely.
- [x] 3.2 On add, pre-fill Constraint Name with `generate_fk_constraint_name(td.table_name, self._fk_index)`, select the text, and focus the entry. On edit, pre-fill with `prefill.constraint_name`.
- [x] 3.3 `_save` requires a non-empty name (no preview fall-back) and rejects duplicates on the same table with a "An FK named 'X' already exists on this table." error.
- [x] 3.4 The editor accepts an optional `index` kwarg (defaults to `len(td.foreign_keys)`). `ui/keys_tab.py:_edit_fk` passes the actual array index.

## 4. UI editor changes (Index)

- [x] 4.1 `ui/keys_tab.py:IndexEditor` accepts required `source_table` and `index` arguments plus an optional `existing_names` list.
- [x] 4.2 On add, pre-fill Index Name with `generate_index_name(source_table, index)`, select the text, and focus the entry. On edit, pre-fill with `prefill.index_name`.
- [x] 4.3 `_save` rejects empty names and duplicates on the same table.
- [x] 4.4 `ui/keys_tab.py:_add_index` and `_edit_index` pass the new arguments (table name, position, current index names).

## 5. Specs

- [x] 5.1 `specs/fk-name-generation/spec.md` rewritten for the new positional rule (algorithm + bulk script).
- [x] 5.2 Replace `specs/fk-editor-optional-name/` with `specs/fk-editor-auto-name/`: pre-filled, editable, no preview, duplicate check.
- [x] 5.3 New `specs/index-name-generation/spec.md` for the index side (algorithm + bulk script + editor auto-fill).
- [x] 5.4 `design.md` updated (D1 split into FK + index; D5 now "no read-only preview"; D6 pre-fill focus; D7 dup check; risks updated).
- [x] 5.5 `proposal.md` updated to cover the index side as a new capability.

## 6. Verification

- [x] 6.1 `python -m core.fk_naming` self-check passes (FK + index paths).
- [x] 6.2 FK script: dry-run + real run on the workspace; second pass is a no-op.
- [x] 6.3 Index script: dry-run + real run on the workspace; second pass is a no-op.
- [x] 6.4 Smoke-import the editors; confirm no algorithm duplication in `ui/foreign_key_editor.py` or `ui/keys_tab.py`.
