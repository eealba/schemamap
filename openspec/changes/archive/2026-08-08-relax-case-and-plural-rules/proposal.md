## Why

The `identifier-strategy` spec (archived as part of
`adr-002-architecture-alignment`, v0.8.0) describes SchemaMap as
a tool that enforces English + uppercase ASCII, operative
plural / catalog singular, and word-count limits on table and
column names. The implementation (v0.8.0) followed the spec.
Since then, the workspace consuming SchemaMap has decided that
those four rules are workspace concerns, not tool concerns, and
should live in the workspace's own `CONVENCIONES_NOMENCLATURA.md`
rather than be enforced by the tool. The implementation in
`core/validation.py::validate_table_rules` has already been
relaxed in this branch. This change updates the spec to match:
SchemaMap is now case-agnostic and plural-agnostic; it enforces
only the structural invariants of the identifier model.

## What Changes

- **MODIFIED**: `openspec/specs/identifier-strategy/spec.md`
  removes the four requirements that encoded case, plural, and
  word-count rules. The five requirements that encode the
  structural invariants (identifiers block well-formed, column
  role enum, internal_id in primary_key, public_id covered by
  an index, business_key covered by a unique index) stay.
- The new behaviour is documented as: "SchemaMap is agnostic
  to case, plural form, and naming convention. Those are
  workspace concerns. The tool enforces only the structural
  invariants of the identifier model."

No new capability, no breaking change to the JSON contract.
Existing tests that used uppercase or English-only names keep
working; new tests with lowercase or non-English names now also
work.

## Capabilities

### Modified Capabilities
- `identifier-strategy`: remove case, plural, and word-count
  requirements; the remaining requirements describe the
  structural invariants only.

## Impact

- `openspec/specs/identifier-strategy/spec.md` — 4 requirements
  removed, scenarios reworded, the 5 invariant requirements
  re-grouped under a new "Structural invariants" header.
- `core/validation.py::validate_table_rules` — already relaxed
  in this branch; nothing more to do.
- `tests/fixtures/adr002/` — already migrated to lowercase
  snake_case; nothing more to do.
- `tests/test_adr002_alignment.py` — already updated; nothing
  more to do.
