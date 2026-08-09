## Why

SchemaMap currently only allows relational column types (CHAR, VARCHAR2, NUMBER, DATE, TIMESTAMP, CLOB, BLOB, BOOLEAN, ...). Users need to model two common schema shapes that these types cannot represent:

1. **UUID** columns — the natural type for `public_id` identifier columns already supported by the identifier model, but not selectable as a column type.
2. **Virtual** columns — computed columns that derive their value from an SQL expression at read time (e.g. a full-name expression that concatenates `name`, `first_surname`, and `second_surname` depending on `entity_type_code`). Without them, computed values must be denormalized into stored columns.

## What Changes

- Add `UUID` as a new supported column type. It behaves like other scalar types: valid in `schemas/table.json`, selectable in the column editor, and preserved through `ColumnDef` round-trip.
- Add `VIRTUAL` as a new supported column type. A virtual column carries a required SQL `expression` (stored as `expression` on the column). The expression SHALL NOT be parsed or executed by SchemaMap — it is stored as opaque metadata and emitted as-is by generators/consumers.
- The column editor gains UI for the virtual column expression: a multiline field shown only when `VIRTUAL` is selected, and hidden otherwise.
- Validation rejects a `VIRTUAL` column without a non-empty `expression`, and rejects `expression` on non-virtual columns.
- Existing types, files, and round-trip behavior remain unchanged. No **BREAKING** changes.

## Capabilities

### New Capabilities
- `uuid-column-type`: UUID as a first-class selectable column type (schema, model, editor, validation).
- `virtual-column-type`: VIRTUAL column type with an opaque SQL `expression` stored in column metadata and surfaced in the editor.

### Modified Capabilities
- None.

## Impact

- `schemas/table.json` — `type` enum gains `UUID` and `VIRTUAL`; column object gains optional `expression`.
- `core/models.py` — `ColumnDef` gains `expression` field; `from_dict`/`to_dict` updated.
- `core/validation.py` — rule: `VIRTUAL` requires non-empty `expression`; non-virtual columns must not carry `expression`.
- `ui/column_editor.py` — `_TYPES` list and expression editor widget.
- `ui/general_tab.py` — `_TYPES` list if reused for display.
- `ARCHITECTURE.md` — documented type enum.
- `tests/test_validation.py` and column model round-trip tests — new cases for `UUID` and `VIRTUAL`.
