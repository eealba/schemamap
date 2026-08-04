# fk-editor-auto-name Specification

## Purpose

Make the FK editor feel like a typed form: when the user opens the dialog to add a new FK, the Constraint Name field is pre-filled with the next free `FK_<TABLE>_<NN>`. The user can accept the suggested name or type any other. No separate read-only preview is shown.

## Requirements

### Requirement: Add pre-fills the next free FK name
`ui.foreign_key_editor.ForeignKeyEditor` SHALL, when opened without a `prefill`, set the Constraint Name field to the value of `core.fk_naming.generate_fk_constraint_name(table_name, len(table.foreign_keys))` (the 0-based position the new FK will occupy after a save-as-append). The field SHALL be editable.

#### Scenario: First FK on a fresh table
- **WHEN** the user clicks "Add FK" on a table with no FKs
- **THEN** the Constraint Name field shows `FK_<TABLE>_01` and the field has focus with the value pre-selected

#### Scenario: Third FK on a table with two existing FKs
- **WHEN** the user clicks "Add FK" on a table that has two FKs
- **THEN** the Constraint Name field shows `FK_<TABLE>_03` (the 0-based position is `len(foreign_keys) = 2`)

### Requirement: Edit pre-fills the existing name
When the editor is opened with a `prefill`, the Constraint Name field SHALL show `prefill.constraint_name` unchanged. The field SHALL be editable.

#### Scenario: Edit keeps the existing name
- **WHEN** the user clicks "Edit FK" on the second FK of a table
- **THEN** the Constraint Name field shows the existing constraint name and is editable

### Requirement: User can override the pre-filled name
The user MAY type any value into the Constraint Name field, replacing the pre-filled suggestion. The editor SHALL NOT prevent the user from changing the name and SHALL NOT silently re-fill it.

#### Scenario: User overrides the auto-name
- **WHEN** the Constraint Name field is pre-filled with `FK_CLIENTE_01` and the user clears it and types `FK_MY_OWN`
- **THEN** clicking Save produces a `ForeignKey` with `constraint_name = "FK_MY_OWN"`

### Requirement: Save validates the name
`_save` SHALL require a non-empty Constraint Name after strip. It SHALL also reject the save when the name already exists on another FK in the same source table, surfacing a `Validation Error` with the offending name.

#### Scenario: Empty name is rejected
- **WHEN** the user clears the Constraint Name field and clicks Save
- **THEN** a "Constraint Name required." error is shown and the dialog stays open

#### Scenario: Duplicate name in the same table is rejected
- **WHEN** the user types the name of an existing FK on the same table and clicks Save
- **THEN** a "An FK named 'X' already exists on this table." error is shown and the dialog stays open

### Requirement: Routing fields are validated as before
`_save` SHALL keep the existing routing-field validation: Source Column, Target System, Target Module, Target Table, and Target Column are all required. A save is rejected if any of those is empty, with the same error message as before.

#### Scenario: Missing routing field blocks the save
- **WHEN** any routing field is empty and the user clicks Save
- **THEN** the same "X required." error as the previous editor version is shown

### Requirement: No read-only preview field
The editor SHALL NOT show a read-only "Generated Name" field. The pre-filled editable Constraint Name field is the source of truth for what will be written; the operator either accepts it or replaces it.

#### Scenario: No Generated Name row in the dialog
- **WHEN** the FK editor is rendered
- **THEN** there is no "Generated Name" label or read-only entry in the dialog

### Requirement: Editor imports the core generator, not its own copy
`ui.foreign_key_editor.py` SHALL import `generate_fk_constraint_name` from `core.fk_naming` and SHALL NOT redefine the algorithm. A future algorithm change in core SHALL be picked up by the editor without further UI edits.

#### Scenario: No duplicated algorithm in the UI module
- **WHEN** `ui/foreign_key_editor.py` is searched for the abbreviation map, the vowel-stripping regex, or any inline FK-name formatting
- **THEN** none of those patterns appear in the file
