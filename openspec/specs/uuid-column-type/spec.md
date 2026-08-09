# uuid-column-type Specification

## Purpose
Declares `UUID` as a first-class column type in SchemaMap: accepted by the
JSON Schema, selectable in the column editor, and preserved through
`ColumnDef` round-trip.

## Requirements

### Requirement: UUID is a supported column type

The system SHALL accept `UUID` as a valid column type. `UUID` SHALL be included in the JSON Schema `type` enum for columns, selectable in the column editor, and preserved unchanged through `ColumnDef` load/save round-trip. Columns of type `UUID` SHALL behave as ordinary scalar columns: nullable and hidden flags apply, and no other type-specific fields (length, precision, scale, timezone, expression) SHALL be required or implied.

#### Scenario: UUID type passes schema validation

- **WHEN** a table column has `"type": "UUID"` and the standard required column fields
- **THEN** `validate_table` returns no errors

#### Scenario: UUID type selectable in column editor

- **WHEN** a user opens the add/edit column dialog
- **THEN** `UUID` appears in the Data Type combobox

#### Scenario: UUID survives save/load round-trip

- **WHEN** a table with a `UUID` column is saved to disk and reloaded
- **THEN** the column's `type` value is still `UUID`

#### Scenario: UUID used as public_id identifier

- **WHEN** a table declares an `identifiers.public_id` pointing at a column of type `UUID`
- **THEN** the save is accepted and the column remains type `UUID`
