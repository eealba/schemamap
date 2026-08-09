# virtual-column-type Specification

## Purpose
Declares `VIRTUAL` as a first-class column type in SchemaMap. Virtual
columns carry an opaque SQL `expression` (e.g. `CASE WHEN ... END`) that is
stored and emitted verbatim for downstream generators; the tool never parses
or executes it.

## Requirements

### Requirement: VIRTUAL is a supported column type

The system SHALL accept `VIRTUAL` as a valid column type. `VIRTUAL` SHALL be included in the JSON Schema `type` enum for columns, selectable in the column editor, and preserved unchanged through `ColumnDef` load/save round-trip.

A virtual column SHALL declare its computed value through an `expression` field holding the raw SQL expression text (e.g. a `CASE WHEN ... END` statement). The expression SHALL be treated as opaque metadata: the system SHALL NOT parse, validate, or execute it, and SHALL store and emit it verbatim for downstream generators/consumers to use. Saving a `VIRTUAL` column without a non-empty `expression` SHALL be rejected by validation.

#### Scenario: VIRTUAL type passes schema validation

- **WHEN** a table column has `"type": "VIRTUAL"`, the standard required column fields, and a non-empty `expression`
- **THEN** `validate_table` returns no errors

#### Scenario: VIRTUAL selectable in column editor

- **WHEN** a user opens the add/edit column dialog
- **THEN** `VIRTUAL` appears in the Data Type combobox

#### Scenario: VIRTUAL survives save/load round-trip

- **WHEN** a table with a `VIRTUAL` column is saved to disk and reloaded
- **THEN** the column's `type` is still `VIRTUAL` and its `expression` is unchanged

### Requirement: Virtual column expression is required

A column of type `VIRTUAL` SHALL have a non-empty `expression` string. Saving a `VIRTUAL` column with a missing, empty, or whitespace-only `expression` SHALL be rejected by validation with an error identifying the column. The expression SHALL NOT be interpreted by the system.

#### Scenario: VIRTUAL column without expression rejected

- **WHEN** a column has `"type": "VIRTUAL"` and no `expression` field
- **THEN** the save is rejected by validation

#### Scenario: Empty expression rejected

- **WHEN** a column has `"type": "VIRTUAL"` and `"expression": ""`
- **THEN** the save is rejected by validation

#### Scenario: CASE expression preserved verbatim

- **WHEN** a column has `"type": "VIRTUAL"` and an `expression` containing `CASE WHEN entity_type_code = 'LEGAL' THEN legal_name ELSE TRIM(...) END`
- **THEN** the save is accepted and the exact expression text is stored without modification

### Requirement: Expression is restricted to virtual columns

Only columns of type `VIRTUAL` SHALL carry an `expression`. Saving a non-virtual column with an `expression` field SHALL be rejected by validation.

#### Scenario: Expression on non-virtual column rejected

- **WHEN** a column has `"type": "VARCHAR2"` and an `expression` field
- **THEN** the save is rejected by validation

### Requirement: Column editor provides virtual expression input

When the selected Data Type is `VIRTUAL`, the column editor SHALL display a multiline expression input labelled with guidance that the value is an SQL expression (e.g. `CASE WHEN ...`). The field SHALL be hidden or disabled for all other column types. On save, the entered text SHALL be stored as the column's `expression`; trailing/leading whitespace SHALL be trimmed before storage.

#### Scenario: Expression field visible for VIRTUAL

- **WHEN** a user selects `VIRTUAL` as the Data Type
- **THEN** the expression input is shown and enabled

#### Scenario: Expression field hidden for other types

- **WHEN** a user selects any type other than `VIRTUAL`
- **THEN** the expression input is hidden or disabled and no expression is saved for the column

#### Scenario: Existing expression loaded for editing

- **WHEN** a user edits an existing `VIRTUAL` column
- **THEN** the expression field is pre-populated with the column's stored `expression`
