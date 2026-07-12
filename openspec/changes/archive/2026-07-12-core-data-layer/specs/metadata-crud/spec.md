## ADDED Requirements

### Requirement: Read system metadata
`read_system_metadata(system_id)` SHALL return `ReadResult(dict | None, list[str])`.
If `metadata.json` exists and is valid, return parsed dict.
If `metadata.json` does not exist, return `(None, [warning])`.
If `metadata.json` is malformed, return `(None, [warning])`.

#### Scenario: Read existing metadata
- **WHEN** `read_system_metadata("crm_system")` is called and `crm_system/metadata.json` exists
- **THEN** returns the parsed metadata dict

#### Scenario: Read missing metadata
- **WHEN** `read_system_metadata("crm_system")` is called and no `metadata.json` exists
- **THEN** returns `(None, ["metadata.json not found"])`

### Requirement: Save system metadata
`save_system_metadata(system_id, data: dict)` SHALL write `metadata.json` in the system directory.
`save_system_metadata` SHALL overwrite the file completely.
`save_system_metadata` SHALL create the system directory if it does not exist.

#### Scenario: Save metadata to existing system
- **WHEN** `save_system_metadata("crm_system", {"description": "..."})` is called
- **THEN** `crm_system/metadata.json` is created/overwritten

#### Scenario: Save metadata creates system directory
- **WHEN** `save_system_metadata("new_system", {"description": "..."})` is called and `new_system/` does not exist
- **THEN** `new_system/` directory is created and `metadata.json` written inside
