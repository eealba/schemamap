import json
import os
import re
from typing import Any, Dict, List, Optional

_SCHEMA_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "schemas")

_TABLE_SCHEMA: Optional[dict] = None
_QUERIES_SCHEMA: Optional[dict] = None
_SYSTEMS_SCHEMA: Optional[dict] = None
_VALUES_SCHEMA: Optional[dict] = None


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
