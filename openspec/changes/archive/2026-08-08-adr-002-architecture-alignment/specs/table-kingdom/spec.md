## ADDED Requirements

### Requirement: Table may declare identifier metadata alongside kingdom
The system SHALL accept the `identifiers` block and columns with
`role: "internal_id" | "public_id" | "business_key"` on the same
table that already carries a `kingdom` attribute, and SHALL
persist them in the same isolated table JSON file along with the
required identifier indexes. None of the new fields SHALL
override or be overridden by the `kingdom` value.

#### Scenario: Kingdom and identifiers coexist
- **WHEN** a table is saved with `kingdom: 1`, an `identifiers` block, and a `public_id` column
- **THEN** all pieces of metadata persist independently, the required public-id index is present, and the table loads back with the same values

#### Scenario: Kingdom and business keys coexist
- **WHEN** a table is saved with `kingdom: 2` and two business-key columns covered by a unique composite index
- **THEN** both pieces of metadata persist and the kingdom classification is unchanged
