## MODIFIED Requirements

### Requirement: Table values reside in a sibling JSON file
The system SHALL store the value list of any table in a sibling JSON file located in the same module directory as the table's metadata file. The file SHALL be named `<TABLE_NAME>.values.json` where `<TABLE_NAME>` matches the table's `table_name` exactly (case-sensitive, uppercase). The file SHALL be a JSON object with `system_id`, `module_id`, `table_name`, and a `values` array. An absent file SHALL be treated as an empty value set.

#### Scenario: Table with values file
- **WHEN** a table `cat_gender` exists in `mod_entities/`
- **THEN** the values are read from `mod_entities/cat_gender.values.json` when present, otherwise the value set is empty

#### Scenario: Absent file
- **WHEN** a table has no sibling `*.values.json` file
- **THEN** `Workspace.get_values(...)` returns an empty `LookupValueSet` and does not raise

#### Scenario: Operational table
- **WHEN** a table is named `customer` and a `customer.values.json` sidecar exists
- **THEN** the values are read from `customer.values.json`; the values APIs SHALL NOT restrict reads or writes to catalog / lookup table names

### Requirement: Values file JSON schema
The system SHALL validate every `*.values.json` file against `schemas/values.json` (requiring `system_id`, `module_id`, `table_name`, and a `values` array) AND against the columns of its sibling table definition, resolved at runtime from the selected table. Each item in `values` SHALL be an object whose keys are a subset of the table's `columns[].name`; a row is NOT required to include every column, and only the keys actually present SHALL be type-checked against the corresponding column types. The table's key column (the `business_key.code` column, falling back to the first `primary_key` column) SHALL be present and non-empty in every row. Key values SHALL be unique within the array.

#### Scenario: Valid file loads
- **WHEN** a values file's rows reference only existing table columns, use matching value types, and have unique key values
- **THEN** the file is accepted and exposed by `Workspace.get_values`

#### Scenario: Duplicate key rejected
- **WHEN** a values file contains two entries with the same key-column value
- **THEN** validation fails and `Workspace.save_values` raises `WorkspaceError` with a clear message naming the duplicate key

#### Scenario: Unknown column rejected
- **WHEN** a values file contains a row key that is not a column of the sibling table
- **THEN** validation fails and the file is not written

#### Scenario: Row with a subset of columns accepted
- **WHEN** a values row provides only the key column and one description column (e.g. `{ "gender_code": "MALE", "description_es": "Masculino" }` for `cat_gender`)
- **THEN** validation passes; rows SHALL NOT be required to include every column of the table

#### Scenario: Missing key rejected
- **WHEN** a values file contains a row whose key column is absent or empty
- **THEN** validation fails and the file is not written

### Requirement: Core API for values CRUD
`core.workspace.Workspace` SHALL expose `list_values`, `get_values`, and `save_values` methods that take `(system_id, module_id, table_name)` and return / accept a `LookupValueSet` (or list of `LookupValue`). The key column and allowed columns SHALL be resolved from the sibling table definition. `save_values` SHALL write the sibling `*.values.json` file atomically and only touch that one file.

#### Scenario: Round-trip
- **WHEN** the user saves a `LookupValueSet` and then re-opens the table
- **THEN** the values returned by `get_values` equal what was saved (same rows, same column values, same order)

#### Scenario: Atomic write
- **WHEN** `save_values` is called
- **THEN** either the new file is fully written or the previous file is left untouched (no partial files)

#### Scenario: Other tables unaffected
- **WHEN** `save_values` is called for `cat_country`
- **THEN** no other table file or `queries.json` is rewritten

### Requirement: UI Values tab visible for any selected table
The detail notebook SHALL include a `Values` tab. The tab SHALL be visible while a table is selected, regardless of the table name, and SHALL be hidden when no table is selected.

#### Scenario: Any table
- **WHEN** a user selects a table, whether catalog or operational
- **THEN** the detail notebook shows the `Values` tab alongside General, Columns, Keys/Indexes, Queries, Relations, and Rules

#### Scenario: No table selected
- **WHEN** no table is selected
- **THEN** the `Values` tab is hidden and the notebook shows the placeholder

### Requirement: Values tab grid and columns
The `Values` tab SHALL render a `ttk.Treeview` whose columns are derived from the selected table's definition: the key column first, then each remaining `columns[].name` in definition order. The grid SHALL be sorted by the key column ascending by default and SHALL display an empty-state label when the value set is empty.

#### Scenario: Columns derived from table definition
- **WHEN** the user opens the `Values` tab for `cat_gender`
- **THEN** the grid has columns `gender_code`, `description_es`, `description_en`, `description_pt`, `is_active` (key column first, then table order)

#### Scenario: Empty value set
- **WHEN** the user opens the `Values` tab for a table with no values file
- **THEN** the grid is empty and an "No values yet" label is shown

### Requirement: User can add, edit, and delete value rows
The `Values` tab SHALL let the user (a) add a new row, (b) edit the selected row's key and column values, and (c) delete the selected row after confirmation. Each action SHALL call the core API and re-render the grid from the saved data.

#### Scenario: Add a row
- **WHEN** the user clicks Add, fills the form, and clicks Save
- **THEN** the new row appears in the grid, the sibling JSON file contains it, and `save_values` was called exactly once

#### Scenario: Edit a row
- **WHEN** the user selects an existing row, changes a column value, and clicks Save
- **THEN** the grid shows the new value and the JSON file reflects the change

#### Scenario: Delete a row
- **WHEN** the user selects a row and clicks Delete and confirms
- **THEN** the row is removed from the grid and from the JSON file

#### Scenario: Delete confirmation
- **WHEN** the user clicks Delete
- **THEN** a confirmation dialog is shown; the row is only removed if the user confirms

### Requirement: `cat_country` ships with ISO 3166-1 alpha-2 seed data
The active data workspace SHALL contain a `cat_country.values.json` file populated from ISO 3166-1 alpha-2, following the dynamic column-keyed values contract: each row carries the `country_code` key column and the `description_es`, `description_en`, and `description_pt` columns. The seed SHALL include every ISO 3166-1 alpha-2 country.

#### Scenario: Seed file present
- **WHEN** the data workspace is opened
- **THEN** the catalog table `cat_country` loads with a value set containing ~250 entries

#### Scenario: Seed fields
- **WHEN** the user opens the `Values` tab for `cat_country`
- **THEN** the grid shows the `country_code` key column and the Spanish, English, and Portuguese description columns for every country

## REMOVED Requirements

### Requirement: Catalog / lookup table name pattern
**Reason**: Values are no longer restricted to catalog / lookup tables, so the `is_lookup_table_name` gating helper and the API-level restriction it enforced are removed.
**Migration**: Remove `is_lookup_table_name` and its regex from `core/workspace.py`. Values APIs and the detail panel no longer filter on the catalog / lookup pattern; table kingdom classification remains available through the `kingdom_pk` rules in `schema/rules.json`.
