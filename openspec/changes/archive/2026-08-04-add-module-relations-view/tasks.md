## 1. Core: module-relations API

- [x] 1.1 Add `ModuleRelations` and `ModuleEdge` dataclasses to `core/models.py` (fields per design §2 / `table-relations-core` delta).
- [x] 1.2 Implement `Workspace.get_module_relations(sys_id, mod_id, allowed_tables)` in `core/workspace.py`: enumerate module tables, resolve each FK via existing `_resolve_target_info`, filter by allowed set, attach incoming edges from the reverse-FK index, return `ModuleRelations`.
- [x] 1.3 Reuse existing reverse-FK index; do not introduce a second cache.
- [x] 1.4 Skip dangling FKs; skip edges with neither endpoint in the allowed set (None → "all tables in module").

## 2. UI: filter-change hook in TableList

- [x] 2.1 In `ui/table_list.py`, add a single-slot filter listener registration (`set_filter_listener(callable)`); invoke it at the end of `_apply_filters` with the current visible-name set.
- [x] 2.2 Debounce the listener with `self.after(150, ...)` to coalesce keystrokes.

## 3. UI: Relations tab mode selector

- [x] 3.1 In `ui/relations_tab.py`, add a `ttk.Frame` above the existing canvas hosting two `ttk.Radiobutton`s bound to a shared `tk.StringVar` (values `"by_table"`, `"all_tables"`); default `"by_table"`.
- [x] 3.2 Expose `set_mode(mode)` and `get_mode()` on `RelationsTab`; trace the variable so a mode change triggers `_render_if_active`.
- [x] 3.3 Refactor `_draw` into a thin dispatcher: `_draw_single(relations)` for By Table, `_draw_module(relations)` for All Tables. Both share `_draw_node` / `_draw_edges` / `_group_nodes` / `_kingdom_rows`.

## 4. UI: module-graph render path

- [x] 4.1 Implement `_draw_module(module_relations: ModuleRelations)` in `ui/relations_tab.py`: lay out in-module source tables as a horizontal band, outgoing targets above, incoming sources below; arrowed edges.
- [x] 4.2 External (out-of-module) target/source nodes show a `module/table` subtitle inside the node box.
- [x] 4.3 Empty-state placeholder when no module is active in All Tables mode.

## 5. UI: wiring

- [x] 5.1 In `ui/detail_panel.py`, route `show_module` to the new module-graph redraw when mode is `all_tables`; keep current `clear()` for `by_table`.
- [x] 5.2 In `ui/main_window.py`, after constructing `DetailPanel`, register the Relations redraw callback as the `TableList` filter listener; wire `_on_select` so module selection re-renders in All Tables mode.
- [x] 5.3 Persist `"relations_mode"` in `MainWindow.get_ui_state` / `_restore_ui_state`; restore the radiobutton value on startup.

## 6. Verification

- [x] 6.1 Run `python -m compileall core ui` (or existing lint command) to catch syntax/import errors.
- [ ] 6.2 Manual check: open a module with at least 2 internal FKs and 1 external FK; switch modes; toggle kingdom filter; verify graph updates and mode persists across restart.
- [x] 6.3 Bump `__version__` in `core/__init__.py` (MINOR) and add `## [X.Y.Z] - YYYY-MM-DD` entry to `CHANGELOG.md` under **Added**.
