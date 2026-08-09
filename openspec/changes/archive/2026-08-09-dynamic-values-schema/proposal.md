## Why

The values sidecar is hardcoded to a v1 catalog shape (`code` + `descripcion_<lang>`) enforced in five places (`schemas/values.json`, `core/validation.py`, `core/models.py`, `core/workspace.py`, `ui/values_tab.py`). Seed data for v2 tables such as `cat_gender` (columns `gender_code`, `description_es`, `is_active`) cannot be written without violating the schema, and operational (Reino 1/2) tables cannot carry seed data at all because values are gated to `cat_/lkp_/lut_` names. The root fix is to make the values schema dynamic: rows store whatever columns the table defines, regardless of table type.

## What Changes

- **BREAKING**: `schemas/values.json` becomes an agnostic container: `values` is an array of objects whose keys are the table's own column names. The fixed `code` / `descripcion_<lang>` shape is removed. Static schema can no longer be column-aware, so row-level structural and type validation moves to runtime against the sibling table definition.
- `core.validation.validate_values(data)` gains an optional table-columns parameter: when provided, each row's keys SHALL be a subset of the table's columns, value types SHALL match the column types, and the table's key column (business key / PK) SHALL be present and non-empty.
- `LookupValue` / `LookupValueSet` generalize to store arbitrary column→value rows; the natural key is the table's key column instead of a hardcoded `code`.
- `Workspace.get_values` / `save_values` / `list_values` resolve columns and key column from the sibling table definition and SHALL no longer restrict values to catalog / lookup names — any table type may have a `.values.json` sidecar.
- **BREAKING**: `ui/values_tab.py` grid and form derive columns from the table definition (key column first, then remaining columns) instead of the `profiles/` language codes; the `Values` tab becomes visible for every table in `ui/detail_panel.py`.
- Existing `*.values.json` seed files using the old `code` / `descripcion_<lang>` contract are migrated to the new column-keyed contract.

## Capabilities

### New Capabilities

### Modified Capabilities
- `catalog-lookup-values`: the values sidecar is no longer catalog-only nor `code`-shaped — rows are keyed by the table's own columns, any table type may carry values, and the UI derives columns from the table definition instead of language profiles.

## Impact

- `schemas/values.json` — rewritten as dynamic container.
- `core/validation.py`, `core/models.py`, `core/workspace.py` — values subsystem generalized; `is_lookup_table_name` no longer gates values APIs.
- `ui/values_tab.py`, `ui/detail_panel.py` — grid/form from table columns; tab shown for all tables.
- `tests/test_catalog_values.py` — updated to the new contract.
- **BREAKING**: seed files in `schemamap-insurance-pension-core` (`cat_country.values.json` and the pending `catalog-values-seed` files) must be regenerated to column-keyed rows.
- Downstream `catalog-values-seed` change (insurance core) aligns its seed files to the new dynamic contract.
