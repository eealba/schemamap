## 1. Core: kingdom attribute

- [ ] 1.1 Add optional `"kingdom": {"type": "integer", "enum": [1, 2, 3]}` property to `schemas/table.json` (keep `additionalProperties: false`)
- [ ] 1.2 Add `kingdom: Optional[int] = None` to `core/models.py` `TableData`; read in `from_dict`, write in `to_dict` only when not `None`
- [ ] 1.3 Add `kingdom: Optional[int] = None` to `TableInfo` in `core/workspace.py`; populate it in `list_tables()` from each table file's JSON
- [ ] 1.4 Add `KINGDOM_LABELS = {1: "Kingdom 1 — Entities", 2: "Kingdom 2 — Roles/Associations", 3: "Kingdom 3 — Catalogs/Lookups"}` helper (shared label map) in `core/models.py` or `core/workspace.py`; `Unclassified` for absent/None

## 2. UI: table list navigation

- [ ] 2.1 Create `ui/table_list.py` with `TableList` (ttk.Frame): module combobox, name-prefix filter entry, four Kingdom filter checkboxes (descriptive labels), `ttk.Treeview(show="headings")` grid with columns Name / Kingdom / Description, vertical scrollbar
- [ ] 2.2 Implement module combobox population across systems (composite `system — module` labels with `(system_id, module_id)` lookup); auto-select sole module when workspace has one system + one module
- [ ] 2.3 Implement grid load: `workspace.list_tables()`, sort rows alphabetically (case-insensitive) by name, render kingdom label from `KINGDOM_LABELS` or `Unclassified`, store per-row system/module/table ids
- [ ] 2.4 Implement name-prefix filter entry: live re-apply on every keystroke/delete (case-insensitive `startswith` on table name)
- [ ] 2.5 Implement kingdom filter logic: row visible iff its kingdom bucket checkbox is checked; all unchecked = show all; combine with name filter using AND; re-apply on checkbox toggle, text change, and module change
- [ ] 2.6 Preserve toolbar actions in `TableList`: + System, + Module, + Table (targets selected module), Move, Delete; port logic from `ui/nav_tree.py`
- [ ] 2.7 Bind row selection to `on_select(sys_id, mod_id, table_name)` callback (same signature as `NavTree`)
- [ ] 2.8 Update `ui/main_window.py` to instantiate `TableList` instead of `NavTree`; adapt `_reload`, `_restore_ui_state`, and `get_ui_state` to the module/row model (drop tree expansion state)
- [ ] 2.9 Delete `ui/nav_tree.py` and its references

## 3. UI: kingdom maintenance

- [ ] 3.1 Add Kingdom combobox (Unclassified / Kingdom 1 — Entities / Kingdom 2 — Roles/Associations / Kingdom 3 — Catalogs/Lookups) row to `ui/general_tab.py` table view; save via `td.kingdom` through existing `put_table()`; reclassify to Unclassified by setting `kingdom = None`
- [ ] 3.2 Add "Classify →" context-menu submenu to `TableList` rows (same descriptive labels) calling `put_table()` then reloading/re-filtering the grid
- [ ] 3.3 Refresh the grid after a save so the Kingdom column and filters reflect the change

## 4. Versioning & release notes

- [ ] 4.1 Bump `__version__` in `core/__init__.py` from `0.2.0` to `0.3.0`
- [ ] 4.2 Create `CHANGELOG.md` at repo root with `## [0.3.0]` entry summarizing this change (Keep-a-Changelog style)
- [ ] 4.3 Add a section to `AGENTS.md` (main repo) requiring every new OpenSpec proposal to create a new version (increment `core/__init__.py`) and register a `CHANGELOG.md` entry

## 5. Tests

- [ ] 5.1 Unit test: `TableData` round-trips `kingdom` 1/2/3 and omits the key when unset
- [ ] 5.2 Unit test: `list_tables()` returns kingdom for classified and unclassified tables
- [ ] 5.3 Unit test: schema rejects `kingdom` values outside `[1, 2, 3]` and accepts valid ones
- [ ] 5.4 Unit test: grid sort + filter logic (alphabetical order, kingdom OR combination, name-prefix filter, combined AND, all-unchecked = all, Unclassified bucket)
- [ ] 5.5 Run existing test suite (`tests/`) to confirm no regressions

## 6. Migration: classify existing workspace

- [ ] 6.1 Verify every table file in `schemamap-insurance-pension-core/schema/insurance_pension_core/mod_entidades/` passes against the updated schema/model (compatibility check)
- [ ] 6.2 Write `kingdom` into the 13 table files: Kingdom 1 → `entidad`, `domicilio`, `entidad_correo`, `entidad_documento`, `entidad_domicilio`, `entidad_telefono`; Kingdom 2 → `cliente`, `relacion_entidad`; Kingdom 3 → `cat_genero`, `cat_pais`, `cat_tipo_documento`, `cat_tipo_entidad`, `cat_tipo_relacion`, `cat_tipo_uso` (via the workspace save path so rules validation runs)
- [ ] 6.3 Confirm no table remains Unclassified and the workspace repo shows exactly 13 modified files; commit the classification in the workspace repo
