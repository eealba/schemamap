# operation-id-policy Specification

## Purpose
TBD - created by archiving change adr-002-architecture-alignment. Update Purpose after archive.
## ADDED Requirements

### Requirement: Operation ID metadata lives at the workspace level
Operation ID metadata SHALL live at the workspace level. A workspace MAY declare an `operation_id` propagation policy
inside its `systems.json` (or per-system `metadata.json` for
finer scope). The policy SHALL be an object with two optional
fields: `propagation_header` (string, default `"X-Operation-Id"`)
and `required` (boolean, default `false`). Tables in that scope
SHALL inherit the policy and SHALL NOT carry it on their own
metadata. Audit-related columns (e.g. operation id stored on
the row) are ordinary data columns without a role and are not
covered by this capability.

#### Scenario: Workspace declares propagation header
- **WHEN** `systems.json` contains an `operation_id` block with `propagation_header: "X-Operacion"`
- **THEN** every table loaded from that workspace is treated as inheriting that header name

#### Scenario: Per-system override
- **WHEN** a system's `metadata.json` contains its own `operation_id` block
- **THEN** tables inside that system inherit the per-system policy and the workspace-level one is ignored for those tables

#### Scenario: No policy declared
- **WHEN** neither `systems.json` nor the system's `metadata.json` contains an `operation_id` block
- **THEN** tables are unaffected and no error is raised

### Requirement: Identifier and policy metadata coexist on one table
Identifier and policy metadata SHALL coexist on one table. A table that declares an `identifiers` block
indexes, a `kingdom`, and inherits an operation-ID policy SHALL
save and load round-trip without any field interfering with the
others.

#### Scenario: All metadata on one table
- **WHEN** a table is saved with `kingdom`, an `identifiers` block, the required indexes, and the workspace has an operation-ID policy
- **THEN** all fields persist independently and the table loads back with the same values
