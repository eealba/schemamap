## 1. Setup

- [x] 1.1 Create and check out a new feature branch from `main` (e.g. `feat/relations-view`).
- [x] 1.2 Re-read `openspec/changes/add-relations-view/{proposal,design}.md` and the two spec files before coding.

## 2. Core: typed relationship resolver

- [x] 2.1 In `core/models.py`, add `RelationEdge` and `TableRelations` dataclasses with the shape described in `design.md` (D1). Reuse existing `TableInfo` for the related-table side.
- [x] 2.2 In `core/workspace.py`, add a lazily-built `_reverse_fk_cache` and invalidate it from the existing `_invalidate_module_cache()` so it stays coherent with `save_table` / `delete_table` / `move_table`.
- [x] 2.3 Implement `Workspace.get_table_relations(system_id, module_id, table_name) -> TableRelations`. Build `dependencies` from the selected table's own `foreign_keys` and `dependents` from the reverse-index scan; skip dangling targets.
- [x] 2.4 Re-export the new types from `core/__init__.py`.

## 3. UI: Relations tab

- [x] 3.1 Create `ui/relations_tab.py` with `RelationsTab(ttk.Frame)` holding a `tk.Canvas` + scrollbars; implement `show_table()` (stores selection only) and `_render_if_active()` (no-op unless both guards hold).
- [x] 3.2 Implement canvas drawing: center node for the selected table, top region for dependencies, bottom region for dependents; annotate edges with constraint name + columns; color-code nodes by kingdom using `kingdom_label()`; render "(none)" notes for empty regions.
- [x] 3.3 Bind the tab to defer redraw until it is the active notebook tab and clear the canvas when it loses focus.

## 4. Wire into the detail panel

- [x] 4.1 In `ui/detail_panel.py`, construct `RelationsTab`, add it to the notebook as "Relations", include it in `_show_tabs` / `_hide_all`, call `show_table` from `show_table`, and bind `<<NotebookTabChanged>>` to the render guard.
- [x] 4.2 Confirm `show_system` / `show_module` / `show_placeholder` hide the Relations tab alongside the other table-only tabs.

## 5. Self-check

- [x] 5.1 Add a small `tests/test_table_relations.py` that builds a temp workspace, creates a table with two FK targets and a third table referencing it, calls `get_table_relations`, and asserts the dependency/dependent lists match (table names, constraint name, columns, target columns, kingdom).
- [x] 5.2 Run the full test suite (`python -m unittest discover -s tests`) and confirm it passes.

## 6. Versioning & release notes

- [x] 6.1 Bump `__version__` in `core/__init__.py` from `0.3.0` to `0.4.0` (MINOR, new feature).
- [x] 6.2 Add a new top-level `## [0.4.0] - <today>` entry to `CHANGELOG.md` summarising the Relations tab + core resolver, under **Added**.

## 7. Verify, PR, archive

- [ ] 7.1 Open the app against the `schemamap-insurance-pension-core` workspace, select a table, switch to the Relations tab, and verify the three regions render with correct tables / columns / kingdoms and that the render is deferred until the tab is active.
- [ ] 7.2 Wait for user verification of the UI behavior; do not proceed until the user signs off.
- [ ] 7.3 After user approval, offer to create a pull request: push the feature branch and open a PR from `feat/relations-view` to `main` using `gh pr create`.
- [ ] 7.4 After the PR is merged (or on user request once the work is accepted), run `openspec archive add-relations-view` to archive the change.
