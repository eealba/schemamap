## Why

Catalog / lookup tables (`lkp_*`, `lut_*`, `cat_*`) currently have no in-tool
way to maintain their value lists. Engineers either hand-edit raw JSON or fall
back to ad-hoc spreadsheets outside the workspace, which is the single biggest
source of drift between the documented schema and the values the app actually
sees. As more catalog tables land (countries, document types, channels, etc.)
the cost of that drift is growing linearly, so the values editor belongs in
the same place the table definition already lives.

## What Changes

- Add a new **`Values`** tab to the right-hand detail notebook, shown only
  when the selected table matches the catalog/lookup naming patterns
  (`lkp_*`, `lut_*`, `cat_*`). The tab renders a `ttk.Treeview` of the
  table's value rows with the columns `cod_<table>` and one
  `descripcion_<lang>` column per active language profile (`en`, `es`).
- Allow add / edit / delete of value rows from the tab with a small
  per-row form (code + descriptions) and a dedicated delete action.
  Edits write through the core layer and re-render the grid.
- Store values in a sibling JSON file next to the table file:
  `[module_dir]/<TABLE_NAME>.values.json`. One file per table keeps the
  hybrid storage layout intact (table metadata, queries, and values each
  live in isolated, git-friendly files).
- Ship a seed file for the existing `cat_pais` table in the data
  workspace, populated from ISO 3166-1 alpha-2 (Spanish + English names).
- Wire a new core API on `Workspace` (`list_values`, `get_values`,
  `save_values`) and a new `LookupValue` / `LookupValueSet` model pair.
- Bump `__version__` to **0.6.0** (MINOR: new feature) and add a
  `[0.6.0]` entry to `CHANGELOG.md`.

No breaking changes. Existing tables, queries, and modules load unchanged.

## Capabilities

### New Capabilities

- `catalog-lookup-values`: end-to-end capability for catalog/lookup tables
  — values JSON schema, core CRUD API, per-language column derivation,
  and the UI Values tab with add/edit/delete.

### Modified Capabilities

- `table-kingdom`: extend the surface with a `Values` tab and a
  per-table sibling values file, so the kingdom spec acknowledges the new
  data sidecar and naming-pattern gate.
- `workspace-rules`: the rules engine already recognises `lkp_`/`lut_`
  /`cat_` patterns; no requirement change, but the capability is touched
  by the new tab-gate. Listed for traceability only — no delta spec
  required unless a rule semantics change is needed.

## Impact

- **Code**:
  - `core/models.py` — add `LookupValue`, `LookupValueSet`.
  - `core/workspace.py` — add `list_values`, `get_values`, `save_values`,
    and discovery of sibling `*.values.json` files.
  - `schemas/values.json` — new JSON Schema for the values file.
  - `schemas/table.json` — unchanged (values are a sidecar, not a
    property of the table file).
  - `ui/detail_panel.py` — register the new tab and gate visibility by
    naming pattern.
  - `ui/values_tab.py` — new module: `ttk.Treeview` + add/edit/delete.
  - `tests/test_catalog_values.py` — round-trip + gate tests.
- **Data**: new `cat_pais.values.json` seeded in the active data
  workspace (250 entries, alpha-2).
- **Docs**: `CHANGELOG.md` (0.6.0 entry), `core/__init__.py` version
  bump. README touched only if a public CLI flag emerges — currently
  none planned.
- **Dependencies**: none. Stdlib + `tkinter.ttk` only.
- **Git workflow**: new branch `feat/catalog-lookup-values` for
  development. Manual verification gate before archive and PR.
