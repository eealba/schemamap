## Context

The left navigation is a lazy-loading `ttk.Treeview` (`ui/nav_tree.py`) with three levels: system → module → table. Each table row shows only name + description. The Kingdom classification ("Reino") of a table is a first-class modelling concept in the workspace architecture (`ARCHITECTURE.md` §5 "Tabla Resumen de Clasificación de Reinos" — Kingdom 1 Entities, Kingdom 2 Roles/Associations, Kingdom 3 Catalogs/Lookups), but it is currently expressed only in free-text `description` fields, so it cannot be filtered or queried.

The current workspace (`schemamap-insurance-pension-core`) has 1 system, 1 module, 13 tables, all structurally valid against `schemas/table.json`. None has a `kingdom` field.

Constraints from AGENTS.md: standard library only (ttk), no third-party UI; core must stay UI-agnostic; paths via `pathlib`/`os.path`; table files written in isolation (one file per table).

## Goals / Non-Goals

**Goals:**
- Replace the tree with a per-module table grid: columns **Name**, **Kingdom**, **Description**, rows sorted alphabetically by Name.
- Module selector (combobox) above the grid, values disambiguated across systems.
- Four filter checkboxes with descriptive labels: `Kingdom 1 — Entities`, `Kingdom 2 — Roles/Associations`, `Kingdom 3 — Catalogs/Lookups`, `Unclassified`.
- Live name-prefix filter box (rows filtered as the user types/deletes).
- Physical, maintainable `kingdom` attribute on each table JSON file (1|2|3, absent = Unclassified), plumbed through schema, typed model, and workspace read/write.
- Preserve existing maintenance actions (add system/module/table, move, delete) and the detail panel selection callback.
- Version `0.3.0`, `CHANGELOG.md`, AGENTS.md versioning rule.
- Migrate/classify the 13 existing tables in `schemamap-insurance-pension-core`.

**Non-Goals:**
- No tree view fallback / toggle between tree and table.
- No auto-inference of Kingdom on save (classification is manual/curated; existing `kingdom_pk` rules engine is untouched).
- No sorting UI (fixed alphabetical by Name).
- No persistence of filter state across sessions.
- No changes to the rules engine or validation severity semantics.

## Decisions

### 1. Table grid = `ttk.Treeview` with headings, not a new widget

Use a `ttk.Treeview(show="headings")` with columns `("name", "kingdom", "description")`, horizontal header click disabled. This is the native stdlib "table" primitive; no external dependency.

**Why**: ttk has no spreadsheet grid. `Treeview` with column headings is the standard, dependency-free table pattern and already used elsewhere in the app (e.g. `keys_tab.py`).

### 2. `kingdom` as optional integer in table JSON

```json
"kingdom": 2
```

- Allowed values `1 | 2 | 3`. Absent or `null` = **Unclassified**.
- `schemas/table.json`: add optional property `"kingdom": { "type": "integer", "enum": [1, 2, 3] }`. `additionalProperties` stays `false`.
- `core/models.py` `TableData`: add `kingdom: Optional[int] = None`. `from_dict` reads `d.get("kingdom")`; `to_dict` writes it only when not `None` — old files round-trip unchanged until classified.
- `core/workspace.py`: `TableInfo` gains `kingdom: Optional[int]`; `list_tables()` populates it from each file's JSON. The "table list" read becomes a shallow scan (already the case — `list_tables` parses each file).

**Why**: Integer matches the "Reino 1/2/3" numbering in the workspace markdown and is trivially filterable. Writing it only when set keeps pre-migration files untouched and stays Git-friendly.

### 3. Module combobox drives the grid

Combobox values are composite labels `"{system} — {module}"` (falling back to ids when names are empty) backed by a `(system_id, module_id)` lookup dict. On selection, the grid reloads that module's tables. If a workspace has exactly one system and one module, it is auto-selected on load.

**Why**: The request names a single module combobox; flattening system+module into one combobox handles multi-system workspaces without adding a second control.

### 4. Kingdom labels are descriptive, stored as integers

The UI never shows bare "Kingdom 1/2/3". A single label map drives the checkbox captions and the grid's Kingdom column:

```python
KINGDOM_LABELS = {
    1: "Kingdom 1 — Entities",
    2: "Kingdom 2 — Roles/Associations",
    3: "Kingdom 3 — Catalogs/Lookups",
}
# bucket 0 / None → "Unclassified"
```

Storage stays `kingdom: 1 | 2 | 3 | null`. The labels mirror the workspace `ARCHITECTURE.md` §5 categories (Entities / Roles·Associations / Catalogs·Lookups), so terminology is consistent with the data repo.

**Why**: The category names carry meaning ("Catalogs/Lookups" tells the user what a Kingdom 3 table is); bare numbers don't.

### 5. Filter semantics: name prefix AND kingdom buckets; all unchecked = show all

Two independent filters combine with AND:
- **Name box**: prefix match on the table name, case-insensitive (`name.startswith(text.lower())`). Re-applied live on every keystroke (textvariable trace / `<KeyRelease>`), so rows appear/disappear as the user types or deletes letters.
- **Kingdom checkboxes**: each box maps to a bucket — 1, 2, 3, Unclassified (`kingdom is None or not in {1,2,3}`). A row passes if its bucket is checked. If no box is checked, the kingdom filter is neutral (all rows pass).

**Why**: Prefix matching matches the requested behaviour ("escribo 'entidad' → solo tablas que empiecen por entidad"); live re-apply needs no submit button. All-unchecked = show all avoids a confusing zero-row default.

### 6. Kingdom maintenance lives in the General tab + context-menu shortcut

- `ui/general_tab.py`: add a **Kingdom** row with a combobox (Unclassified / Kingdom 1 — Entities / Kingdom 2 — Roles/Associations / Kingdom 3 — Catalogs/Lookups) next to Description; Save writes `td.kingdom` via existing `put_table()`.
- `ui/table_list.py`: context menu on a row adds "Classify →" submenu (same four options) calling the same `put_table()` path, then reloads the grid (and re-applies filters).

**Why**: The General tab is the existing place for table-level attributes; the context menu gives a fast inline path. Both reuse `Workspace.put_table`, keeping the core UI-agnostic.

### 7. Versioning & release-note rule

- `core/__init__.py`: `__version__ = "0.3.0"`.
- New `CHANGELOG.md` at repo root (Keep-a-Changelog style) with a `## [0.3.0]` entry.
- `AGENTS.md`: new short section — every new OpenSpec proposal MUST increment the version in `core/__init__.py` and add a `CHANGELOG.md` entry.

**Why**: The repo has no release-notes mechanism today (version only lives in `core/__init__.py` and the git tag). A lightweight rule prevents drift.

### 8. Migration runs after code + schema support exists

The classification pass writes `kingdom` into the 13 table files of `schemamap-insurance-pension-core`. It runs only after `schemas/table.json` and the model accept the field, using the workspace repo's own save path so rules validation runs (all tables pass today, so no new violations).

Classification is decided from `ARCHITECTURE.md` §5, not guesswork: `cat_*` → Kingdom 3; strong/weak entities holding physical data → Kingdom 1; roles and N:M crosses (FK + metadata only) → Kingdom 2.

## Risks / Trade-offs

| Risk | Mitigation |
|------|-----------|
| `additionalProperties: false` rejects saves before schema updated | Schema/model updated before any `kingdom` write; migration task ordered after schema task. |
| "All unchecked = show all" confuses users | Tooltip/label hint "All = show all"; checkboxes default unchecked. |
| Flattened combobox ambiguous across systems | Composite label `system — module`; lookup table keeps ids distinct. |
| Migration rewrites whole workspace repo | One field per file, isolated writes; run inside the workspace git repo so any issue is a revert. |
| `kingdom` and `kingdom_pk` rules sound similar | `kingdom_pk` validates PK *patterns* by name (unchanged); `kingdom` is a stored classification. Both can coexist; no overlap. |
| Large module → long grid | Grid loads once per module selection (bounded by module size); no per-expansion re-read. |
| Live re-filter on every keystroke | Filtering runs in memory over already-loaded rows (no disk I/O); row count is bounded by module size. |

## Migration Plan

1. Land code changes (schema, model, workspace, UI) with version bump + CHANGELOG + AGENTS rule.
2. In `schemamap-insurance-pension-core`, write `kingdom` for the 13 tables: 6× Kingdom 1 (`entidad`, `domicilio`, `entidad_correo`, `entidad_documento`, `entidad_domicilio`, `entidad_telefono`), 2× Kingdom 2 (`cliente`, `relacion_entidad`), 6× Kingdom 3 (`cat_genero`, `cat_pais`, `cat_tipo_documento`, `cat_tipo_entidad`, `cat_tipo_relacion`, `cat_tipo_uso`).
3. Commit the classification in the workspace repo.

Rollback: revert the workspace commit; code change is additive/optional-field so it degrades gracefully (no `kingdom` = Unclassified).

## Open Questions

(none)
