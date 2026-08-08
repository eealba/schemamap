## Why

SchemaMap's table model today only carries a single `primary_key`
(a flat list of column names) and arbitrary `columns`. It has no
first-class notion of the three identifier kinds (internal NUMBER,
public UUID, business key) that ADR-002 prescribes for the
insurance/pension platform, and no first-class notion of the
identifier-driven indexes (unique business-key, public-id index)
that the same architecture mandates.

Concretely: teams modelling `ENTITIES`, `POLICIES` and
`POLICY_PARTICIPANTS` cannot express the architecture inside
SchemaMap, the English/plural naming convention is not enforced,
and cross-module foreign keys are written without the
"must point to the public-id or business-key column of the
target" rule that ADR-002 mandates.

## What Changes

- **BREAKING**: extend the `table.json` schema with an optional
  `identifiers` block describing the table's identifier strategy.
  `internal_id` and `public_id` are scalars; `business_key` is an
  object mapping a semantic name (e.g. `"policy"`,
  `"certificate"`) to the column that fulfils it, so a table may
  declare zero, one, or many business keys. The block is validated
  on write. Existing tables without the block stay valid (lenient
  on read).
- **BREAKING**: extend the column schema with an optional `role`
  enum (`internal_id`, `public_id`, `business_key`). The previous
  `audit_alta` and `audit_ult_mod` roles are removed. Existing
  columns without a `role` remain valid; the role is opt-in and
  blank is the default for ordinary data columns.
- **BREAKING**: enforce the platform naming convention on save:
  a column with `role: "internal_id"` SHALL be named `<TABLE>_ID`
  and a column with `role: "public_id"` SHALL be named
  `<TABLE>_UUID` (both upper-cased, case-insensitive check).
  `business_key` columns have no naming constraint.
- **BREAKING**: enforce the platform naming and language
  convention on save. Table names and column names SHALL be in
  English, and SHALL be ASCII (`[A-Z0-9_]+`). Operative table
  names SHALL be plural (e.g. `ENTITIES`, `POLICIES`,
  `POLICY_PARTICIPANTS`); catalog / lookup table names
  (`CAT_*`, `LKP_*`, `LUT_*`) SHALL be singular (e.g.
  `CAT_COUNTRY`, `LKP_CHANNEL`).
- **BREAKING**: enforce the word-count limit on save. Table names
  SHALL have one or two words after stripping any catalog prefix
  (`CAT_`, `LKP_`, `LUT_`); column names SHALL have one to three
  words. Words are split on `_`.
- **BREAKING**: enforce the index convention on save. A table
  that declares a `public_id` SHALL have an index (not necessarily
  unique) covering that column. A table that declares one or more
  `business_key` columns SHALL have a unique index whose columns,
  in order, exactly match the union of all `business_key` values.
- Add a core helper
  `core.identifier_routing.resolve_fk_target_column` that,
  given a target table and a foreign key's declared
  `target_columns`, returns the matching target column by
  preferring `public_id` then any `business_key` then the first
  declared column. Used by the relations view to flag mis-routed
  FKs.
- Expose the resolved target column and the matched identifier
  kind on `RelationEdge` so the relations view can render
  `-> public_id` arrows.
- Add an `OperationIdPolicy` block in `systems.json` (with
  per-system override in `metadata.json`) that records the HTTP
  header name used to propagate the operation id and whether it
  is required. Tables inherit the policy; it is not stored on
  each table.
- Add a small fixture under `tests/fixtures/adr002/` with one
  operative table (`ENTITIES`), one operative table with two
  business keys (`POLICIES`), one N:M join (`ENTITY_ROLES`),
  one cross-module intervinientes table
  (`POLICY_PARTICIPANTS`), and one catalog (`CAT_COUNTRY`) to
  exercise the singular/plural distinction and the unique-BK
  index rule.
- Update `ARCHITECTURE.md` with a short section describing how
  the SchemaMap data model maps onto ADR-002's three pillars
  (Party Pattern, identifier strategy, saga traceability) and
  the English / plural / naming conventions.
- Bump `__version__` per AGENTS.md §6 and add a CHANGELOG entry.

No new external dependency. No tkinter imports in `core/`. No
behaviour change for tables that do not opt in.

## Capabilities

### New Capabilities
- `identifier-strategy`: first-class modelling of the
  identifier columns (internal NUMBER, public UUID, one or
  many business keys) per table, with the platform naming
  convention, the English / plural naming convention, the
  word-count limit, the required-index rules, and the routing
  helper.
- `operation-id-policy`: a workspace-level (or per-system)
  policy recording the HTTP header used to propagate the
  operation id and whether it is required. Pure metadata, not
  a column attribute.
- `adr002-fixture`: a small checked-in example
  (`ENTITIES`, `POLICIES`, `ENTITY_ROLES`,
  `POLICY_PARTICIPANTS`, `CAT_COUNTRY`) that demonstrates the
  new patterns and is reused by tests and the relations view.

### Modified Capabilities
- `table-kingdom`: add a scenario that an `identifiers` block
  and the required indexes coexist with the existing `kingdom`
  attribute.
- `table-relations-core`: add a requirement that outgoing FK
  resolution prefers the public-id and business-key columns of
  the target, and surfaces the resolved column name in the
  dependency edge.

## Impact

- `schemas/table.json` — schema extended (additive, optional
  fields, plus new strict-on-write rules).
- `core/workspace.py` — read/write helpers for the new fields,
  index enforcement, identifier routing.
- `core/identifier_routing.py` — new pure module.
- `core/validation.py` — extended strict-on-write validation:
  identifier block, role, naming convention, word count, index
  presence, duplicate BK columns.
- `ui/main_window.py`, `ui/relations_view.py` (or equivalent) —
  show the identifier kind and the resolved FK target column.
- `tests/` — new test covering identifier routing, required
  indexes, and the singular/plural split; existing tests must
  still pass.
- `ARCHITECTURE.md`, `CHANGELOG.md`, `core/__init__.py` — doc
  and version bumps per AGENTS.md §6.
