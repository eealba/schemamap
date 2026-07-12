## ADDED Requirements

### Requirement: FolderChooser opens directory selection
The system SHALL open a native directory selection dialog when user clicks "Change Workspace" or on first launch.
The system SHALL validate the selected path after selection.

#### Scenario: Select valid workspace
- **WHEN** user selects a directory containing `systems.json`
- **THEN** Workspace is constructed with that path and MainWindow loads

#### Scenario: Select empty directory offers initialisation
- **WHEN** user selects a directory WITHOUT `systems.json`
- **THEN** dialog shows "This directory is not a SchemaMap workspace. Initialise as empty workspace?"
- **AND** if user confirms, `{"systems": []}` is written to `systems.json` and Workspace is constructed
- **AND** if user cancels, FolderChooser remains open

### Requirement: Change Workspace button in status bar
The status bar SHALL show the current workspace path.
The status bar SHALL have a "Change…" button.
Clicking "Change…" SHALL open the FolderChooser dialog.
On change, MainWindow SHALL reload entirely with the new workspace.

#### Scenario: Change workspace from status bar
- **WHEN** user clicks "Change…" in status bar and selects a new workspace
- **THEN** MainWindow reloads showing the new workspace's systems
