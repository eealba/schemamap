# catalog-lookup-values Specification

## Purpose
TBD - created by archiving change catalog-lookup-values-tab. Update Purpose after archive.
## Requirements
### Requirement: Catalog table values reside in a sibling JSON file
The system SHALL store the value list of a catalog / lookup table in a
sibling JSON file located in the same module directory as the table's
metadata file. The file SHALL be named `<TABLE_NAME>.values.json` where
`<TABLE_NAME>` matches the table's `table_name` exactly (case-sensitive,
uppercase). The file SHALL be a JSON object with `system_id`, `module_id`,
`table_name`, and a `values` array. An absent file SHALL be treated as
an empty value set.

#### Scenario: New catalog table
- **WHEN** a catalog table `cat_pais` exists in `mod_country/`
- **THEN** the values are read from `mod_country/cat_pais.values.json`
  when present, otherwise the value set is empty

#### Scenario: Absent file
- **WHEN** a catalog table has no sibling `*.values.json` file
- **THEN** `Workspace.get_values(...)` returns an empty `LookupValueSet`
  and does not raise

#### Scenario: Non-catalog table
- **WHEN** a table's name does not match a catalog / lookup pattern
- **THEN** no `*.values.json` file is read, written, or created by the
  values APIs

### Requirement: Values file JSON schema
The system SHALL validate every `*.values.json` file against a JSON
Schema (`schemas/values.json`) that requires `system_id`, `module_id`,
`table_name` (strings), and a `values` array. Each item in `values`
SHALL be an object with a non-empty string `code` and zero or more
`descripcion_<lang>` string properties. Codes SHALL be unique within
the array.

#### Scenario: Valid file loads
- **WHEN** a values file matches the schema and has unique codes
- **THEN** the file is accepted and exposed by `Workspace.get_values`

#### Scenario: Duplicate code rejected
- **WHEN** a values file contains two entries with the same `code`
- **THEN** validation fails and `Workspace.save_values` raises
  `WorkspaceError` with a clear message naming the duplicate code

#### Scenario: Empty code rejected
- **WHEN** a values file contains an entry with `code` being an empty
  string
- **THEN** validation fails and the file is not written

### Requirement: Catalog / lookup table name pattern
The system SHALL identify a table as a catalog / lookup table when its
`table_name` matches the regular expression
`^(lkp|lut|cat)_[a-z][a-z0-9_]*$`. The helper exposing this rule
SHALL be a single function so the prefix set can be extended without
touching the UI.

#### Scenario: Lookup prefix matches
- **WHEN** a table is named `lkp_country`, `lut_channel`, or
  `cat_pais`
- **THEN** it is classified as a catalog / lookup table

#### Scenario: Non-lookup name does not match
- **WHEN** a table is named `customer`, `order_item`, or
  `fact_sales`
- **THEN** it is NOT classified as a catalog / lookup table

### Requirement: Core API for values CRUD
`core.workspace.Workspace` SHALL expose `list_values`,
`get_values`, and `save_values` methods that take `(system_id,
module_id, table_name)` and return / accept a `LookupValueSet` (or
list of `LookupValue`). `save_values` SHALL write the sibling
`*.values.json` file atomically and only touch that one file.

#### Scenario: Round-trip
- **WHEN** the user saves a `LookupValueSet` and then re-opens the
  table
- **THEN** the values returned by `get_values` equal what was saved
  (same codes, same descriptions, same order)

#### Scenario: Atomic write
- **WHEN** `save_values` is called
- **THEN** either the new file is fully written or the previous file
  is left untouched (no partial files)

#### Scenario: Other tables unaffected
- **WHEN** `save_values` is called for `cat_pais`
- **THEN** no other table file or `queries.json` is rewritten

### Requirement: UI Values tab visible only for catalog / lookup tables
The detail notebook SHALL include a `Values` tab. The tab SHALL be
visible only while the selected table's name matches the catalog /
lookup pattern. The tab SHALL be hidden when no table is selected or
when the selected table is not a catalog / lookup.

#### Scenario: Catalog table
- **WHEN** a user selects a table named `cat_pais`
- **THEN** the detail notebook shows the `Values` tab alongside
  General, Columns, Keys/Indexes, Queries, Relations, and Rules

#### Scenario: Non-catalog table
- **WHEN** a user selects a table named `customer`
- **THEN** the `Values` tab is hidden and the notebook shows the
  original six tabs

### Requirement: Values tab grid and columns
The `Values` tab SHALL render a `ttk.Treeview` whose first column is
`cod_<table>` (the table name lowercased, prefixed with `cod_`) and
whose remaining columns are one `descripcion_<lang>` per language
profile found in `profiles/` (mapping `english.json` -> `en`,
`espanol.json` -> `es`, etc.). The grid SHALL be sorted by `code`
ascending by default and SHALL display an empty-state label when the
value set is empty.

#### Scenario: Columns derived from profiles
- **WHEN** the user opens the `Values` tab for `cat_pais` and
  `profiles/english.json` and `profiles/espanol.json` exist
- **THEN** the grid has columns `cod_pais`, `descripcion_en`,
  `descripcion_es`

#### Scenario: Empty catalog
- **WHEN** the user opens the `Values` tab for a catalog with no
  values file
- **THEN** the grid is empty and an "No values yet" label is shown

### Requirement: User can add, edit, and delete value rows
The `Values` tab SHALL let the user (a) add a new row, (b) edit the
selected row's code and descriptions, and (c) delete the selected row
after confirmation. Each action SHALL call the core API and
re-render the grid from the saved data.

#### Scenario: Add a row
- **WHEN** the user clicks Add, fills the form, and clicks Save
- **THEN** the new row appears in the grid, the sibling JSON file
  contains it, and `save_values` was called exactly once

#### Scenario: Edit a row
- **WHEN** the user selects an existing row, changes a description,
  and clicks Save
- **THEN** the grid shows the new value and the JSON file reflects
  the change

#### Scenario: Delete a row
- **WHEN** the user selects a row and clicks Delete and confirms
- **THEN** the row is removed from the grid and from the JSON file

#### Scenario: Delete confirmation
- **WHEN** the user clicks Delete
- **THEN** a confirmation dialog is shown; the row is only removed
  if the user confirms

### Requirement: `cat_pais` ships with ISO 3166-1 alpha-2 seed data
The active data workspace SHALL contain a `cat_pais.values.json` file
populated from ISO 3166-1 alpha-2. The seed SHALL include `code`
(2-letter), `descripcion_es` (Spanish name), and `descripcion_en`
(English name) for every ISO 3166-1 alpha-2 country.

#### Scenario: Seed file present
- **WHEN** the data workspace is opened
- **THEN** the catalog table `cat_pais` loads with a value set
  containing ~250 entries

#### Scenario: Seed fields
- **WHEN** the user opens the `Values` tab for `cat_pais`
- **THEN** the grid shows the code, Spanish name, and English name
  for every country

