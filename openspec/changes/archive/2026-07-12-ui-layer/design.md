## Context

Core data layer complete (Workspace class, schema-driven validation, 94 tests). No UI exists. The application needs a full tkinter/ttk desktop interface that consumes the Workspace API without duplicating business logic.

Constraints: Python 3.8+ stdlib only, tkinter.ttk for native cross-platform widgets, no third-party dependencies.

## Goals / Non-Goals

**Goals:**
- Functional desktop application: browse workspace, edit tables, manage queries
- Lazy-loading Treeview: only read what the user expands
- Modal editors for columns and foreign keys (reliable, no inline grid editing)
- Persistent UI state across sessions (last workspace, expanded nodes, selection)
- File watcher detects external workspace changes every 5s
- Empty workspace initialisation from FolderChooser
- Architecturally clean: UI layer calls Workspace, never touches filesystem or json directly

**Non-Goals:**
- Drag-and-drop, inline editing, rich text — intentionally avoided for reliability
- Multi-window or detached panels — single window with Notebook
- Real-time file watching (polling is sufficient for Git-based workflow)

## Decisions

### 1. Application structure: classes per UI section
**Chosen:** `MainWindow` composes `NavTree`, `DetailPanel` (Notebook with `GeneralTab`, `ColumnsTab`, `KeysTab`, `QueriesTab`), and `StatusBar` as separate classes.
- `NavTree` handles treeview + toolbar + context menu + lazy loading
- `DetailPanel` manages Notebook tabs and shows/hides based on selection depth
- Each tab class receives the Workspace and the current selection path

### 2. Tab visibility by selection depth
- **System selected:** General tab shows system metadata (from metadata.json)
- **Module selected:** General tab shows empty, Queries tab shows all queries for module
- **Table selected:** All tabs active (General, Columns, Keys/Indexes, Queries)
- At startup or no selection: Notebook shows informative placeholder

### 3. Column editing: modal dialog, not inline
**Chosen:** `ColumnEditor` modal with fields (Name, Type dropdown, Nullable checkbox, Hidden checkbox, conditional Length/Precision/Scale). Add/Edit share same dialog. Columns tab shows ttk.Treeview as read-only list with [Add] [Edit] [Delete] buttons.
- Foreign keys edited via separate `ForeignKeyEditor` modal with cascading dropdowns populated from Workspace API
- Primary key: checkboxes in the columns Treeview or a separate list editor

### 4. Config persistence: homedir + save-on-close
**Chosen:** `config.json` lives at `~/.config/schemamap/config.json` (or `%APPDATA%/schemamap/config.json` on Windows). Stores `workspace_path` and `ui_state` (expanded systems, expanded modules, selected item). Written when application closes gracefully (Window protocol `WM_DELETE_WINDOW`). Also written when workspace changes.

### 5. Folder Chooser: handles empty workspace
When user selects a directory without `systems.json`, dialog offers "Initialise as empty workspace?" User confirms → UI creates `{"systems": []}` before constructing Workspace.

### 6. Reconciliation dialog: per-item or bulk
- ≤10 mismatches: show each with radio buttons (Integrate / Remove / Keep)
- >10 mismatches: show summary with "Integrate all" / "Remove all broken" buttons

### 7. File watcher: ttk Widget.after() polling
`MainWindow._poll_workspace()` checks `systems.json` mtime via `os.stat()`. If changed, runs `detect_changes()`. If any mismatch, shows prompt: "Workspace changed externally — review changes?" → opens Reconciliation dialog. Poll interval: 5000ms.

### 8. Context menu: right-click on tree nodes
- System: Add Module, Remove System, Rename System
- Module: Add Table, Remove Module, Rename Module
- Table: Delete Table, Duplicate Table

Actions that are more natural as toolbar buttons also exist (Add System at root level).

## Risks / Trade-offs

| Risk | Likelihood | Mitigation |
|------|------------|------------|
| tkinter modal dialogs block event loop | Always | Unavoidable with tkinter `wait_window`. Acceptable for short operations. |
| Large workspaces (1000+ tables) slow module expand | Low | list_tables() reads all JSONs in module; could show progress if slow |
| Config save-on-close loses state on crash | Medium | Acceptable tradeoff; save-on-change would be noisy disk writes |
| Polling every 5s is wasteful on battery | Low | Cost is one stat() call — negligible |
