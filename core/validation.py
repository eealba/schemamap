import json
import os
import re
from typing import Any, Dict, List, Optional

_SCHEMA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "schemas")

_TABLE_SCHEMA: Optional[dict] = None
_QUERIES_SCHEMA: Optional[dict] = None
_SYSTEMS_SCHEMA: Optional[dict] = None
_VALUES_SCHEMA: Optional[dict] = None

_VALID_ROLES = {"internal_id", "public_id", "business_key"}
_AUDIT_ROLES = {"audit_alta", "audit_ult_mod"}


def _load_schema(name: str) -> dict:
    path = os.path.join(_SCHEMA_DIR, name)
    with open(path, "r", encoding="utf-8") as f:
        return json.load(f)


def _get_table_schema() -> dict:
    global _TABLE_SCHEMA
    if _TABLE_SCHEMA is None:
        _TABLE_SCHEMA = _load_schema("table.json")
    return _TABLE_SCHEMA


def _get_queries_schema() -> dict:
    global _QUERIES_SCHEMA
    if _QUERIES_SCHEMA is None:
        _QUERIES_SCHEMA = _load_schema("queries.json")
    return _QUERIES_SCHEMA


def _get_systems_schema() -> dict:
    global _SYSTEMS_SCHEMA
    if _SYSTEMS_SCHEMA is None:
        _SYSTEMS_SCHEMA = _load_schema("systems.json")
    return _SYSTEMS_SCHEMA


def _get_values_schema() -> dict:
    global _VALUES_SCHEMA
    if _VALUES_SCHEMA is None:
        _VALUES_SCHEMA = _load_schema("values.json")
    return _VALUES_SCHEMA


def _validate(value: Any, schema: dict, path: str = "") -> List[str]:
    errors: List[str] = []

    schema_type = schema.get("type")
    if schema_type:
        err = _check_type(value, schema_type, path)
        if err:
            return [err]
    else:
        if isinstance(schema, bool):
            if not schema:
                return ["{}schema false — no value allowed".format(path)]
            return errors

    if isinstance(value, dict):
        required = schema.get("required", [])
        for field in required:
            if field not in value:
                errors.append("{}missing required field: '{}'".format(path, field))
        props = schema.get("properties", {})
        pattern_props = schema.get("patternProperties", {})
        for key, prop_schema in props.items():
            if key in value:
                sub_path = "{}.{}".format(path, key) if path else key
                errors.extend(_validate(value[key], prop_schema, sub_path))
        if pattern_props:
            for key in value:
                for pat, prop_schema in pattern_props.items():
                    if re.match(pat, key):
                        sub_path = "{}.{}".format(path, key) if path else key
                        errors.extend(_validate(value[key], prop_schema, sub_path))
        if schema.get("additionalProperties") is False:
            allowed = set(props.keys())
            for key in value:
                if key in allowed:
                    continue
                if pattern_props and any(re.match(pat, key) for pat in pattern_props):
                    continue
                errors.append("{}unexpected field: '{}'".format(path, key))

    if isinstance(value, list):
        items_schema = schema.get("items")
        if items_schema:
            for i, item in enumerate(value):
                sub_path = "{}[{}]".format(path, i)
                errors.extend(_validate(item, items_schema, sub_path))

    if isinstance(value, str):
        pattern = schema.get("pattern")
        if pattern and not re.match(pattern, value):
            errors.append("{} must match pattern {}, got '{}'".format(path, pattern, value))
        min_length = schema.get("minLength")
        if min_length is not None and len(value) < min_length:
            errors.append("{} must be at least {} chars, got {}".format(path, min_length, len(value)))
        enum = schema.get("enum")
        if enum and value not in enum:
            errors.append("{} must be one of {}, got '{}'".format(path, sorted(enum), value))

    if isinstance(value, int) and not isinstance(value, bool):
        minimum = schema.get("minimum")
        if minimum is not None and value < minimum:
            errors.append("{} must be >= {}, got {}".format(path, minimum, value))
        enum = schema.get("enum")
        if enum and value not in enum:
            errors.append("{} must be one of {}, got '{}'".format(path, sorted(enum), value))

    return errors


def _check_type(value: Any, expected: str, path: str) -> Optional[str]:
    mapping = {
        "object": dict,
        "array": list,
        "string": str,
        "boolean": bool,
        "integer": int,
        "number": float,
    }
    py_type = mapping.get(expected)
    if py_type is None:
        return None

    if expected in ("integer", "number"):
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            return "{}must be {}, got {}".format(path, expected, type(value).__name__)
        if expected == "integer" and not isinstance(value, int):
            return "{}must be integer, got {}".format(path, type(value).__name__)
        return None

    if expected == "boolean":
        if not isinstance(value, bool):
            return "{}must be boolean, got {}".format(path, type(value).__name__)
        return None

    if not isinstance(value, py_type):
        return "{}must be {}, got {}".format(path, expected, type(value).__name__)
    return None


def validate_table(data: dict) -> List[str]:
    return _validate(data, _get_table_schema())


def validate_queries(data: dict) -> List[str]:
    return _validate(data, _get_queries_schema())


def validate_systems(data: dict) -> List[str]:
    return _validate(data, _get_systems_schema())


def validate_values(data: dict, columns: Optional[list] = None,
                    key_column: Optional[str] = None) -> List[str]:
    """Validate a `*.values.json` payload.

    Without table context (`columns`), only the generic container schema
    is enforced. When the sibling table's columns are provided, each row
    is additionally checked: every key must be a column of the table,
    each *present* value must match its column type, and the `key_column`
    (business key / PK) must be present, non-empty, and unique. Rows are
    not required to include every column.
    """
    errors = _validate(data, _get_values_schema())
    if columns is None:
        return errors

    col_index = {c["name"]: c for c in columns if isinstance(c, dict) and c.get("name")}
    rows = data.get("values", [])
    if not isinstance(rows, list):
        return errors

    seen: set = set()
    for i, row in enumerate(rows):
        if not isinstance(row, dict):
            errors.append("values[{}] must be an object".format(i))
            continue
        for key, value in row.items():
            col = col_index.get(key)
            if col is None:
                errors.append(
                    "values[{}] has unknown column '{}'; table defines: {}".format(
                        i, key, ", ".join(sorted(col_index)) or "<none>"
                    )
                )
                continue
            expected = _json_type_for_column(col.get("type"))
            if expected is not None:
                err = _check_type(value, expected, "values[{}].{}".format(i, key))
                if err:
                    errors.append(err)
        if key_column:
            if key_column not in row or row[key_column] is None or row[key_column] == "":
                errors.append(
                    "values[{}] missing non-empty key column '{}'".format(i, key_column)
                )
            else:
                if row[key_column] in seen:
                    errors.append("duplicate key '{}' in values".format(row[key_column]))
                seen.add(row[key_column])
    return errors


def _json_type_for_column(col_type: Optional[str]) -> Optional[str]:
    """Map a table column type to its JSON value type; None = no type check.

    Unknown / domain-specific column types are left unchecked so SchemaMap
    stays agnostic to the workspace's type vocabulary.
    """
    t = (col_type or "").upper()
    if t in ("VARCHAR2", "VARCHAR", "CHAR", "NCHAR", "NVARCHAR2", "CLOB", "TEXT",
             "DATE", "TIMESTAMP", "UUID", "RAW"):
        return "string"
    if t == "BOOLEAN":
        return "boolean"
    if t in ("NUMBER", "DECIMAL", "FLOAT", "DOUBLE"):
        return "number"
    if t in ("INT", "INTEGER", "BIGINT", "SMALLINT"):
        return "integer"
    return None


# ---------------------------------------------------------------------- #
# Identifier / naming / index rules (ADR-002)
# ---------------------------------------------------------------------- #
# These checks fire on `save_table` (strict-on-write) and are intentionally
# separate from the pure JSON-schema validation above so existing read paths
# remain lenient-on-read.
#
# SchemaMap is **agnostic** to case, plural form, and column-naming
# convention. Those are workspace concerns. What it does enforce is the
# **structural invariants of the identifier model**: the identifiers
# block is well-formed, the column role is one of the three allowed
# values, the internal_id column is in the primary key, the public_id
# is covered by an index, and the business_key is covered by a unique
# index. Workspaces that want extra conventions (case, plural,
# naming) layer them on top via their own `metadata.json` or external
# rules.


def _columns_index(data: dict) -> Dict[str, dict]:
    return {c["name"]: c for c in data.get("columns", []) if isinstance(c, dict) and c.get("name")}


def _index_column_lists(data: dict) -> List[List[str]]:
    """Return each index's column list in declaration order."""
    out: List[List[str]] = []
    for idx in data.get("indexes", []):
        if not isinstance(idx, dict):
            continue
        cols = []
        for entry in idx.get("columns", []):
            if isinstance(entry, dict):
                cn = entry.get("column_name")
            else:
                cn = entry
            if cn:
                cols.append(str(cn))
        out.append(cols)
    return out


def _index_column_sets(data: dict) -> List[set]:
    return [set(cols) for cols in _index_column_lists(data)]


def validate_table_rules(data: dict) -> List[str]:
    """Strict-on-write rules for the identifier model. Always returns a
    list of human-readable error messages; empty list means the table
    is acceptable.

    SchemaMap is agnostic to case, plural form, and naming convention.
    This function enforces only the **structural invariants of the
    identifier model**: the identifiers block is well-formed, the
    column role is one of the three allowed values, the internal_id
    column is in the primary key, the public_id is covered by an
    index, and the business_key is covered by a unique index. All
    case, plural, and naming checks are workspace concerns.
    """
    errors: List[str] = []

    if not isinstance(data, dict):
        return errors

    columns = _columns_index(data)
    primary_key = data.get("primary_key", []) or []
    pk_set = {str(c) for c in primary_key if c}

    # Identifiers block: well-formed shape, business_key is an object,
    # every named column exists in columns[], no duplicate BK columns.
    identifiers = data.get("identifiers")
    if isinstance(identifiers, dict):
        allowed_id_keys = {"internal_id", "public_id", "business_key"}
        for k in identifiers.keys():
            if k not in allowed_id_keys:
                errors.append(
                    "identifiers has unknown key '{}'; allowed: {}".format(k, sorted(allowed_id_keys))
                )
        bk = identifiers.get("business_key")
        if bk is not None and not isinstance(bk, dict):
            errors.append("identifiers.business_key must be an object")
        if isinstance(bk, dict):
            seen_cols: Dict[str, str] = {}
            for sem_name, col in bk.items():
                if col in seen_cols:
                    errors.append(
                        "business_key column '{}' is declared under both '{}' and '{}'".format(
                            col, seen_cols[col], sem_name
                        )
                    )
                else:
                    seen_cols[col] = sem_name
                if col and col not in columns:
                    errors.append(
                        "business_key column '{}' (semantic '{}') is not defined in columns[]".format(col, sem_name)
                    )
        for role_key in ("internal_id", "public_id"):
            v = identifiers.get(role_key)
            if v is not None and v not in columns:
                errors.append(
                    "identifiers.{} column '{}' is not defined in columns[]".format(role_key, v)
                )

    # Column role: one of the three allowed values; audit rejected.
    # internal_id MUST be in primary_key.
    for col_name, col in columns.items():
        role = col.get("role")
        if role is None:
            continue
        if role in _AUDIT_ROLES:
            errors.append(
                "column '{}' has role '{}' which is no longer allowed; audit columns are ordinary data columns without a role".format(col_name, role)
            )
        elif role not in _VALID_ROLES:
            errors.append(
                "column '{}' has invalid role '{}'; allowed: {}".format(col_name, role, sorted(_VALID_ROLES))
            )
        if role == "internal_id" and col_name not in pk_set:
            errors.append(
                "column '{}' has role internal_id but is not in primary_key".format(col_name)
            )

    # public_id must be covered by an index (not necessarily unique).
    if isinstance(identifiers, dict):
        public_id = identifiers.get("public_id")
        if public_id:
            covered = any(public_id in cols for cols in _index_column_sets(data))
            if not covered:
                errors.append(
                    "public_id column '{}' must be covered by an index".format(public_id)
                )

        # business_key must be covered by a unique index in declaration order.
        bk = identifiers.get("business_key")
        if isinstance(bk, dict) and bk:
            expected_cols = [str(v) for v in bk.values() if v]
            idx_lists = _index_column_lists(data)
            unique_lists = [
                cols for cols, idx in zip(idx_lists, data.get("indexes", []))
                if isinstance(idx, dict) and idx.get("is_unique")
            ]
            if not any(cols == expected_cols for cols in unique_lists):
                errors.append(
                    "business_key columns {} must be covered by a unique index in that order".format(expected_cols)
                )

    # Virtual columns: VIRTUAL requires a non-empty expression; other
    # column types must not carry one.
    for col_name, col in columns.items():
        col_type = col.get("type")
        expr = col.get("expression")
        if col_type == "VIRTUAL":
            if expr is None or not str(expr).strip():
                errors.append(
                    "column '{}' has type VIRTUAL and requires a non-empty 'expression'".format(col_name)
                )
        elif expr is not None:
            errors.append(
                "column '{}' of type '{}' must not carry an 'expression'; only VIRTUAL columns support it".format(
                    col_name, col_type
                )
            )

    return errors
