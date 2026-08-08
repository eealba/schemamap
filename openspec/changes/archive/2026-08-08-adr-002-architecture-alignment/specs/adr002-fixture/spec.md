# adr002-fixture Specification

## Purpose
TBD - created by archiving change adr-002-architecture-alignment. Update Purpose after archive.
## ADDED Requirements

### Requirement: A canonical ENTITIES table is shipped
A canonical ENTITIES table is shipped. A checked-in JSON file at the canonical location SHALL exist and SHALL validate against the table JSON Schema
`tests/fixtures/adr002/insurance_system/mod_entities/ENTITIES.json`
SHALL represent the canonical `ENTITIES` (Party) table defined
by ADR-002. The file SHALL declare an `identifiers` block with
`internal_id`, `public_id`, and `business_key`; SHALL have a
column with `role: "internal_id"` named `ENTITIES_ID` that
appears in `primary_key`; SHALL have a column with
`role: "public_id"` named `ENTITIES_UUID` covered by a
non-unique index; and SHALL have a business-key column covered
by a unique index. The table SHALL be in English, in plural
form, and SHALL have at most two words in the name.

#### Scenario: ENTITIES fixture loads
- **WHEN** the fixture is loaded through `core.workspace.read_table`
- **THEN** it validates against the table JSON Schema, the `internal_id` / `public_id` naming convention passes, the required indexes are present, and the table exposes all three identifier kinds

### Requirement: A canonical POLICIES table is shipped with two business keys
A canonical POLICIES table is shipped with two business keys. A checked-in JSON file at the canonical location SHALL declare two business keys
`tests/fixtures/adr002/insurance_system/mod_policies/POLICIES.json`
SHALL represent the `POLICIES` table. The `identifiers` block
SHALL declare `internal_id` and `business_key` with two entries
(`policy -> POLICY_NUMBER`, `certificate -> CERTIFICATE_NUMBER`).
A unique composite index SHALL cover both columns in that
order. No `public_id` is declared.

#### Scenario: POLICIES declares two business keys
- **WHEN** the `POLICIES` fixture is loaded
- **THEN** its `identifiers.business_key` object contains the entries `policy -> POLICY_NUMBER` and `certificate -> CERTIFICATE_NUMBER`

#### Scenario: POLICIES has a unique composite BK index
- **WHEN** the `POLICIES` fixture is loaded
- **THEN** it has a unique index whose columns, in order, are `POLICY_NUMBER` then `CERTIFICATE_NUMBER`

### Requirement: A canonical ENTITY_ROLES table is shipped
A canonical ENTITY_ROLES table is shipped. A checked-in JSON file at the canonical location SHALL represent the N:M join
`tests/fixtures/adr002/insurance_system/mod_entities/ENTITY_ROLES.json`
SHALL represent the `ENTITY_ROLES` join table. It SHALL have an
FK to `ENTITIES` whose `target_columns` include both the
public_id and the business_key of `ENTITIES`, so the relations
view can demonstrate the identifier-routing requirement.

#### Scenario: ENTITY_ROLES FK resolves to public_id
- **WHEN** the relations API is asked for the outgoing dependencies of `ENTITY_ROLES`
- **THEN** the returned edge's resolved target column is the `public_id` column of `ENTITIES` and the matched identifier kind is `public_id`

### Requirement: A canonical POLICY_PARTICIPANTS table is shipped
A canonical POLICY_PARTICIPANTS table is shipped. A checked-in JSON file at the canonical location SHALL represent the homogeneous participants table
`tests/fixtures/adr002/insurance_system/mod_policies/POLICY_PARTICIPANTS.json`
SHALL represent the homogeneous participants table from
ADR-002 section 4. It SHALL have an FK to `ENTITIES` (via
`ENTITIES_CODE` / `ENTITIES_UUID`) demonstrating the
cross-module logical FK pattern, and a composite FK to
`POLICIES` whose `target_columns` declare the two business-key
columns of `POLICIES`.

#### Scenario: POLICY_PARTICIPANTS loads across modules
- **WHEN** the relations API is asked for the outgoing dependencies of `POLICY_PARTICIPANTS`
- **THEN** `ENTITIES` (in a different module) is returned as a dependency with the resolved target column and identifier kind populated

#### Scenario: POLICY_PARTICIPANTS FK to POLICIES matches business key
- **WHEN** the relations API is asked for the FK to `POLICIES` whose `target_columns` declare `POLICY_NUMBER` and `CERTIFICATE_NUMBER`
- **THEN** the resolved target column is `POLICY_NUMBER` (the first declared) and the matched identifier kind is `business_key`

### Requirement: A canonical CAT_COUNTRY table is shipped (singular catalog)
A canonical CAT_COUNTRY table is shipped. A checked-in JSON file at the canonical location SHALL represent a catalog of countries
`tests/fixtures/adr002/insurance_system/mod_catalogs/CAT_COUNTRY.json`
SHALL represent a catalog of countries. The `identifiers` block
SHALL declare `internal_id` and a single alphanumerical
`business_key` (`country -> COUNTRY_CODE`); no `public_id`. A
unique index SHALL cover `COUNTRY_CODE`. The table name SHALL
start with `CAT_` and SHALL be singular, demonstrating the
catalog exception to the plural rule.

#### Scenario: CAT_COUNTRY is singular with catalog prefix
- **WHEN** the `CAT_COUNTRY` fixture is loaded
- **THEN** its name starts with `CAT_`, ends with `COUNTRY` (singular), and the save-time validation accepts the singular form because of the catalog prefix

#### Scenario: CAT_COUNTRY has a unique BK index
- **WHEN** the `CAT_COUNTRY` fixture is loaded
- **THEN** it has a unique index on `COUNTRY_CODE` and no public-id index is required (no `public_id` declared)

### Requirement: Fixture validates end-to-end
A single test SHALL load the five fixture tables (ENTITIES,
POLICIES, ENTITY_ROLES, POLICY_PARTICIPANTS, CAT_COUNTRY),
validate them against the JSON Schema, and assert that the
relations API returns the expected identifier-kind metadata for
each FK edge. The test SHALL be the only runnable check
required by the change (no framework, no fixtures beyond these
files).

#### Scenario: All five fixture tables validate
- **WHEN** the test runs against the five fixture files
- **THEN** each table validates, the outgoing-dependencies API returns the expected edges, identifier routing reports `public_id` for the `ENTITIES` targets and `business_key` for the `POLICIES` targets, and the singular/plural naming rule is respected
