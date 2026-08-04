## Context

SchemaMap today stores table metadata in isolated JSON files
(`[system]/[module]/[TABLE_NAME].json`) and queries in a per-module
`queries.json`. Catalog / lookup tables (`lkp_*`, `lut_*`, `cat_*`) are
schemaed identically to any other table, but their value lists live
nowhere in the workspace. To populate them today an engineer hand-edits
JSON outside the tool, or worse, maintains the values in a spreadsheet
that drifts from the documented schema. The kingdom-rules engine
already recognises the catalog naming pattern, so the codebase has
first-class awareness of the table family — it's just missing a values
sidecar and an editor.

The new tab must coexist with the existing detail notebook
(`General / Columns / Keys-Indexes / Queries / Relations / Rules`),
reuse the same lazy-load discipline used by the `Relations` tab, and
preserve the git-friendliness of the hybrid storage layout. No new
third-party dependencies are allowed; tkinter.ttk only.

## Goals / Non-Goals

**Goals:**

- New `Values` notebook tab, auto-visible only for catalog/lookup
  tables (`lkp_*`, `lut_*`, `cat_*`).
- Treeview grid with columns `cod_<table>` + `descripcion_<lang>` for
  every active language profile (currently `en`, `es`).
- Add / edit / delete rows from the tab; writes go through the core
  layer and re-render the grid.
- Sibling storage: `[module_dir]/<TABLE_NAME>.values.json`. One file
  per table; absent file == empty set; no fallback to a global registry.
- `Workspace` API: `list_values(system, module, table)`,
  `get_values(system, module, table)`, `save_values(...)` — returns
  typed `LookupValueSet` / `LookupValue`.
- Seed `cat_pais` with ISO 3166-1 alpha-2 (Spanish + English names)
  in the active data workspace.
- Bump `__version__` to 0.6.0, add `CHANGELOG.md` entry.

**Non-Goals:**

- Import-from-CSV / export-to-CSV in v1 (can be a follow-up).
- Server-side multi-user locking; values are workspace-local files
  covered by the existing Git workflow.
- New validation rules (catalogs already pass the kingdom rules).
- Search / filter UI inside the tab for v1 (sorted grid is enough for
  the 250-row `cat_pais` and smaller lookups).
- Bulk translate / auto-fill across languages.

## Decisions

### D1. Values file location: sibling `<TABLE>.values.json`

- **Chosen:** same directory as the table file.
- **Why:** matches the existing hybrid storage convention (one
  isolated file per concern: table, queries, now values). Git diffs
  stay scoped to a single table's values; merge conflicts are local.
- **Alternatives:** `values/` subfolder (extra dir, harder to reason
  about) or per-table subfolder (breaks the flat table-file
  convention; ruled out).

### D2. Naming-pattern gate for tab visibility

- **Chosen:** show the `Values` tab iff the table name matches
  `^(lkp|lut|cat)_[a-z][a-z0-9_]*$`. The same regex already exists in
  the kingdom rules.
- **Why:** zero per-table metadata needed, no schema change to
  `table.json`, discoverable for the engineer by reading the table
  name. Keeps non-lookup tables free of a tab that would always be
  empty.
- **Alternatives:** explicit `is_lookup: true` flag (extra ceremony
  for a pattern the rules engine already knows); always-on tab with
  empty state (noisier).

### D3. Per-language description columns derived from `profiles/`

- **Chosen:** at tab-render time, scan `profiles/*.json`, extract the
  `<lang>` from each filename (`english.json` -> `en`,
  `espanol.json` -> `es`), and add a `descripcion_<lang>` column per
  profile.
- **Why:** adding a new language is a drop-in (drop a profile, restart,
  new column appears). No hard-coded language list in the tab.
- **Alternatives:** hard-coded `[en, es]` (simpler but breaks every
  time the language pack grows).

### D4. Storage schema: one object per row, keyed by code

```json
{
  "system_id": "insurance",
  "module_id": "mod_country",
  "table_name": "cat_pais",
  "values": [
    { "code": "ES", "descripcion_es": "España",      "descripcion_en": "Spain" },
    { "code": "US", "descripcion_es": "Estados Unidos", "descripcion_en": "United States" }
  ]
}
```

- **Chosen:** flat array, code is the natural key, descriptions live
  on the same row.
- **Why:** round-trips cleanly through the existing `from_dict` /
  `to_dict` model pattern, plays well with the treeview, and the code
  is the unique key the kernel expects for lookups.
- **Alternatives:** keyed-by-code object (`{"ES": {...}}`) — slightly
  faster lookup but breaks ordering, which matters for the treeview
  sort and for git diff stability.

### D5. Core API: list / get / save, no caching layer

- **Chosen:** three new methods on `Workspace` that read/write the
  sibling file directly. No in-memory cache, no index file.
- **Why:** at 250 rows per file the read cost is negligible; the file
  is the single source of truth and the values are only ever opened
  when the user clicks the tab.
- **Alternatives:** preload-on-system-open cache (premature for v1
  and complicates the lazy-load contract).

### D6. Add / edit UX: side form, not a modal

- **Chosen:** right-side form with a Save button that commits the
  current row; Add creates a blank row, Delete removes the selected
  row after a `messagebox.askyesno` confirm.
- **Why:** matches the rest of the detail panel (no extra windows),
  uses ttk widgets the user already has muscle memory for.
- **Alternatives:** modal `Toplevel` editor (more clicks, breaks the
  single-window feel).

### D7. Validation: code non-empty, unique; descriptions non-empty if
present

- **Chosen:** JSON Schema (new `schemas/values.json`) +
  app-level guard at save time (duplicate code raises a clear
  `WorkspaceError`). Mirrors the existing table validation pattern.
- **Why:** schema gives IDE / lint support; app-level guard gives a
  human-readable error without schema jargon.

### D8. `cat_pais` seed: ISO 3166-1 alpha-2

- **Chosen:** generate from a hard-coded Python literal in a
  one-shot seed script under `tests/fixtures/` (or
  `scripts/seed_iso3166.py`), invoked once during the data-workspace
  init task. The script is run by the implementer, not by the app at
  runtime — keeps ISO data out of the app binary.
- **Why:** alpha-2 is the most common `cat_pais` width; the script
  is reproducible and reviewable; runtime stays free of an ISO data
  dependency.

## Risks / Trade-offs

- **Large catalogs (>10k rows) freeze the tab** — treeview on a single
  flat list will degrade. → Mitigation: defer; v1 is bounded by the
  current catalog sizes (cat_pais ~250). If a catalog crosses ~5k,
  add a search box as a follow-up.
- **Code edits collide with another engineer's branch** — same risk
  every JSON file in the workspace has. → Mitigation: trust the Git
  workflow; values files are isolated per table, so blast radius is
  one table.
- **Naming pattern misses a real catalog** — `ctr_` or `dom_` lookups
  would not get the tab. → Mitigation: gate regex lives in one helper
  (`is_lookup_table_name`) so it's a one-line change to add prefixes
  later. Document the helper in the spec.
- **Profile rename breaks the language code** — renaming
  `espanol.json` -> `spanish.json` would change `descripcion_es` to
  `descripcion_spanish`, invalidating existing values files.
  → Mitigation: derive the column code from a stable mapping
  (`espanol.json` -> `es` via a small `LANG_CODE` dict in
  `ui/values_tab.py`). Adding a language stays a one-line change.
- **Accidental bulk delete** — Delete is a one-click action.
  → Mitigation: `messagebox.askyesno` confirm, undo is a Git revert
  (the app never trashes data outside the working tree).

## Migration Plan

1. Land core API + schema on a `feat/catalog-lookup-values` branch.
2. Land UI tab gated by the pattern.
3. Run the ISO 3166 seed script against the active data workspace to
   produce `<data-ws>/<sys>/<mod>/cat_pais.values.json` and commit.
4. Manual verification (see below).
5. Bump `__version__` to 0.6.0, update `CHANGELOG.md`, archive the
   change, open the PR.

**Rollback:** revert the branch; the new `*.values.json` files are
additive and do not affect any existing file. No data migration is
needed in either direction.

**Manual verification gate** (do this before marking the work done):

1. Open the app against the data workspace.
2. Navigate to `cat_pais`, confirm the `Values` tab appears.
3. Confirm ~250 rows load, sorted by code, with `cod_pais`,
   `descripcion_es`, `descripcion_en` columns.
4. Add a new row, edit a row, delete a row — confirm the JSON file
   on disk reflects the change and the grid re-renders.
5. Navigate to a non-lookup table — confirm the `Values` tab does
   **not** appear.
6. Reload the app, confirm all edits persisted.

## Open Questions

- None blocking. Two follow-ups parked for after archive:
  (a) CSV import/export, (b) search box for >5k-row catalogs.
