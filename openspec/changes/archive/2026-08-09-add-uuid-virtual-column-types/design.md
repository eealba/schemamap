## Context

SchemaMap models database tables as isolated JSON files validated against `schemas/table.json`. Column types are a closed enum shared across three layers: the JSON Schema (`schemas/table.json`), the `ColumnDef` dataclass (`core/models.py`), and the UI type comboboxes (`ui/column_editor.py`, `ui/general_tab.py`). Validation happens twice: a pure JSON-Schema pass (`validate_table`) and a strict-on-write rule pass (`validate_table_rules`) plus workspace save-time checks in `core/workspace.py`.

The identifier model already treats `public_id` as "the single public UUID column", but `UUID` is not a selectable type. Virtual (computed) columns do not exist at all; computed values today must be stored denormalized. This change makes `UUID` a first-class scalar type and introduces `VIRTUAL` columns carrying an opaque SQL `expression`.

## Goals / Non-Goals

**Goals:**
- `UUID` accepted, validated, selectable, and round-tripped like any scalar type.
- `VIRTUAL` type with a stored SQL `expression`, required on virtual columns, forbidden on others.
- Editor UI for entering the expression (multiline, shown only for `VIRTUAL`).
- No behavior change for existing types/files.

**Non-Goals:**
- Parsing, validating, or executing the expression — it is opaque metadata emitted verbatim.
- SQL DDL/DML generation for virtual columns (e.g. `GENERATED ALWAYS AS (...)`) — downstream generators consume the metadata.
- Type-specific rendering of virtual columns in the tree/relations views.
- Making `UUID` the default type or changing identifier behavior.

## Decisions

### D1: Store expression as a plain `expression` string on the column

Add `expression: Optional[str] = None` to `ColumnDef`, serialized as `"expression"` in `to_dict()` (only when set). JSON Schema gains an optional `expression: {"type": "string"}` property on column items.

**Alternatives considered:** nested `virtual: {expression: ...}` object — rejected as over-structured; the single field is flat, matches the existing `check_constraint`/`default_value` pattern, and keeps `additionalProperties: false` simple. Reusing `default_value` — rejected: that field already means "literal default on insert" for DB-generated columns; a virtual expression is a read-time computation with distinct semantics.

### D2: Enforce expression rules in a validation rule, not only the schema

`schemas/table.json` alone cannot express "VIRTUAL requires expression" (JSON Schema has no cross-field dependency with `additionalProperties` handled manually). Add the check to `validate_table_rules` (and the corresponding save path in `core/workspace.py`): a `VIRTUAL` column must have a non-empty `expression`; a non-`VIRTUAL` column must not have one. This mirrors how `is_app_sequence`/role rules are already enforced.

**Alternatives considered:** a JSON-Schema `if/then` (draft-07 supported) — workable for the "require when virtual" direction but the project's hand-rolled validator (`_validate`) does not implement `if`/`then`/`dependentRequired`, so a schema-only solution would silently not fire. Central rule function is the smallest correct fix.

### D3: Editor shows a multiline expression widget only for VIRTUAL

Reuse the existing conditional-visibility pattern in `ui/column_editor.py._on_type()` (like length/precision/timezone). Add a `tk.Text`-based row (height ~4, `wrap=WORD`) with gray hint text `e.g. "CASE WHEN ..."`. `_on_type` enables it only when `t == "VIRTUAL"`; `_load` pre-fills it; `_save` trims and stores it. No new editor file, no tabs.

**Alternatives considered:** a popup dialog to edit the expression — extra navigation for a common field; inline row is consistent with existing editor layout.

### D4: Update both `_TYPES` lists

`ui/column_editor.py._TYPES` and `ui/general_tab.py._TYPES` both gain `"UUID"` and `"VIRTUAL"`. They are separate lists today (the general tab list predates some types); keeping both in sync is the pragmatic choice over a shared constant, but a shared constant is acceptable if a reviewer prefers — both files already import from `core.models`.

### D5: UUID has no type-specific fields

`UUID` behaves like `BOOLEAN`/`CLOB`: no length/precision/scale/timezone/expression, no autoincrement/app-sequence implications. Only nullable + hidden + role apply. `_on_type` needs no new branch for `UUID` (it falls into the "everything disabled" case).

## Risks / Trade-offs

- [Expression field silently dropped on old readers] → old `ColumnDef.from_dict` tolerated extra JSON keys before `additionalProperties:false` became strict; after this change the schema enforces the field, and both `from_dict` and `to_dict` are updated together, so round-trip is safe.
- [Workspace save path validates before rule exists] → add the expression rule to the same function used by `save_table`; covered by unit tests so a missed path surfaces.
- [Two `_TYPES` lists drift] → low risk; both are trivial literals and this change updates both. A later refactor may unify them.
- [Expression is free text, typos uncaught] → intentional; SchemaMap is metadata-agnostic. Downstream generators validate SQL. No mitigation inside the tool.

## Migration Plan

No migration. The schema enum only gains values, the new `expression` field is optional, and existing files without `expression` remain valid. Old files with a `VIRTUAL` column (none exist yet) would fail the new rule and be rejected on next save — expected.

## Open Questions

- Should the tree or columns grid display virtual columns distinctly (e.g. icon/label)? Not required by this change; deferred.
- Should `UUID` imply a default unique constraint or index? No — identifier rules already govern that; keep `UUID` as a plain scalar.
