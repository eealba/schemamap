## 1. Skip lookup-values sidecars in table discovery

- [x] 1.1 In `core/workspace.py`, in `list_tables`, extend the skip guard to ignore any entry whose name ends with `.values.json` (alongside the existing `queries.json` / `metadata.json` exact-name exclusions). The check goes before `table_name = entry.name[:-5]` so the sidecar stem never reaches the cache key or the returned `TableInfo`.

- [x] 1.2 Add `test_list_tables_excludes_values_sidecars` to `tests/test_workspace.py`, in `TestWorkspaceDiscovery`, immediately after `test_list_tables_excludes_queries_and_metadata`. It saves a regular `CUSTOMERS.json` table plus a sibling `cat_pais.values.json` (using a `_valid_values_payload`-shaped dict or a minimal valid `values.json` body) and asserts the returned list contains only `CUSTOMERS`, not `cat_pais.values`.

- [x] 1.3 Run `python -m unittest tests.test_workspace -v` and `python -m unittest tests.test_catalog_values -v` from the repo root; both pass and the new test fails without the guard in 1.1.
