## 1. Core Structure

- [x] 1.1 Create `core/__init__.py`
- [x] 1.2 Create `core/workspace.py` with `Workspace` class skeleton, `WorkspaceError`, `ReadResult`, `TableInfo`

## 2. Workspace Lifecycle

- [x] 2.1 Implement `__init__` with root validation (exists, systems.json exists, valid JSON, has `systems` array)
- [x] 2.2 Implement `detect_changes()` (orphan dirs, broken refs)
- [x] 2.3 Implement `reconcile()` (integrate orphans, remove broken refs from systems.json)
- [x] 2.4 Add self-check: constructor + detect_changes on a temp workspace directory

## 3. Discovery API

- [x] 3.1 Implement `list_systems()` — reads systems.json, returns system list
- [x] 3.2 Implement `list_modules(system_id)` — reads systems.json, returns module list, ValueError if not found
- [x] 3.3 Implement `list_tables(system_id, module_id)` — scans dir, excludes queries.json/metadata.json, reads + parses each JSON, returns `list[TableInfo]`, caches results
- [x] 3.4 Add self-check: build temp workspace with 2 systems, 2 modules each, 3 tables each; verify lazy loading contract

## 4. Table CRUD

- [x] 4.1 Implement `read_table()` — returns `ReadResult(parsed_dict | None, warnings)`, handles missing/corrupt/non-conforming files
- [x] 4.2 Implement `save_table()` — validates naming conventions (strict), writes single file, does NOT modify any other file
- [x] 4.3 Implement `delete_table()` — removes file, raises FileNotFoundError if missing
- [x] 4.4 Ensure save/delete invalidate table cache for the affected module
- [x] 4.5 Add self-check: round-trip save→read→delete; corrupt file read; invalid name rejection

## 5. Queries & Metadata

- [x] 5.1 Implement `read_queries()` and `save_queries()` — read/write queries.json at module level
- [x] 5.2 Implement `read_system_metadata()` and `save_system_metadata()` — read/write metadata.json at system level
- [x] 5.3 Add self-check: verify save creates parent directory if missing

## 6. System & Module Management

- [x] 6.1 Implement `add_system()`, `remove_system()` — mutates systems.json + creates/removes directory
- [x] 6.2 Implement `add_module()`, `remove_module()` — mutates systems.json + creates/removes directory
- [x] 6.3 Add self-check: add system, add module, verify in systems.json and FS

## 7. Validation

- [x] 7.1 Create `core/validation.py` with `validate_table()`, `validate_queries()`, `validate_systems()`
- [x] 7.2 Update `workspace.py` to call `validate_table()` before `save_table()` and `validate_queries()` before `save_queries()`
- [x] 7.3 Add self-check: valid data saves, missing field rejected, invalid type rejected, bad FK rejected, bad index order rejected

## 8. Tests

- [x] 8.1 Create `tests/test_validation.py` — 29 tests for all validation functions
- [x] 8.2 Create `tests/test_workspace.py` — 58 tests for Workspace CRUD, discovery, lifecycle, management

## 9. Polish

- [x] 9.1 Review all public method signatures for consistency
- [x] 9.2 Verify ARCHITECTURE.md alignment
- [x] 9.3 Final review: no tkinter imports, no third-party deps, pathlib-only paths
