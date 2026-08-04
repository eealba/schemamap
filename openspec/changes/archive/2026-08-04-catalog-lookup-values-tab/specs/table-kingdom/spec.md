## ADDED Requirements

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

## MODIFIED Requirements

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
