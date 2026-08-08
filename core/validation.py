import json
import os
import re
from typing import Any, Dict, List, Optional

_SCHEMA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "schemas")

_TABLE_SCHEMA: Optional[dict] = None
_QUERIES_SCHEMA: Optional[dict] = None
_SYSTEMS_SCHEMA: Optional[dict] = None
_VALUES_SCHEMA: Optional[dict] = None

_NAME_RE = re.compile(r"^[A-Z0-9_]+$")
_CATALOG_PREFIXES = ("CAT_", "LKP_", "LUT_")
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
    }
    py_type = mapping.get(expected)
    if py_type is None:
        return None

    if expected == "integer":
        if isinstance(value, bool) or not isinstance(value, int):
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


def validate_values(data: dict) -> List[str]:
    return _validate(data, _get_values_schema())


# ---------------------------------------------------------------------- #
# Identifier / naming / index rules (ADR-002)
# ---------------------------------------------------------------------- #
# These checks fire on `save_table` (strict-on-write) and are intentionally
# separate from the pure JSON-schema validation above so existing read paths
# remain lenient-on-read.

def _is_catalog_name(name: str) -> bool:
    return any(name.startswith(p) for p in _CATALOG_PREFIXES)


def _strip_catalog_prefix(name: str) -> str:
    for p in _CATALOG_PREFIXES:
        if name.startswith(p):
            return name[len(p):]
    return name


def _word_count(name: str) -> int:
    if not name:
        return 0
    return len([w for w in name.split("_") if w])


def _columns_index(data: dict) -> Dict[str, dict]:
    return {c["name"]: c for c in data.get("columns", []) if isinstance(c, dict) and c.get("name")}


def _index_column_lists(data: dict) -> List[List[str]]:
    """Return each index's column list in declaration order, upper-cased."""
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
                cols.append(str(cn).upper())
        out.append(cols)
    return out


def _index_column_sets(data: dict) -> List[set]:
    return [set(cols) for cols in _index_column_lists(data)]


def validate_table_rules(data: dict) -> List[str]:
    """Strict-on-write rules for ADR-002 alignment. Always returns a list
    of human-readable error messages; empty list means the table is
    acceptable.
    """
    errors: List[str] = []

    if not isinstance(data, dict):
        return errors

    table_name = data.get("table_name", "")
    columns = _columns_index(data)
    primary_key = data.get("primary_key", []) or []
    pk_upper = {str(c).upper() for c in primary_key if c}

    # 3.1 / 3.3: English + ASCII for table_name and column names.
    if table_name and not _NAME_RE.match(table_name):
        errors.append(
            "table_name '{}' must be in English, uppercase ASCII, matching ^[A-Z0-9_]+$".format(table_name)
        )
    for col_name in columns.keys():
        if not _NAME_RE.match(col_name):
            errors.append(
                "column name '{}' must be in English, uppercase ASCII, matching ^[A-Z0-9_]+$".format(col_name)
            )

    # 3.3: word-count limits.
    if table_name:
        stripped = _strip_catalog_prefix(table_name)
        wc = _word_count(stripped)
        if wc > 2:
            errors.append(
                "table_name '{}' has {} words after catalog prefix; max is 2".format(table_name, wc)
            )

    for col_name in columns.keys():
        wc = _word_count(col_name)
        if wc > 3:
            errors.append(
                "column name '{}' has {} words; max is 3".format(col_name, wc)
            )

    # 3.2: operative plural vs catalog singular.
    if table_name and not _is_catalog_name(table_name) and not table_name.endswith("S"):
        errors.append(
            "table_name '{}' is operative and must end with 'S' (or use a CAT_/LKP_/LUT_ prefix)".format(table_name)
        )
    if table_name and _is_catalog_name(table_name) and table_name.endswith("S"):
        errors.append(
            "table_name '{}' has a catalog prefix and must be singular".format(table_name)
        )

    # 3.4: identifiers block keys + audit roles on columns.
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
            # 3.7: duplicate business-key column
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

    for col_name, col in columns.items():
        role = col.get("role")
        if role is None:
            continue
        # 3.4: invalid / audit roles rejected.
        if role in _AUDIT_ROLES:
            errors.append(
                "column '{}' has role '{}' which is no longer allowed; audit columns are ordinary data columns without a role".format(col_name, role)
            )
        elif role not in _VALID_ROLES:
            errors.append(
                "column '{}' has invalid role '{}'; allowed: {}".format(col_name, role, sorted(_VALID_ROLES))
            )
        # 3.5: internal_id in primary_key + naming.
        if role == "internal_id":
            if col_name.upper() not in pk_upper:
                errors.append(
                    "column '{}' has role internal_id but is not in primary_key".format(col_name)
                )
            expected = "{}_ID".format(table_name.upper())
            if col_name.upper() != expected:
                errors.append(
                    "column '{}' has role internal_id; expected name '{}'".format(col_name, expected)
                )
        # 3.6: public_id naming.
        if role == "public_id":
            expected = "{}_UUID".format(table_name.upper())
            if col_name.upper() != expected:
                errors.append(
                    "column '{}' has role public_id; expected name '{}'".format(col_name, expected)
                )

    # 3.8: public_id must be covered by an index (not necessarily unique).
    if isinstance(identifiers, dict):
        public_id = identifiers.get("public_id")
        if public_id:
            covered = any(public_id.upper() in cols for cols in _index_column_sets(data))
            if not covered:
                errors.append(
                    "public_id column '{}' must be covered by an index".format(public_id)
                )

        # 3.9: business_key must be covered by a unique index in declaration order.
        bk = identifiers.get("business_key")
        if isinstance(bk, dict) and bk:
            expected_cols = [str(v).upper() for v in bk.values() if v]
            idx_lists = _index_column_lists(data)
            unique_lists = [
                cols for cols, idx in zip(idx_lists, data.get("indexes", []))
                if isinstance(idx, dict) and idx.get("is_unique")
            ]
            if not any(cols == expected_cols for cols in unique_lists):
                errors.append(
                    "business_key columns {} must be covered by a unique index in that order".format(expected_cols)
                )

    return errors
