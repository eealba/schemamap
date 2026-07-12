## Why

SchemaMap has a complete core data layer but no user interface. The application cannot be used without a graphical frontend — there is no way to browse workspaces, view tables, edit metadata, or manage queries. This change builds the entire tkinter UI layer so SchemaMap becomes a usable desktop tool.

## What Changes

- Create `app.py` — entry point that reads config.json, initialises Workspace, handles first-run flow, and launches MainWindow
- Create `ui/main_window.py` — main application window with lazy-loading Treeview navigation and ttk.Notebook detail panel
- Create `ui/components.py` — reusable dialogs: FolderChooser, Reconciliation dialog, ColumnEditor modal, ForeignKeyEditor modal, AddSystem/AddModule dialogs
- Create `config.json` — persistent workspace path and UI state (expanded nodes, selection)
- File watcher polls workspace every 5 seconds for external changes and prompts user on drift
- Zero new dependencies — tkinter.ttk is part of Python stdlib

## Capabilities

### New Capabilities
- `app-bootstrap`: Entry point, config persistence, workspace state restoration across sessions
- `workspace-selection`: Folder chooser with empty workspace initialisation (creates systems.json)
- `nav-tree`: Lazy-loading Treeview with toolbar (+ System/Module/Table, Delete) and right-click context menu; shows name + description at module expand
- `table-editor`: Notebook with General, Columns, Keys/Indexes, Queries tabs; tabs activate based on selection depth (system→metadata, module→queries, table→all)
- `column-editor`: Modal dialog for adding/editing columns with type enum, nullable/hidden toggles, conditional fields (length/precision/scale)
- `foreign-key-editor`: Modal dialog with cascading dropdowns (system → module → table → columns) for cross-module FK creation
- `reconciliation`: Modal dialog listing workspace orphans and broken refs with per-item or bulk resolution
- `file-watcher`: Periodic polling (5s interval) detecting workspace changes; prompts user to refresh on drift

### Modified Capabilities

- *(none — no existing specs)*

## Impact

- New files: `app.py`, `ui/main_window.py`, `ui/components.py`, `ui/__init__.py`, `config.json`
- `core/workspace.py` unchanged
- First-run experience: no config.json → FolderChooser → optional workspace creation → MainWindow
