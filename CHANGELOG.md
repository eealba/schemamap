# Changelog

All notable changes to SchemaMap are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0] - 2026-08-09

### Changed
- **Breaking**: the sidecar values contract (`<table>.values.json`) is now
  dynamic. `schemas/values.json` is an agnostic container (`values` array of
  objects); rows are validated at runtime against the sibling table's real
  columns via `validate_values(data, columns, key_column)` instead of a static
  `code` + `descripcion_<lang>` shape. Row keys must be table columns, rows may
  be a subset of columns, and only the key column is mandatory.
- Key column for a values file is resolved from the table definition:
  `identifiers.business_key.code`, falling back to the first primary-key
  column. Duplicate keys are rejected on save.
- Values sidecar files are now accepted for any table (including operational
  tables); the lookup-table gating (`is_lookup_table_name`) was removed.
- The Values tab in the UI derives its grid columns and form from the selected
  table's definition and loads lazily.

### Added
- `Workspace.resolve_key_column` and dynamic type checking (`number`,
  `integer`, `boolean`, `string`) for row values mapped from table column
  types.

## [0.10.0] - 2026-08-09

### Added
- New column types `UUID` and `VIRTUAL`. `VIRTUAL` columns carry an
  opaque SQL `expression` (e.g. `CASE WHEN ... END`) that is stored
  verbatim and emitted for downstream generators; the tool never
  parses or executes it. Virtual columns require a non-empty
  `expression`; other types must not carry one. The column editor
  shows a multiline expression input only when `VIRTUAL` is selected.

## [0.9.0] - 2026-08-08

### Changed
- **SchemaMap is now case-agnostic and plural-agnostic.** The
  strict-on-write rules that required English + ASCII uppercase
  (`^[A-Z0-9_]+$`), operative plural / catalog singular, and
  a word-count limit (tables ≤2 words, columns ≤3) are
  removed. SchemaMap is a tool; the case, plural form, and
  naming convention are workspace concerns and live in the
  workspace's own convention document. The tool still enforces
  the **structural invariants of the identifier model**: the
  `identifiers` block is well-formed, the column `role` is one
  of the three allowed values, `internal_id` is in the primary
  key, `public_id` is covered by an index, and `business_key`
  is covered by a unique index.
- The `openspec/specs/identifier-strategy/spec.md` is updated
  to reflect the agnostic behaviour. The 4 convention
  requirements (case, plural, word count, naming) are
  removed; the 5 invariant requirements stay.

## [0.8.0] - 2026-08-08

### Added
- **ADR-002 identifier strategy**: tables may declare an `identifiers`
  block with `internal_id` (single NUMBER, expected name `<TABLE>_ID`),
  `public_id` (single UUID, expected name `<TABLE>_UUID`), and a
  `business_key` object mapping a semantic name to a column (zero,
  one, or many entries). Columns may carry a matching `role` of
  `internal_id`, `public_id`, or `business_key`. Existing
  audit-style roles are no longer allowed; audit-related columns
  are ordinary data columns without a role. The block is opt-in
  and round-trips through `TableData.from_dict` / `to_dict`.
- **English + plural / singular naming convention**: table and
  column names are required to match `^[A-Z0-9_]+$` and use
  English. Operative table names must end with `S`; catalog /
  lookup table names (`CAT_*`, `LKP_*`, `LUT_*`) must be
  singular. Word count is bounded (tables 1-2 after catalog
  prefix, columns 1-3). All rules are strict-on-write; existing
  workspaces are not migrated and still load lenient-on-read.
- **Required identifier indexes**: a table that declares a
  `public_id` must have a (non-unique) index covering that
  column. A table that declares one or more `business_key`
  columns must have a unique index whose column list, in order,
  exactly matches the union of the `business_key` values.
- **`core.identifier_routing.resolve_fk_target_column`**: a pure
  helper that resolves a foreign key's `target_columns` to the
  column the FK actually points to (preference order: public_id,
  then any business_key, then the first declared column). A
  sibling helper `matched_identifier_kind` reports which kind
  was matched. Both are UI-agnostic, tkinter-free, and re-exported
  from `core/__init__.py`.
- **`RelationEdge` carries the resolved target**: outgoing
  dependencies and reverse-dependents now include
  `resolved_target_column` and `matched_identifier_kind` so the
  relations view can render `-> public_id ENTITIES_UUID` style
  arrows. Existing `RelationEdge` consumers are unaffected
  (both fields default to `None`).
- **Operation-ID propagation policy**: an `operation_id` block
  can be declared at workspace level (`systems.json`) and
  overridden per system (`metadata.json`). The block records
  the HTTP header name used to propagate the operation id and
  whether propagation is required. Tables inherit the policy
  and never carry it themselves. Exposed via
  `Workspace.get_operation_id_policy(system_id)`.
- **ADR-002 fixture workspace** under `tests/fixtures/adr002/`
  with `ENTITIES`, `POLICIES` (two business keys, unique
  composite index), `ENTITY_ROLES`, `POLICY_PARTICIPANTS`
  (cross-module FKs), and `CAT_COUNTRY` (singular catalog).
  Plus a self-check test (`tests/test_adr002_alignment.py`,
  8 scenarios) that loads the fixture, validates the
  relations API, the singular/plural rule, and the
  identifier-kind routing for every FK edge.
- **Relations view** now prints the identifier kind and the
  resolved target column below each FK constraint name
  (e.g. `-> public_id ENTITIES_UUID`).

### Changed
- **`schemas/table.json`** accepts the new optional
  `identifiers` block and the `role` enum on columns. Both
  are additions; existing fields and required lists are
  unchanged.
- **Existing tests** were migrated to use English, plural,
  uppercase table / column names that satisfy the new
  strict-on-write rules (e.g. `ENTIDADES` → `ENTITIES`,
  `CAT_PAIS` → `CAT_COUNTRY`). The migration is a rename only;
  no assertion logic changed.

## [0.7.0] - 2026-08-04

### Added
- **`core.fk_naming.generate_fk_constraint_name(source_table, existing_fks_count)`**
  and **`core.fk_naming.generate_index_name(source_table, existing_indexes_count)`** —
  Oracle-compliant name generators for foreign keys and indexes.
  FK names are `FK_<TABLE>_<NN>`, index names are `IX_<TABLE>_<NN>`,
  where `<TABLE>` is the source table upper-cased and truncated
  to 23 characters, and `<NN>` is the 1-based, zero-padded,
  2-digit positional index of the entry inside the source table's
  `foreign_keys` / `indexes` array. The result never exceeds 30
  characters (29 in the common 2-digit case). Both functions are
  pure stdlib, UI-agnostic (no tkinter import), share a single
  `_positional_name(prefix, ...)` helper, and are re-exported
  from `core/__init__.py` along with the small `all_fk_names_for`
  and `all_index_names_for` list helpers.
- **`scripts/regenerate_fk_names.py`** — one-shot CLI that walks
  a SchemaMap workspace and rewrites every
  `foreign_keys[*].constraint_name` using the FK generator.
- **`scripts/regenerate_index_names.py`** — one-shot CLI for
  `indexes[*].index_name` using the index generator.
- Both scripts skip `queries.json`, `metadata.json`, and
  `*.values.json`; only write a table file when at least one name
  actually changes; are idempotent on re-run; accept
  `--workspace PATH` and `--dry-run` flags.

### Changed
- **FK editor is now a pre-filled, editable form**
  (`ui/foreign_key_editor.py`). The previous read-only "Generated
  Name" preview field is gone. On add, the Constraint Name field
  is pre-filled with the next free `FK_<TABLE>_<NN>` (selected and
  focused); on edit, it shows the existing name. The user can
  accept the suggestion or type any other. Empty names and
  duplicates on the same table are rejected on save. The editor
  accepts an optional `index` keyword argument so the pre-filled
  name matches the FK's slot; `ui/keys_tab.py:_edit_fk` passes
  the actual array index. The editor no longer pre-fills
  `FK_{table_name}` and no longer carries its own copy of the
  algorithm.
- **Index editor mirrors the FK editor**
  (`ui/keys_tab.py:IndexEditor`). On add, the Index Name field is
  pre-filled with the next free `IX_<TABLE>_<NN>`; on edit, it
  shows the existing name. Duplicate names on the same table are
  rejected on save. `ui/keys_tab.py:_add_index` and `_edit_index`
  pass the new arguments.

## [0.6.2] - 2026-08-04

### Fixed
- **`Workspace.list_tables` no longer lists values sidecars as tables.**
  The discovery loop in `core/workspace.py:list_tables` previously
  enumerated every `*.json` file in a module directory, with the only
  exclusions being `queries.json` and `metadata.json`. After the
  catalog-lookup-values feature shipped, every catalog table also has a
  sibling `<TABLE>.values.json` sidecar; that file was being indexed as a
  table and surfacing phantom entries like `cat_pais.values` in the UI.
  The scanner now skips any entry whose name ends with `.values.json`,
  keeping the on-disk layout intact and the table list accurate.
  Self-check: `tests/test_workspace.py::TestWorkspaceDiscovery::test_list_tables_excludes_values_sidecars`
  (fails without the guard with the exact `cat_pais.values` symptom, passes with it).

## [0.6.1] - 2026-08-04

### Fixed
- **FK edit dialog no longer deletes the foreign key on Cancel.** The
  editor (`ui/foreign_key_editor.py`) used to `append` on Save and the
  caller (`ui/keys_tab.py:_edit_fk`) used to `pop` the FK before opening
  the dialog, restoring it only when the original was the last entry.
  Clicking Cancel on any non-last FK silently deleted it. The editor now
  is a pure value producer (`self.result`); the caller owns the list and
  replaces the FK in place on Confirm. FK edit Confirm also no longer
  appends a duplicate. `ForeignKeyEditor` Add path now checks `self.result`
  before appending. Index edit flow was already correct and is unchanged.
  Self-check: `tests/test_fk_edit_cancel.py` (8 cases, 100% pass).

## [0.6.0] - 2026-08-04

### Added
- **Values tab** in the detail notebook, visible only for catalog / lookup
  tables (`lkp_*`, `lut_*`, `cat_*`). Renders a `ttk.Treeview` with the
  column `cod_<table>` and one `descripcion_<lang>` column per language
  profile, plus an Add / Save / Delete form to manage rows.
- **Sibling values file**: each catalog table can be paired with a
  `<TABLE_NAME>.values.json` file in the same module directory. One
  isolated file per table keeps the hybrid storage layout intact and
  git-friendly.
- **Core API** (`core.workspace.Workspace`): `is_lookup_table_name`,
  `list_values`, `get_values`, `save_values` plus the `LookupValue` and
  `LookupValueSet` dataclasses. Atomic writes, schema validation, and
  duplicate-code rejection at save time.
- **cat_pais seed**: `scripts/seed_iso3166.py` emits a
  `cat_pais.values.json` populated from ISO 3166-1 alpha-2
  (Spanish + English names, 249 entries), seeded into the active data
  workspace.

## [0.5.0] - 2026-08-04

### Added
- **All Tables mode** in the Relations tab. A By Table / All Tables radio
  selector at the top of the panel switches between the existing single-table
  graph (default) and a new module-wide graph. All Tables renders the union of
  foreign-key edges across the active module, scoped to the tables currently
  visible in the left-side list, so the existing name/kingdom filters drive the
  graph with no extra filter UI. In-module source tables form a central band,
  outgoing FK targets sit above and incoming dependents below; external
  (other-module) tables render with a `module/table` subtitle. The graph
  re-renders on filter change and the selected mode persists across restarts.
- **Core module-relations resolver**
  (`core.workspace.Workspace.get_module_relations`) returning typed
  `ModuleRelations` / `ModuleEdge` values. Reuses the existing reverse-FK index
  for inbound edges; dangling FKs and edges with no visible endpoint are
  skipped. `TableInfo` now carries optional `system_id` / `module_id`.
- Self-check test (`tests/test_module_relations.py`) covering internal,
  outgoing, incoming, filtered, and dangling edge cases.

## [0.4.0] - 2026-08-04

### Added
- **Relations tab** in the right-hand detail notebook, visible only when a
  table is selected. Renders a dependency graph with the selected table in the
  center, the tables it depends on (its foreign-key targets) above, and the
  tables that depend on it (reverse FK references) below. Nodes show the table
  name and the descriptive kingdom label; edges annotate the FK constraint
  name and the involved columns (`local → target`). Empty regions render a
  muted "(none)" note.
- **Lazy render guard**: the graph is only computed and drawn when the
  Relations tab is the active notebook tab **and** a table is selected.
  Switching away clears the canvas so no stale graph lingers.
- **Core relationship resolver** (`core.workspace.Workspace.get_table_relations`)
  returning typed `TableRelations` / `RelationEdge` values. Backed by a
  lazily-built reverse-FK index, invalidated alongside the existing table
  cache on save / delete / move so it stays coherent at zero extra cost.
  Dangling FK targets (missing table file) are skipped in both directions.
- Self-check test (`tests/test_table_relations.py`) covering dependencies,
  dependents, dangling targets, and cache invalidation on save.

## [0.3.0] - 2026-08-04

### Added
- **Kingdom classification** as a first-class, physical attribute on each table
  (`kingdom: 1 | 2 | 3`; absent = `Unclassified`). Backed by `schemas/table.json`
  enum, `core.models.TableData.kingdom`, and `core.workspace.TableInfo.kingdom`.
- **Shared label map** `KINGDOM_LABELS` and helper `kingdom_label()` in
  `core.workspace` so the UI never shows bare numbers.
- **Table list navigation** (`ui.table_list.TableList`) replacing the previous
  `ttk.Treeview` tree:
  - module combobox with composite `system — module` labels (auto-selects on
    single-system + single-module workspaces);
  - sortable `ttk.Treeview(show="headings")` grid with columns
    **Name / Kingdom / Description** (Kingdom shows the descriptive label);
  - four descriptive Kingdom filter checkboxes (`Entities`, `Roles/Associations`,
    `Catalogs/Lookups`, `Unclassified`; combined with OR; all unchecked = show all);
  - live name-prefix filter entry (case-insensitive, re-applies on every
    keystroke);
  - toolbar actions (+ System, + Module, + Table, Move, Delete) ported from
    the old `nav_tree.py`;
  - "Classify →" right-click submenu for fast inline classification.
- **Kingdom editor** in `ui.general_tab.GeneralTab` (combobox with
  `Unclassified` + the three descriptive labels — `Entities`,
  `Roles/Associations`, `Catalogs/Lookups`); saving writes through the
  standard `put_table()` path.
- **Migration**: every table in
  `schemamap-insurance-pension-core/schema/insurance_pension_core/mod_entidades`
  is classified (6× Kingdom 1, 2× Kingdom 2, 6× Kingdom 3) and committed in
  the workspace repo.

### Changed
- `ui.nav_tree.NavTree` removed; `ui.main_window.MainWindow` composes
  `ui.table_list.TableList` instead.
- `ui.config` UI state now stores the selected module, name-filter text, the
  per-bucket Kingdom checkbox flags, and the selected table iid (dropping the
  old tree expansion state).
- `TableData.to_dict()` writes `kingdom` only when set so pre-migration files
  remain byte-identical on round-trip.

## [0.2.0] - 2026-07-12

### Added
- Workspace rules engine with 12 rule types and per-table warning surfacing.

## [0.1.0] - 2026-07-12

### Added
- Core data layer (`core/workspace.py`, `core/models.py`, `core/validation.py`)
  with schema-driven JSON validation, isolated per-table file storage, and
  systems/modules/tables discovery API.
- tkinter UI (`ui/main_window.py`, `ui/nav_tree.py`, `ui/general_tab.py`,
  `ui/columns_tab.py`, `ui/keys_tab.py`, `ui/queries_tab.py`,
  `ui/column_editor.py`, `ui/foreign_key_editor.py`, `ui/reconciliation.py`).
- Reconciliation dialog for orphan / broken-ref detection.
- File-watcher poll loop that re-detects workspace changes.
