## Context

SchemaMap validates JSON structure at save time (`core/validation.py` via JSON Schema in `schemas/*.json`). This catches type errors, missing fields, and invalid enums, but has no awareness of naming conventions, architectural patterns, or team-specific DB standards.

The user wants per-workspace convention profiles — like `.eslintrc` for database schemas. A `rules.json` file in the workspace root defines the rules. The engine evaluates them at save time and rejects violations with severity `error` (blocks save) or `warning` (displayed, allows save).

Two default profiles are bundled: Spanish conventions (snake_case español, reinos, prefijos fecha_/num_/cod_) and English conventions (snake_case, lookup table pattern, common prefixes). Users load one or define their own.

## Goals / Non-Goals

**Goals:**
- Workspace-scoped rule profile in `rules.json` (optional, adjacent to `systems.json`)
- Rule engine in `core/rules_engine.py` with pluggable rule types
- ~10 rule type implementations covering naming, PK kingdom, column prefixes, FK integrity, self-reference, MVD heuristic
- Severity system: `error` → `ValueError` on save, `warning` → stored + shown in UI
- Save-time hook in `workspace.save_table()` runs rules after JSON Schema validation
- RulesTab in UI: on/off toggle, add/edit/delete rules, preview pattern live
- "Validate All Tables" button → batch cross-table validation, results in text window
- Default profiles: `profiles/espanol.json`, `profiles/english.json`
- Load Default Profile button → copies profile to workspace `rules.json`
- `is_app_sequence` prefix rule (`business_sequence_prefix`) for both profiles

**Non-Goals:**
- Auto-correction of names (validation only)
- Built-in 4NF enforcement via formal proof (heuristic warnings only)
- Multi-workspace rule inheritance
- Rule composition/AND-OR logic between rules

## Decisions

### 1. Rules as data (JSON), not code

Each rule type is a Python class registered in a dict. The profile JSON lists enabled rules with parameters.

```python
# Rule types are registered at module load
_RULE_REGISTRY = {}

def register(name: str):
    def wrapper(cls):
        _RULE_REGISTRY[name] = cls()
        return cls
    return wrapper
```

**Why**: Users define rules without writing Python. New rule types are added as code by the developer, then parameterized in JSON.

### 2. Rule evaluation on `TableData` (typed model), not raw dicts

The engine receives `TableData` (from `core/models.py`), not raw dicts.

**Why**: Typed access, IDE support, cleaner code. `workspace.save_table()` already converts via `td.to_dict()` — the engine evaluates before that conversion.

### 3. Validation order: JSON Schema first, then rules

`workspace.save_table()`:
1. `validate_table(data)` — JSON Schema (structural)
2. `validate_rules(td, workspace)` — rule engine (conventions)
3. If both pass, write to disk

**Why**: No point checking naming conventions on structurally invalid data.

### 4. Workspace context for FK resolution

Rules that need cross-table info (e.g., `fk_matches_referenced_pk`) get a `RulesContext` object with read-only access to the workspace.

```python
@dataclass
class RulesContext:
    workspace: Workspace
    
    def get_table(self, system_id, module_id, table_name) -> Optional[TableData]:
        # read-only, no validation invoked
```

**Why**: Avoids circular validation (rule validation triggers rule validation). The context reads raw JSON and constructs `TableData` directly.

### 5. MVD heuristic — batch only, warning severity

The `no_mvd` rule fires only in "Validate All Tables" mode (not on single save). Heuristic: if a table has ≥2 FK columns to different entity tables and none of those FK columns are part of the PK, flag as possible MVD.

**Why**: Single-table save lacks the full-schema view needed for MVD detection. Heuristic will have false positives — keeping it as warning with human review is honest.

### 6. Profile file lives at workspace root

```
workspace/
  systems.json
  rules.json        ← NEW
```

**Why**: Parallel to `systems.json` — belongs to the workspace, not inside any system/module. Absence means "no rules" (only JSON Schema validation active).

### 7. UI: RulesTab added to Notebook

The existing `DetailPanel` has tabs: General, Columns, Keys/Indexes, Queries. RulesTab is added as a fifth tab, visible always (not table-context-dependent). Shows rule list + edit form split.

**Why**: Rules are a workspace-level concern, not table-level. They belong in the detail panel but don't need a table selected.

### 8. Rule type metadata drives UI forms

Each rule type exposes its parameter schema:

```python
@register("naming_case")
class NamingCaseRule(RuleType):
    meta = {
        "description": "Validate casing convention (snake_case, camelCase, etc.)",
        "targets": ["table_name", "column_name", "constraint_name"],
        "params": [
            {"name": "case", "type": "enum", "values": [
                "snake_lower", "snake_upper", "camel", "pascal", "upper", "lower"
            ]}
        ]
    }
```

**Why**: The add/edit form dynamically renders controls based on the selected rule type. No hardcoded forms per rule type — adding a new rule type auto-generates its UI.

## Risks / Trade-offs

| Risk | Mitigation |
|------|-----------|
| MVD heuristic false positives | Always `warning` severity, never blocks save. User can disable the rule. |
| Rules file schema drifts from rule type registry | Validation at load time: unknown rule types are skipped with a logged warning. |
| Performance: batch validation on large workspace | Run in `after_idle()` or thread. Show progress. Cache table reads. |
| FK lookup during save-time rule eval is slow | Context caches fetched tables per save call. FK-lookup rules are optional (user enables them). |
| Users confused by error/warning distinction | UI shows clear icon per severity. Save-time popup lists errors (blockers) vs warnings (advisory). |
