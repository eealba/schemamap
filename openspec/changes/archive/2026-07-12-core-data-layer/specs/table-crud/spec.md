## ADDED Requirements

### Requirement: Read table returns data and warnings
`read_table(system_id, module_id, table_name)` SHALL return a `ReadResult(dict | None, list[str])`.
First element SHALL be the parsed JSON dict, or `None` if the file does not exist.
Second element SHALL be a list of warning strings (empty if no issues).

#### Scenario: Read existing table returns data
- **WHEN** `read_table("crm_system", "mod_customers", "CUSTOMERS")` is called and `CUSTOMERS.json` exists and is valid
- **THEN** result is `({"table_name": "CUSTOMERS", ...}, [])`

#### Scenario: Read non-existent table returns None
- **WHEN** `read_table("crm_system", "mod_customers", "NONEXISTENT")` is called
- **THEN** result is `(None, ["Table file not found: ..."])`

#### Scenario: Read corrupt table returns partial data with warning
- **WHEN** `CUSTOMERS.json` contains `{table_name: "CUSTOMERS" invalid json`
- **THEN** result is `(None, ["Parse error in CUSTOMERS.json: ..."])`

#### Scenario: Read table with soft validation warning
- **WHEN** `CUSTOMERS.json` has valid JSON but `table_name` is `"my_table"` (lowercase, violates naming convention)
- **THEN** result contains warning `"table_name 'my_table' does not match pattern ^[A-Z0-9_]+$"` but data is returned

### Requirement: Save table validates strictly and writes single file
`save_table(system_id, module_id, data: dict)` SHALL validate table data against ARCHITECTURE.md JSON schema on write.
`save_table` SHALL call `validation.validate_table(data)` before writing.
`save_table` SHALL raise `ValueError` if validation fails, with all violations in the message.
`save_table` SHALL write exactly one file: `{module_path}/{table_name}.json`.
`save_table` SHALL NOT modify `systems.json`, `queries.json`, or any other file.

#### Scenario: Save valid table passes schema validation
- **WHEN** `save_table("crm_system", "mod_customers", complete_table_dict)` is called with all required fields, valid types, proper FK and index structure
- **THEN** `crm_system/mod_customers/CUSTOMERS.json` is created/overwritten
- **AND** no other files in the workspace are modified

#### Scenario: Save table with missing required field raises error
- **WHEN** `save_table("crm_system", "mod_customers", {"table_name": "CUSTOMERS"})` is called (missing `columns`, `primary_key`, etc.)
- **THEN** `ValueError` is raised with message containing "missing required field"
- **AND** no files are written

#### Scenario: Save table with invalid column type raises error
- **WHEN** `save_table("crm_system", "mod_customers", {"table_name": "CUSTOMERS", "columns": [{"type": "INVALID"}]})` is called
- **THEN** `ValueError` is raised with message containing "invalid type"
- **AND** no files are written

#### Scenario: Save table with incomplete foreign key raises error
- **WHEN** `save_table` is called with `foreign_keys` containing `{"constraint_name": "FK"}` but missing `target_system`, `target_module`, `target_table`, `target_columns`
- **THEN** `ValueError` is raised with message containing "missing required field"
- **AND** no files are written

#### Scenario: Save table with invalid index column order raises error
- **WHEN** `save_table` is called with an index containing `columns: [{"column_name": "ID", "order": "WRONG"}]`
- **THEN** `ValueError` is raised with message containing "order must be ASC or DESC"

#### Scenario: Save table with invalid table_name raises error
- **WHEN** `save_table("crm_system", "mod_customers", {"table_name": "my table", ...})` is called
- **THEN** `ValueError` is raised with message containing "table_name"

### Requirement: Delete table removes single file
`delete_table(system_id, module_id, table_name)` SHALL remove the table JSON file.
`delete_table` SHALL raise `FileNotFoundError` if the file does not exist.
`delete_table` SHALL NOT modify any other files.

#### Scenario: Delete existing table removes file
- **WHEN** `delete_table("crm_system", "mod_customers", "CUSTOMERS")` is called
- **THEN** `crm_system/mod_customers/CUSTOMERS.json` no longer exists

#### Scenario: Delete non-existent table raises error
- **WHEN** `delete_table("crm_system", "mod_customers", "NONEXISTENT")` is called
- **THEN** `FileNotFoundError` is raised
