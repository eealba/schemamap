## Why

The Relations tab currently visualises the foreign-key graph of a **single** table. When auditing or onboarding onto a module, the user has no way to see, at a glance, the relations **across every table in the active module** — they must click each table in turn. The left-side table list already exposes a name filter and kingdom filter; an "All Tables" mode that reuses those filters to scope a module-wide dependency graph removes a click-heavy workflow without introducing new filtering UI.

## What Changes

- Add a second mode in the **Relations** tab: **All Tables**, in addition to the existing **By Table** mode (default).
- A pair of radio buttons at the top of the Relations panel switches between modes. The active mode is part of UI state and persisted across restarts.
- **By Table** keeps current behaviour unchanged (graph for the selected table, redraw on table change).
- **All Tables** renders a single graph whose nodes are **exactly** the tables currently visible in the left-side table list, grouped by kingdom and, within each kingdom, layered by dependency level. Edges are drawn only between two visible tables; foreign keys to filtered-out or other-module tables are omitted (no extra boxes).
- In **All Tables** mode, the graph redraws whenever the left-side table list filters change (name filter, kingdom filter) or the active module changes.
- Switching to the Relations tab while a module is selected (and mode = All Tables) re-renders the graph from current filters; while no table is selected in By Table mode the panel keeps its existing empty/placeholder behaviour.
- New core method `Workspace.get_module_relations(sys_id, mod_id, allowed_tables)` returning edges across the module filtered by the allowed set.

No breaking changes. Existing single-table graph, persistence, tab wiring and detail-panel routing are untouched.

## Capabilities

### New Capabilities
- `module-relations-view`: a new mode in the Relations tab that renders the union of foreign-key edges across all tables in the active module, scoped to the set of tables currently visible in the left-side table list.

### Modified Capabilities
- `relations-view`: extend the existing relations panel with a By Table / All Tables mode selector and re-render triggers; the per-table graph behaviour becomes one of two modes.
- `table-relations-core`: add a new core method that enumerates foreign-key edges across a module and filters by an allowed-table set.

## Impact

- **UI**: `ui/relations_tab.py` (mode selector, new render path, filter-change listener), `ui/main_window.py` / `ui/detail_panel.py` (mode persistence + filter-change routing), `ui/table_list.py` (expose filter-change signal so Relations can subscribe).
- **Core**: `core/workspace.py` — new `get_module_relations` method; reuse existing `_resolve_target_info` and reverse-FK index.
- **No new dependencies**. Standard library only. Tkinter `ttk.Radiobutton` is the first use of the widget in the app.
- **Performance**: a module's FK scan is already cached via the reverse-FK index (`_reverse_fk_cache`). Module-wide rendering scales with the filtered set, not the whole workspace.
