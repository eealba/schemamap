## ADDED Requirements

### Requirement: File watcher polls workspace for changes
The system SHALL poll the workspace every 5 seconds using `tkinter.after()`.
The watcher SHALL compare `systems.json` mtime against the last known value.
If mtime changed, `detect_changes()` SHALL be called.
If changes are detected, the system SHALL prompt user: "Workspace changed externally. Review changes?"
If user confirms, the Reconciliation dialog SHALL open.
If user dismisses, the change notice SHALL be suppressed until next poll cycle.

#### Scenario: Detect external workspace change
- **WHEN** `systems.json` mtime changes (e.g., Git checkout)
- **THEN** watcher detects the change and prompts user

#### Scenario: No prompt for unchanged workspace
- **WHEN** workspace has not changed externally
- **THEN** watcher does nothing, no UI feedback

### Requirement: Watcher pauses during modal dialogs
The file watcher SHALL not trigger prompts while a modal dialog is open (config_dialog, reconciliation, column_editor, etc.).
The watcher SHALL resume after the modal is closed.

#### Scenario: No prompt during editing
- **WHEN** ColumnEditor modal is open and workspace changes externally
- **THEN** no prompt is shown until the modal is closed
