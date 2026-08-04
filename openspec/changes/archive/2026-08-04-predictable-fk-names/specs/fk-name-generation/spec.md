# fk-name-generation Specification

## Purpose

Define the deterministic, Oracle-compliant FK constraint naming rule and the bulk-regeneration workflow that rewrites every FK in a workspace without touching unrelated files.

## Requirements

### Requirement: Core FK-name generator
The system SHALL provide a `generate_fk_constraint_name(source_table, existing_fks_count)` function in `core/fk_naming.py`. It returns the next FK constraint name for `source_table`, computed as:

```
FK_<SOURCE_TABLE>_<NN>
```

where `<SOURCE_TABLE>` is `source_table` upper-cased, stripped, and truncated to a maximum of 23 characters (with a trailing `_` stripped), and `<NN>` is the 1-based, zero-padded 2-digit positional index `existing_fks_count + 1`. The function SHALL live in core and SHALL NOT import or reference tkinter.

The function SHALL:
1. Raise `ValueError` if `existing_fks_count < 0`.
2. Raise `ValueError` if `source_table` (after `upper().strip()[:23].rstrip("_")`) is empty.
3. Return the formatted name. The result SHALL never exceed 30 characters.

#### Scenario: First FK on a table
- **WHEN** `generate_fk_constraint_name("cliente", 0)` is called
- **THEN** it returns `FK_CLIENTE_01` (12 chars)

#### Scenario: Third FK on a table
- **WHEN** `generate_fk_constraint_name("entidad", 2)` is called
- **THEN** it returns `FK_ENTIDAD_03`

#### Scenario: Source table longer than 23 characters is truncated
- **WHEN** `generate_fk_constraint_name("a" * 25, 0)` is called
- **THEN** it returns `FK_AAAAAAAAAAAAAAAAAAAAAAA_01` (29 chars; the source table is truncated to 23 a's)

#### Scenario: Result fits the Oracle 30-char limit
- **WHEN** the function is called with any valid input
- **THEN** `len(result) <= 30`

#### Scenario: Empty source table is rejected
- **WHEN** `generate_fk_constraint_name("", 0)` is called
- **THEN** it raises `ValueError`

#### Scenario: Pure-underscore source table is rejected
- **WHEN** `generate_fk_constraint_name("___", 0)` is called
- **THEN** it raises `ValueError` (the truncated-and-stripped name is empty)

#### Scenario: Negative count is rejected
- **WHEN** `generate_fk_constraint_name("cliente", -1)` is called
- **THEN** it raises `ValueError`

### Requirement: Generator is deterministic
`generate_fk_constraint_name` SHALL be a pure function: same `(source_table, existing_fks_count)` MUST always return the same string, with no dependency on time, file system, globals, or random sources.

#### Scenario: Repeated calls return the same string
- **WHEN** the function is called twice with identical arguments
- **THEN** both calls return byte-identical strings

### Requirement: Bulk regeneration script rewrites only FK constraint names
The system SHALL provide a CLI script `scripts/regenerate_fk_names.py` that walks a workspace root, reads every `<TABLE>.json` under `<workspace>/<system_id>/<module_id>/`, and rewrites `foreign_keys[*].constraint_name` using `generate_fk_constraint_name`. The script SHALL:
- For each table, iterate its `foreign_keys` array in order and assign `generate_fk_constraint_name(local_table, pos)` for the 0-based position `pos`.
- Write only the table file that actually changed; never rewrite a system file, a queries file, or a values file.
- Print a summary line per changed table and a final count of files touched.
- Be safe to re-run (idempotent): a second run with no edits SHALL change zero files.

#### Scenario: One FK in a table is renamed
- **WHEN** a table named `cliente` has one FK with the legacy name `FK_OLD`
- **THEN** after running the script the file's `foreign_keys[0].constraint_name` equals `FK_CLIENTE_01` and no other field in the file changes

#### Scenario: Multiple FKs on a table are sequentially numbered
- **WHEN** a table named `entidad` has three FKs in its array
- **THEN** after running the script the file's `foreign_keys` array contains `FK_ENTIDAD_01`, `FK_ENTIDAD_02`, `FK_ENTIDAD_03` in that order

#### Scenario: Untouched files are not rewritten
- **WHEN** a table has zero FKs or its FKs already match the algorithm output
- **THEN** the script does not write that file (mtime unchanged, no diff)

#### Scenario: Idempotence on re-run
- **WHEN** the script is run a second time with no manual edits
- **THEN** zero files are rewritten

### Requirement: Reordering reshuffles names (documented behaviour)
Because the index is positional, inserting, deleting, or reordering an entry in a source table's `foreign_keys` array renames every subsequent FK on that table. The script SHALL treat this as expected behaviour: re-running the script after any reordering rewrites the affected table file in a single deterministic pass.

#### Scenario: Reordering renames subsequent FKs
- **WHEN** an operator moves the second FK to the end of the array in `entidad.json`
- **THEN** the next run of the script rewrites `FK_ENTIDAD_02` and `FK_ENTIDAD_03` to swap their numeric suffixes so each FK again has a unique, positionally derived name

### Requirement: Generator has no UI imports
`core/fk_naming.py` SHALL be importable in headless contexts. Importing it SHALL NOT import `tkinter` or any other UI module.

#### Scenario: Headless import works
- **WHEN** `import core.fk_naming` is executed in a process that has not loaded tkinter
- **THEN** the import succeeds
