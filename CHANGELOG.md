# Changelog

All notable changes to SchemaMap are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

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
