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
  - `type` — enum: `CHAR`, `VARCHAR2`, `NUMBER`, `INTEGER`, `DATE`, `TIMESTAMP`, `TIMESTAMP WITH TIME ZONE`, `CLOB`, `BLOB`, `BOOLEAN`, `UUID`, `VIRTUAL`
  - `nullable` — boolean
  - `is_hidden` — boolean
  - Optional: `length`, `precision`, `scale` — integer ≥ 0
  - Optional: `expression` — string, SQL expression; only allowed on `VIRTUAL` columns and required for them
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

## 4. ADR-002 Alignment (Identifier Strategy, Naming, Saga)

The table model is designed to express the three architectural pillars of
the insurance/pension platform (ADR-002) and the naming conventions
agreed alongside it.

### 4.1 Identifier strategy

A table MAY declare an `identifiers` block with three optional keys:

- `internal_id` — scalar, the name of the single internal `NUMBER`
  column (typically the primary key). The expected column name is
  `<TABLE>_ID`. Saving a table that declares `internal_id` but
  whose name does not match the convention, or whose column is not
  in `primary_key`, is rejected.
- `public_id` — scalar, the name of the single public UUID column.
  Expected name `<TABLE>_UUID`. Required to be covered by an index
  (not necessarily unique).
- `business_key` — object `{semantic_name: column_name}`. A table
  may declare zero, one, or many business keys (e.g. `POLICIES`
  declares both `policy -> POLICY_NUMBER` and `certificate ->
  CERTIFICATE_NUMBER`). Required to be covered by a unique
  composite index whose column list, in order, exactly matches the
  union of the values.

A column may carry a `role` of `internal_id`, `public_id`, or
`business_key` to make the convention machine-readable. Columns
without a `role` are ordinary data columns. Audit-related columns
(e.g. `OPERATION_ID_ALTA`) are ordinary data columns without a
role.

### 4.2 Naming and language (workspace concern)

SchemaMap is **agnostic** to case, plural form, and naming
convention. The tool accepts any non-empty string for table
and column names. Case (English / Spanish / mixed), plural /
singular, word count, and naming pattern are all workspace
concerns and live in the workspace's own convention document
(e.g. `CONVENCIONES_NOMENCLATURA.md`). The tool enforces only
the structural invariants of the identifier model (see §4.1
and the `identifier-strategy` spec).

### 4.3 Foreign-key routing

Cross-module foreign keys declare the columns on the target they
point to via `target_columns`. `core.identifier_routing
.resolve_fk_target_column(target_table, declared_target_columns)`
prefers a column that matches the target's `public_id`, then any
`business_key`, then the first declared column. The resolved
column and the matched identifier kind are exposed on
`RelationEdge` and rendered in the relations view as
`-> public_id ENTITIES_UUID` style annotations.

### 4.4 Operation-id propagation (saga traceability)

The HTTP header used to propagate the operation id is recorded in
an `operation_id` block on `systems.json` (workspace default) and
overridden per system in `metadata.json`. The block records
`propagation_header` (default `X-Operation-Id`) and `required`
(default `false`). Tables inherit the policy and never carry it
on their own metadata. Rollback is a separate architectural
mechanism out of scope for the metadata model.
