## Why

SchemaMap has no data layer — `core/workspace.py` is an empty spec. Currently there is no way to read, write, or discover schema metadata from a workspace directory. Every UI operation that touches the filesystem must be built from scratch, risking duplicated file I/O logic, path bugs, and broken Git-friendly isolation. A single Workspace class centralizes all JSON file operations, directory traversal, and validation so the UI layer never touches the filesystem directly.

## What Changes

- Create `core/workspace.py` with a `Workspace` class
- Workspace resolves a dynamic root path, validates it, and exposes read/write operations for systems, modules, tables, queries, and metadata
- Lazy-loading API: `list_systems()` (reads systems.json only), `list_modules()` (reads systems.json), `list_tables()` (scans dir + reads each JSON for name + description)
- Full table CRUD: read, save, delete — each operation touches exactly one JSON file
- Asymmetric validation: strict on write (enforces naming conventions), lenient on read (warnings for non-conforming data)
- Error handling: `read_table()` returns `(data, warnings)` tuple; corrupt tables partially load with warnings instead of crashing
- Startup mismatch detection: scan for modules in systems.json not on disk (broken) and on disk not in systems.json (orphans); prompt user to reconcile
- Path building via `pathlib` only — no string concatenation or hardcoded slashes
- No new dependencies — Python stdlib only (`json`, `pathlib`, `os`, `typing`, `dataclasses`)

## Capabilities

### New Capabilities
- `workspace-lifecycle`: Opening, validating, and switching workspace paths; startup mismatch detection between systems.json and filesystem
- `table-crud`: Reading, saving, and deleting individual table JSON files with asymmetric validation
- `query-crud`: Reading and saving module-level queries.json
- `metadata-crud`: Reading and saving system-level metadata.json
- `discovery`: Lazy enumeration of systems, modules, and tables for the navigation tree

### Modified Capabilities

- *(none — no specs exist yet)*

## Impact

- New file: `core/workspace.py` + `core/__init__.py`
- ARCHITECTURE.md may need minor updates if implementation reveals spec gaps
- Future `ui/` modules will depend on `Workspace` and must never call `open()` or `json.load()` directly
- Zero impact on existing code — this is additive
