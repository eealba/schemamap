## ADDED Requirements

### Requirement: List systems reads from systems.json only
`list_systems()` SHALL read `systems.json` and return a list of system dicts.
`list_systems()` SHALL NOT scan the filesystem for directories.
Each returned dict SHALL contain `system_id` and `system_name`.

#### Scenario: List systems from valid workspace
- **WHEN** `list_systems()` is called on a workspace with 3 systems in `systems.json`
- **THEN** returns a list of 3 dicts, each with `system_id` and `system_name`

### Requirement: List modules reads from systems.json
`list_modules(system_id)` SHALL read `systems.json` and return modules for the specified system.
`list_modules(system_id)` SHALL raise `ValueError` if `system_id` is not found in `systems.json`.

#### Scenario: List modules for existing system
- **WHEN** `list_modules("crm_system")` is called and `crm_system` has 2 modules in `systems.json`
- **THEN** returns a list of 2 module dicts, each with `module_id` and `module_name`

#### Scenario: List modules for non-existent system raises error
- **WHEN** `list_modules("nonexistent_system")` is called
- **THEN** `ValueError` is raised

### Requirement: List tables scans directory and returns metadata
`list_tables(system_id, module_id)` SHALL scan the module directory for `*.json` files.
`list_tables` SHALL exclude `queries.json` and `metadata.json` from results.
`list_tables` SHALL read each table JSON file and return `TableInfo(table_name, description)`.
`list_tables` SHALL cache parsed table data for subsequent `read_table()` calls.
`list_tables` SHALL return an empty list if the module directory does not exist.

#### Scenario: List tables in module with tables
- **WHEN** `list_tables("crm_system", "mod_customers")` is called and dir contains `CUSTOMERS.json` and `ADDRESSES.json`
- **THEN** returns `[TableInfo("CUSTOMERS", "Customer master data"), TableInfo("ADDRESSES", "Address records")]`
- **AND** subsequent `read_table("crm_system", "mod_customers", "CUSTOMERS")` returns cached dict without re-reading disk

#### Scenario: List tables in module with no tables
- **WHEN** `list_tables("crm_system", "mod_empty")` is called and dir contains only `queries.json`
- **THEN** returns empty list

#### Scenario: List tables in non-existent module
- **WHEN** `list_tables("crm_system", "mod_missing")` is called and directory does not exist
- **THEN** returns empty list

### Requirement: Table cache is invalidated on write or delete
`save_table()` and `delete_table()` SHALL invalidate the table cache for the affected `(system_id, module_id)` scope.

#### Scenario: Save table invalidates cache
- **WHEN** `save_table("crm_system", "mod_customers", data)` is called
- **THEN** next `list_tables()` call for same module re-reads directory from disk
