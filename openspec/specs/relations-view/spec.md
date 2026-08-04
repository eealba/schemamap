# relations-view Specification

## Purpose
TBD - created by archiving change add-relations-view. Update Purpose after archive.
## Requirements
### Requirement: Relations tab in detail panel
The system SHALL show a **Relations** tab in the right-hand detail notebook whenever a table is selected, and SHALL hide it when no table is selected (system or module selection, or placeholder). The tab SHALL be labeled "Relations".

#### Scenario: Table selected shows Relations tab
- **WHEN** a user selects a table in the navigation grid
- **THEN** the detail notebook shows a "Relations" tab alongside General, Columns, and Keys/Indexes

#### Scenario: No table selected hides Relations tab
- **WHEN** a user selects a system, a module, or nothing
- **THEN** the "Relations" tab is not shown in the detail notebook

### Requirement: Dependency graph layout
The Relations tab SHALL render a dependency graph with the selected table drawn in the center, the tables it depends on (its foreign-key targets) drawn above it, and the tables that depend on it (tables whose foreign keys target the selected table) drawn below it.

#### Scenario: Graph renders three regions
- **WHEN** the selected table has both FK targets and incoming references
- **THEN** the graph shows the selected table centered, its FK targets above, and its dependents below

#### Scenario: Empty dependencies region
- **WHEN** the selected table has no FK targets
- **THEN** the dependencies region shows a muted "(none)" note

#### Scenario: Empty dependents region
- **WHEN** no table references the selected table
- **THEN** the dependents region shows a muted "(none)" note

### Requirement: Nodes highlight table, kingdom, and columns
The graph SHALL visually highlight, for each related table, its table name, its kingdom label (via the shared kingdom label map), and the columns involved on each relation edge (local columns and referenced target columns).

#### Scenario: Node shows name and kingdom
- **WHEN** a related table with a kingdom is rendered
- **THEN** its node shows the table name and the descriptive kingdom label

#### Scenario: Edge shows involved columns
- **WHEN** an edge between two tables is rendered
- **THEN** the edge is annotated with the FK constraint name and the involved columns (`local → target`)

### Requirement: Render only when tab is visible and a table is selected
The system SHALL compute and draw the graph only when (a) the Relations tab is the currently selected notebook tab AND (b) a table is selected. Switching to the Relations tab while a table is selected SHALL trigger a redraw; switching away SHALL clear the graph; selecting a different table while the tab is not visible SHALL NOT redraw it.

#### Scenario: Deferred render on tab switch
- **WHEN** a table is selected while the General tab is active, and the user then switches to the Relations tab
- **THEN** the graph is computed and drawn at that switch, not before

#### Scenario: No render while tab not visible
- **WHEN** a table is selected while a tab other than Relations is active
- **THEN** the graph is not computed or drawn until the Relations tab is selected

#### Scenario: Tab switch away clears graph
- **WHEN** the user switches from the Relations tab to another tab
- **THEN** the graph is cleared from the canvas

### Requirement: Dangling FK targets are skipped
The system SHALL skip foreign-key targets whose target table file does not exist in the workspace, so the graph never shows broken references as nodes.

#### Scenario: Missing target omitted
- **WHEN** a table declares an FK whose target table file does not exist
- **THEN** that FK target is omitted from the graph without error

