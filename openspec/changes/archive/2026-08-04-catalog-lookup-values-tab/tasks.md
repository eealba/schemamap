## 1. Branch & scaffolding

- [x] 1.1 Create branch `feat/catalog-lookup-values` from `main`
- [x] 1.2 Add `schemas/values.json` (JSON Schema for the sidecar
  file: `system_id`, `module_id`, `table_name` strings + `values`
  array of `{code, descripcion_<lang>?}`; unique codes)
- [x] 1.3 Add a `LANG_CODE` mapping dict in a new tiny helper
  `ui/_lang_codes.py` (`english.json` -> `en`, `espanol.json` -> `es`,
  default = basename without `.json`)

## 2. Core models

- [x] 2.1 In `core/models.py` add `LookupValue` dataclass with
  `code: str` and `descriptions: dict[str, str]` plus
  `from_dict` / `to_dict`
- [x] 2.2 Add `LookupValueSet` dataclass with `system_id`, `module_id`,
  `table_name`, `values: list[LookupValue]`, helpers `add`, `remove`,
  `by_code`, `from_dict`, `to_dict`
- [x] 2.3 Re-export both from `core/__init__.py`

## 3. Core workspace API

- [x] 3.1 In `core/workspace.py` add `is_lookup_table_name(name)` helper
  (regex `^(lkp|lut|cat)_[a-z][a-z0-9_]*$`)
- [x] 3.2 Add `_values_path(system, module, table)` using
  `os.path.join` returning `[module_dir]/<TABLE>.values.json`
- [x] 3.3 Add `list_values(system, module, table) -> list[str]` returning
  the codes (empty list when file absent or non-lookup)
- [x] 3.4 Add `get_values(system, module, table) -> LookupValueSet`
  (empty set when file absent; raises `WorkspaceError` on invalid
  file)
- [x] 3.5 Add `save_values(value_set: LookupValueSet) -> None`
  (atomic write: temp file in the same dir + `os.replace`; validates
  against the JSON Schema and rejects duplicate codes with a clear
  `WorkspaceError`; writes only the one values file)
- [x] 3.6 Validate the values file at read time against
  `schemas/values.json`; surface a `WorkspaceError` with a human
  message on failure

## 4. UI Values tab

- [x] 4.1 Create `ui/values_tab.py` with `ValuesTab(ttk.Frame)`
  holding a `ttk.Treeview`, a right-side form (code + description
  entries per language), and Add / Save / Delete buttons
- [x] 4.2 Derive columns at render time from `profiles/*.json` using
  the `LANG_CODE` helper; first column is always `cod_<table>`
- [x] 4.3 Implement Add: blank form, Save appends a new row and calls
  `Workspace.save_values`
- [x] 4.4 Implement Edit: selecting a row populates the form; Save
  updates the in-memory set, calls `save_values`, refreshes the grid
- [x] 4.5 Implement Delete: `messagebox.askyesno` confirm, then remove
  from the set, `save_values`, refresh
- [x] 4.6 Show an empty-state label when the set is empty
- [x] 4.7 Sort the grid by `code` ascending after every reload

## 5. Notebook wiring

- [x] 5.1 In `ui/detail_panel.py` instantiate `ValuesTab` and add it
  to the notebook with text `Values`
- [x] 5.2 Include the new tab in the `table_only_tabs` tuple so it
  is shown only when a table is selected
- [x] 5.3 Gate visibility: when a non-lookup table is selected,
  call `notebook.hide(values_tab)`; when a catalog / lookup table
  is selected, `notebook.show(values_tab)`. Hook into the existing
  selection-change flow
- [x] 5.4 Refresh the tab from `get_values` whenever the selection
  changes AND the user switches to the tab (lazy load, same pattern
  as the Relations tab)

## 6. Tests

- [x] 6.1 `tests/test_catalog_values.py`: round-trip a 3-row
  `LookupValueSet` through `save_values` / `get_values`
- [x] 6.2 Test duplicate-code rejection
- [x] 6.3 Test that `save_values` writes only the one sidecar file
  (no other table file or `queries.json` is touched)
- [x] 6.4 Test `is_lookup_table_name` against positive and negative
  examples
- [x] 6.5 Test that an absent values file returns an empty
  `LookupValueSet` instead of raising
- [x] 6.6 One runnable self-check: load the seeded `cat_pais.values.json`
  and assert ~250 unique 2-letter codes (no GUI required)

## 7. Seed `cat_pais`

- [x] 7.1 Add `scripts/seed_iso3166.py` that emits a `cat_pais.values.json`
  from a hard-coded list of `{code, es, en}` triples covering every
  ISO 3166-1 alpha-2 country (~250 rows)
- [x] 7.2 Run the script against the active data workspace to produce
  `<data-ws>/<system>/<mod>/cat_pais.values.json`
- [x] 7.3 Verify the table file `cat_pais.json` already exists in the
  data workspace; if not, halt and ask the user to create it first
  (the seed script never creates the table metadata)

## 8. Versioning

- [x] 8.1 Bump `__version__` in `core/__init__.py` to `0.6.0`
- [x] 8.2 Add a `## [0.6.0] - YYYY-MM-DD` entry to `CHANGELOG.md`
  under **Added**, summarising the Values tab, the sibling values
  file, the core API, and the `cat_pais` seed
- [x] 8.3 Use today's date for the changelog entry

## 9. Manual verification (gate before archive)

- [x] 9.1 Launch the app against the data workspace
- [x] 9.2 Select `cat_pais`; confirm the `Values` tab appears and
  shows ~250 rows sorted by code with `cod_pais`, `descripcion_es`,
  `descripcion_en` columns
- [x] 9.3 Add a row, edit a row, delete a row (with confirmation);
  confirm the sibling JSON file reflects the change and the grid
  re-renders
- [x] 9.4 Select a non-lookup table (e.g. `customer`); confirm the
  `Values` tab is hidden
- [x] 9.5 Restart the app; confirm all edits persisted
- [x] 9.6 Run the full test suite and confirm green
- [x] 9.7 Pause for the user to manually verify before continuing
  to archive and PR

## 10. Archive & PR

- [ ] 10.1 After the user confirms completion, run `openspec archive
  catalog-lookup-values-tab` to fold the change into `openspec/specs/`
- [ ] 10.2 Push the branch and open a PR against `main` with a
  summary that links back to the archived change
- [ ] 10.3 PR description lists the manual verification steps the
  user has already validated
