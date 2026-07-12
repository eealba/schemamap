## ADDED Requirements

### Requirement: Notebook shows tab content based on selection
The detail panel SHALL be a ttk.Notebook with tabs: General, Columns, Keys/Indexes, Queries.
Tab visibility/activity SHALL depend on the selected tree node type.

#### Scenario: No selection shows placeholder
- **WHEN** no tree node is selected
- **THEN** Notebook shows a label: "Select a system, module, or table to begin"

### Requirement: General tab shows table metadata
When a table is selected, General tab SHALL show:
- Table name (read-only)
- System and module (read-only)
- Description (editable Text widget)
- Save button

#### Scenario: Edit and save description
- **WHEN** user edits description in General tab and clicks Save
- **THEN** `save_table()` is called with updated data

### Requirement: General tab shows system metadata when system selected
When a system is selected, General tab SHALL show system metadata from `read_system_metadata()`.
Description SHALL be editable and savable via `save_system_metadata()`.

#### Scenario: Edit system metadata
- **WHEN** user selects a system and edits its metadata description
- **THEN** changes are saved via `save_system_metadata()`

### Requirement: Columns tab lists columns
Columns tab SHALL show a ttk.Treeview with columns: Name, Type, Nullable, Hidden, Length, Precision, Scale.
Each row corresponds to one column from `data["columns"]`.
[Add] [Edit] [Delete] buttons below the treeview open the ColumnEditor modal.
Primary key columns SHALL be visually indicated (e.g., bold or PK icon).

#### Scenario: Columns tab shows table columns
- **WHEN** user selects a table with 2 columns
- **THEN** Columns tab shows 2 rows with Name, Type, Nullable, Hidden values

### Requirement: Keys/Indexes tab shows PK, FKs, indexes
Keys/Indexes tab SHALL show three sections:
- Primary Key: list of column names forming the PK
- Foreign Keys: ttk.Treeview listing constraint_name → target_table
- Indexes: ttk.Treeview listing index_name, unique, columns

#### Scenario: Keys tab shows foreign keys
- **WHEN** table has foreign keys
- **THEN** each FK shows constraint_name and target in a Treeview row

### Requirement: Queries tab shows all module queries
When a module or table is selected, Queries tab SHALL show all queries for the module (from `read_queries()`).
If a table is selected, queries targeting that table SHALL be highlighted or filterable.
[Add Query] [Edit] [Delete] buttons allow query management.

#### Scenario: Queries tab shows all module queries
- **WHEN** module "mod_customers" is selected
- **THEN** Queries tab shows all queries from `queries.json`
