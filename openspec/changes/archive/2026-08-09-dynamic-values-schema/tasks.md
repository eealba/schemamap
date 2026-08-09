## 1. Schema and model layer

- [x] 1.1 Rewrite `schemas/values.json` as a generic container: require `system_id`, `module_id`, `table_name`, `values` (array of objects); drop the required `code` and the `descripcion_<lang>` patternProperties from row items
- [x] 1.2 Generalize `LookupValue` in `core/models.py`: store arbitrary column→value `data` dict; make `code` a derived property and replace the `descripcion_`-only parser in `from_dict`/`to_dict` with a passthrough
- [x] 1.3 Add `key_column` to `LookupValueSet`; `codes()`/`by_code()`/`add()`/`remove()` operate on the key column value

## 2. Validation layer

- [x] 2.1 Extend `core.validation.validate_values(data, columns=None, key_column=None)`: with table context, reject row keys not in `columns`, enforce value type vs column type (VARCHAR2→str, BOOLEAN→bool, NUMBER→int/float, DATE→str), require the key column present and non-empty, and enforce key uniqueness
- [x] 2.2 Keep container-only validation when no table context is passed (backwards-compatible call sites)

## 3. Workspace layer

- [x] 3.1 In `core/workspace.py`, resolve key column and columns from the sibling table via `read_table` inside `get_values` / `save_values` / `list_values`
- [x] 3.2 Remove the `is_lookup_table_name` gate from `get_values` / `save_values` / `list_values` and delete the helper and its regex
- [x] 3.3 Update `save_values` duplicate detection to use the resolved key column value

## 4. UI layer

- [x] 4.1 Rework `ui/values_tab.py`: build grid columns as `[key_column] + remaining table columns` from `Workspace.get_table`; render a per-column form field (text/boolean/number); sort by key column ascending
- [x] 4.2 Update `ui/detail_panel.py` to show the `Values` tab for every selected table (remove `is_lookup_table_name` filtering)

## 5. Tests and migration

- [x] 5.1 Update `tests/test_catalog_values.py`: round-trip and CRUD against a table definition with v2 columns; duplicate/unknown-column/missing-key rejection; remove `is_lookup_table_name` tests
- [x] 5.2 Migrate the `cat_pais` / `cat_country.values.json` seed in `schemamap-insurance-pension-core` to the column-keyed contract and verify the self-check test passes
- [x] 5.3 Align the pending `catalog-values-seed` change (insurance core) to write rows keyed by the real table columns
