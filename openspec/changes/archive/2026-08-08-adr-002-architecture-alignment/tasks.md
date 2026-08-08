## 1. Schema and models

- [x] 1.1 Extend `schemas/table.json` with optional `identifiers` block (`internal_id`, `public_id`, `business_key` as object) and per-column `role` enum (`internal_id`, `public_id`, `business_key`).
- [x] 1.2 Extend `core.models.ColumnDef` with optional `role` field; round-trip via `from_dict`/`to_dict` and omit when unset.
- [x] 1.3 Extend `core.models.TableData` with optional `identifiers` dict; round-trip via `from_dict`/`to_dict` and omit when unset.
- [x] 1.4 Extend `core.models.TableInfo` with optional `identifiers` dict so the navigation grid can surface the strategy without opening the full editor.
- [x] 1.5 Extend `core.models.RelationEdge` with `resolved_target_column: Optional[str]` and `matched_identifier_kind: Optional[str]`, both defaulting to `None`.
- [x] 1.6 Add `OperationIdPolicy` dataclass to `core.models` with `propagation_header` (default `"X-Operation-Id"`) and `required` (default `False`).

## 2. Core helpers

- [x] 2.1 Add `core/identifier_routing.py` with `resolve_fk_target_column(target_table, declared_target_columns)` implementing the public-id-then-business-key-then-first rule. No tkinter import.
- [x] 2.2 Re-export the helper from `core/__init__.py`.
- [x] 2.3 In `core.workspace.get_relations`, populate the new `RelationEdge` fields by calling `resolve_fk_target_column` for each edge.
- [x] 2.4 In `core.workspace`, load the `operation_id` policy from `systems.json` first, then override with per-system `metadata.json` when present, and expose a `get_operation_id_policy(system_id)` accessor.

## 3. Validation

- [x] 3.1 In `core.validation`, reject non-ASCII or non-`[A-Z0-9_]+` table names and column names on `save_table` (strict-on-write); load lenientes en lectura.
- [x] 3.2 In `core.validation`, reject operative table names not ending in `S` and catalog names (`CAT_`/`LKP_`/`LUT_`) not in singular.
- [x] 3.3 In `core.validation`, reject table names with more than 2 words after stripping the catalog prefix, and column names with more than 3 words.
- [x] 3.4 In `core.validation`, reject unknown `identifiers` keys, invalid `role` values, and `audit_*` roles.
- [x] 3.5 In `core.validation`, reject a column with `role: "internal_id"` whose name is not in `primary_key` or whose name does not match `<TABLE>_ID` (case-insensitive).
- [x] 3.6 In `core.validation`, reject a column with `role: "public_id"` whose name does not match `<TABLE>_UUID` (case-insensitive).
- [x] 3.7 In `core.validation`, reject a `business_key` object that lists the same column under two different semantic names.
- [x] 3.8 In `core.validation`, reject a table whose declared `public_id` is not covered by any index in its `indexes` array.
- [x] 3.9 In `core.validation`, reject a table whose declared `business_key` columns are not covered by a unique index whose column list, in order, exactly matches the union of the `business_key` values.

## 3b. Existing-test migration (clean-up)

The new strict-on-write rules broke 9 existing tests that used
Spanish table / column names and singular operative names. Per
the user decision in the change conversation, the rules are
**kept global** and the existing test fixtures were migrated
in place to ADR-002-compliant names (`ENTIDAD` → `ENTITIES`,
`CAT_PAIS` → `CAT_COUNTRY`, `customers` → `CUSTOMERS`, `id` →
`ID`, etc.). One pre-existing test failure in
`test_fk_edit_cancel` was identified as unrelated to this change
and left as-is.

- [x] 3b.1 Rename `ENTIDAD` → `ENTITIES`, `CAT_PAIS` → `CAT_COUNTRY`, `CAT_TIPO_ENTIDAD` → `CAT_ENTITY_TYPE` in `tests/test_table_relations.py` and `tests/test_module_relations.py`.
- [x] 3b.2 Rename `INVOICE` → `INVOICES`, `INVENTORY` → `INVENTORIES`, `customers` → `CUSTOMERS`, `orders` → `ORDERS`, `customer_id` → `CUSTOMER_ID`, `customer_data` → `CUSTOMERS`, `empty_pk` → `EMPTY_PKS`, `id` → `ID` etc. in `tests/test_rules_engine.py`, `tests/test_workspace.py`, `tests/test_table_relations.py`.
- [x] 3b.3 Revert intentional non-ADR-002 names in `TestNamingCase` (the rules-engine casing tests must keep using mixed-case names to test the engine itself; `validate_rules` does not call the new ADR-002 validators, so those tests are unaffected).
- [x] 3b.4 Make `TestGridFilterLogic` use the `ENTIDAD` filter again (the table rows stay in Spanish, only the test query is reverted to the correct case-insensitive match).
- [x] 3b.5 Fix the regex patterns in `TestFKMatchesReferencedPK` and `TestColumnPrefixByFK` that hard-coded `^customers$` and `^customer` to use uppercase to match the renamed tables.

## 4. Fixture and self-check test

- [x] 4.1 Add `tests/fixtures/adr002/insurance_system/systems.json` with one system, two modules (`mod_entities`, `mod_policies`, `mod_catalogs`) and the `operation_id` policy at workspace level.
- [x] 4.2 Add `tests/fixtures/adr002/insurance_system/insurance_system/metadata.json` declaring the per-system `operation_id` override.
- [x] 4.3 Add `tests/fixtures/adr002/insurance_system/insurance_system/mod_entities/ENTITIES.json` with the triple-ID `identifiers` block, `ENTITIES_ID` in `primary_key`, `ENTITIES_UUID` covered by a non-unique index, and a unique index on `ENTITIES_CODE`.
- [x] 4.4 Add `tests/fixtures/adr002/insurance_system/insurance_system/mod_policies/POLICIES.json` with two business keys (`policy -> POLICY_NUMBER`, `certificate -> CERTIFICATE_NUMBER`) and a unique composite index covering both in order.
- [x] 4.5 Add `tests/fixtures/adr002/insurance_system/insurance_system/mod_entities/ENTITY_ROLES.json` with an FK to `ENTITIES` whose `target_columns` include both `ENTITIES_UUID` and `ENTITIES_CODE`.
- [x] 4.6 Add `tests/fixtures/adr002/insurance_system/insurance_system/mod_policies/POLICY_PARTICIPANTS.json` with an FK to `ENTITIES` (cross-module) and a composite FK to `POLICIES` whose `target_columns` declare `POLICY_NUMBER` and `CERTIFICATE_NUMBER`.
- [x] 4.7 Add `tests/fixtures/adr002/insurance_system/insurance_system/mod_catalogs/CAT_COUNTRY.json` with `CAT_` prefix, singular form, `internal_id` and a single alphanumerical business key, and a unique index on `COUNTRY_CODE`.
- [x] 4.8 Add `tests/test_adr002_alignment.py` (no framework) that loads the five fixture tables, validates them, and asserts (a) the relations API returns the expected `resolved_target_column` and `matched_identifier_kind` for each FK edge, (b) the singular/plural rule is respected, and (c) each required index is present.

## 5. UI surface

- [x] 5.1 In the relations view, render the resolved target column and identifier kind next to each FK (e.g. `-> public_id ENTITIES_UUID`). No new notebook tab.

## 6. Versioning and docs

- [x] 6.1 Bump `__version__` in `core/__init__.py` to `0.8.0` (MINOR — new capability).
- [x] 6.2 Add a top-level `## [0.8.0] - YYYY-MM-DD` entry in `CHANGELOG.md` with **Added** bullets summarising the identifier block, the new roles, the naming and word-count rules, the required indexes, the routing helper, the operation-id policy, and the new fixtures.
- [x] 6.3 Add a short section to `ARCHITECTURE.md` mapping the SchemaMap data model to ADR-002's three pillars (Party Pattern, identifier strategy, saga traceability) and the English / plural / naming conventions.
