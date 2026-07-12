## ADDED Requirements

### Requirement: Workspace opens valid directory
Workspace SHALL accept a `root` path and validate it on construction.
Workspace SHALL raise `WorkspaceError` if `systems.json` does not exist at root.
Workspace SHALL raise `WorkspaceError` if `systems.json` is not valid JSON.
Workspace SHALL raise `WorkspaceError` if `systems.json` lacks required `systems` array.

#### Scenario: Open valid workspace
- **WHEN** `Workspace("/path/to/valid/workspace")` is constructed
- **THEN** no error is raised and `list_systems()` returns the contents of `systems.json`

#### Scenario: Open workspace without systems.json
- **WHEN** `Workspace("/path/without/systems.json")` is constructed
- **THEN** `WorkspaceError` is raised with message containing "systems.json not found"

#### Scenario: Open workspace with malformed systems.json
- **WHEN** `Workspace("/path")` is constructed and `systems.json` contains `{invalid json`
- **THEN** `WorkspaceError` is raised with message containing "parse error"

### Requirement: Workspace detects startup mismatches
Workspace SHALL scan the filesystem on initialization and detect modules listed in `systems.json` whose directories do not exist (broken refs).
Workspace SHALL detect module directories that exist on disk but are not listed in `systems.json` (orphans).
Workspace SHALL expose `detect_changes()` returning structured info about mismatches.

#### Scenario: Detects missing module directory
- **WHEN** `systems.json` lists `mod_customers` but no `crm_system/mod_customers/` directory exists
- **THEN** `detect_changes()` returns `{"broken_refs": [{"system_id": "crm_system", "module_id": "mod_customers"}]}`

#### Scenario: Detects orphan module directory
- **WHEN** `crm_system/mod_analytics/` directory exists on disk but `systems.json` lists no `mod_analytics` for `crm_system`
- **THEN** `detect_changes()` returns `{"orphans": [{"system_id": "crm_system", "module_id": "mod_analytics"}]}`

### Requirement: Workspace reconciles mismatches
Workspace SHALL expose `reconcile(resolution: dict)` that applies user decisions to fix mismatches.
Workspace SHALL integrate orphan modules into `systems.json` when directed.
Workspace SHALL remove broken refs from `systems.json` when directed.
Workspace SHALL keep broken refs as-is when user chooses "keep reference anyway".

#### Scenario: Integrate orphan into systems.json
- **WHEN** `reconcile({"orphans": [{"action": "integrate", "system_id": "crm_system", "module_id": "mod_analytics", "module_name": "Analytics"}]})` is called
- **THEN** `systems.json` now includes `mod_analytics` in `crm_system.modules`

#### Scenario: Remove broken ref from systems.json
- **WHEN** `reconcile({"broken_refs": [{"action": "remove", "system_id": "crm_system", "module_id": "mod_reports"}]})` is called
- **THEN** `mod_reports` is no longer in `systems.json` under `crm_system`

### Requirement: Workspace rejects non-existent root
Workspace SHALL raise `WorkspaceError` if the root directory does not exist.

#### Scenario: Root directory does not exist
- **WHEN** `Workspace("/nonexistent/path")` is constructed
- **THEN** `WorkspaceError` is raised
