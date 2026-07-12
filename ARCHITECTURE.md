# SchemaMap - System Architecture & Data Contract Specification

This document details the architectural data contracts and file system structures for SchemaMap. Both human developers and AI Agents must treat these specifications as strict, immutable standards.

## 1. Storage Topology (Git-Friendly Folder Tree)

To prevent merge conflicts in multi-team environments, metadata is fully decentralized. The application root reads from a dynamic workspace path containing the following directory structure:

```text
[Workspace Root]/
|
|-- systems.json           (Global index of systems and their respective modules)
|
|-- [system_id]/           (Root folder for a specific platform, e.g., crm_system)
|   |
|   |-- metadata.json      (System-level descriptions and environmental attributes)
|   |
|-- [module_id]/       (Folder representing a microservice or domain, e.g., mod_customers)
|       |
|       |-- queries.json      (Consolidated SQL queries for all tables in this module)
|       |
|       |-- [TABLE_NAME].json (Isolated file containing schema, columns, and indexes for ONE table)
```

## 2. The Core Data Contracts (JSON Schemas)

AI Agents must use these schema specifications to validate data inputs and generate file I/O operations.

**Canonical schemas live in `schemas/*.json`** — the application reads from those files at runtime. The blocks below are human-readable summaries; the JSON files are the authoritative source of truth.

### A. Global Systems Index Schema (systems.json)

Located at the root of the data workspace, this file maps the higher-level hierarchy before tables are lazy-loaded.

Canonical schema: [`schemas/systems.json`](schemas/systems.json)

Required structure:
- `systems` — array of objects
  - `system_id` — string, pattern `^[a-z0-9_]+$`
  - `system_name` — string
  - `modules` — array of objects
    - `module_id` — string, pattern `^[a-z0-9_]+$`
    - `module_name` — string

### B. Table Metadata Schema ([TABLE_NAME].json)

Every individual table file inside a module folder must strictly validate against this schema. It includes metadata, columns, keys, and indexes.

Canonical schema: [`schemas/table.json`](schemas/table.json)

Required structure:
- `table_name` — string, pattern `^[A-Z0-9_]+$`
- `description` — string
- `system_id` — string, pattern `^[a-z0-9_]+$`
- `module_id` — string, pattern `^[a-z0-9_]+$`
- `columns` — array of objects:
  - `name` — string, pattern `^[A-Z0-9_]+$`
  - `type` — enum: `CHAR`, `VARCHAR2`, `NUMBER`, `DATE`, `TIMESTAMP`, `CLOB`, `BLOB`, `BOOLEAN`
  - `nullable` — boolean
  - `is_hidden` — boolean
  - Optional: `length`, `precision`, `scale` — integer ≥ 0
- `primary_key` — array of strings
- `foreign_keys` — array of objects:
  - `constraint_name` — string
  - `columns` — array of strings
  - `target_system`, `target_module`, `target_table` — string
  - `target_columns` — array of strings
- `indexes` — array of objects:
  - `index_name` — string
  - `is_unique` — boolean
  - `columns` — array of objects with `column_name` (string) and `order` (`ASC` or `DESC`)

### C. Module Queries Schema (queries.json)

Located in each module folder, this file centralizes stored queries for all tables belonging to the module.

Canonical schema: [`schemas/queries.json`](schemas/queries.json)

Required structure:
- `queries` — array of objects
  - `target_table` — string
  - `query_name` — string
  - `sql_text` — string
  - `description` — string

## 3. Data Integration & Validation Flow

- Read Operations: The UI triggers a directory scan using Python's `os.scandir`. Files are parsed via the native `json` library.
- Write Operations: When saving structural updates, the Core Data Layer (`core/workspace.py`) calls `core.validation` which loads schemas from `schemas/*.json` and validates data against them at the trust boundary (before write). Raises `ValueError` with all violations if data fails.
- Validation is **strict on write, lenient on read**: `read_table()` returns schema violations as warnings but never rejects data. `save_table()` refuses to write data that violates the schema.
- Referential Integrity: Cross-module Foreign Keys are treated as structural text pointers. The application resolves these references at runtime in memory without enforcing physical lock constraints on the storage layer.
