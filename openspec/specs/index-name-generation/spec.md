# index-name-generation Specification

## Purpose

Define the deterministic, Oracle-compliant index naming rule and the bulk-regeneration workflow that rewrites every index in a workspace without touching unrelated files. The index rule mirrors the FK rule: `IX_<TABLE>_<NN>` instead of `FK_<TABLE>_<NN>`.

## Requirements

### Requirement: Core index-name generator
The system SHALL provide a `generate_index_name(source_table, existing_indexes_count)` function in `core/fk_naming.py`. It returns the next index name for `source_table`, computed as:

```
IX_<SOURCE_TABLE>_<NN>
```

where `<SOURCE_TABLE>` is `source_table` upper-cased, stripped, and truncated to a maximum of 23 characters (with a trailing `_` stripped), and `<NN>` is the 1-based, zero-padded 2-digit positional index `existing_indexes_count + 1`. The function SHALL live in core and SHALL NOT import or reference tkinter. The result SHALL never exceed 30 characters.

#### Scenario: First index on a table
- **WHEN** `generate_index_name("cliente", 0)` is called
- **THEN** it returns `IX_CLIENTE_01`

#### Scenario: Source table longer than 23 characters is truncated
- **WHEN** `generate_index_name("a" * 25, 0)` is called
- **THEN** it returns `IX_AAAAAAAAAAAAAAAAAAAAAAA_01` (29 chars; the source table is truncated to 23 a's)

#### Scenario: Result fits the Oracle 30-char limit
- **WHEN** the function is called with any valid input
- **THEN** `len(result) <= 30`

#### Scenario: Empty source table is rejected
- **WHEN** `generate_index_name("", 0)` is called
- **THEN** it raises `ValueError`

#### Scenario: Negative count is rejected
- **WHEN** `generate_index_name("cliente", -1)` is called
- **THEN** it raises `ValueError`

### Requirement: Generator is deterministic
`generate_index_name` SHALL be a pure function: same `(source_table, existing_indexes_count)` MUST always return the same string, with no dependency on time, file system, globals, or random sources.

#### Scenario: Repeated calls return the same string
- **WHEN** the function is called twice with identical arguments
- **THEN** both calls return byte-identical strings

### Requirement: Index editor auto-fills the next free name
`ui.keys_tab.IndexEditor` SHALL, when opened without a `prefill`, set the Index Name field to `core.fk_naming.generate_index_name(source_table, index)` where `index` is the 0-based array position the new index will occupy. The Index Name field SHALL be editable.

#### Scenario: First index on a fresh table
- **WHEN** the user clicks "Add Index" on a table with no indexes
- **THEN** the Index Name field shows `IX_<TABLE>_01` and has focus with the value pre-selected

### Requirement: Index editor accepts the target index position
`IndexEditor.__init__` SHALL accept a required `source_table` and `index` argument, plus an optional `existing_names` list used to reject duplicates on save. `ui.keys_tab._add_index` passes `(td.table_name, len(td.indexes))` and the current `td.indexes` names. `ui.keys_tab._edit_index` passes `(td.table_name, idx, prefill=...)` plus the current index names excluding the one being edited.

#### Scenario: Add path uses the next free slot
- **WHEN** the index editor is opened to add the 4th index on a table with 3 existing indexes
- **THEN** the Index Name field shows `IX_<TABLE>_04`

#### Scenario: Edit path uses the existing slot
- **WHEN** the index editor is opened on the 2nd index of a 3-index table
- **THEN** the Index Name field shows the existing `index_name` and a save with a different name replaces it at the same slot

### Requirement: Index save validates the name
`_save` SHALL require a non-empty Index Name after strip. It SHALL also reject the save when the name already exists on another index in the same source table, surfacing an `Error` with the offending name.

#### Scenario: Empty name is rejected
- **WHEN** the user clears the Index Name field and clicks Save
- **THEN** an "Index name required." error is shown and the dialog stays open

#### Scenario: Duplicate name in the same table is rejected
- **WHEN** the user types the name of an existing index on the same table and clicks Save
- **THEN** an "An index named 'X' already exists on this table." error is shown and the dialog stays open

### Requirement: Index column validation is unchanged
`_save` SHALL keep the existing column-list validation: at least one column must be present in the right list before save is allowed.

#### Scenario: Empty index column list is rejected
- **WHEN** the user clicks Save with no columns in the right list
- **THEN** an "Add at least one column." error is shown and the dialog stays open

### Requirement: Bulk regeneration script rewrites only index names
The system SHALL provide a CLI script `scripts/regenerate_index_names.py` that walks a workspace root, reads every `<TABLE>.json` under `<workspace>/<system_id>/<module_id>/`, and rewrites `indexes[*].index_name` using `generate_index_name`. The script SHALL:
- For each table, iterate its `indexes` array in order and assign `generate_index_name(local_table, pos)` for the 0-based position `pos`.
- Write only the table file that actually changed; never rewrite a system file, a queries file, or a values file.
- Print a summary line per changed table and a final count of files touched.
- Be safe to re-run (idempotent): a second run with no edits SHALL change zero files.

#### Scenario: First index in a table is renamed
- **WHEN** a table named `cliente` has one index with the legacy name `IDX_OLD`
- **THEN** after running the script the file's `indexes[0].index_name` equals `IX_CLIENTE_01`

#### Scenario: Multiple indexes on a table are sequentially numbered
- **WHEN** a table named `entidad` has three indexes
- **THEN** after running the script the file's `indexes` array contains `IX_ENTIDAD_01`, `IX_ENTIDAD_02`, `IX_ENTIDAD_03` in that order

#### Scenario: Untouched files are not rewritten
- **WHEN** a table has zero indexes or its indexes already match the algorithm output
- **THEN** the script does not write that file (mtime unchanged, no diff)

#### Scenario: Idempotence on re-run
- **WHEN** the script is run a second time with no manual edits
- **THEN** zero files are rewritten

### Requirement: Reordering reshuffles index names (documented behaviour)
Because the index counter is positional, inserting, deleting, or reordering an entry in a source table's `indexes` array renames every subsequent index on that table. The script SHALL treat this as expected behaviour: re-running the script after any reordering rewrites the affected table file in a single deterministic pass.

#### Scenario: Reordering renames subsequent indexes
- **WHEN** an operator moves the second index to the end of the array in `entidad.json`
- **THEN** the next run of the script rewrites `IX_ENTIDAD_02` and `IX_ENTIDAD_03` to swap their numeric suffixes so each index again has a unique, positionally derived name

### Requirement: Generator has no UI imports
`core/fk_naming.py` SHALL be importable in headless contexts. Importing it SHALL NOT import `tkinter` or any other UI module.

#### Scenario: Headless import works
- **WHEN** `import core.fk_naming` is executed in a process that has not loaded tkinter
- **THEN** the import succeeds
