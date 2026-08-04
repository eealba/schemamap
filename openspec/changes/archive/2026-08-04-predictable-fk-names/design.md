## Context

The SchemaMap app stores each table as its own JSON file under `<workspace>/<system_id>/<module_id>/<TABLE>.json`, with `foreign_keys` and `indexes` as flat arrays of metadata. Today the `constraint_name` / `index_name` fields are hand-typed in their respective editors (FK defaults to `FK_{table_name}`; index defaults to empty), so names across `/Users/enrique/git/schemamap-insurance-pension-core/schema` are inconsistent and uninformative.

This change lands:
1. A deterministic generator in core (`core/fk_naming.py`) that produces Oracle-compliant names of the form `FK_<TABLE>_<NN>` for foreign keys and `IX_<TABLE>_<NN>` for indexes — 1-based, zero-padded, positional per source table.
2. Two bulk-regen scripts (one for FKs, one for indexes) that rewrite only the affected field on each table file.
3. The FK and Index editors are upgraded: the name field is **pre-filled** with the next free auto name on add (showing the existing name on edit), the user can accept the suggestion or type any other, and a duplicate on the same table is rejected on save.

Core must remain UI-agnostic; both editors must call into core, never re-implement the algorithm.

## Goals / Non-Goals

**Goals:**
- Pure stdlib generators in `core/fk_naming.py` with zero UI dependencies.
- Stable, reproducible names: same input → same output, every time.
- Two one-shot, idempotent scripts (FK + index) that rewrite only the affected field on each table file.
- Both editors (FK, Index) pre-fill the name field with the next free auto name on add; on edit they show the existing name. The user can accept the suggestion or override it. Duplicates on the same table are rejected on save.

**Non-Goals:**
- Changing FK / index semantics (column lists, target, on-delete, unique, etc.) — only the name.
- Backfilling any new metadata field in the JSON.
- Touching lookup values, queries.json, or system metadata files.
- Stable, content-derived name counters (the rule is positional by design).

## Decisions

### D1. Algorithm lives in core, called from both UI and the bulk scripts
- **Choice**: Two functions in `core/fk_naming.py`: `generate_fk_constraint_name(source_table, existing_fks_count)` and `generate_index_name(source_table, existing_indexes_count)`. Both editors import them; both bulk scripts import them. Internally they share a single `_positional_name(prefix, ...)` helper so the two formulas cannot drift.
- **Why**: One source of truth. A future tweak (e.g. cap change, prefix swap) lands once and is picked up everywhere.
- **Alternative considered**: Inline the algorithm in the editor and re-use from the script. Rejected: two definitions drift, and the specs require both editors to delegate to core.

### D2. Generator signature: `(source_table: str, existing_count: int) -> str`
- **Why**: Matches the corporate rule: the name depends only on which table it lives on and where it sits in that table's array. The caller passes the count; the function is pure.
- **Alternative considered**: `(source_table, *other_metadata)`. Rejected: the rule has no other inputs; extra args would invite callers to misuse them (e.g. passing target table to influence the FK name).

### D3. Bulk-regen scripts are separate CLIs, not `Workspace` methods
- **Choice**: Two top-level scripts: `scripts/regenerate_fk_names.py` and `scripts/regenerate_index_names.py`. Each takes `--workspace <path>` and `--dry-run`. They never import tkinter.
- **Why**: The scripts live outside the GUI process; they have no need for reverse indexes, lazy loading, or any of the Workspace runtime. Keeping them script-level also means a CI step can call them without booting Python+tkinter.
- **Alternative considered**: Add a `Workspace.regenerate_*_names()` method. Rejected: it would force the GUI process or a headless harness to construct a full `Workspace` just to walk JSON files — overkill.

### D4. The index is positional, not stable
- **Choice**: `existing_count` is the 0-based array position of the FK / index in its source table. The script uses the index; the editor uses the same index (passed in by the caller for edits, defaulted to `len(table.foreign_keys)` / `len(table.indexes)` for adds).
- **Why**: Matches the corporate rule literally. The number IS the position. Stable, content-derived counters would diverge from the rule.
- **Trade-off**: Reordering an FK / index array renames every subsequent entry on that table. The specs call this out. Acceptable because the bulk scripts are idempotent and the rewriter is a single pass.
- **Alternative considered**: Hash the source column + target triple to derive a stable counter. Rejected: off-spec and produces numbers that are no longer "1, 2, 3, …" (which is what the rule says).

### D5. No read-only preview field
- **Choice**: The Constraint Name / Index Name entry is the only name field on the dialog. It is editable, pre-filled with the next free auto name on add, pre-filled with the existing name on edit. There is no separate "Generated Name" row.
- **Why**: Two fields showing the same thing (one editable, one not) is visual noise and a UX pitfall — the user is left wondering which one will be saved. One field, pre-selected on add, removes the ambiguity.
- **Alternative considered**: Keep the preview field for reference and make it the fall-back when the editable field is empty. Rejected: the auto-prefill already covers the common case ("I want the next name"), the editable field covers the override case ("I want a custom name"), and a preview row covers nothing the editable field doesn't.

### D6. Pre-fill on add selects the value and focuses the entry
- **Choice**: When the editor opens for an add, the name field is set to the auto name, all of its text is selected, and the entry has keyboard focus. The user can press Tab to move on or start typing to override.
- **Why**: Mirrors how a "name suggestion" works in most modern tools. Saves a click + select for the common "accept" case.
- **Alternative considered**: Pre-fill without selecting. Rejected: the user has to clear the field manually if they want to override, which is wasted effort.

### D7. Duplicate-name check happens in the editor before save
- **Choice**: The editor computes the set of existing names on the same source table at construction time and rejects a save when the chosen name collides. The workspace's `put_table` is the final gate, but the early check gives immediate feedback.
- **Why**: A duplicate FK / index name on the same table is a runtime error in the underlying DB; surfacing it in the editor prevents the operator from a Save → error → Save round-trip.
- **Alternative considered**: Trust the workspace layer. Rejected: a fast, in-process check costs ~nothing and gives a friendlier error message.

### D8. Idempotence strategy
- **Choice**: Each script computes the new name and only writes the file when at least one entry name differs from the current value. It also preserves original JSON formatting (`indent=2`, `ensure_ascii=False`, `sort_keys=False`) so the diff is minimal and reviewable.
- **Why**: Re-runs are safe; a CI step can call them every night without producing noise.
- **Alternative considered**: Always write. Rejected: mtime churn for unchanged files is annoying in code review and in IDEs that watch the file tree.

## Risks / Trade-offs

- **R1. Reordering churn** → Inserting, deleting, or reordering an FK / index renames every subsequent entry on that table. Mitigation: the bulk scripts handle it in one pass, and the specs document the behaviour. Upgrade path: persist a per-table name map in the table JSON if stable names ever become required.
- **R2. JSON formatting drift** → `json.dump` may re-order keys or re-indent. Mitigation: keep the script I/O path tiny and load+save through a single helper so any future "preserve key order" tweak is one function.
- **R3. Large bulk diff on the target workspace** → Reviewers will see many lines changed (every FK / index name in every table). Mitigation: scripts write only changed files, summary prints the count, and a `--dry-run` flag lets users preview the change set before committing.
- **R4. Loss of disambiguation in the name** → `FK_ENTIDAD_03` and `IX_ENTIDAD_03` do not say which table `entidad` references. The target is still in the JSON `target_*` fields; only the name drops it. Mitigation: searches for "FK pointing to cat_pais" must open the JSON, but that's a workspace search problem the rule does not need to solve.
- **R5. Pre-fill fails when source table is unusable** → e.g. empty `table_name`. Mitigation: catch `ValueError` from the generator and pre-fill with `""`; `_save` then rejects the empty name with a clear error.

## Migration Plan

1. Land `core/fk_naming.py`, the editor changes, and the two scripts; no data move.
2. Run `scripts/regenerate_fk_names.py --workspace /Users/enrique/git/schemamap-insurance-pension-core/schema --dry-run` to review the FK diff set; do the same for `scripts/regenerate_index_names.py`.
3. Drop `--dry-run` for each. Commit the resulting data diff as a single change.
4. Rollback: revert the commit. No schema structural change, so revert is clean.

## Open Questions

- Do we want a `--only-system` / `--only-module` filter on the scripts for staged rollouts across systems? Defer until first real use.
- Should the editor show the name field in monospace (it is an identifier) or the default font? Defer to first UI pass; default font is fine.
