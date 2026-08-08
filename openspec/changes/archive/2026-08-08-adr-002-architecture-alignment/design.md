## Context

SchemaMap models databases as JSON files inside a workspace.
Today, the table model (`core.models.TableData` /
`core.models.ColumnDef`) captures a single `primary_key` list and
arbitrary columns, but has no first-class notion of the three
identifier kinds (internal NUMBER, public UUID, business key)
that ADR-002 prescribes for the insurance/pension platform, no
English / plural / word-count naming rule, and no enforcement
that the identifier columns are covered by the indexes the
architecture mandates. Cross-module foreign keys are already
first-class (`core.workspace` resolves them lazily) but they do
not record which identifier of the target they actually route
to.

The change is additive. Pre-existing tables and the existing
`kingdom` field MUST keep loading when they do not opt in. Strict
rules fire only on save.

## Goals / Non-Goals

**Goals:**
- Make the ADR-002 triple-ID strategy (internal NUMBER, public
  UUID, one or many business keys) representable on every table,
  with strict-on-write validation and lenient-on-read
  compatibility.
- Enforce the platform naming convention:
  `<TABLE>_ID` for the internal NUMBER, `<TABLE>_UUID` for the
  public UUID, no rule for business-key columns.
- Enforce the English language, plural (operative) vs singular
  (catalog) naming, and word-count limits (tables 1-2 after
  catalog prefix, columns 1-3) on save.
- Enforce the required indexes: non-unique on `public_id`,
  unique composite on the union of `business_key` columns.
- Add a pure `core.identifier_routing` helper that resolves a
  foreign key to the public-id, then any business-key, then the
  first declared column of the target.
- Expose the resolved target column and the matched identifier
  kind on `RelationEdge` so the relations view can render
  `-> public_id` arrows.
- Add an `OperationIdPolicy` block in `systems.json` (with
  per-system override in `metadata.json`) that records the HTTP
  header used to propagate the operation id and whether it is
  required. Tables inherit it; nothing column-level.
- Ship a tiny checked-in fixture (ENTITIES, POLICIES,
  ENTITY_ROLES, POLICY_PARTICIPANTS, CAT_COUNTRY) and a single
  self-check test that loads it end-to-end.
- Bump version per AGENTS.md §6, update `CHANGELOG.md` and
  `ARCHITECTURE.md` with a short alignment section.

**Non-Goals:**
- No new third-party dependency.
- No tkinter import in any `core/*` module.
- No code generation, no SQL emitter, no migration of existing
  data files. Existing workspaces that don't opt in are not
  touched.
- No full migration of the existing insurance-pension-core
  workspace; only the five new fixture files are added.
- No UI work beyond rendering identifier routing in the relations
  view (no new notebook tab).
- Audit columns are ordinary data columns without a role. No
  audit-specific column validation, no audit column index rule.

## Decisions

### 1. Identifier block is asymmetric; role lives on the column
The block on the table is the human-readable summary; the
column-level `role` is the machine-readable source of truth. We
reject the save if a column carries `role: "internal_id"` but is
not in `primary_key`, or if its name does not match the
naming-convention rule, which prevents the two representations
from drifting.

The block is asymmetric by design: `internal_id` and `public_id`
are scalars because the platform has exactly one internal NUMBER
and one public UUID per table, but `business_key` is an object
(`{name: column}`) so tables that carry several business keys
(e.g. `POLICIES` with `policy` + `certificate`) can declare all
of them under a single key.

**Alternative considered:** a flat array of business-key columns
without semantic names. Rejected: the semantic name is what the
relations view and the SQL emitter (out of scope) need to
produce human-readable labels like "FK to POLICIES by
certificate" instead of "FK to POLICIES by column 2".

### 2. PK is NUMBER, not INT
The platform uses `NUMBER` (Oracle) with enough precision to act
as a bigint. We do not constrain precision or scale in the
schema; the column's `type` follows the existing enum
(`CHAR`, `VARCHAR2`, `NUMBER`, `DATE`, `TIMESTAMP`, `CLOB`,
`BLOB`, `BOOLEAN`). The "INT" wording from earlier drafts is
discarded; spec text uses NUMBER throughout.

**Alternative considered:** add a new column type `BIGINT`.
Rejected: the platform is Oracle, NUMBER is the canonical type,
and adding a type the SQL emitter would not handle buys nothing.

### 3. New pure module `core/identifier_routing.py`
Keeping the routing rule in its own 30-line file (no UI, no I/O)
matches the existing split (`core/fk_naming.py`,
`core/rules_engine.py`). It is unit-testable in isolation and
can later be reused by the SQL emitter (out of scope for this
change) without dragging in workspace state. Because a target
may have several business-key columns, the function iterates
the `business_key` object and accepts the first declared
`target_columns` entry that matches any of them.

**Alternative considered:** inlining the rule inside
`core/workspace.get_relations`. Rejected because (a) the rule
is pure and reusable, and (b) keeping `core/workspace` lean
matches the existing layering.

### 4. `RelationEdge` gains two optional fields
`resolved_target_column: Optional[str]` and
`matched_identifier_kind: Optional[str]`. Both default to
`None` so existing callers and the relations grid do not break.
The new fields are populated by `core.workspace.get_relations`
after calling `core.identifier_routing.resolve_fk_target_column`.

**Alternative considered:** a parallel `RelationEdge.identifiers`
sub-dataclass. Rejected because two optional scalars are simpler
than a new dataclass and the spec only needs the two values.

### 5. Operation-ID policy is workspace-level metadata
ADR-002 says the operation id is propagated through HTTP/event
metadata. Modelling it as a workspace / per-system policy
keeps the column model small and matches reality: a deployment
either propagates the header or it doesn't; that's a system-wide
decision, not a per-row one. We add it to `systems.json` and to
`metadata.json` (per-system override) and never on individual
table files.

**Alternative considered:** store it on every table. Rejected
as boilerplate nobody asked for; AGENTS.md §7 explicitly forbids
unrequested boilerplate.

### 6. Naming convention for `internal_id` and `public_id` only
The platform convention is that the internal NUMBER column is
`<TABLE>_ID` and the public UUID column is `<TABLE>_UUID`. We
encode that as a strict-on-write rule on the column `role`. The
check is case-insensitive (both sides upper-cased) so existing
files with mixed-case names are not penalised, but SchemaMap
itself always writes the canonical upper-cased form on save.
Business-key columns have no naming constraint — they may be
`POLICY_NUMBER`, `COUNTRY_CODE`, etc.

**Alternative considered:** make the naming rule configurable
per workspace. Rejected: the rule is a platform convention, not
a team preference, and a config flag would let two teams in the
same platform diverge, which is the opposite of what ADR-002
asks for.

### 7. English + plural/singular + word-count are platform-wide
All table and column names are in English and ASCII. Operative
table names are plural (`ENTITIES`, `POLICIES`,
`POLICY_PARTICIPANTS`); catalog names keep the `CAT_` / `LKP_` /
`LUT_` prefix and are singular (`CAT_COUNTRY`). Word count is
bounded (1-2 for tables after the catalog prefix, 1-3 for
columns).

The plural / singular rule is a coarse heuristic
("ends with S, except for catalog names"), not a full
English-pluralisation engine. That is intentional: we only need
to catch the two cases the platform cares about (singular
catalog vs plural operative), and a full English-pluralisation
engine would be YAGNI for a metadata tool. If a future table
name happens to be legitimately singular and not a catalog
(e.g. `INVOICE` for a single-fact table) the user can rename it
to `INVOICES` or wrap it as `CAT_INVOICE`; both are clear
choices.

**Alternative considered:** no plural rule at all. Rejected: the
goal of the change is consistency with the rest of the
data-modelling community, and plural operative names is the
norm.

### 8. Required indexes are part of the model
A `public_id` requires a non-unique index; a `business_key`
requires a unique composite index in declaration order. Both
rules fire on save. Catalogs (no `public_id`) only need the
unique BK index. Operative tables with all three kinds need
both indexes.

**Alternative considered:** make indexes optional and trust the
DBA to add them. Rejected: ADR-002 makes them part of the
architectural contract, and a metadata tool that does not
enforce the contract of the architecture it documents is half a
tool.

### 9. Validation is strict on write, lenient on read
Same policy as the rest of SchemaMap (`core/validation`).
Unknown identifier keys, invalid `role` values, internal-id
not in PK, internal-id / public-id naming violations, missing
or mis-ordered indexes, duplicate business-key columns,
non-English names, wrong plural form, and overlong word count
all raise on `save_table()`. Reading files that do not carry
the new fields is unchanged and never raises.

## Risks / Trade-offs

- **Drift between `identifiers` block and column `role`** —
  mitigated by making the column `role` the source of truth for
  validation (internal-id-must-be-in-PK, naming convention,
  required indexes) and the block the human-readable summary;
  the save is rejected when they disagree.
- **`RelationEdge` schema change** — two new optional fields
  with `None` defaults, so the relations view and any external
  code consuming `RelationEdge` keeps working. Mitigated by the
  dataclass defaulting mechanism and the round-trip test.
- **Workspace policy precedence** — `systems.json` vs
  per-system `metadata.json`. The spec says per-system wins.
  Per-module overrides are out of scope.
- **Plural heuristic is coarse** — only catches the operative /
  catalog distinction. A legitimately-singular operative name
  (e.g. `INVOICE`) would be rejected. The workaround is `S` or
  a catalog prefix; both are unambiguous.
- **Strict-on-write for English** — a workspace that already
  has a column named `ID_ENTIDAD` keeps loading. Editing and
  saving that table fails until the column is renamed. This is
  the lenient-on-read guarantee and the intended behaviour.
- **Index rule is a static check** — the system checks that an
  index covers the required columns, not that the index actually
  exists in the deployed database. A user could declare an
  index in JSON that is never created in production. That is
  out of scope; this is a metadata tool, not a migration tool.
- **Five fixture files expand the repo** — small JSON files,
  checked in once, used by both tests and docs. No
  code-generator trickery. The fixture is opt-in: a workspace
  that does not carry it is unaffected.

## Migration Plan

No data migration. The change is additive and opt-in:

1. Land the new schemas, models and helpers.
2. Add the fixture files under `tests/fixtures/adr002/`.
3. Add the self-check test that loads the fixtures and asserts
   the identifier routing, the singular/plural split, and the
   required-index rules.
4. Bump `core/__init__.py` version per SemVer (MINOR — new
   capability) and add the `CHANGELOG.md` entry.
5. Update `ARCHITECTURE.md` with a short alignment section
   describing how the SchemaMap data model maps onto ADR-002's
   three pillars and the new naming conventions.

Rollback = revert the merge. No destructive operations are run
on the user's workspace, so rollback is trivial.

## Open Questions

- Should `core.identifier_routing` handle the case where a
  target table has multiple `public_id` columns (composite
  public key)? The current spec assumes a single column per
  kind; revisit only if a concrete fixture demands it.
- Should the `operation_id` policy allow per-module overrides
  (e.g. one module opts out)? The proposal and the spec stop
  at per-system; per-module is a follow-up.
- Should the plural rule grow a small allow-list of legitimate
  singular operative names (`INVOICE`, `EQUIPMENT`)? Out of
  scope for v1; revisit if a real fixture trips on it.
