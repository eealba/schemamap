## ADDED Requirements

### Requirement: SchemaMap is agnostic to case, plural form, and naming convention
SchemaMap SHALL NOT enforce case, plural form, word-count limits, or naming conventions (e.g. `<TABLE>_ID`) on table or column names. Those are workspace concerns and live in the workspace's own convention document. The only structural invariant SchemaMap enforces on names is that the underlying JSON Schema accepts the value (a non-empty string); the only structural invariant on the identifier model is described in the remaining requirements of this spec.

#### Scenario: Uppercase table name accepted
- **WHEN** a table is saved with `"table_name": "ENTITIES"`
- **THEN** the save is accepted

#### Scenario: Lowercase table name accepted
- **WHEN** a table is saved with `"table_name": "entities"`
- **THEN** the save is accepted

#### Scenario: Mixed-case table name accepted
- **WHEN** a table is saved with `"table_name": "Entities"`
- **THEN** the save is accepted

#### Scenario: Snake-case column name with English suffix accepted
- **WHEN** a column is saved with `"name": "entity_id"`
- **THEN** the save is accepted

#### Scenario: Non-English column name accepted (workspace convention)
- **WHEN** a column is saved with `"name": "id_entidad"`
- **THEN** the save is accepted (the workspace may add its own rules in `metadata.json` or in an external rules engine; SchemaMap does not block)

#### Scenario: Single-word operative table name accepted
- **WHEN** a table is saved with `"table_name": "policy"`
- **THEN** the save is accepted (singular is a valid operative form; SchemaMap does not enforce plural)

#### Scenario: Plural operative table name accepted
- **WHEN** a table is saved with `"table_name": "policies"`
- **THEN** the save is accepted

#### Scenario: Catalog table name without prefix accepted
- **WHEN** a table is saved with `"table_name": "country"`
- **THEN** the save is accepted (no `cat_` prefix is required; the workspace decides)

#### Scenario: Catalog table name with prefix accepted
- **WHEN** a table is saved with `"table_name": "cat_country"`
- **THEN** the save is accepted

#### Scenario: Table name with more than two words accepted
- **WHEN** a table is saved with `"table_name": "policy_holder_annual_premium_breakdown"`
- **THEN** the save is accepted (word-count is a workspace convention, not a tool invariant)

### Requirement: Internal ID column is in the primary key
A column marked with `role: "internal_id"` SHALL appear in the table's `primary_key` array. Saving a table whose `internal_id` column is missing from `primary_key` SHALL be rejected by validation. A table MAY have a composite primary key even when exactly one column carries the `internal_id` role. The internal_id column's NAME is not constrained by the tool: it MAY be `entity_id`, `id_entidad`, or any other string the workspace chooses.

#### Scenario: Internal ID column is in primary_key
- **WHEN** a table has a column with `"role": "internal_id"`
- **THEN** that column name is present in the table's `primary_key` array

#### Scenario: Internal ID missing from primary_key rejected
- **WHEN** a table has a column with `"role": "internal_id"` whose name is not in `primary_key`
- **THEN** the save is rejected by validation

#### Scenario: No internal_id declared
- **WHEN** a table has no column with `role: "internal_id"`
- **THEN** the `primary_key` array is not required to contain any specific column and no validation error is raised

#### Scenario: Internal_id column name is free
- **WHEN** a table named `entities` has a column `"name": "entity_id"` with `"role": "internal_id"`
- **THEN** the save is accepted (the tool does not enforce a naming convention on the internal_id column)

## MODIFIED Requirements

### Requirement: Identifier columns carry a role tag
A column MAY declare a `role` whose value is one of `internal_id`, `public_id`, `business_key`. Columns without a `role` SHALL be treated as ordinary data columns. The role SHALL be optional and SHALL NOT change the column's data type or nullability rules. Audit-style roles (`audit_alta`, `audit_ult_mod`) SHALL NOT be accepted; audit-related columns are ordinary data columns without a role.

#### Scenario: Column marked as business key
- **WHEN** a column has `"role": "business_key"`
- **THEN** the column is recognised as a business-key column for its table

#### Scenario: Column without a role
- **WHEN** a column has no `role` field
- **THEN** the column is treated as an ordinary data column (the default case)

#### Scenario: Audit role rejected
- **WHEN** a column is saved with `"role": "audit_alta"` or `"role": "audit_ult_mod"`
- **THEN** the save is rejected by validation

#### Scenario: Invalid role rejected
- **WHEN** a column is saved with a `role` value other than the three allowed values
- **THEN** the save is rejected by validation

## REMOVED Requirements

### Requirement: Tables and columns are named in English
**Reason**: SchemaMap is now case-agnostic and ASCII-agnostic on table and column names. The English / ASCII / uppercase convention is a workspace concern, not a tool invariant. Workspaces that want it (e.g. `schemamap-insurance-pension-core`) document it in their own `CONVENCIONES_NOMENCLATURA.md` and enforce it via their own rules engine, not via `core/validation.py`.
**Migration**: None. Pre-existing JSON files that used English-uppercase names (`ENTITIES`, `ENTITY_ID`) keep loading and saving unchanged. New files may use any case or language the workspace prefers; the tool does not block.

### Requirement: Operative table names are plural; catalog table names are singular
**Reason**: Same as above. Plural form is a workspace convention.
**Migration**: None. The existing `naming_case` rules engine entry in `schema/rules.json` (workspace-side) still enforces the convention per-workspace.

### Requirement: Table and column names are bounded by word count
**Reason**: Word count is a workspace convention; the tool does not enforce it.
**Migration**: None.

### Requirement: Identifier columns follow the naming convention
**Reason**: The `<TABLE>_ID` / `<TABLE>_UUID` naming pattern is a workspace convention. The tool only requires that a column with `role: "internal_id"` is in the primary key; it does not constrain the column's name.
**Migration**: None. The structural invariant (internal_id in primary_key) is preserved under the renamed requirement "Internal ID column is in the primary key" (now under `## ADDED Requirements`).
