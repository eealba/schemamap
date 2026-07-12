## Why

SchemaMap validates structural JSON Schema but has no way to enforce semantic naming conventions or architectural rules per workspace. Teams define DB naming standards (snake_case, PK patterns, column prefixes, kingdom classification) but the app can't validate them. Add a configurable rules engine per workspace so each team defines its conventions once and gets enforcement at save time.

## What Changes

- **New file: `rules.json`** per workspace (optional, adjacent to `systems.json`)
- **New module: `core/rules_engine.py`** — pluggable rule evaluator engine
- **New UI: RulesTab** in detail panel Notebook (⚙ Rules)
- **New UI: Validate All Tables** button → batch validation results window
- **Validation hook** in `workspace.save_table()`: runs rules alongside existing JSON Schema validation
- **Default profiles** bundled: `espanol.json`, `english.json` — one-click load
- **Rule types** implemented:
  - `naming_case` (snake_lower, snake_upper, camel, pascal, etc.)
  - `naming_pattern` (arbitrary regex)
  - `singular` (no plural endings)
  - `max_length` (max chars)
  - `kingdom_pk` (PK pattern + type per table name pattern)
  - `column_prefix_by_type` (prefix based on data type)
  - `column_prefix_by_fk` (prefix when FK target matches pattern)
  - `business_sequence_prefix` (prefix for `is_app_sequence` columns)
  - `fk_matches_referenced_pk` (FK column = referenced PK column)
  - `self_reference` (self-FK column pattern)
  - `no_mvd` (heuristic MVD detection, batch only — warning)

## Capabilities

### New Capabilities
- `workspace-rules`: Per-workspace convention profile loaded from `rules.json`; save-time validation hook; error vs warning severity
- `batch-validation`: Validate All Tables button runs cross-table rules (MVD, FK integrity) and shows results in a scrollable text window
- `rule-profiles`: Bundled default profiles (español, english) loadable via one-click; user-editable rule list

### Modified Capabilities

(none)

## Impact

- **New file**: `core/rules_engine.py` (engine + all rule type implementations)
- **New file**: `profiles/espanol.json`, `profiles/english.json`
- **Modified**: `core/workspace.py` — add `load_rules()`, hook rules into `save_table()`
- **Modified**: `ui/detail_panel.py` — add RulesTab to Notebook
- **New file**: `ui/rules_tab.py` — rule list, add/edit form, preview
- **New file**: `ui/validate_dialog.py` — batch results window
- **New file**: `tests/test_rules_engine.py` — unit tests per rule type
