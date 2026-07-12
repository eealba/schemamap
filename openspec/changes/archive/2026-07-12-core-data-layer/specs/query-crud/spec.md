## ADDED Requirements

### Requirement: Read queries returns list
`read_queries(system_id, module_id)` SHALL return `ReadResult(dict | None, list[str])`.
If `queries.json` does not exist, return `(None, [warning])`.
If `queries.json` is malformed, return `(None, [warning])`.

#### Scenario: Read existing queries.json
- **WHEN** `read_queries("crm_system", "mod_customers")` is called and `queries.json` exists
- **THEN** returns parsed dict with `queries` array

#### Scenario: Read missing queries.json
- **WHEN** `read_queries("crm_system", "mod_new_module")` is called and no `queries.json` exists
- **THEN** returns `(None, ["queries.json not found"])`

### Requirement: Save queries validates and writes file
`save_queries(system_id, module_id, data: dict)` SHALL validate query data against ARCHITECTURE.md schema on write.
`save_queries` SHALL call `validation.validate_queries(data)` before writing.
`save_queries` SHALL raise `ValueError` if validation fails.
`save_queries` SHALL write `queries.json` in the module directory.
`save_queries` SHALL overwrite the file completely.
`save_queries` SHALL create the module directory if it does not exist.

#### Scenario: Save valid queries passes schema validation
- **WHEN** `save_queries("crm_system", "mod_customers", {"queries": [{"target_table": "CUSTOMERS", "query_name": "q1", "sql_text": "SELECT 1", "description": "test"}]})` is called
- **THEN** `crm_system/mod_customers/queries.json` is created

#### Scenario: Save queries with missing required field raises error
- **WHEN** `save_queries("crm_system", "mod_customers", {"bad": "data"})` is called (missing `queries` array)
- **THEN** `ValueError` is raised with message containing "missing required field"

#### Scenario: Save queries creates module directory
- **WHEN** `save_queries("crm_system", "mod_new", {"queries": []})` is called and `mod_new/` does not exist
- **THEN** `crm_system/mod_new/` directory is created and `queries.json` written inside
