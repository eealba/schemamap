## ADDED Requirements

### Requirement: Foreign key editor must not mutate the table on Cancel
The system SHALL preserve the original foreign key entry on the table when the user opens the foreign key editor and clicks Cancel. The editor MUST only commit changes to `TableData.foreign_keys` when the user clicks Confirm/Save.

#### Scenario: Cancel on a non-last foreign key preserves it
- **WHEN** the user opens the foreign key editor for a foreign key that is not the last one in the list
- **AND** the user clicks Cancel
- **THEN** the table's `foreign_keys` list is unchanged: the edited FK remains at its original index with its original values
- **AND** the change is not persisted to disk

#### Scenario: Cancel on the last foreign key preserves it
- **WHEN** the user opens the foreign key editor for the last foreign key in the list
- **AND** the user clicks Cancel
- **THEN** the table's `foreign_keys` list is unchanged: the FK remains at its original index with its original values
- **AND** the change is not persisted to disk

#### Scenario: Confirm replaces the foreign key in place
- **WHEN** the user opens the foreign key editor and edits one or more fields
- **AND** the user clicks Save/Confirm
- **THEN** the table's `foreign_keys` list contains the edited FK at the original index
- **AND** the list length is unchanged (no duplicate entry is appended)

### Requirement: Index editor must not mutate the table on Cancel
The system SHALL preserve the original index entry on the table when the user opens the index editor and clicks Cancel. The editor MUST only commit changes to `TableData.indexes` when the user clicks Confirm/Save.

#### Scenario: Cancel on an index preserves it
- **WHEN** the user opens the index editor for any index in the list
- **AND** the user clicks Cancel
- **THEN** the table's `indexes` list is unchanged: the index remains at its original index with its original values
- **AND** the change is not persisted to disk

#### Scenario: Confirm replaces the index in place
- **WHEN** the user opens the index editor and edits one or more fields
- **AND** the user clicks Save/Confirm
- **THEN** the table's `indexes` list contains the edited index at the original index
- **AND** the list length is unchanged
