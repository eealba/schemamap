## ADDED Requirements

### Requirement: ColumnEditor modal creates or edits columns
The system SHALL provide a modal dialog for adding and editing columns.
The dialog SHALL contain:
- Column Name: text input, validated against `^[A-Z0-9_]+$`
- Data Type: dropdown with valid types (CHAR, VARCHAR2, NUMBER, DATE, TIMESTAMP, CLOB, BLOB, BOOLEAN)
- Nullable: checkbox
- Hidden: checkbox
- Length: integer input (shown only for CHAR, VARCHAR2)
- Precision: integer input (shown only for NUMBER)
- Scale: integer input (shown only for NUMBER)
On save, the column dict SHALL be returned to the caller.
The dialog SHALL validate the form before closing (name required, type selected).

#### Scenario: Add new column
- **WHEN** user fills Column Name "EMAIL", Type "VARCHAR2", Length "200", Nullable true
- **AND** clicks Save
- **THEN** column `{"name": "EMAIL", "type": "VARCHAR2", "nullable": true, "is_hidden": false, "length": 200}` is added to the table's columns array

#### Scenario: Edit existing column
- **WHEN** user selects a column row and clicks Edit
- **THEN** ColumnEditor opens pre-filled with that column's values
- **AND** on Save, the column array is updated

#### Scenario: Delete column
- **WHEN** user selects a column row and clicks Delete
- **THEN** confirmation is shown
- **AND** on confirm, the column is removed from the columns array
- **AND** if the column was part of primary_key, it is also removed from primary_key
