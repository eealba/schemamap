## Why

Today `constraint_name` on every FK and `index_name` on every index are hand-typed in their respective editors (FK defaults to `FK_{table_name}`; index defaults to empty), so names are inconsistent across the workspace and meaningless for grep/SQL. We need a deterministic generator that produces Oracle-compliant `FK_<TABLE>_<NN>` / `IX_<TABLE>_<NN>` identifiers and apply it to every existing table, while making the editors pre-fill the next free name on add so future entries are also consistent.

## What Changes

- Add a new core utility `core/fk_naming.py` exposing `generate_fk_constraint_name(source_table, existing_fks_count)` and `generate_index_name(source_table, existing_indexes_count)`. Both produce 1-based, zero-padded, 2-digit positional names of the form `<PFX>_<TABLE>_<NN>` (Oracle 30-char safe).
- Bulk-regenerate every `foreign_keys[*].constraint_name` in the target workspace `/Users/enrique/git/schemamap-insurance-pension-core/schema` using the FK generator. Add a second script for `indexes[*].index_name`.
- `core.fk_naming` is pure stdlib, no tkinter import, reusable from the UI and from the bulk scripts.
- Update `ui/foreign_key_editor.py`:
  - On **add**, the Constraint Name field is **pre-filled** with the next free `FK_<TABLE>_<NN>`, selected and focused.
  - On **edit**, the field shows the existing name.
  - The user can accept the suggestion or type any other. Empty names and duplicates on the same table are rejected on save.
  - The previous read-only "Generated Name" preview field is **removed**.
- Apply the same pattern to `ui/keys_tab.py:IndexEditor` for indexes (`IX_<TABLE>_<NN>`).
- Provide two one-shot scripts `scripts/regenerate_fk_names.py` and `scripts/regenerate_index_names.py` that walk the workspace and rewrite each table's relevant field, writing each table file only (no system-wide rewrite).

## Capabilities

### New Capabilities
- `fk-name-generation`: Core algorithm + bulk-regen script that produces deterministic FK constraint names from a source table and a positional count.
- `fk-editor-auto-name`: UI behaviour for the FK editor: pre-filled, editable Constraint Name on add; existing name on edit; override and duplicate checks.
- `index-name-generation`: Same shape as `fk-name-generation` but for indexes (`IX_` prefix), plus a matching auto-fill in the Index editor and a separate bulk script.

### Modified Capabilities
- `table-relations-core`: No requirement change. Edge `constraint_name` is still whatever the table stores; this change only rewrites the stored value, not the API surface.
- `relations-view`, `module-relations-view`: No requirement change. They consume `constraint_name` as-is.

## Impact

- Code: new / modified files in `core/fk_naming.py`, `ui/foreign_key_editor.py`, `ui/keys_tab.py`; new scripts `scripts/regenerate_fk_names.py` and `scripts/regenerate_index_names.py`; minimal `core/__init__.py` re-export.
- Data: every `<TABLE>.json` in the target workspace has its `foreign_keys[*].constraint_name` and (where present) `indexes[*].index_name` rewritten in place by the scripts. Reviewers will see large diffs — that is expected and correct.
- Dependencies: none (stdlib only).
- UX: existing FKs / indexes render with new names immediately after the scripts run; future adds in the UI get the same rule applied automatically.
