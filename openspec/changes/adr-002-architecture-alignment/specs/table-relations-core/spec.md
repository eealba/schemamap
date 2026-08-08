## MODIFIED Requirements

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
