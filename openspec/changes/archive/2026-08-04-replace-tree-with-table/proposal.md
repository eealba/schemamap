## Why

The left-hand navigation is a system → module → table tree, which becomes slow to browse once a workspace holds hundreds of tables and hides the Kingdom classification (currently only embedded in free-text descriptions). Users need a flat, alphabetically-sorted table grid per module with an explicit, physical Kingdom attribute that can be filtered and maintained.

## What Changes

- **Replace the navigation tree with a table view**: remove the system/module/table `ttk.Treeview` and render a table grid with columns **Name**, **Kingdom**, **Description**, sorted alphabetically by table name.
- **Module selector**: a `ttk.Combobox` above the grid selects the module (entries disambiguated across systems). Selecting a module loads its tables.
- **Kingdom filters**: four checkboxes next to the combobox with descriptive labels — `Kingdom 1 — Entities`, `Kingdom 2 — Roles/Associations`, `Kingdom 3 — Catalogs/Lookups`, and `Unclassified` — filter the grid rows (OR semantics; all unchecked = show all). The same descriptive labels appear in the grid's Kingdom column.
- **Name filter box**: a text box above the grid filters rows live as the user types (or deletes letters); only tables whose name starts with the typed text are shown, applied together with the Kingdom checkboxes.
- **Physical Kingdom attribute**: add `"kingdom": 1 | 2 | 3 | null` to each table JSON file, to `schemas/table.json`, and to the typed model. Absent/null = Unclassified. Classification becomes maintainable data, not interpretation.
- **Kingdom maintenance UI**: the table's Kingdom can be edited (combobox in the General tab and/or context-menu classification on the grid row).
- **Keep existing maintenance actions**: add system/module/table, move table, delete, and workspace change polling still work against the new view.
- **Versioning & release notes**: bump version to `0.3.0`, create `CHANGELOG.md`, and add an AGENTS.md rule that every new proposal must create a new version and register a changelog entry.
- **Data migration**: verify compatibility and classify the current tables in `schemamap-insurance-pension-core` (13 tables) by writing their Kingdom attribute.

## Capabilities

### New Capabilities
- `table-list-navigation`: table-based navigation (module combobox + sorted table grid) with Kingdom filter checkboxes and a live name-prefix filter box.
- `table-kingdom`: physical `kingdom` attribute on table metadata — schema, typed model, read/write plumbing, and maintenance UI.

### Modified Capabilities

(none — existing specs cover rules/validation, not navigation or table schema)

## Impact

- **Modified**: `ui/nav_tree.py` (replaced by new `ui/table_list.py`), `ui/main_window.py`, `core/workspace.py` (`TableInfo` + `list_tables()` gain `kingdom`), `core/models.py` (`TableData` gains `kingdom`), `schemas/table.json` (optional `kingdom` enum), `ui/general_tab.py` (Kingdom editor), `core/__init__.py` (version bump to `0.3.0`), `AGENTS.md` (versioning rule).
- **New**: `ui/table_list.py`, `CHANGELOG.md`, `openspec/specs/table-list-navigation/spec.md`, `openspec/specs/table-kingdom/spec.md`.
- **External workspace data**: `schemamap-insurance-pension-core` table JSON files gain a `kingdom` field (6× Kingdom 1, 2× Kingdom 2, 6× Kingdom 3).
- **No breaking changes**: `kingdom` is optional; unclassified tables remain fully valid.
