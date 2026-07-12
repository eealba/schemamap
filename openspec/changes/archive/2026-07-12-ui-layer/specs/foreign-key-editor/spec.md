## ADDED Requirements

### Requirement: ForeignKeyEditor modal creates or edits FKs
The system SHALL provide a modal dialog for adding and editing foreign keys.
The dialog SHALL contain:
- Constraint Name: text input
- Source Columns: multi-select from table's column list
- Target System: dropdown from `list_systems()`
- Target Module: dropdown from `list_modules()` (populated after system selection)
- Target Table: dropdown from `list_tables()` (populated after module selection)
- Target Columns: multi-select from target table's columns (loaded via `read_table()`)

#### Scenario: Create foreign key with cascading selection
- **WHEN** user selects Target System "crm_system"
- **THEN** Target Module dropdown populates with modules from that system
- **WHEN** user selects Target Module "mod_customers"
- **THEN** Target Table dropdown populates with tables from that module
- **WHEN** user selects Target Table "CUSTOMERS"
- **THEN** Target Columns dropdown populates with columns from CUSTOMERS

#### Scenario: Save foreign key
- **WHEN** user completes all FK fields and clicks Save
- **THEN** the FK dict is added to the table's `foreign_keys` array

### Requirement: Delete foreign key
The system SHALL allow deleting a foreign key from the Keys/Indexes tab via a Delete button.

#### Scenario: Delete foreign key
- **WHEN** user selects an FK row and clicks Delete
- **THEN** the FK is removed from the `foreign_keys` array after confirmation
