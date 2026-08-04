## Why

`Workspace.list_tables` treats every `*.json` file in a module directory as a table, with the only exclusions being `queries.json` and `metadata.json`. The lookup-values sidecar files (`<TABLE>.values.json`) introduced for the catalog-lookup-values capability are therefore being indexed as if they were tables, surfacing bogus entries like `cat_pais.values` in the UI. This is a bug: the values sidecar is metadata, not a table, and per the catalog-lookup-values spec it is "read from `mod_country/cat_pais.values.json`" — a sibling, not a table.

## What Changes

- `core/workspace.py` `list_tables` SHALL skip any `*.values.json` file when enumerating tables in a module directory, alongside the existing exclusions for `queries.json` and `metadata.json`.
- A new unit test SHALL cover the exclusion so the regression cannot return.

No public API, schema, or on-disk layout changes. The fix is a one-line guard.

## Capabilities

### New Capabilities

(none)

### Modified Capabilities

(none)

The fix is an implementation-only bug fix; existing specs already state that `*.values.json` is a sibling metadata file, not a table. No requirement changes.

## Impact

- `core/workspace.py` (`list_tables`): add `*.values.json` to the skip list and derive the table name from the stem without the `.values` suffix for any future legitimate case.
- `tests/test_workspace.py`: add a regression test next to `test_list_tables_excludes_queries_and_metadata`.
- Data workspace: the bug currently makes `cat_pais.values` appear as a phantom table. After the fix, the file remains on disk as a values sidecar and is correctly ignored by table listing.
