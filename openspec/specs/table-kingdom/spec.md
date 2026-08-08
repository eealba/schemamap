# table-kingdom Specification

## Purpose
TBD - created by archiving change replace-tree-with-table. Update Purpose after archive.
## Requirements
### Requirement: Table metadata stores a kingdom attribute
The system SHALL support an optional `kingdom` field on each table's
JSON metadata with an integer value of `1`, `2`, or `3`. When the
field is absent or `null`, the table SHALL be treated as Unclassified.
The field SHALL be stored in the table's own isolated JSON file.
Catalog / lookup tables (`lkp_*`, `lut_*`, `cat_*`) MAY additionally
have a sibling `*.values.json` file in the same module directory
maintained through the `Values` notebook tab.

#### Scenario: Classified table
- **WHEN** a table file contains `"kingdom": 2`
- **THEN** the table is classified as Kingdom 2

#### Scenario: Unclassified table
- **WHEN** a table file has no `kingdom` field
- **THEN** the table is treated as Unclassified

#### Scenario: Invalid kingdom rejected
- **WHEN** a table is saved with a `kingdom` value other than 1, 2,
  or 3
- **THEN** the save is rejected by validation

#### Scenario: Catalog with values sidecar
- **WHEN** a catalog / lookup table has both `kingdom: 3` and a
  sibling `*.values.json`
- **THEN** both files coexist and are loaded independently; the
  kingdom field lives in the table file, the values live in the
  sidecar

### Requirement: Schema and model accept kingdom
The table JSON Schema SHALL accept the optional `kingdom` property with enum `[1, 2, 3]`. The typed table model SHALL expose the kingdom attribute, round-trip it through `from_dict`/`to_dict`, and omit it from serialized output when unset so pre-existing files remain unchanged.

#### Scenario: Save classified table
- **WHEN** a table with a kingdom of 1, 2, or 3 is saved
- **THEN** it passes JSON Schema validation and the kingdom is persisted

#### Scenario: Model round-trip
- **WHEN** a table is loaded and saved without changing the kingdom
- **THEN** the kingdom value is preserved

#### Scenario: Unset kingdom not written
- **WHEN** a table with no kingdom is saved
- **THEN** the serialized file contains no `kingdom` key

### Requirement: Table list exposes kingdom
The system SHALL expose each table's kingdom through the table-list API so the navigation view can render and filter it without opening the full table editor.

#### Scenario: List includes kingdom
- **WHEN** the system lists the tables of a module
- **THEN** each list entry includes its kingdom value (or Unclassified marker)

### Requirement: User can classify a table
The system SHALL let the user set a table's kingdom to Kingdom 1, Kingdom 2, Kingdom 3, or Unclassified through the UI, and persist it through the standard table save path. The detail panel SHALL show the current kingdom with a selector to change it.

#### Scenario: Classify via detail panel
- **WHEN** the user changes the kingdom in the table's general tab and saves
- **THEN** the table file is updated with the new kingdom and the navigation grid reflects it

#### Scenario: Reclassify to Unclassified
- **WHEN** the user sets a table's kingdom to Unclassified and saves
- **THEN** the `kingdom` field is removed from the table file

### Requirement: Existing tables are classified
The system SHALL ship a one-time migration that assigns a kingdom to every existing table in the `schemamap-insurance-pension-core` workspace using the classification rules in that workspace's `ARCHITECTURE.md` (Section 5): `cat_*` tables are Kingdom 3, entities holding physical data are Kingdom 1, and roles/N:M crosses are Kingdom 2.

#### Scenario: Migration classifies all tables
- **WHEN** the migration runs against the insurance-pension-core workspace
- **THEN** each of the 13 tables receives its correct kingdom and no table remains unclassified

### Requirement: Catalog tables expose a Values tab in the detail notebook
The detail notebook SHALL include a `Values` tab whose visibility is
gated by the catalog / lookup naming pattern. The tab renders the
sibling values file for the selected catalog table. The
`table-kingdom` capability is extended with this surface so the
kingdom spec acknowledges the values sidecar it shares with the
catalog kingdom (Kingdom 3).

#### Scenario: Catalog table in any kingdom shows the Values tab
- **WHEN** a user selects a catalog / lookup table (e.g. `cat_pais`,
  `lkp_channel`)
- **THEN** the detail notebook shows the `Values` tab regardless of
  the table's kingdom (catalog tables are typically Kingdom 3 but the
  tab is purely a function of the name pattern)

#### Scenario: Values tab does not affect kingdom classification
- **WHEN** a user adds or edits values in the `Values` tab
- **THEN** the table's `kingdom` field is unchanged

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

