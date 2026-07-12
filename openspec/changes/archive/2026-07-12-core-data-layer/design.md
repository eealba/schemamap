## Context

SchemaMap needs a core data layer — `core/workspace.py` — that bridges the UI layer and the Git-friendly metadata workspace. ARCHITECTURE.md defines the storage topology and JSON schemas but doesn't specify an API or runtime behavior.

The data layer must:
- Read/write JSON files in a dynamic workspace directory
- Support lazy-loading for navigation trees with thousands of tables
- Enforce naming conventions (write) while tolerating legacy data (read)
- Never rewrite more than one table file per table operation
- Use only Python stdlib (`pathlib`, `json`, `os`, `typing`, `dataclasses`)

9 design decisions were explored and resolved before writing this document.

## Goals / Non-Goals

**Goals:**
- Single `Workspace` class in `core/workspace.py` that handles all filesystem I/O
- Clear lazy-loading API contract: `list_systems()` → `list_modules()` → `list_tables()` → `read_table()`
- Asymmetric validation: strict on write, lenient on read
- Startup detection of workspace drift (orphan modules, missing directories)
- Path-safe via `pathlib`, zero hardcoded slashes

**Non-Goals:**
- UI rendering, event binding, or widget logic (belongs in `ui/`)
- Cross-table foreign key resolution at load time (resolved in memory at runtime per ARCH §3)
- Git operations (trust branch context per ARCH §5)

## Decisions

### 1. Authority model: systems.json is source of truth for modules
**Chosen:** systems.json declares systems + modules. At startup, Workspace scans FS for mismatches:
- Modules in systems.json without FS directory → marked "broken ref"
- FS directories not in systems.json → marked "orphan"
- User prompted to reconcile (integrate orphans into systems.json, remove/keep broken refs)

### 2. list_tables() returns full table metadata
**Chosen:** `list_tables()` scans module directory, reads + parses each JSON file, returns `TableInfo(table_name, description)`. Results cached in `Workspace._table_cache` keyed by `{system}/{module}/{table}`.
- Pro: UI tree shows description at module expand time; clicking table is cache hit → zero additional reads
- Con: N JSON parses at expand time (acceptable — typical module has <100 tables)
- Cache invalidated on `save_table()` and `delete_table()` for the affected module

### 3. Error handling: fail-fast for structural, lenient for content
**Chosen:**
- `systems.json` missing or malformed → `WorkspaceError` at construction — cannot recover
- Table JSON corrupt → `read_table()` returns `(partial_dict | None, [warnings])`. UI shows warning icon. Other tables unaffected.
- Module directory missing → `list_tables()` returns empty list, appends warning
- Permission errors → propagated as `WorkspaceError`

### 4. Path abstraction: private pathlib builders
**Chosen:** Private methods `_system_path()`, `_module_path()`, `_table_path()`, `_queries_path()`, `_metadata_path()` all return `pathlib.Path`. No caller outside class accesses them.

### 5. Query & metadata APIs: methods on Workspace
**Chosen:** `read_queries()`, `save_queries()`, `read_system_metadata()`, `save_system_metadata()` are methods on the same class — one file, one import.

### 6. Asymmetric validation
- **Write:** `save_table()` calls `validation.validate_table()` and `save_queries()` calls `validation.validate_queries()` before writing. Raises `ValueError` with all violations if data fails.
- **Read:** `read_table()` collects naming convention violations as warnings but returns data. No rejections.

### 8. Validation module: core/validation.py
**Chosen:** Separate `core/validation.py` module from `workspace.py`.
- `validate_table(data)` → `list[str]` — checks ARCHITECTURE.md JSON schema: required fields, column types, composite PKs, FK structure, index columns + ordering.
- `validate_queries(data)` → `list[str]` — checks queries array structure.
- `validate_systems(data)` → `list[str]` — checks systems.json schema.
- Called at trust boundary (before write). UI never needs to call it directly.
- Zero dependencies. Manual validation — no `jsonschema` lib needed.

### 7. Stateless Workspace
**Chosen:** Constructor takes `root: str | Path`. No config persistence. Caller (`app.py`) manages `config.json`. Workspace receives resolved path.

## Risks / Trade-offs

| Risk | Likelihood | Mitigation |
|------|------------|------------|
| Workspace with 10K+ tables in one module | Low (unrealistic module granularity) | Cache limits: bounded by module expand — user controls lazy load timing |
| Write validation too strict for legacy data | Medium | Soft read ensures data is never lost; write only fails at save time with actionable error |
| Concurrent edits via Git (external checkout changes files mid-session) | Medium | Cache invalidated lazily — user can trigger "refresh" from UI to flush cache |
| Startup scan slow for deep workspaces | Low | Scan is cheap (stat + dir listing). Only at startup or explicit "reconcile" action |
