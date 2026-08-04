## Context

The Relations tab (`ui/relations_tab.py`) renders a single-table dependency graph on a `tk.Canvas`. The user needs the same panel to also show a module-wide graph scoped to whatever tables the left-side `TableList` is currently showing. The left-side grid already has a name filter and four kingdom checkboxes (`ui/table_list.py:74-89`) that drive a hidden-row set inside that grid; we want those to become the source-of-truth for "which tables are visible" so the user reuses muscle memory instead of getting a second filter UI inside Relations.

The existing `Workspace.get_table_relations` (`core/workspace.py:558`) already returns a `TableRelations` value for one table. A new core method will collect edges across a module and let the UI subset by table name. The reverse-FK index (`_reverse_fk_cache`, `core/workspace.py:610`) is the existing infrastructure for finding incoming edges; module-wide rendering is essentially "apply this index over a set of source tables".

## Goals / Non-Goals

**Goals:**
- One additional mode in the Relations tab: **All Tables**, defaulting to **By Table**.
- Module-wide graph reuses the existing canvas drawer; the only new logic is the data path that produces a single combined edge list.
- The set of "visible" tables in All Tables mode is exactly the set of rows the left-side `TableList` shows after its filters apply — no new filter UI.
- Mode and last module are persisted in UI state, matching how the existing name/kingdom filters are persisted (`ui/table_list.py:446-453`, `ui/main_window.py:143-150`).
- Filter changes in `TableList` trigger a re-render in All Tables mode without changing By Table mode.

**Non-Goals:**
- No cross-module module-relations view — only tables inside the active module participate as nodes (FKs can still point to other modules; those targets render as external nodes, but the user does not get a "whole-system" view).
- No layout algorithm rewrite. Module-wide rendering uses the same `_draw` path with a different data shape (combined dependency/dependent edges over many source tables).
- No new dependency.
- No keyboard shortcut for mode switching in v1.

## Decisions

### 1. Mode selector as `ttk.Radiobutton` group, not a second tab

The Relations tab stays a single tab. Two `ttk.Radiobutton`s bound to a shared `tk.StringVar` (values `"by_table"`, `"all_tables"`) sit in a new top `ttk.Frame` above the existing canvas. Rationale: the panel is one visualisation surface, the user said "en el mismo panel 'Relations'", and reusing the existing canvas + scroller avoids two parallel detail views. First use of `Radiobutton` in the app — chosen over `ttk.Combobox` because there are only two options and a binary toggle reads faster.

### 2. New core method `Workspace.get_module_relations`

Signature: `get_module_relations(sys_id, mod_id, allowed_tables: set[str] | None) -> ModuleRelations`.

Returns a new dataclass `ModuleRelations` with:
- `nodes: list[TableInfo]` — exactly the visible in-module tables.
- `edges: list[ModuleEdge]` — each edge has `source: TableInfo`, `target: TableInfo`, `constraint_name`, `local_columns`, `target_columns`, `direction` (always `"internal"` in this restricted graph; the field is retained for forward-compatibility).

Algorithm (**refined**: the graph must show *only* boxes for tables that actually appear in the left-side list, so external/filtered endpoints are dropped entirely rather than rendered as extra nodes):
1. If `allowed_tables is None`, treat it as "all tables in module" (`Workspace.list_tables`). Otherwise intersect the allowed set with the module's real table names (case-insensitive).
2. Every allowed in-module table becomes a node — even with no relations.
3. Walk each allowed table's `foreign_keys`. Emit an edge **only if** the target is in the same module AND its name is in the allowed set (both endpoints visible). FKs to another module, to a filtered-out table, or to a missing table are skipped and add no node.

This makes the reverse-FK index unnecessary for module relations (inbound edges from other modules are external and never shown). Dangling FKs are skipped implicitly because a missing target can never be in the allowed in-module set.

### 3. Visible-table set is owned by `TableList`

`TableList._apply_filters` already iterates rows and toggles `tree.detach` / `tree.move`. After that, the set of visible table names is known. Add a callback hook: `TableList.set_filter_listener(callable)`; on each `_apply_filters` pass, invoke the listener with the visible-name set. `MainWindow` wires this to a method on `DetailPanel` that re-renders the Relations tab if its mode is `all_tables`.

Rationale: avoids two places computing "what is visible". The hook is a single `setattr`/list of one callable, matching the existing `bind_notebook` pattern in `detail_panel.py:34`.

### 4. Render path: `_draw_single` vs `_draw_module`

`_draw` is split into `_draw_single` (By Table, unchanged) and `_draw_module` (All Tables), switched in `_render_if_active`. Both reuse `_draw_node` for box styling and scrollbar/canvas reset.

**Layout (refined)**: `_draw_module` groups nodes into vertical blocks by kingdom (existing importance order), and within each kingdom block arranges rows by dependency level computed from the visible edges — top row = tables that depend on nobody in the block, each lower row depends on a row above. The level computation is extracted to a pure module-level helper `dependency_levels(names, deps)` (topological longest-chain with a cycle guard) so it is unit-testable without a Tk root. Edges are arrowed lines pointing from the dependent table to the table it depends on.

Rationale: kingdom-first grouping matches the left-side kingdom filters; per-kingdom dependency layering makes the FK hierarchy readable instead of a single flat band.

### 5. State persistence in `get_ui_state` / `_restore_ui_state`

`TableList.get_ui_state` already returns a dict with `name_filter` and `kingdom_filters`. Add a new key `"relations_mode": "by_table" | "all_tables"` to the **MainWindow-level** UI state (not the table list) because the mode belongs to the detail panel, not the table list. `MainWindow._restore_ui_state` sets the radiobutton value on the `DetailPanel` after constructing it.

### 6. Module-change and tab-change triggers

`DetailPanel.show_module(sys_id, mod_id)` currently calls `self._relations_tab.clear()`. In All Tables mode this becomes a redraw against the new module's tables. `MainWindow._on_select` (table vs module vs system routing, `main_window.py:68-77`) is the central switch; we add one branch: when the selection is a module **and** mode is All Tables, route through `DetailPanel.show_module_graph(sys_id, mod_id)` instead of the current `show_module` placeholder.

## Risks / Trade-offs

- **[Risk] Module with hundreds of tables → graph gets unreadable** → Mitigation: same canvas + scrollbars. We do not enforce a soft cap in v1, but the existing `_draw_node` already abbreviates long FK lists. The user asked for "only the visible ones on the left", so the count is bounded by the filter, not the module.
- **[Risk] Filter listener is called on every keystroke → many redraws** → Mitigation: filter listener is debounced via `self.after(150, ...)` in the listener registration site, same pattern as the existing `trace_add("write", ...)` on the name entry. Cheaper than throttling inside the canvas.
- **[Risk] First-time reverse-FK scan for a large workspace can take seconds** → Mitigation: this scan already happens on first `get_table_relations` call; not a new cost. Documented as "first relations query builds the index" in `table-relations-core` already.
- **[Trade-off] External FK targets render as nodes even when the target module/table is huge** → we cap with a "this target lives in another module — `mod_billing/INVOICES`" label inside the node; do not auto-load the foreign module's tables.
- **[Trade-off] Renaming a column in another tab does not redraw the module graph** → matches existing behaviour: By Table mode also defers until tab becomes active or selection changes.

## Migration Plan

- No data migration. No schema change. Per-table JSON files are untouched.
- Rollback: delete the mode selector widget from `RelationsTab.__init__` and the All Tables branch in `_render_if_active`; everything else continues to work. No persistent state loss beyond the (acceptable) re-default to By Table.
- Versioning: bump `__version__` in `core/__init__.py` (MINOR) and add `## [X.Y.Z] - YYYY-MM-DD` entry to `CHANGELOG.md` under **Added**.

## Open Questions

- Should the module-wide graph colour FKs differently when both endpoints are inside the module vs when one is external? **Default proposal: no**, keep existing edge styling. Decide during implementation if the visual gets noisy.
- Should the "clear on system selection" behaviour be retained, or should we auto-default back to By Table when the user picks a single table? **Default proposal: keep clear, the user re-selects the mode on next module open.** Persistence handles cross-restart, not cross-selection.
