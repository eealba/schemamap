# table-relations-core Specification

## Purpose
TBD - created by archiving change add-relations-view. Update Purpose after archive.
## Requirements
### Requirement: Workspace resolves outgoing dependencies
The core workspace SHALL provide a typed API that, given a table's `system_id`, `module_id`, and `table_name`, returns the tables it depends on (each entry in its `foreign_keys` array), including for each edge the constraint name, local columns, referenced target columns, and the related table's `TableInfo` (table name, description, kingdom). The API SHALL live in `core/workspace.py` and SHALL NOT import or reference tkinter.

#### Scenario: Dependencies resolved from foreign_keys
- **WHEN** the API is called for a table with foreign keys to `cat_pais` and `cat_tipo_entidad`
- **THEN** it returns both lookup tables as dependencies, each with the FK constraint name, columns, and target columns

#### Scenario: No dependencies returns empty
- **WHEN** the API is called for a table with no foreign keys
- **THEN** the dependencies list is empty

#### Scenario: Dangling target resolved as skipped
- **WHEN** a table declares an FK whose target table file does not exist
- **THEN** that edge is not included in the returned dependencies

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

