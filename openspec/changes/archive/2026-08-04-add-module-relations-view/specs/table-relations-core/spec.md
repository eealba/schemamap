# table-relations-core Specification (delta)

## ADDED Requirements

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
