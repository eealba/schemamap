# identifier-strategy Specification

## Purpose
TBD - created by archiving change adr-002-architecture-alignment. Update Purpose after archive.
## ADDED Requirements

### Requirement: Tables and columns are named in English
Tables and columns SHALL be named in English. All table names and column names stored in SchemaMap JSON files SHALL be in English and SHALL match the pattern `^[A-Z0-9_]+$`
SHALL be in English and SHALL match the pattern `^[A-Z0-9_]+$`.
Saving a table whose `table_name` or any column `name` contains
non-ASCII characters, lower-case letters, or characters outside
that pattern SHALL be rejected by validation. Pre-existing files
that violate the rule still load (lenient-on-read) but their
siblings MUST be migrated before they can be re-saved.

#### Scenario: English table name accepted
- **WHEN** a table is saved with `"table_name": "ENTITIES"`
- **THEN** the save is accepted

#### Scenario: Non-English table name rejected
- **WHEN** a table is saved with `"table_name": "ENTIDADES"`
- **THEN** the save is rejected by validation

#### Scenario: English column name accepted
- **WHEN** a column is saved with `"name": "ENTITY_ID"`
- **THEN** the save is accepted

#### Scenario: Non-English column name rejected
- **WHEN** a column is saved with `"name": "ID_ENTIDAD"`
- **THEN** the save is rejected by validation

### Requirement: Operative table names are plural; catalog table names are singular
Operative table names SHALL be plural. Catalog / lookup table
names — those whose name starts with `CAT_`, `LKP_`, or `LUT_`
— SHALL be singular and SHALL keep the catalog prefix. The
plural / singular check is a coarse heuristic: a name is treated
as plural if it ends with `S` and is not a known singular catalog
name; otherwise singular. The system SHALL accept any name that
satisfies the English + ASCII pattern plus the catalog-prefix
rule, and SHALL reject operative table names that do not end
with `S` and are not flagged as catalog.

#### Scenario: Operative table name ends with S
- **WHEN** a table is saved with `"table_name": "POLICIES"`
- **THEN** the save is accepted

#### Scenario: Operative table name not ending with S rejected
- **WHEN** a table is saved with `"table_name": "POLICY"` (no catalog prefix)
- **THEN** the save is rejected by validation

#### Scenario: Catalog table name is singular with prefix
- **WHEN** a table is saved with `"table_name": "CAT_COUNTRY"`
- **THEN** the save is accepted (catalog prefix exempts the plural rule)

#### Scenario: Catalog table name in plural rejected
- **WHEN** a table is saved with `"table_name": "CAT_COUNTRIES"`
- **THEN** the save is rejected by validation

### Requirement: Table and column names are bounded by word count
A table name SHALL have at most two words after stripping any
catalog prefix (`CAT_`, `LKP_`, `LUT_`). A column name SHALL
have at most three words. Words are split on `_`. Saving a
table whose name has more than the allowed number of words
SHALL be rejected by validation.

#### Scenario: Operative table with one or two words
- **WHEN** a table is saved with `"table_name": "ENTITIES"` or `"table_name": "POLICY_PARTICIPANTS"`
- **THEN** the save is accepted

#### Scenario: Operative table with three words rejected
- **WHEN** a table is saved with `"table_name": "POLICY_PARTICIPANT_ASSIGNMENT"`
- **THEN** the save is rejected by validation

#### Scenario: Catalog prefix does not count as a word
- **WHEN** a table is saved with `"table_name": "CAT_COUNTRY"` (one word after `CAT_`)
- **THEN** the save is accepted

#### Scenario: Column with one to three words
- **WHEN** a column is saved with `"name": "ENTITY_ID"`, `"name": "POLICY_NUMBER"`, or `"name": "CERTIFICATE_NUMBER"`
- **THEN** the save is accepted

#### Scenario: Column with four words rejected
- **WHEN** a column is saved with `"name": "POLICY_HOLDER_ANNUAL_PREMIUM"`
- **THEN** the save is rejected by validation

### Requirement: Table metadata declares its identifier strategy
Table metadata SHALL declare its identifier strategy. A table MAY declare an `identifiers` object inside its isolated JSON file
JSON file. The object SHALL have three optional keys:
- `internal_id` — string, the name of the single internal NUMBER
  column (typically the primary key).
- `public_id` — string, the name of the single public UUID
  column.
- `business_key` — object whose keys are semantic names
  (e.g. `"policy"`, `"certificate"`) and whose values are
  column names. The object MAY be empty, MAY have one entry, or
  MAY have many entries. Duplicate business-key column names
  inside the object SHALL be rejected.

The system SHALL accept any subset of these keys, and tables
without the block SHALL be treated as having no declared
identifier strategy. The block SHALL be stored inside the
table's own JSON file (no separate file).

#### Scenario: Entitative table declares all three kinds
- **WHEN** a table file contains `"identifiers": {"internal_id": "ENTITY_ID", "public_id": "ENTITY_UUID", "business_key": {"entity": "ENTITY_CODE"}}`
- **THEN** the table is recognised as declaring all three identifier kinds

#### Scenario: Catalog declares internal_id and one business_key
- **WHEN** a catalog table file contains `"identifiers": {"internal_id": "CAT_COUNTRY_ID", "business_key": {"country": "COUNTRY_CODE"}}` and no `public_id`
- **THEN** the table is recognised as a catalog with one business key and no public identifier

#### Scenario: Operative table declares multiple business keys
- **WHEN** a table file contains `"business_key": {"policy": "POLICY_NUMBER", "certificate": "CERTIFICATE_NUMBER"}`
- **THEN** the table is recognised as declaring two business keys and both are exposed through the table-info API

#### Scenario: Operative table with only internal_id
- **WHEN** a table file contains `"identifiers": {"internal_id": "RECEIPT_ID"}` (no `public_id`, no `business_key`)
- **THEN** the table is recognised as a private-only table (e.g. an internal staging table)

#### Scenario: Table without identifiers block
- **WHEN** a table file does not contain an `identifiers` key
- **THEN** the table is treated as having no declared identifier strategy and no error is raised

#### Scenario: Unknown identifier key rejected
- **WHEN** a table is saved with an `identifiers` key other than `internal_id`, `public_id`, or `business_key`
- **THEN** the save is rejected by validation

#### Scenario: Duplicate business-key column rejected
- **WHEN** a table is saved with `"business_key": {"a": "POLICY_NUMBER", "b": "POLICY_NUMBER"}`
- **THEN** the save is rejected by validation

### Requirement: Identifier columns carry a role tag
Identifier columns SHALL carry a role tag. A column MAY declare a `role` whose value is one of `internal_id`, `public_id`, `business_key`
`public_id`, `business_key`. Columns without a `role` SHALL be
treated as ordinary data columns. The role SHALL be optional and
SHALL NOT change the column's data type or nullability rules.
The previously proposed `audit_alta` and `audit_ult_mod` roles
are not part of the model; audit-related columns are ordinary
data columns without a role.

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

### Requirement: Internal ID column is the primary key
A column marked with `role: "internal_id"` SHALL appear in the
table's `primary_key` array. Saving a table whose `internal_id`
column is missing from `primary_key` SHALL be rejected by
validation. A table MAY have a composite primary key even when
exactly one column carries the `internal_id` role.

#### Scenario: Internal ID column is in primary_key
- **WHEN** a table has a column with `"role": "internal_id"`
- **THEN** that column name is present in the table's `primary_key` array

#### Scenario: Internal ID missing from primary_key rejected
- **WHEN** a table has a column with `"role": "internal_id"` whose name is not in `primary_key`
- **THEN** the save is rejected by validation

#### Scenario: No internal_id declared
- **WHEN** a table has no column with `role: "internal_id"`
- **THEN** the `primary_key` array is not required to contain any specific column and no validation error is raised

### Requirement: Identifier columns follow the naming convention
A column with `role: "internal_id"` SHALL be named
`<TABLE>_ID` (upper-cased, where `<TABLE>` is the table's
`table_name`). A column with `role: "public_id"` SHALL be named
`<TABLE>_UUID`. Columns with `role: "business_key"` SHALL have no
naming constraint. Saving a table whose internal-id or public-id
column does not follow the convention SHALL be rejected by
validation. The check is case-insensitive (the column name and
the expected name are both upper-cased before comparison).

#### Scenario: Internal ID follows the convention
- **WHEN** a table named `ENTITIES` has a column `"name": "ENTITIES_ID"` with `"role": "internal_id"`
- **THEN** the save is accepted

#### Scenario: Internal ID violates the convention rejected
- **WHEN** a table named `ENTITIES` has a column `"name": "ENT_ID"` with `"role": "internal_id"`
- **THEN** the save is rejected by validation

#### Scenario: Public ID follows the convention
- **WHEN** a table named `POLICIES` has a column `"name": "POLICIES_UUID"` with `"role": "public_id"`
- **THEN** the save is accepted

#### Scenario: Public ID violates the convention rejected
- **WHEN** a table named `POLICIES` has a column `"name": "UUID_POLICIES"` with `"role": "public_id"`
- **THEN** the save is rejected by validation

#### Scenario: Business key has no naming constraint
- **WHEN** a table has a column `"name": "POLICY_NUMBER"` with `"role": "business_key"`
- **THEN** the save is accepted regardless of the column name

### Requirement: Public ID requires a non-unique index
A table that declares a `public_id` SHALL have at least one
index whose column list includes the `public_id` column. The
index SHALL NOT be required to be unique. Saving a table whose
declared `public_id` is not covered by any index SHALL be
rejected by validation.

#### Scenario: Public ID covered by an index
- **WHEN** a table declares `"public_id": "ENTITIES_UUID"` and has an index whose column list includes `ENTITIES_UUID`
- **THEN** the save is accepted

#### Scenario: Public ID without an index rejected
- **WHEN** a table declares `"public_id": "ENTITIES_UUID"` and no index covers that column
- **THEN** the save is rejected by validation

#### Scenario: Unique index on public ID is accepted
- **WHEN** a table declares `"public_id": "ENTITIES_UUID"` and has a unique index on `ENTITIES_UUID`
- **THEN** the save is accepted (uniqueness is allowed but not required)

#### Scenario: No public_id declared
- **WHEN** a table does not declare a `public_id`
- **THEN** no public-id index is required and no validation error is raised

### Requirement: Business keys require a unique composite index
A table that declares one or more `business_key` columns SHALL
have a unique index whose column list — in the same order —
exactly matches the union of all values of the
`identifiers.business_key` object (semantic names ignored, only
column names matter). Saving a table whose business-key
columns are not covered by such an index SHALL be rejected by
validation.

#### Scenario: Single business key covered by unique index
- **WHEN** a table declares `"business_key": {"country": "COUNTRY_CODE"}` and has a unique index whose single column is `COUNTRY_CODE`
- **THEN** the save is accepted

#### Scenario: Multiple business keys covered by unique composite index
- **WHEN** a table declares `"business_key": {"policy": "POLICY_NUMBER", "certificate": "CERTIFICATE_NUMBER"}` and has a unique index whose columns, in order, are `POLICY_NUMBER` then `CERTIFICATE_NUMBER`
- **THEN** the save is accepted

#### Scenario: Business key without unique index rejected
- **WHEN** a table declares `"business_key": {"country": "COUNTRY_CODE"}` and has no unique index on `COUNTRY_CODE` (only a non-unique one or none)
- **THEN** the save is rejected by validation

#### Scenario: Index order mismatch rejected
- **WHEN** a table declares two business keys and has a unique index whose columns are in a different order than the declaration
- **THEN** the save is rejected by validation

#### Scenario: No business_key declared
- **WHEN** a table does not declare a `business_key`
- **THEN** no unique business-key index is required and no validation error is raised

### Requirement: Core provides identifier routing for foreign keys
The core workspace SHALL provide a pure function
`resolve_fk_target_column(target_table, declared_target_columns)`
that returns the column name on the target table that the
foreign key should resolve to. Resolution SHALL prefer (in
order):
1. a declared `target_columns` entry whose name matches the
   target's `public_id` column,
2. a declared `target_columns` entry whose name matches any of
   the target's `business_key` columns (any semantic name, any
   column),
3. the first declared `target_columns` entry as a fallback.

The function SHALL live in `core/identifier_routing.py` and
SHALL NOT import or reference tkinter.

#### Scenario: Public ID preferred
- **WHEN** a target table has a `public_id` column and the foreign key declares `["ENTITIES_UUID", "ENTITIES_CODE"]` as `target_columns`
- **THEN** the function returns `"ENTITIES_UUID"`

#### Scenario: Business key used when no public ID
- **WHEN** a target table has no `public_id` column but has a `business_key` column and the foreign key declares `["COUNTRY_CODE"]`
- **THEN** the function returns `"COUNTRY_CODE"`

#### Scenario: Any business key matches
- **WHEN** a target table has two business keys (`{"policy": "POLICY_NUMBER", "certificate": "CERTIFICATE_NUMBER"}`) and the foreign key declares `["CERTIFICATE_NUMBER"]`
- **THEN** the function returns `"CERTIFICATE_NUMBER"`

#### Scenario: Fallback to first declared column
- **WHEN** a target table has neither `public_id` nor `business_key` columns and the foreign key declares `["ENTITIES_ID"]`
- **THEN** the function returns `"ENTITIES_ID"`

#### Scenario: Empty declared columns
- **WHEN** a foreign key has no `target_columns` entries
- **THEN** the function returns `None`

### Requirement: Identifier routing is exposed through the relations API
The outgoing-dependencies API SHALL attach the resolved target
column to each `RelationEdge` (the column the FK actually
points to on the target, computed by
`resolve_fk_target_column`). When the target table declares an
`identifiers` block, the edge SHALL also include which
identifier kind was matched (`public_id` or `business_key`).

#### Scenario: Edge carries resolved target column
- **WHEN** the outgoing-dependencies API returns an edge whose target has a `public_id` column
- **THEN** the `RelationEdge` includes the name of that column and the matched identifier kind `public_id`

#### Scenario: Edge without identifiers block
- **WHEN** the target table has no `identifiers` block
- **THEN** the `RelationEdge` includes the resolved column (the first `target_columns` entry) and no identifier kind is reported
