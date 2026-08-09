## 1. Core model

- [x] 1.1 Add `expression: Optional[str] = None` field to `ColumnDef` in `core/models.py`
- [x] 1.2 Update `ColumnDef.from_dict` to read `expression` from the column dict
- [x] 1.3 Update `ColumnDef.to_dict` to emit `expression` when set

## 2. JSON Schema

- [x] 2.1 Add `"UUID"` and `"VIRTUAL"` to the `type` enum in `schemas/table.json`
- [x] 2.2 Add optional `"expression": {"type": "string"}` property to the column object in `schemas/table.json`

## 3. Validation rules

- [x] 3.1 Add rule in `validate_table_rules` (core/validation.py): `VIRTUAL` column with missing, empty, or whitespace-only `expression` is rejected
- [x] 3.2 Add rule in `validate_table_rules`: non-`VIRTUAL` column carrying an `expression` is rejected
- [x] 3.3 Confirm `core/workspace.save_table` calls the updated `validate_table_rules` so both new rules fire on save

## 4. Column editor UI

- [x] 4.1 Add `"UUID"` and `"VIRTUAL"` to `_TYPES` in `ui/column_editor.py`
- [x] 4.2 Add multiline expression input row (tk.Text, height ~4, wrap WORD) with gray hint text for `VIRTUAL`
- [x] 4.3 In `_on_type`, enable the expression input only when `VIRTUAL` is selected; hide/disable otherwise
- [x] 4.4 In `_load`, pre-fill the expression input from `col.expression`
- [x] 4.5 In `_save`, trim and store the expression for `VIRTUAL` columns; clear it for other types
- [x] 4.6 Add `"UUID"` and `"VIRTUAL"` to `_TYPES` in `ui/general_tab.py` to keep lists in sync

## 5. Documentation

- [x] 5.1 Update the documented type enum in `ARCHITECTURE.md` to include `UUID` and `VIRTUAL` (and the `expression` field)

## 6. Tests

- [x] 6.1 `tests/test_validation.py`: add `UUID` and `VIRTUAL` (with expression) to valid-type coverage
- [x] 6.2 `tests/test_validation.py`: `VIRTUAL` without expression rejected; empty/whitespace expression rejected; `expression` on `VARCHAR2` rejected
- [x] 6.3 Add round-trip test: `ColumnDef` with `expression` preserves value through `from_dict`/`to_dict`

## 7. Verify

- [x] 7.1 Run the full test suite (e.g. `python -m unittest discover tests`) and confirm all pass
