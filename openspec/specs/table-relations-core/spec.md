# table-relations-core Specification

## Purpose
TBD - created by archiving change add-relations-view. Update Purpose after archive.
## Requirements
### Requirement: Workspace resolves outgoing dependencies
The core workspace SHALL provide a typed API that, given a table's `system_id`, `module_id`, and `table_name`, returns the tables it depends on (each entry in its `foreign_keys` array), including for each edge the constraint name, local columns, referenced target columns, the related table's `TableInfo` (table name, description, kingdom), the resolved target column (computed by `core.identifier_routing.resolve_fk_target_column`), and the matched identifier kind when the target declares an `identifiers` block. The API SHALL live in `core/workspace.py` and SHALL NOT import or reference tkinter.

#### Scenario: Dependencies resolved from foreign_keys
- **WHEN** the API is called for a table with foreign keys to `cat_pais` and `cat_tipo_entidad`
- **THEN** it returns both lookup tables as dependencies, each with the FK constraint name, columns, target columns, and resolved target column

#### Scenario: No dependencies returns empty
- **WHEN** the API is called for a table with no foreign keys
- **THEN** the dependencies list is empty

#### Scenario: Dangling target resolved as skipped
- **WHEN** a table declares an FK whose target table file does not exist
- **THEN** that edge is not included in the returned dependencies

#### Scenario: Edge reports resolved target column and identifier kind
- **WHEN** the target table declares an `identifiers` block with a `public_id` column and the FK lists that column among its `target_columns`
- **THEN** the returned `RelationEdge` includes the resolved target column name and the matched identifier kind `public_id`

### Requirement: Workspace resolves incoming dependents
The core workspace SHALL provide a typed API that returns the tables which depend on a given table — any table in the workspace whose `foreign_keys` target `(system_id, module_id, table_name)` — including the same edge details (constraint name, columns, target columns, and related `TableInfo`).

#### Scenario: Dependents found across workspace
- **WHEN** two tables in different modules both declare foreign keys targeting the selected table
- **THEN** both are returned as dependents with their edge details

#### Scenario: No dependents returns empty
- **WHEN** no table references the selected table
- **THEN** the dependents list is empty

### Requirement: Reverse-index cache with invalidation
The system SHALL compute incoming dependents via a lazily-built reverse index keyed per target table, and SHALL invalidate that index whenever a module table cache is invalidated (on table save, delete, or move). The index SHALL be built only on first use so that workspaces with many tables are not scanned until a relations query is made.

#### Scenario: Index built lazily
- **WHEN** a relations query is made for the first time
- **THEN** the reverse index is built at that point, not at workspace load

#### Scenario: Index invalidated on save
- **WHEN** a table is saved, deleted, or moved after the reverse index was built
- **THEN** the index is invalidated so the next relations query reflects the change

### Requirement: Relation results are typed and UI-agnostic
The API SHALL return dataclass values (`TableRelations`, `RelationEdge`) built from the existing typed models (`TableData`, `TableInfo`), never raw dictionaries or widget objects, so the UI layer can consume it without touching JSON and the core remains independent of the UI.

#### Scenario: Returned as typed values
- **WHEN** the API is called
- **THEN** the result is a `TableRelations` value whose lists contain `RelationEdge` values

### Requirement: Workspace returns module-wide relations restricted to an allowed set
The core workspace SHALL provide a typed API that, given a `system_id`, `module_id`, and a set of allowed table names, returns the module's foreign-key graph restricted to those tables. `nodes` SHALL contain exactly the allowed in-module tables (one `TableInfo` each), and `edges` SHALL contain only foreign keys whose source AND target are both allowed in-module tables. Each edge carries `source`, `target`, `constraint_name`, `local_columns`, `target_columns`, and `direction` (always `"internal"` in this restricted graph). If `allowed_tables` is `None`, it SHALL be treated as the set of all tables in the module. Foreign keys pointing outside the module, to a filtered-out table, or to a missing table SHALL be excluded and SHALL NOT introduce extra nodes.

#### Scenario: Module with internal FK returns one internal edge
- **WHEN** two tables in the same module both belong to the allowed set and one declares an FK to the other
- **THEN** the result contains both tables as nodes and one edge with `direction == "internal"`

#### Scenario: FK to a foreign module is excluded
- **WHEN** an allowed table declares an FK whose target lives in a different module
- **THEN** the foreign target is not a node and no edge is returned for it

#### Scenario: FK to a filtered-out table is excluded
- **WHEN** an allowed table declares an FK to an in-module table that is not in the allowed set
- **THEN** no edge is returned and the filtered-out target does not appear as a node

#### Scenario: Every allowed table is a node
- **WHEN** the API is called with an allowed set of table names
- **THEN** each allowed in-module table appears as a node even if it has no relations

#### Scenario: Empty allowed set returns empty relations
- **WHEN** the allowed set is empty
- **THEN** the result has empty `nodes` and `edges` collections

#### Scenario: Dangling FK is skipped
- **WHEN** a table in the allowed set declares an FK whose target file does not exist
- **THEN** the edge is not included in the result

### Requirement: Module-relations API is typed and UI-agnostic
The module-relations API SHALL return a `ModuleRelations` dataclass whose collections contain typed values (`TableInfo`, `ModuleEdge`) and SHALL NOT return raw dictionaries or widget objects. The implementation SHALL live in `core/workspace.py` and SHALL NOT import or reference tkinter.

#### Scenario: Returned as typed values
- **WHEN** the API is called
- **THEN** the result is a `ModuleRelations` value with `nodes: list[TableInfo]` and `edges: list[ModuleEdge]`

#### Scenario: Core has no UI imports
- **WHEN** `core/workspace.py` is inspected
- **THEN** it does not import `tkinter` or any UI module

