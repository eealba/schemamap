import re
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Callable, Dict, List, Optional

from core.models import TableData, ColumnDef


@dataclass
class RuleViolation:
    rule_name: str
    message: str
    field_path: str
    severity: str


@dataclass
class RulesContext:
    _get_table: Callable[..., Optional[TableData]]

    def get_table(self, system_id: str, module_id: str, table_name: str) -> Optional[TableData]:
        return self._get_table(system_id, module_id, table_name)


class RuleType(ABC):
    meta: Dict[str, Any] = {}

    @abstractmethod
    def evaluate(self, table: TableData, params: dict, context: RulesContext) -> List[RuleViolation]:
        ...


_RULE_REGISTRY: Dict[str, RuleType] = {}


def register(name: str):
    def wrapper(cls):
        _RULE_REGISTRY[name] = cls()
        return cls
    return wrapper


# ------------------------------------------------------------------ #
# Entry point
# ------------------------------------------------------------------ #

_NUMERIC_TYPES = {"NUMBER", "INTEGER", "NUMERIC", "DECIMAL", "FLOAT", "DOUBLE"}


def _types_equal(actual: str, expected: str) -> bool:
    actual_upper = actual.upper().strip()
    expected_upper = expected.upper().strip()
    if actual_upper == expected_upper:
        return True
    if actual_upper in _NUMERIC_TYPES and expected_upper in _NUMERIC_TYPES:
        return True
    return False


def validate_rules(rules_config: list, table: TableData, context: RulesContext) -> List[RuleViolation]:
    violations: List[RuleViolation] = []
    for rule_entry in rules_config:
        if not rule_entry.get("enabled", True):
            continue
        rule_type_name = rule_entry.get("type", "")
        if rule_type_name not in _RULE_REGISTRY:
            continue
        rule = _RULE_REGISTRY[rule_type_name]
        params = rule_entry.get("params", {})
        results = rule.evaluate(table, params, context)
        severity = rule_entry.get("severity", "error")
        for v in results:
            v.severity = severity
            v.rule_name = rule_type_name
            violations.append(v)
    return violations


# ------------------------------------------------------------------ #
# 2.1  naming_case
# ------------------------------------------------------------------ #

_CASE_PATTERNS = {
    "snake_lower": re.compile(r"^[a-z][a-z0-9]*(_[a-z0-9]+)*$"),
    "snake_upper": re.compile(r"^[A-Z][A-Z0-9]*(_[A-Z0-9]+)*$"),
    "camel":       re.compile(r"^[a-z][a-zA-Z0-9]*$"),
    "pascal":      re.compile(r"^[A-Z][a-zA-Z0-9]*$"),
    "upper":       re.compile(r"^[A-Z][A-Z0-9]*$"),
    "lower":       re.compile(r"^[a-z][a-z0-9]*$"),
}


@register("naming_case")
class NamingCaseRule(RuleType):
    meta = {
        "description": "Validate casing convention (snake_lower, snake_upper, camel, pascal, upper, lower)",
        "targets": ["table_name", "column_name", "constraint_name"],
        "params": [
            {"name": "case", "type": "enum", "values": list(_CASE_PATTERNS.keys())},
            {"name": "target", "type": "enum", "values": ["table_name", "column_name", "constraint_name"]},
        ],
    }

    def evaluate(self, table: TableData, params: dict, context: RulesContext) -> List[RuleViolation]:
        case = params.get("case", "snake_lower")
        target = params.get("target", "table_name")
        pattern = _CASE_PATTERNS.get(case)
        if pattern is None:
            return []

        violations: List[RuleViolation] = []

        if target == "table_name":
            if not pattern.match(table.table_name):
                violations.append(RuleViolation(
                    rule_name="", message="{}: '{}' does not match {} casing".format(
                        table.table_name, table.table_name, case),
                    field_path="table_name", severity="",
                ))
        elif target == "column_name":
            for col in table.columns:
                if not pattern.match(col.name):
                    violations.append(RuleViolation(
                        rule_name="", message="{}: column '{}' does not match {} casing".format(
                            table.table_name, col.name, case),
                        field_path="columns[{}].name".format(col.name), severity="",
                    ))
        elif target == "constraint_name":
            for fk in table.foreign_keys:
                if not pattern.match(fk.constraint_name):
                    violations.append(RuleViolation(
                        rule_name="", message="{}: constraint '{}' does not match {} casing".format(
                            table.table_name, fk.constraint_name, case),
                        field_path="foreign_keys[{}].constraint_name".format(fk.constraint_name), severity="",
                    ))

        return violations


# ------------------------------------------------------------------ #
# 2.2  naming_pattern
# ------------------------------------------------------------------ #

@register("naming_pattern")
class NamingPatternRule(RuleType):
    meta = {
        "description": "Arbitrary regex match against target name",
        "targets": ["table_name", "column_name", "constraint_name"],
        "params": [
            {"name": "pattern", "type": "string"},
            {"name": "target", "type": "enum", "values": ["table_name", "column_name", "constraint_name"]},
        ],
    }

    def evaluate(self, table: TableData, params: dict, context: RulesContext) -> List[RuleViolation]:
        raw_pattern = params.get("pattern", "")
        target = params.get("target", "table_name")
        if not raw_pattern:
            return []
        try:
            regex = re.compile(raw_pattern)
        except re.error:
            return []

        violations: List[RuleViolation] = []

        if target == "table_name":
            if not regex.match(table.table_name):
                violations.append(RuleViolation(
                    rule_name="", message="{}: '{}' does not match pattern /{}/".format(
                        table.table_name, table.table_name, raw_pattern),
                    field_path="table_name", severity="",
                ))
        elif target == "column_name":
            for col in table.columns:
                if not regex.match(col.name):
                    violations.append(RuleViolation(
                        rule_name="", message="{}: column '{}' does not match pattern /{}/".format(
                            table.table_name, col.name, raw_pattern),
                        field_path="columns[{}].name".format(col.name), severity="",
                    ))
        elif target == "constraint_name":
            for fk in table.foreign_keys:
                if not regex.match(fk.constraint_name):
                    violations.append(RuleViolation(
                        rule_name="", message="{}: constraint '{}' does not match pattern /{}/".format(
                            table.table_name, fk.constraint_name, raw_pattern),
                        field_path="foreign_keys[{}].constraint_name".format(fk.constraint_name), severity="",
                    ))

        return violations


# ------------------------------------------------------------------ #
# 2.3  singular
# ------------------------------------------------------------------ #

_PLURAL_SUFFIXES = ["s", "es", "ies", "ves", "ses", "xes", "zes", "ches", "shes", "ren", "men"]


@register("singular")
class SingularRule(RuleType):
    meta = {
        "description": "Check table_name doesn't end in common plural suffixes",
        "targets": ["table_name"],
        "params": [],
    }

    def evaluate(self, table: TableData, params: dict, context: RulesContext) -> List[RuleViolation]:
        name_lower = table.table_name.lower()
        for suffix in sorted(_PLURAL_SUFFIXES, key=len, reverse=True):
            if name_lower.endswith(suffix) and name_lower != suffix:
                return [RuleViolation(
                    rule_name="", message="{}: table name appears plural (ends in '{}')".format(
                        table.table_name, suffix),
                    field_path="table_name", severity="",
                )]
        return []


# ------------------------------------------------------------------ #
# 2.4  max_length
# ------------------------------------------------------------------ #

@register("max_length")
class MaxLengthRule(RuleType):
    meta = {
        "description": "Validate max character count on name",
        "targets": ["table_name", "column_name"],
        "params": [
            {"name": "max", "type": "integer"},
            {"name": "target", "type": "enum", "values": ["table_name", "column_name"]},
        ],
    }

    def evaluate(self, table: TableData, params: dict, context: RulesContext) -> List[RuleViolation]:
        max_len = params.get("max", 30)
        target = params.get("target", "table_name")
        violations: List[RuleViolation] = []

        if target == "table_name":
            if len(table.table_name) > max_len:
                violations.append(RuleViolation(
                    rule_name="", message="{}: table name exceeds max length {} (current: {})".format(
                        table.table_name, max_len, len(table.table_name)),
                    field_path="table_name", severity="",
                ))
        elif target == "column_name":
            for col in table.columns:
                if len(col.name) > max_len:
                    violations.append(RuleViolation(
                        rule_name="", message="{}: column '{}' exceeds max length {} (current: {})".format(
                            table.table_name, col.name, max_len, len(col.name)),
                        field_path="columns[{}].name".format(col.name), severity="",
                    ))

        return violations


# ------------------------------------------------------------------ #
# 2.5  kingdom_pk
# ------------------------------------------------------------------ #

@register("kingdom_pk")
class KingdomPKRule(RuleType):
    meta = {
        "description": "Validate PK name/type/autoincrement based on table_name pattern match",
        "targets": ["primary_key"],
        "params": [
            {"name": "kingdoms", "type": "list", "item_schema": {
                "table_pattern": "regex",
                "pk_name": "string",
                "pk_type": "string (optional)",
                "autoincrement": "boolean (optional)",
            }},
        ],
    }

    def evaluate(self, table: TableData, params: dict, context: RulesContext) -> List[RuleViolation]:
        kingdoms = params.get("kingdoms", [])
        if not kingdoms:
            return []

        violations: List[RuleViolation] = []
        matched = False

        for kingdom in kingdoms:
            pattern_str = kingdom.get("table_pattern", "")
            if not pattern_str:
                continue
            try:
                regex = re.compile(pattern_str)
            except re.error:
                continue
            m = regex.match(table.table_name)
            if not m:
                continue
            matched = True

            expected_pk_name = kingdom.get("pk_name", "")
            if expected_pk_name and "{table}" in expected_pk_name:
                substitute = m.group(1) if m.groups() else table.table_name
                expected_pk_name = expected_pk_name.replace("{table}", substitute)

            expected_pk_type = kingdom.get("pk_type")
            expected_autoincrement = kingdom.get("autoincrement")

            if not table.primary_key:
                break

            pk_col_name = table.primary_key[0]
            pk_col = next((c for c in table.columns if c.name == pk_col_name), None)

            if expected_pk_name and pk_col_name != expected_pk_name:
                violations.append(RuleViolation(
                    rule_name="", message="{}: PK column '{}' does not match expected name '{}'".format(
                        table.table_name, pk_col_name, expected_pk_name),
                    field_path="primary_key", severity="",
                ))

            if pk_col and expected_pk_type and not _types_equal(pk_col.col_type, expected_pk_type):
                violations.append(RuleViolation(
                    rule_name="", message="{}: PK column '{}' type '{}' does not match expected '{}'".format(
                        table.table_name, pk_col_name, pk_col.col_type, expected_pk_type),
                    field_path="columns[{}].type".format(pk_col_name), severity="",
                ))

            if pk_col and expected_autoincrement is not None and pk_col.is_autoincrement != expected_autoincrement:
                violations.append(RuleViolation(
                    rule_name="", message="{}: PK column '{}' autoincrement {} does not match expected {}".format(
                        table.table_name, pk_col_name, pk_col.is_autoincrement, expected_autoincrement),
                    field_path="columns[{}].is_autoincrement".format(pk_col_name), severity="",
                ))
            break

        return violations


# ------------------------------------------------------------------ #
# 2.6  column_prefix_by_type
# ------------------------------------------------------------------ #

@register("column_prefix_by_type")
class ColumnPrefixByTypeRule(RuleType):
    meta = {
        "description": "Validate column names start with prefix when type matches",
        "targets": ["column_name"],
        "params": [
            {"name": "mappings", "type": "list", "item_schema": {
                "type_pattern": "regex",
                "prefix": "string",
            }},
        ],
    }

    def evaluate(self, table: TableData, params: dict, context: RulesContext) -> List[RuleViolation]:
        mappings = params.get("mappings", [])
        if not mappings:
            return []

        violations: List[RuleViolation] = []
        for col in table.columns:
            for mapping in mappings:
                type_pattern = mapping.get("type_pattern", "")
                prefix = mapping.get("prefix", "")
                if not type_pattern or not prefix:
                    continue
                try:
                    regex = re.compile(type_pattern, re.IGNORECASE)
                except re.error:
                    continue
                if col.name in table.primary_key:
                    continue
                if regex.match(col.col_type) and not col.name.lower().startswith(prefix.lower()):
                    violations.append(RuleViolation(
                        rule_name="", message="{}: column '{}' (type {}) should start with prefix '{}'".format(
                            table.table_name, col.name, col.col_type, prefix),
                        field_path="columns[{}].name".format(col.name), severity="",
                    ))
                    break
        return violations


# ------------------------------------------------------------------ #
# 2.7  column_prefix_by_fk
# ------------------------------------------------------------------ #

@register("column_prefix_by_fk")
class ColumnPrefixByFKRule(RuleType):
    meta = {
        "description": "Validate FK columns use prefix when target table matches pattern",
        "targets": ["foreign_keys"],
        "params": [
            {"name": "target_table_pattern", "type": "string"},
            {"name": "prefix", "type": "string"},
        ],
    }

    def evaluate(self, table: TableData, params: dict, context: RulesContext) -> List[RuleViolation]:
        target_pattern = params.get("target_table_pattern", "")
        prefix = params.get("prefix", "")
        if not target_pattern or not prefix:
            return []

        try:
            regex = re.compile(target_pattern)
        except re.error:
            return []

        violations: List[RuleViolation] = []
        for fk in table.foreign_keys:
            if not regex.match(fk.target_table):
                continue
            for col_name in fk.columns:
                if not col_name.lower().startswith(prefix.lower()):
                    violations.append(RuleViolation(
                        rule_name="", message="{}: FK column '{}' to '{}' should start with prefix '{}'".format(
                            table.table_name, col_name, fk.target_table, prefix),
                        field_path="foreign_keys[{}].columns".format(fk.constraint_name), severity="",
                    ))
        return violations


# ------------------------------------------------------------------ #
# 2.8  business_sequence_prefix
# ------------------------------------------------------------------ #

@register("business_sequence_prefix")
class BusinessSequencePrefixRule(RuleType):
    meta = {
        "description": "Validate is_app_sequence columns match regex pattern",
        "targets": ["column_name"],
        "params": [
            {"name": "pattern", "type": "string"},
        ],
    }

    def evaluate(self, table: TableData, params: dict, context: RulesContext) -> List[RuleViolation]:
        raw_pattern = params.get("pattern", r"^num_[a-z][a-z0-9_]*$")
        if not raw_pattern:
            return []
        try:
            regex = re.compile(raw_pattern)
        except re.error:
            return []

        violations: List[RuleViolation] = []
        for col in table.columns:
            if col.is_app_sequence and not regex.match(col.name):
                violations.append(RuleViolation(
                    rule_name="", message="{}: app-sequence column '{}' does not match pattern /{}/".format(
                        table.table_name, col.name, raw_pattern),
                    field_path="columns[{}].name".format(col.name), severity="",
                ))
        return violations


# ------------------------------------------------------------------ #
# 2.8b  business_sequence_type
# ------------------------------------------------------------------ #

@register("business_sequence_type")
class BusinessSequenceTypeRule(RuleType):
    meta = {
        "description": "Validate is_app_sequence columns are NUMBER type and have unique constraint",
        "targets": ["column_name"],
        "params": [],
    }

    def evaluate(self, table: TableData, params: dict, context: RulesContext) -> List[RuleViolation]:
        violations: List[RuleViolation] = []
        for col in table.columns:
            if not col.is_app_sequence:
                continue
            if not _types_equal(col.col_type, "NUMBER"):
                violations.append(RuleViolation(
                    rule_name="", message="{}: app-sequence column '{}' must be NUMBER type, got {}".format(
                        table.table_name, col.name, col.col_type),
                    field_path="columns[{}].type".format(col.name), severity="",
                ))
            if not col.unique_constraint:
                violations.append(RuleViolation(
                    rule_name="", message="{}: app-sequence column '{}' must have UNIQUE constraint".format(
                        table.table_name, col.name),
                    field_path="columns[{}].unique_constraint".format(col.name), severity="",
                ))
        return violations


# ------------------------------------------------------------------ #
# 2.9  fk_matches_referenced_pk
# ------------------------------------------------------------------ #

@register("fk_matches_referenced_pk")
class FKMatchesReferencedPKRule(RuleType):
    meta = {
        "description": "FK column name must equal referenced PK column name (allow role override)",
        "targets": ["foreign_keys"],
        "params": [
            {"name": "allow_role_override", "type": "boolean"},
        ],
    }

    def evaluate(self, table: TableData, params: dict, context: RulesContext) -> List[RuleViolation]:
        violations: List[RuleViolation] = []
        for fk in table.foreign_keys:
            if not fk.target_system or not fk.target_module or not fk.target_table:
                continue
            ref_table = context.get_table(fk.target_system, fk.target_module, fk.target_table)
            if ref_table is None:
                continue
            ref_pk = ref_table.primary_key
            if not ref_pk:
                continue
            for i, fk_col in enumerate(fk.columns):
                expected = ref_pk[i] if i < len(ref_pk) else ""
                if not expected:
                    continue
                if fk_col != expected:
                    violations.append(RuleViolation(
                        rule_name="", message="{}: FK column '{}' should match referenced PK column '{}' in {}/{}/{}".format(
                            table.table_name, fk_col, expected,
                            fk.target_system, fk.target_module, fk.target_table),
                        field_path="foreign_keys[{}].columns[{}]".format(fk.constraint_name, i), severity="",
                    ))
        return violations


# ------------------------------------------------------------------ #
# 2.10  self_reference
# ------------------------------------------------------------------ #

@register("self_reference")
class SelfReferenceRule(RuleType):
    meta = {
        "description": "Validate self-FK column names match pattern (e.g. ^id_[a-z]+_padre$)",
        "targets": ["foreign_keys"],
        "params": [
            {"name": "pattern", "type": "string"},
        ],
    }

    def evaluate(self, table: TableData, params: dict, context: RulesContext) -> List[RuleViolation]:
        raw_pattern = params.get("pattern", r"^id_[a-z]+_padre$")
        if not raw_pattern:
            return []
        try:
            regex = re.compile(raw_pattern)
        except re.error:
            return []

        violations: List[RuleViolation] = []
        for fk in table.foreign_keys:
            is_self_ref = (
                (not fk.target_system or fk.target_system == table.system_id) and
                (not fk.target_module or fk.target_module == table.module_id) and
                fk.target_table == table.table_name
            )
            if not is_self_ref:
                continue
            for col_name in fk.columns:
                if not regex.match(col_name):
                    violations.append(RuleViolation(
                        rule_name="", message="{}: self-reference FK column '{}' does not match pattern /{}/".format(
                            table.table_name, col_name, raw_pattern),
                        field_path="foreign_keys[{}].columns".format(fk.constraint_name), severity="",
                    ))
        return violations


# ------------------------------------------------------------------ #
# 2.11  no_mvd  (batch-only, heuristic)
# ------------------------------------------------------------------ #

@register("no_mvd")
class NoMVDRule(RuleType):
    meta = {
        "description": "Heuristic: flag tables with >=2 FKs to different entity tables, none in PK (batch-only)",
        "targets": ["foreign_keys"],
        "params": [],
    }

    def evaluate(self, table: TableData, params: dict, context: RulesContext) -> List[RuleViolation]:
        entity_fks = []
        for fk in table.foreign_keys:
            fk_col_set = set(fk.columns)
            if fk_col_set.isdisjoint(set(table.primary_key)):
                entity_key = (fk.target_system, fk.target_module, fk.target_table)
                entity_fks.append(entity_key)

        unique_entities = set(entity_fks)
        if len(unique_entities) >= 2:
            return [RuleViolation(
                rule_name="", message="{}: {} FKs to different entity tables with no FK in PK — possible MVD".format(
                    table.table_name, len(unique_entities)),
                field_path="foreign_keys", severity="warning",
            )]
        return []
