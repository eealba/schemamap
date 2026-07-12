## 1. Core: Rules engine foundation

- [x] 1.1 Create `core/rules_engine.py` with `RuleType` ABC, `RuleViolation` dataclass, `_RULE_REGISTRY`, `register()` decorator
- [x] 1.2 Implement `validate_rules(rules_config: list, table: TableData, context: RulesContext) -> List[RuleViolation]` entry point
- [x] 1.3 Create `RulesContext` dataclass with `get_table()` for read-only cross-table lookup
- [x] 1.4 Add `Workspace.load_rules()` — reads `rules.json`, parses, validates against known types
- [x] 1.5 Hook rules into `Workspace.save_table()`: after JSON Schema validation, run `validate_rules()`; errors raise `ValueError`, warnings stored in cache + returned on read

## 2. Core: Rule type implementations

- [x] 2.1 `naming_case` rule — validate casing (snake_lower, snake_upper, camel, pascal, upper, lower)
- [x] 2.2 `naming_pattern` rule — arbitrary regex match against target name
- [x] 2.3 `singular` rule — check table_name doesn't end in common plural suffixes
- [x] 2.4 `max_length` rule — validate max character count on name
- [x] 2.5 `kingdom_pk` rule — validate PK name/type/autoincrement based on table_name pattern match
- [x] 2.6 `column_prefix_by_type` rule — validate column names start with prefix when type matches
- [x] 2.7 `column_prefix_by_fk` rule — validate FK columns use prefix when target table matches pattern
- [x] 2.8 `business_sequence_prefix` rule — validate `is_app_sequence: true` columns match regex pattern
- [x] 2.9 `fk_matches_referenced_pk` rule — FK column name must equal referenced PK column name (allow role override)
- [x] 2.10 `self_reference` rule — validate self-FK column names match pattern (e.g. `^id_[a-z]+_padre$`)
- [x] 2.11 `no_mvd` rule — heuristic: flag tables with ≥2 FKs to different entities, none in PK (batch-only)

## 3. Default profiles

- [x] 3.1 Create `profiles/espanol.json` with Spanish conventions (snake_case, singular, reinos, prefijos fecha_/num_/cod_, id|id_tabla PK, autorreferencia _padre)
- [x] 3.2 Create `profiles/english.json` with English conventions (snake_case, singular, entity/lookup kingdoms, num_ prefix for sequences, FK match)

## 4. UI: RulesTab

- [x] 4.1 Create `ui/rules_tab.py` with rule list table (columns: enabled toggle, rule type, target, params preview, severity)
- [x] 4.2 Implement Add Rule form: dropdown for rule type, dynamic params based on selected type's meta, severity selector
- [x] 4.3 Implement Edit Rule: pre-populates form from selected row
- [x] 4.4 Implement Delete Rule: removes row from list
- [x] 4.5 Implement "Save Profile" button writes to workspace `rules.json`
- [x] 4.6 Implement "Load Default Profile" dropdown button with Español/English options
- [x] 4.7 Add RulesTab to `ui/detail_panel.py` Notebook (visible always, not table-dependent)

## 5. UI: Batch validation dialog

- [x] 5.1 Create `ui/validate_dialog.py` with "Validate All Tables" button in RulesTab
- [x] 5.2 Implement batch iteration: walk all systems/modules/tables, run all rules (including cross-table), collect violations
- [x] 5.3 Display results in read-only scrollable text window grouped by table path, with severity icons
- [x] 5.4 Show "All tables pass validation" when no violations

## 6. Tests

- [x] 6.1 Unit tests for each rule type (naming_case, kingdom_pk, column_prefix_by_type, etc.)
- [x] 6.2 Test error vs warning severity behavior
- [x] 6.3 Test rules.json parsing (valid, missing, unknown rule types)
- [x] 6.4 Test save-time validation hook (error blocks write, warning allows)
- [x] 6.5 Test batch validation MVD heuristic
- [x] 6.6 Test profile load (default profiles load correctly)
