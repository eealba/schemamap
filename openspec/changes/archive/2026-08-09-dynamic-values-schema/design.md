## Context

The values sidecar (`<TABLE_NAME>.values.json`) was built for the v1 catalog contract: rows are `{ "code": ..., "descripcion_<lang>": ... }`. That shape is hardcoded in five places: `schemas/values.json` (JSON Schema, `additionalProperties: false`), `core/validation.py` (`validate_values`), `core/models.py` (`LookupValue.from_dict` rejects any key not starting with `descripcion_`), `core/workspace.py` (`get_values`/`save_values`/`list_values` gated by `is_lookup_table_name`), and `ui/values_tab.py` (grid built from `profiles/*.json` language codes).

The v2 data workspace defines catalogs whose columns follow the table's real schema (`gender_code`, `description_es`, `is_active`, …). A `cat_gender.values.json` written with v2 column names is rejected today. The fix: make the values subsystem table-aware and dynamic instead of per-language catalog-shaped.

## Goals / Non-Goals

**Goals:**
- `schemas/values.json` becomes an agnostic container; row keys come from the table's own columns.
- Column-aware validation happens at runtime against the sibling table definition.
- Any table type (Reino 1/2/3) can carry a values sidecar.
- UI grid/form derive from the table definition, not language profiles.
- Keep the sibling-file naming, atomic write, and file isolation guarantees.

**Non-Goals:**
- No UI redesign of the tab layout; only column derivation changes.
- No changes to table JSON structure, rules engine, or query handling.
- No new dependencies.

## Decisions

- **Schema container `schemas/values.json` stays static but becomes generic**: `values` is an array of objects with no fixed properties (`additionalProperties: true`, no `required` on items). Column/key/type enforcement cannot be expressed in a static JSON Schema because the table is dynamic — it moves to runtime validation. The file still validates the container shape (identity fields present, `values` is an array of objects).
- **`validate_values(data, columns=None, key_column=None)`**: when table context is provided, check (a) every row key ∈ `columns[].name`, (b) value type matches the column type for each key *actually present* (`VARCHAR2`→str, `BOOLEAN`→bool, `NUMBER`→int/float, DATE→str), (c) key column present & non-empty, (d) key uniqueness. Rows are **not** required to include every column — a partial row (key + a few columns) is valid. Without table context (legacy call sites) it degrades to container-only validation.
- **Key column resolution**: `identifiers.business_key.code` if present, else first entry of `primary_key`. This is the row's natural key (replaces the hardcoded `code`). Determined once in `Workspace` via `read_table`.
- **`LookupValue` generalised**: `code` becomes a derived property reading `data[key_column]`; `descriptions` is replaced by a generic `data` dict (`LookupValue.from_dict`/`to_dict` become passthroughs). Class names stay (`LookupValue`/`LookupValueSet`) to minimise churn, but they now model arbitrary rows. `LookupValueSet` gains `key_column`.
- **Drop `is_lookup_table_name` gating**: `get_values`/`save_values`/`list_values` no longer filter by the `lkp_/lut_/cat_` pattern; the helper and its tests are removed. `save_values` resolves the key column from the sibling table and uses it for duplicate detection.
- **UI derives columns from table**: `ValuesTab.show_table` fetches the table definition via `Workspace.get_table`, builds grid columns `[key_column] + remaining column names`, and renders a form field per column (StringVar for str/DATE, BooleanVar for BOOLEAN, IntVar for NUMBER). `detail_panel.py` shows the tab for every table.
- **Migration of existing seed files**: the `cat_country.values.json` seed (and the pending `catalog-values-seed` files in insurance core) are rewritten so row keys match the v2 columns. A one-shot helper script (modelled on `scripts/seed_iso3166.py`) can remap `descripcion_<lang>` → `description_<lang>` during implementation; the data workspace lives in a separate repo, so migration is coordinated with that repo's change.

## Risks / Trade-offs

- [Static schema can't express per-table constraints] → Runtime column validation against the sibling table is the enforcement point; unit tests cover the main type/key cases.
- [`LookupValue.code` becomes dependent on `key_column`] → Keep `code` as a property only when the set has `key_column`; UI always populates it from the table. Store `key_column` in the set, not per row.
- [BREAKING format change orphans the existing `cat_pais` seed] → Migration step rewrites seed files; `cat_pais` self-check test (`tests/test_catalog_values.py`) is updated to the new row shape.
- [UI forms grow/shrink per table] → Form is built dynamically at `show_table`; acceptable for schema sizes here.
- [Type coercion mismatch (e.g. NUMBER stored as string)] → Validation enforces the column type at save time; `BOOLEAN`/`NUMBER` JSON-native values are preserved on round-trip.
