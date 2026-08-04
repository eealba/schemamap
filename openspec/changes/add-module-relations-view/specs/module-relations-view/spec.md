# module-relations-view Specification

## Purpose
Define the All Tables mode in the Relations tab and the module-wide dependency graph it renders, scoped to the tables currently visible in the left-side table list.

## Requirements

### Requirement: Relations tab offers a By Table / All Tables mode selector
The Relations tab SHALL display a mode selector at the top of the panel with exactly two options: **By Table** (default) and **All Tables**. The selector SHALL be a pair of mutually-exclusive `ttk.Radiobutton` controls bound to a single value, and the currently selected mode SHALL be visible at all times while the tab is shown.

#### Scenario: Selector is visible when the Relations tab is shown
- **WHEN** the Relations tab is the active tab in the detail notebook
- **THEN** the mode selector is rendered above the graph area and shows whichever mode is currently active

#### Scenario: Default mode is By Table
- **WHEN** the application starts and the user has not previously changed the mode
- **THEN** the mode selector shows "By Table" as the active option

### Requirement: Mode change re-renders the panel
Selecting a different mode SHALL replace the rendered graph within the same canvas; the mode selector and the canvas position SHALL remain stable across the change. Switching from By Table to All Tables SHALL clear the previous single-table graph and render the module graph; switching back SHALL restore the single-table graph for the currently selected table, or an empty state if no table is selected.

#### Scenario: Switch to All Tables replaces the graph
- **WHEN** the user selects "All Tables" while a table is selected
- **THEN** the single-table graph is removed and the module graph is drawn using the currently visible tables in the left-side list

#### Scenario: Switch back to By Table restores the single-table view
- **WHEN** the user selects "By Table" while a table is still selected
- **THEN** the module graph is removed and the single-table dependency graph for the selected table is drawn

### Requirement: All Tables mode is reachable only when a module is the active context
The "All Tables" option SHALL be selectable in any context, but the panel SHALL render a muted placeholder explaining "select a module to view module relations" when no module is active and the mode is "All Tables". The "By Table" option SHALL keep its existing behaviour of rendering a placeholder when no table is selected.

#### Scenario: All Tables without an active module shows a placeholder
- **WHEN** the mode is "All Tables" and the active selection is a system or no selection
- **THEN** the canvas shows a muted placeholder instructing the user to select a module

### Requirement: Module graph shows exactly the tables visible in the left-side list
In All Tables mode, the set of tables rendered as nodes SHALL equal exactly the set of table names currently visible in the left-side `TableList` (after its name and kingdom filters are applied) — no more and no less. Tables filtered out of the left-side list SHALL NOT appear as nodes, and tables outside the active module SHALL NEVER appear as nodes. When the user changes a filter in `TableList`, the module graph SHALL re-render to reflect the new visible set without requiring a tab switch.

#### Scenario: Name filter change re-renders the module graph
- **WHEN** the user types into the name filter while All Tables mode is active
- **THEN** the module graph redraws so only tables whose names still match the filter appear as nodes

#### Scenario: Kingdom filter change re-renders the module graph
- **WHEN** the user toggles a kingdom checkbox in `TableList` while All Tables mode is active
- **THEN** the module graph redraws so only tables in the currently checked kingdoms appear as nodes

#### Scenario: All filters off shows every table in the module
- **WHEN** All Tables mode is active and no name or kingdom filter is restricting the left-side list
- **THEN** the module graph includes every table in the active module as a node, and no tables from other modules

#### Scenario: Filtered-out tables never appear
- **WHEN** a table is hidden from the left-side list by a filter
- **THEN** it is not drawn as a node in the module graph, even if a visible table has a foreign key to it

### Requirement: Module graph shows only FK edges between two visible tables
The module graph SHALL draw an edge only when BOTH endpoints of a foreign key are visible in-module nodes. Foreign keys pointing to another module, to a filtered-out table, or to a table whose file does not exist SHALL be omitted, and SHALL NOT cause any extra box to appear.

#### Scenario: Internal FKs render
- **WHEN** two tables in the active module both pass the left-side filters and one declares an FK to the other
- **THEN** the module graph shows an edge between them, annotated with the FK constraint name

#### Scenario: FK to a filtered-out or external table is omitted
- **WHEN** a visible table declares an FK to a table that is filtered out of the left-side list or lives in another module
- **THEN** the edge is not drawn and the target does not appear as a node

#### Scenario: Dangling FK is omitted
- **WHEN** a visible table declares an FK whose target table file does not exist in the workspace
- **THEN** the edge is not drawn

### Requirement: Module graph groups nodes by kingdom then by dependency level
In All Tables mode, nodes SHALL be grouped into vertical blocks by kingdom, in the established kingdom importance order. Within each kingdom block, nodes SHALL be arranged into rows by dependency level computed from the visible edges: the top row holds tables that depend on no other table in the block, the next row holds tables that depend on the top row, and each subsequent row holds tables that depend on a row above it. Edges SHALL be drawn as arrowed lines pointing from the dependent table to the table it depends on.

#### Scenario: Kingdom grouping
- **WHEN** the module graph is rendered with tables of different kingdoms
- **THEN** the tables are grouped into per-kingdom blocks in kingdom importance order

#### Scenario: Dependency levels within a kingdom
- **WHEN** a kingdom block contains a table A with no dependencies, a table B that depends on A, and a table C that depends on B
- **THEN** A is placed in the top row, B in the second row, and C in the third row of that block

### Requirement: Module graph is hidden when a system or no selection is active
The Relations tab SHALL be hidden in the detail notebook when the active selection is a system or no selection, regardless of mode. When the Relations tab is not the active notebook tab, the canvas SHALL be cleared, matching existing tab-switch behaviour.

#### Scenario: Switching to a system clears the module graph
- **WHEN** the user selects a system while in All Tables mode
- **THEN** the Relations tab is hidden and, if it was previously visible, the canvas is cleared

### Requirement: Relations mode persists across restarts
The selected mode SHALL be persisted in the application's UI state and SHALL be restored on next startup, so the user does not need to re-pick the mode each session.

#### Scenario: Mode survives restart
- **WHEN** the user sets the mode to All Tables and closes the application
- **THEN** on next startup the mode selector shows All Tables as the active option
