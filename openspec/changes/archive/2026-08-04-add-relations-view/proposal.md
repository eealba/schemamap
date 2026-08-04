# Proposal: Add Table Relations View

## Why

The detail panel shows a table in isolation (columns, keys, queries), but a schema is a graph: understanding a table means knowing what it depends on (lookup tables) and what depends on it. Today that requires opening each table's Keys/Indexes tab one by one. A dedicated **Relations** view gives the whole dependency picture of the selected table at a glance, including the involved columns and each table's kingdom.

## What Changes

- Add a new **Relations** tab to the right-side `ttk.Notebook` in `ui.detail_panel.DetailPanel`, shown only when a table is selected.
- Render a dependency graph for the selected table:
  - The selected table centered.
  - **Above** it: tables it depends on (FK targets, e.g. `entidad` → `cat_pais`, `cat_tipo_entidad`).
  - **Below** it: tables that depend on it (reverse FK references across the workspace).
- Each node highlights the table name, its kingdom label, and the columns involved in the relation edges.
- Performance guard: the graph is only computed and drawn when (a) the Relations tab is the visible/selected tab AND (b) a table is selected. Switching tabs or selecting a different table triggers a redraw only if needed.
- Core adds a workspace API to resolve both directions of a table's relationships (outgoing FKs + incoming references) without coupling to the UI.
- Backed by a runnable self-check test for the new core relationship resolver.

## Capabilities

### New Capabilities
- `relations-view`: Tabs and graph rendering for a selected table's dependency network, including the lazy render-on-visible guard.
- `table-relations-core`: Workspace API resolving outgoing dependencies and incoming dependents for a table, with columns and kingdom labels per related table.

### Modified Capabilities
<!-- No existing spec requirements change. -->

## Impact

- `core/workspace.py`: new typed relationship-resolver API; no existing method signatures change.
- `ui/detail_panel.py`: wire a new `RelationsTab` into the notebook and the show-table path.
- `ui/relations_tab.py` (new): graph rendering + visible-tab/selected-table render guard.
- `tests/`: new self-check test for the core resolver.
- `core/__init__.py` `__version__` bump (MINOR) and `CHANGELOG.md` entry.
