## Context

`Workspace.list_tables` in `core/workspace.py:305-341` enumerates tables in a module directory by scanning for `*.json` files. The current skip list contains only `queries.json` and `metadata.json` (line 316). After the catalog-lookup-values feature shipped (archive `2026-08-04-catalog-lookup-values-tab`), every catalog table now has a sibling `<TABLE>.values.json` sidecar carrying its lookup rows. Because that sidecar is also a JSON file, the scanner picks it up and produces a phantom table whose name is the file stem, e.g. `cat_pais.values` instead of `cat_pais`.

The values sidecar format and storage convention are already defined by the `catalog-lookup-values` spec (`openspec/specs/catalog-lookup-values/spec.md`) and the `table-kingdom` spec (`openspec/specs/table-kingdom/spec.md`): the file is a sibling, not a table. The bug is a missing guard in the discovery code, not a missing spec.

## Goals / Non-Goals

**Goals:**
- Make `list_tables` ignore every `*.values.json` file in a module directory, regardless of case.
- Keep the on-disk layout unchanged: values sidecars remain siblings of their owning table file.
- Add a regression test that fails without the fix and passes with it.

**Non-Goals:**
- Changing the values file naming convention.
- Renaming, moving, or deleting any existing sidecar file in the data workspace.
- Touching the values read/write code paths (already correct per spec).
- Touching any other list/discovery method (`list_modules`, `list_systems`).

## Decisions

### D1. Skip by suffix, not by exact filename

The current guard uses an exact-name tuple `("queries.json", "metadata.json")`. A `*.values.json` file is not a fixed name — it is a pattern `<TABLE>.values.json`. Extend the guard to also skip any entry whose name ends with `.values.json` before deriving the table name from the stem.

```python
if entry.name in ("queries.json", "metadata.json"):
    continue
if entry.name.endswith(".values.json"):
    continue
```

Rationale: the suffix check is the natural mirror of the file-naming rule defined by the catalog-lookup-values spec. It is robust to any number of catalog tables and to future systems without needing to maintain a list of known values filenames.

Alternative considered: maintain a per-module registry of sidecar filenames (e.g. read `systems.json` to know which modules have catalogs). Rejected — overkill for a file-glob problem and creates a new source of truth to keep in sync.

Alternative considered: rename sidecar files to use a different directory (e.g. `values/<TABLE>.json`). Rejected — the on-disk layout is already speced and shipping in a real workspace (`schemamap-insurance-pension-core`); renaming would be a breaking migration.

### D2. Keep `table_name = entry.name[:-5]`

The stem is still `<file>.json`'s prefix once `.values.json` is filtered out. No change to derivation logic. The `cat_pais.values` stem never reaches the cache key, so no existing test for the values sidecar path (`test_catalog_values.py`) is affected.

### D3. Test mirrors `test_list_tables_excludes_queries_and_metadata`

Add `test_list_tables_excludes_values_sidecars` in `tests/test_workspace.py` that drops a `cat_pais.values.json` file next to a regular `CUSTOMERS.json` and asserts `list_tables` returns only `CUSTOMERS`. Same shape, same setUp, keeps the regression obvious to future readers.

## Risks / Trade-offs

- [Risk] A user might name a real table `something.values` (ending in the literal substring `.values`). → Mitigation: the guard only skips when the suffix is exactly `.values.json`, so a table named `daily_values.json` is also skipped — that is intentional and correct: no table file should be named with the sidecar suffix, and the spec already reserves the suffix for lookup values. If a real catalog table is ever misnamed this way it is a data-workspace bug to fix at the source, not a discovery problem to work around.
- [Risk] Suffix check is case-sensitive on filesystems that preserve case. → Mitigation: the on-disk format is JSON; Python's `str.endswith` is case-sensitive. The seeder (`scripts/seed_iso3166.py`) and `_values_path` both write lowercase `.values.json`. Workspace convention is lowercase. If a system ever produces `Foo.VALUES.json` it would not be skipped — acceptable, treat as data-workspace bug.
- [Risk] Existing workspace data may already contain phantom `cat_pais.values` table entries in any user-edited `systems.json` or per-table metadata. → Mitigation: this change only affects what `list_tables` returns. The phantom entry, if any, is a side effect of the bug already in the data; it cannot be created by this fix. No migration needed.

## Migration Plan

None. Pure code fix; no schema, file layout, or data migration. The on-disk state in `schemamap-insurance-pension-core` already has `cat_pais.values.json` as a sidecar (correct per spec); the fix just stops treating it as a table.

Rollback: revert the single guard change in `core/workspace.py:list_tables`. No other code or data state changes.

## Open Questions

None.
