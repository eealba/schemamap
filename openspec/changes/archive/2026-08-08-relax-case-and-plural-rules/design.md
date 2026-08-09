## Context

The previous change (`adr-002-architecture-alignment`, v0.8.0)
introduced four case/plural/word-count rules in
`core/validation.py::validate_table_rules` and the corresponding
requirements in `openspec/specs/identifier-strategy/spec.md`.
The user has since decided that those rules are workspace
concerns, not tool concerns: the workspace
(`schemamap-insurance-pension-core`) documents them in
`CONVENCIONES_NOMENCLATURA.md`, and SchemaMap should remain
agnostic so it can host any convention (English, Spanish,
uppercase, lowercase, plural, singular) the workspace chooses.

The implementation has already been relaxed in this branch.
This change only updates the spec to match the new
implementation.

## Goals / Non-Goals

**Goals:**
- Align `openspec/specs/identifier-strategy/spec.md` with the
  relaxed behaviour already in `core/validation.py`.
- Make the spec clear that SchemaMap enforces only the
  structural invariants of the identifier model; case, plural,
  and naming are workspace concerns.

**Non-Goals:**
- No new capability, no new validation rules, no changes to
  fixtures or tests. Those are already in place in this
  branch.

## Decisions

### 1. Drop the 4 convention requirements, keep the 5 invariants
The previous spec had 9 requirements. The first 4 (English +
ASCII, operative plural / catalog singular, word-count,
naming convention `<TABLE>_ID` / `<TABLE>_UUID`) are workspace
conventions; they are removed. The remaining 5
(`identifiers` block well-formed, column `role` enum, internal_id
in primary_key, public_id covered by an index, business_key
covered by a unique index) are structural invariants of the
identifier model; they stay and are re-grouped under a "SchemaMap
is agnostic..." header for clarity.

**Alternative considered:** keep the old requirements and mark
them as "not enforced, workspace concern". Rejected: the spec
is normative, and a requirement that is not enforced is
misleading. Removing is cleaner.

### 2. Spec wording makes the agnosticism explicit
The new top requirement says: "SchemaMap SHALL NOT enforce
case, plural form, word-count limits, or naming conventions".
That is the single sentence that captures the change. Every
old scenario that asserted a rejection is replaced with one
that asserts acceptance.

## Risks / Trade-offs

- **The change is documentation-only** but it can be
  surprising: a reader who followed v0.8.0 will see
  requirements disappear. The CHANGELOG entry for v0.9.0 must
  call this out explicitly.
- **Future regressions** (someone re-adding the rules to
  `validate_table_rules`) are caught by the existing test
  suite: `tests/test_adr002_alignment.py` already exercises
  lowercase + snake_case names and would fail if the rules
  came back.

## Migration Plan

1. Land this change together with the implementation change
   (single PR).
2. Bump version to 0.9.0 (per AGENTS.md §6, this is a
   behaviour change).
3. Update CHANGELOG and ARCHITECTURE with a note that
   SchemaMap is now case-agnostic and plural-agnostic.

Rollback = revert the PR. The relaxed rules are additive
(more permissive), so reverting returns to the stricter
behaviour.

## Open Questions

- Should the spec also document the helper API
  (`core.identifier_routing.resolve_fk_target_column`) as a
  separate requirement? Out of scope for this change; that
  spec is owned by `table-relations-core`.
