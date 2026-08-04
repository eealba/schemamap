# relations-view Specification (delta)

## MODIFIED Requirements

### Requirement: Relations tab in detail panel
The system SHALL show a **Relations** tab in the right-hand detail notebook whenever a table is selected, and SHALL hide it when no table is selected (system or module selection, or placeholder). The tab SHALL be labeled "Relations". When a module is selected and the active mode is "All Tables", the Relations tab MAY remain visible so the user can inspect the module graph; the tab SHALL be hidden for system selection or no selection regardless of mode.

#### Scenario: Table selected shows Relations tab
- **WHEN** a user selects a table in the navigation grid
- **THEN** the detail notebook shows a "Relations" tab alongside General, Columns, and Keys/Indexes

#### Scenario: No table selected hides Relations tab
- **WHEN** a user selects a system, a module with the default By Table mode, or nothing
- **THEN** the "Relations" tab is not shown in the detail notebook

#### Scenario: All Tables mode keeps Relations tab visible on module selection
- **WHEN** the active mode is "All Tables" and the user selects a module
- **THEN** the "Relations" tab is shown in the detail notebook and displays the module graph

### Requirement: Render only when tab is visible and a table is selected
The system SHALL compute and draw the graph only when (a) the Relations tab is the currently selected notebook tab AND (b) either a table is selected in By Table mode, or a module is selected in All Tables mode. Switching to the Relations tab while a valid selection is active SHALL trigger a redraw; switching away SHALL clear the graph; changing the active selection while the tab is not visible SHALL NOT redraw it.

#### Scenario: Deferred render on tab switch
- **WHEN** a table is selected while the General tab is active, and the user then switches to the Relations tab
- **THEN** the graph is computed and drawn at that switch, not before

#### Scenario: No render while tab not visible
- **WHEN** a table is selected while a tab other than Relations is active
- **THEN** the graph is not computed or drawn until the Relations tab is selected

#### Scenario: Tab switch away clears graph
- **WHEN** the user switches from the Relations tab to another tab
- **THEN** the graph is cleared from the canvas

#### Scenario: All Tables re-render on filter change
- **WHEN** the Relations tab is visible, the mode is All Tables, and the user changes a filter in the left-side table list
- **THEN** the module graph is re-rendered to reflect the new visible-table set without requiring a tab switch
