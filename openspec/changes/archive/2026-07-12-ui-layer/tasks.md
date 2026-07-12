## 1. Bootstrap & Config

- [x] 1.1 Create `ui/__init__.py` with lazy imports re-exporting everything
- [x] 1.2 Create `ui/config.py` — load/save config.json from `~/.config/schemamap/`, manage ui_state
- [x] 1.3 Create `ui/app.py` — entry point, resolves config, constructs Workspace, launches MainWindow
- [x] 1.4 Create `ui/main_window.py` — MainWindow class, composes NavTree, DetailPanel, StatusBar, file watcher poll loop

## 2. Navigation Tree

- [x] 2.1 Create `ui/nav_tree.py` — NavTree class with ttk.Treeview, lazy loading on expand, toolbar, context menu
- [x] 2.2 Implement system → module → table lazy expansion via Workspace API
- [x] 2.3 Implement toolbar buttons (+System, +Module, +Table, Delete)
- [x] 2.4 Implement context menu (Add Module, Remove System, Add Table, Remove Module, Delete Table)
- [x] 2.5 Wire Treeview selection event to update DetailPanel

## 3. Detail Panel (Notebook)

- [x] 3.1 Create `ui/detail_panel.py` — DetailPanel class holding Notebook with tab classes
- [x] 3.2 Create `ui/general_tab.py` — GeneralTab showing system metadata, table metadata, edit + save
- [x] 3.3 Create `ui/columns_tab.py` — ColumnsTab listing columns in Treeview, [Add] [Edit] [Delete] buttons
- [x] 3.4 Create `ui/keys_tab.py` — KeysTab showing primary key, foreign keys, indexes
- [x] 3.5 Create `ui/queries_tab.py` — QueriesTab showing module queries with add/edit/delete

## 4. Modal Editors

- [x] 4.1 Create `ui/column_editor.py` — ColumnEditor modal dialog with field validation, conditional fields
- [x] 4.2 Create `ui/foreign_key_editor.py` — ForeignKeyEditor modal with cascading dropdowns, multi-select
- [x] 4.3 Wire ColumnEditor into ColumnsTab (add/edit/delete)
- [x] 4.4 Wire ForeignKeyEditor into KeysTab (add/edit/delete)

## 5. Workspace Selection & Init

- [x] 5.1 Create `ui/folder_chooser.py` — FolderChooser dialog with empty workspace init option
- [x] 5.2 Wire "Change…" button in status bar to FolderChooser

## 6. Reconciliation

- [x] 6.1 Create `ui/reconciliation.py` — ReconciliationDialog with per-item (≤10) and bulk (>10) modes
- [x] 6.2 Wire reconciliation into main_window startup drift check and file watcher prompt

## 7. File Watcher

- [x] 7.1 Implement `_poll_workspace()` in MainWindow using `tkinter.after()` every 5000ms
- [x] 7.2 Implement modal-aware pause (skip polling while modal is open)
- [x] 7.3 Wire mtime check → detect_changes() → user prompt → ReconciliationDialog

## 8. Integration & Polish

- [x] 8.1 Create `schemamap.py` entry point (CLI launcher that calls `ui.app.main()`)
- [x] 8.2 Test full workflow: create workspace → add system → add module → add table → edit columns → save
- [x] 8.3 Verify tests still pass (all existing core tests)
