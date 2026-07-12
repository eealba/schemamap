## ADDED Requirements

### Requirement: Treeview loads lazily
On initialisation, only system nodes SHALL be visible (loaded via `list_systems()`).
When a system node is expanded, its modules SHALL be loaded via `list_modules()`.
When a module node is expanded, its tables SHALL be loaded via `list_tables()`.
Each table node SHALL display as `TABLE_NAME — Description`.

#### Scenario: Expand system loads modules
- **WHEN** user expands system node "CRM"
- **THEN** child nodes for "mod_customers" and "mod_billing" appear

#### Scenario: Expand module loads tables with descriptions
- **WHEN** user expands "mod_customers"
- **THEN** child nodes show "CUSTOMERS — Customer master" and "ADDRESSES — Address records"

### Requirement: Toolbar buttons for navigation actions
The navigation panel SHALL have a toolbar with buttons:
- Add System (always enabled above tree root)
- Add Module (enabled when a system is selected)
- Add Table (enabled when a module is selected)
- Delete (enabled when any node is selected, label adapts: "Delete System"/"Delete Module"/"Delete Table")

#### Scenario: Add System via toolbar
- **WHEN** user clicks "+ System" and enters system_id and system_name
- **THEN** `add_system()` is called and tree refreshes to show new system

#### Scenario: Delete Table via toolbar
- **WHEN** user selects a table and clicks "Delete Table"
- **THEN** confirmation dialog appears, and on confirm `delete_table()` is called

### Requirement: Right-click context menu
Right-click on a node SHALL show a context menu with actions appropriate to node type.
System: Add Module, Remove System
Module: Add Table, Remove Module
Table: Delete Table

#### Scenario: Right-click on system shows context menu
- **WHEN** user right-clicks a system node
- **THEN** menu shows "Add Module" and "Remove System"

### Requirement: Treeview selection updates detail panel
When a node is selected in the Treeview, the detail panel SHALL update to show relevant tabs.
System selected → show General tab with system metadata.
Module selected → show Queries tab with all module queries.
Table selected → show all tabs (General, Columns, Keys/Indexes, Queries).

#### Scenario: Select table shows all tabs
- **WHEN** user clicks on a table node
- **THEN** Notebook shows 4 active tabs: General, Columns, Keys/Indexes, Queries
