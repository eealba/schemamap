# table-list-navigation Specification

## Purpose
TBD - created by archiving change replace-tree-with-table. Update Purpose after archive.
## Requirements
### Requirement: Module combobox selects the active module
The system SHALL display a module selector (combobox) above the table grid. The selector SHALL list every module of every system in the workspace, with values disambiguated by a composite label combining the system and module (names when present, ids otherwise). Selecting a value SHALL load that module's tables into the grid.

#### Scenario: Select a module
- **WHEN** the user picks a module from the combobox
- **THEN** the grid is repopulated with that module's tables

#### Scenario: Single-module workspace auto-selects
- **WHEN** the workspace has exactly one system and one module
- **THEN** the combobox is auto-selected on startup and the grid shows its tables without user interaction

### Requirement: Table grid lists Name, Kingdom, and Description
The system SHALL render the selected module's tables in a grid with columns **Name**, **Kingdom**, and **Description**. Rows SHALL be sorted alphabetically by table name (case-insensitive). The Kingdom column SHALL display a descriptive label — `Kingdom 1 — Entities`, `Kingdom 2 — Roles/Associations`, `Kingdom 3 — Catalogs/Lookups`, or `Unclassified` — based on the table's stored kingdom attribute.

#### Scenario: Grid shows table attributes
- **WHEN** a module with tables is selected
- **THEN** each row shows the table name, its descriptive kingdom label, and its description

#### Scenario: Rows sorted alphabetically
- **WHEN** a module with multiple tables is selected
- **THEN** rows are ordered alphabetically by table name regardless of file order

### Requirement: Kingdom filter checkboxes
The system SHALL provide four checkboxes next to the module selector labeled `Kingdom 1 — Entities`, `Kingdom 2 — Roles/Associations`, `Kingdom 3 — Catalogs/Lookups`, and `Unclassified`. A row SHALL be visible if its kingdom bucket is checked. When more than one box is checked the filters SHALL combine as OR. When no box is checked the grid SHALL show all tables.

#### Scenario: Filter by one kingdom
- **WHEN** the user checks only `Kingdom 3 — Catalogs/Lookups`
- **THEN** only tables classified Kingdom 3 are shown

#### Scenario: Multiple kingdoms combined
- **WHEN** the user checks `Kingdom 1 — Entities` and `Kingdom 2 — Roles/Associations`
- **THEN** tables from both kingdoms are shown

#### Scenario: Unclassified filter
- **WHEN** the user checks `Unclassified`
- **THEN** only tables without a kingdom attribute are shown

#### Scenario: No filter selected
- **WHEN** no checkbox is checked
- **THEN** all tables of the selected module are shown

#### Scenario: Filtering respects module change
- **WHEN** the user switches module while filters are active
- **THEN** the new module's tables are filtered with the same checkbox state

### Requirement: Name prefix filter box
The system SHALL provide a text box above the grid that filters rows by table-name prefix, case-insensitive. Only tables whose name starts with the typed text SHALL be shown. The filter SHALL re-apply on every change to the text (typing and deleting). The name filter SHALL combine with the Kingdom checkboxes using AND.

#### Scenario: Filter while typing
- **WHEN** the user types `entidad` into the filter box
- **THEN** only tables whose name starts with `entidad` (e.g. `entidad`, `entidad_correo`) are shown

#### Scenario: Filter narrows as text grows
- **WHEN** the user extends the text from `entidad` to `entidad_documento`
- **THEN** the shown rows shrink to tables matching the longer prefix

#### Scenario: Deleting text widens the filter
- **WHEN** the user deletes letters so the filter text becomes empty
- **THEN** all tables of the selected module are shown again

#### Scenario: Case-insensitive match
- **WHEN** the user types `ENTIDAD` in uppercase
- **THEN** tables whose name starts with `entidad` are shown

#### Scenario: Name filter combines with kingdom filter
- **WHEN** the user types `entidad` and checks `Unclassified`
- **THEN** only unclassified tables whose name starts with `entidad` are shown

### Requirement: Row selection opens the table
The system SHALL treat selecting a table row as opening that table in the detail panel, passing system, module, and table name.

#### Scenario: Select table row
- **WHEN** the user clicks a table row
- **THEN** the detail panel shows that table's full metadata

### Requirement: Maintenance actions remain available
The system SHALL keep the existing maintenance actions working against the new view: add system, add module, add table, move table, and delete. The add-table and move-table actions SHALL target the currently selected module in the combobox.

#### Scenario: Add table to selected module
- **WHEN** the user clicks add-table with a module selected in the combobox
- **THEN** the new table is created in that module and appears in the grid

#### Scenario: Delete table
- **WHEN** the user deletes a table row
- **THEN** the table file is removed and the grid is refreshed

