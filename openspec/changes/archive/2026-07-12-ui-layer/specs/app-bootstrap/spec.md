## ADDED Requirements

### Requirement: App starts with or without config
`app.py` SHALL look for config at `~/.config/schemamap/config.json` (Unix) or `%APPDATA%/schemamap/config.json` (Windows).
If config exists with valid `workspace_path`, app SHALL construct `Workspace(path)` and launch `MainWindow`.
If config does not exist or `workspace_path` is missing, app SHALL open the FolderChooser dialog.
If Workspace construction raises `WorkspaceError`, app SHALL show error message and return to FolderChooser.

#### Scenario: Start with existing config
- **WHEN** `config.json` contains `{"workspace_path": "/valid/path"}`
- **THEN** app constructs Workspace and opens MainWindow without dialogs

#### Scenario: Start without config
- **WHEN** no `config.json` exists
- **THEN** FolderChooser dialog opens on startup

#### Scenario: Start with invalid workspace path
- **WHEN** `config.json` contains `{"workspace_path": "/nonexistent"}`
- **THEN** error dialog is shown and FolderChooser opens

### Requirement: Config saves workspace path on change
App SHALL write `workspace_path` to config whenever user changes workspace via FolderChooser.
App SHALL write `ui_state` to config when MainWindow is closed (WM_DELETE_WINDOW).

#### Scenario: Save workspace on change
- **WHEN** user selects new workspace via FolderChooser
- **THEN** `config.json` is updated with new `workspace_path`

#### Scenario: Save UI state on close
- **WHEN** MainWindow is closed
- **THEN** `config.json` `ui_state` contains expanded systems, expanded modules, and selected item path

### Requirement: UI state restores on launch
On launch, app SHALL read `ui_state` from config and expand matching nodes in the Treeview if they still exist.
App SHALL select the previously selected table if it still exists.

#### Scenario: Restore expanded systems
- **WHEN** `ui_state.expanded_systems` contains `["crm_system"]` and `crm_system` still exists
- **THEN** Treeview shows `crm_system` expanded on launch

#### Scenario: Silently ignore stale state
- **WHEN** `ui_state` references a system that no longer exists in the workspace
- **THEN** the stale reference is silently ignored
