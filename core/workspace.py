import json
import os
import re
import shutil
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple, Union

from core.models import TableInfo, RelationEdge, TableRelations

_RE_SYSTEM_ID = re.compile(r"^[a-z0-9_-]+$")


def resolve_key_column(table_data: Optional[dict]) -> Optional[str]:
    """Return the natural key column for a table definition: the
    `business_key` column when declared, else the first `primary_key`
    column. Used to key value rows and detect duplicates.
    """
    if not isinstance(table_data, dict):
        return None
    identifiers = table_data.get("identifiers")
    if isinstance(identifiers, dict):
        bk = identifiers.get("business_key")
        if isinstance(bk, dict):
            for col in bk.values():
                if col:
                    return str(col)
    pk = table_data.get("primary_key") or []
    if pk:
        return str(pk[0])
    return None


class WorkspaceError(Exception):
    pass


KINGDOM_LABELS = {
    1: "Entities",
    2: "Roles/Associations",
    3: "Catalogs/Lookups",
}
UNCLASSIFIED_LABEL = "Unclassified"


def kingdom_label(kingdom: Optional[int]) -> str:
    return KINGDOM_LABELS.get(kingdom, UNCLASSIFIED_LABEL) if kingdom in KINGDOM_LABELS else UNCLASSIFIED_LABEL


ReadResult = Tuple[Optional[Dict[str, Any]], List[str]]


class Workspace:

    def __init__(self, root: Union[str, os.PathLike]) -> None:
        self._root = Path(root).resolve()
        self._systems_path = self._root / "systems.json"
        self._rules_path = self._root / "rules.json"
        # cache stores {"data": dict, "warnings": list} per table
        self._table_cache: Dict[str, Dict[str, Any]] = {}
        self._rules_config: Optional[List[Dict[str, Any]]] = None
        # _rule_warnings stores per-table warnings from last rule validation
        self._rule_warnings: Dict[str, List[str]] = {}
        # Reverse-FK index: target_key (sys/mod/target) -> list[RelationEdge]
        # Built lazily on first get_table_relations() call, invalidated alongside
        # _table_cache so it stays coherent with save_table/delete_table/move_table.
        # ponytail: this is a workspace-wide scan cached in memory; trade-off is
        # first-call latency vs. per-render cost. Upgrade path: persist to disk
        # or partition by system to cap scan size.
        self._reverse_fk_cache: Optional[Dict[str, List[RelationEdge]]] = None
        # Cached operation_id policies keyed by system_id, computed on first
        # access. Per-system override (metadata.json) wins over the workspace
        # default (systems.json). ponytail: simple in-memory cache; if a
        # workspace later supports hot-reload of systems.json we will need to
        # invalidate this too.
        self._op_policy_cache: Dict[str, "OperationIdPolicy"] = {}

        if not self._root.exists():
            raise WorkspaceError("Workspace root does not exist: {}".format(self._root))
        if not self._root.is_dir():
            raise WorkspaceError("Workspace root is not a directory: {}".format(self._root))
        if not self._systems_path.exists():
            raise WorkspaceError("systems.json not found at {}".format(self._systems_path))

        try:
            self._systems_data = json.loads(self._systems_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as e:
            raise WorkspaceError("Parse error in systems.json: {}".format(e))

        if not isinstance(self._systems_data, dict) or "systems" not in self._systems_data:
            raise WorkspaceError("systems.json must contain a 'systems' array")
        if not isinstance(self._systems_data["systems"], list):
            raise WorkspaceError("'systems' must be an array")

    # ------------------------------------------------------------------ #
    # Private path helpers
    # ------------------------------------------------------------------ #

    def _system_path(self, system_id: str) -> Path:
        return self._root / system_id

    def _module_path(self, system_id: str, module_id: str) -> Path:
        return self._system_path(system_id) / module_id

    def _table_path(self, system_id: str, module_id: str, table_name: str) -> Path:
        return self._module_path(system_id, module_id) / "{}.json".format(table_name)

    def _queries_path(self, system_id: str, module_id: str) -> Path:
        return self._module_path(system_id, module_id) / "queries.json"

    def _values_path(self, system_id: str, module_id: str, table_name: str) -> Path:
        return self._module_path(system_id, module_id) / "{}.values.json".format(table_name)

    def _metadata_path(self, system_id: str) -> Path:
        return self._system_path(system_id) / "metadata.json"

    def _cache_key(self, system_id: str, module_id: str, table_name: str) -> str:
        return "{}/{}/{}".format(system_id, module_id, table_name)

    def _invalidate_module_cache(self, system_id: str, module_id: str) -> None:
        prefix = "{}/{}".format(system_id, module_id)
        self._table_cache = {k: v for k, v in self._table_cache.items() if not k.startswith(prefix)}
        if self._reverse_fk_cache is not None:
            self._reverse_fk_cache = None

    def _read_systems_json(self) -> Dict[str, Any]:
        return json.loads(self._systems_path.read_text(encoding="utf-8"))

    def _write_systems_json(self, data: Dict[str, Any]) -> None:
        self._systems_path.write_text(
            json.dumps(data, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )

    # ------------------------------------------------------------------ #
    # Rules
    # ------------------------------------------------------------------ #

    def load_rules(self) -> List[Dict[str, Any]]:
        if not self._rules_path.exists():
            self._rules_config = None
            self._rule_warnings = {}
            return []

        try:
            data = json.loads(self._rules_path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            self._rules_config = None
            return []

        if not isinstance(data, dict):
            self._rules_config = None
            return []

        from core.rules_engine import _RULE_REGISTRY

        raw_rules = data.get("rules", [])
        if not isinstance(raw_rules, list):
            self._rules_config = None
            return []

        valid_rules = []
        for rule_entry in raw_rules:
            if not isinstance(rule_entry, dict):
                continue
            rule_type = rule_entry.get("type", "")
            if rule_type not in _RULE_REGISTRY:
                continue
            valid_rules.append(rule_entry)

        self._rules_config = valid_rules
        return valid_rules

    def get_rules(self) -> Optional[List[Dict[str, Any]]]:
        if self._rules_config is None:
            self.load_rules()
        return self._rules_config

    def save_rules(self, rules_config: List[Dict[str, Any]]) -> None:
        self._rules_path.write_text(
            json.dumps({"rules": rules_config}, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        self._rules_config = rules_config

    # ------------------------------------------------------------------ #
    # Workspace Lifecycle
    # ------------------------------------------------------------------ #

    def detect_changes(self) -> Dict[str, List[Dict[str, str]]]:
        broken_refs: List[Dict[str, str]] = []
        orphans: List[Dict[str, str]] = []

        data = self._read_systems_json()
        fs_system_ids: set = set()

        try:
            with os.scandir(self._root) as entries:
                for entry in entries:
                    if entry.is_dir() and not entry.name.startswith("."):
                        fs_system_ids.add(entry.name)
        except PermissionError:
            pass

        declared_system_ids: set = set()
        for sys_entry in data.get("systems", []):
            sys_id = sys_entry.get("system_id", "")
            if not sys_id:
                continue
            declared_system_ids.add(sys_id)

            declared_mod_ids: set = set()
            for mod_entry in sys_entry.get("modules", []):
                mod_id = mod_entry.get("module_id", "")
                if not mod_id:
                    continue
                declared_mod_ids.add(mod_id)
                mod_dir = self._module_path(sys_id, mod_id)
                if not mod_dir.exists():
                    broken_refs.append({
                        "system_id": sys_id,
                        "module_id": mod_id,
                        "module_name": mod_entry.get("module_name", mod_id),
                    })

            # Check for orphan module directories inside declared systems
            sys_dir = self._system_path(sys_id)
            if sys_dir.exists():
                try:
                    with os.scandir(sys_dir) as entries:
                        for entry in entries:
                            if entry.is_dir() and entry.name not in declared_mod_ids and not entry.name.startswith("."):
                                orphans.append({
                                    "system_id": sys_id,
                                    "module_id": entry.name,
                                })
                except PermissionError:
                    pass

        for fs_sys_id in fs_system_ids:
            if fs_sys_id not in declared_system_ids and fs_sys_id != ".git":
                sys_dir = self._system_path(fs_sys_id)
                try:
                    with os.scandir(sys_dir) as entries:
                        for entry in entries:
                            if entry.is_dir() and not entry.name.startswith("."):
                                orphans.append({
                                    "system_id": fs_sys_id,
                                    "module_id": entry.name,
                                })
                except PermissionError:
                    pass

        return {"broken_refs": broken_refs, "orphans": orphans}

    def reconcile(self, resolution: Dict[str, List[Dict[str, str]]]) -> None:
        data = self._read_systems_json()
        systems = data.get("systems", [])

        for orphan in resolution.get("orphans", []):
            if orphan.get("action") != "integrate":
                continue
            sys_id = orphan["system_id"]
            mod_id = orphan["module_id"]

            sys_entry = None
            for s in systems:
                if s["system_id"] == sys_id:
                    sys_entry = s
                    break

            if sys_entry is None:
                systems.append({
                    "system_id": sys_id,
                    "system_name": orphan.get("system_name", sys_id),
                    "modules": [{"module_id": mod_id, "module_name": orphan.get("module_name", mod_id)}],
                })
            else:
                existing_mods = {m["module_id"] for m in sys_entry.get("modules", [])}
                if mod_id not in existing_mods:
                    sys_entry.setdefault("modules", []).append({
                        "module_id": mod_id,
                        "module_name": orphan.get("module_name", mod_id),
                    })

        for broken in resolution.get("broken_refs", []):
            if broken.get("action", "remove") != "remove":
                continue
            sys_id = broken["system_id"]
            mod_id = broken["module_id"]
            for sys_entry in systems:
                if sys_entry["system_id"] == sys_id:
                    sys_entry["modules"] = [
                        m for m in sys_entry.get("modules", [])
                        if m["module_id"] != mod_id
                    ]

        data["systems"] = systems
        self._write_systems_json(data)

    # ------------------------------------------------------------------ #
    # Discovery API
    # ------------------------------------------------------------------ #

    def list_systems(self) -> List[Dict[str, Any]]:
        data = self._read_systems_json()
        return [
            {"system_id": s["system_id"], "system_name": s["system_name"]}
            for s in data.get("systems", [])
        ]

    def list_modules(self, system_id: str) -> List[Dict[str, Any]]:
        data = self._read_systems_json()
        for sys_entry in data.get("systems", []):
            if sys_entry["system_id"] == system_id:
                return [
                    {"module_id": m["module_id"], "module_name": m["module_name"]}
                    for m in sys_entry.get("modules", [])
                ]
        raise ValueError("System not found: {}".format(system_id))

    def list_tables(self, system_id: str, module_id: str) -> List[TableInfo]:
        mod_dir = self._module_path(system_id, module_id)
        if not mod_dir.exists():
            return []

        tables: List[TableInfo] = []
        try:
            with os.scandir(mod_dir) as entries:
                for entry in entries:
                    if not entry.is_file() or not entry.name.endswith(".json"):
                        continue
                    if entry.name in ("queries.json", "metadata.json"):
                        continue
                    if entry.name.endswith(".values.json"):
                        continue

                    table_name = entry.name[:-5]
                    cache_key = self._cache_key(system_id, module_id, table_name)
                    from core.validation import validate_table

                    try:
                        content = json.loads(Path(entry.path).read_text(encoding="utf-8"))
                        warnings = validate_table(content)
                        warnings.extend(self._rule_warnings.get(cache_key, []))
                        self._table_cache[cache_key] = {"data": content, "warnings": warnings}
                        desc = content.get("description", "")
                        kingdom = content.get("kingdom")
                        if kingdom is not None and kingdom not in KINGDOM_LABELS:
                            kingdom = None
                    except (json.JSONDecodeError, OSError):
                        self._table_cache[cache_key] = {"data": {}, "warnings": ["Parse error in {}".format(entry.name)]}
                        desc = ""
                        kingdom = None

                    tables.append(TableInfo(table_name=table_name, description=desc, kingdom=kingdom))
        except PermissionError:
            pass

        return tables

    # ------------------------------------------------------------------ #
    # Table CRUD
    # ------------------------------------------------------------------ #

    def read_table(self, system_id: str, module_id: str, table_name: str) -> ReadResult:
        cache_key = self._cache_key(system_id, module_id, table_name)

        if cache_key in self._table_cache:
            entry = self._table_cache[cache_key]
            warnings = list(entry["warnings"])
            warnings.extend(self._rule_warnings.get(cache_key, []))
            return (entry["data"], warnings)

        path = self._table_path(system_id, module_id, table_name)
        if not path.exists():
            return (None, ["Table file not found: {}".format(path)])

        from core.validation import validate_table

        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            warnings = validate_table(data)
            warnings.extend(self._rule_warnings.get(cache_key, []))
            self._table_cache[cache_key] = {"data": data, "warnings": warnings}
            return (data, warnings)
        except json.JSONDecodeError as e:
            return (None, ["Parse error in {}: {}".format(path.name, e)])

    def save_table(self, system_id: str, module_id: str, data: dict) -> None:
        from core.validation import validate_table, validate_table_rules
        from core.models import TableData

        errs = validate_table(data)
        if errs:
            raise ValueError("Validation failed: {}".format("; ".join(errs)))

        rule_errs = validate_table_rules(data)
        if rule_errs:
            raise ValueError("Validation failed: {}".format("; ".join(rule_errs)))

        rules_config = self.get_rules()
        rule_errs: List[str] = []
        rule_warnings: List[str] = []
        if rules_config:
            from core.rules_engine import validate_rules, RulesContext
            from core.models import TableData as TD

            def _ctx_get_table(sid, mid, tname):
                path = self._table_path(sid, mid, tname)
                if not path.exists():
                    return None
                try:
                    raw = json.loads(path.read_text(encoding="utf-8"))
                    return TD.from_dict(raw)
                except Exception:
                    return None

            td = TableData.from_dict(data)
            context = RulesContext(_get_table=_ctx_get_table)
            violations = validate_rules(rules_config, td, context)
            for v in violations:
                if v.severity == "warning":
                    rule_warnings.append("[{}] {}".format(v.rule_name, v.message))
                else:
                    rule_errs.append("[{}] {}".format(v.rule_name, v.message))

        if rule_errs:
            raise ValueError("Rule validation failed: {}".format("; ".join(rule_errs)))

        if not _RE_SYSTEM_ID.match(system_id):
            raise ValueError("system_id '{}' does not match pattern ^[a-z0-9_-]+$".format(system_id))
        if not _RE_SYSTEM_ID.match(module_id):
            raise ValueError("module_id '{}' does not match pattern ^[a-z0-9_-]+$".format(module_id))
        if data.get("system_id") and data["system_id"] != system_id:
            raise ValueError("data.system_id '{}' does not match parameter '{}'".format(data["system_id"], system_id))
        if data.get("module_id") and data["module_id"] != module_id:
            raise ValueError("data.module_id '{}' does not match parameter '{}'".format(data["module_id"], module_id))

        table_name = data["table_name"]
        cache_key = self._cache_key(system_id, module_id, table_name)
        self._rule_warnings[cache_key] = rule_warnings

        mod_dir = self._module_path(system_id, module_id)
        mod_dir.mkdir(parents=True, exist_ok=True)

        path = self._table_path(system_id, module_id, table_name)
        path.write_text(
            json.dumps(data, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        self._invalidate_module_cache(system_id, module_id)

    def delete_table(self, system_id: str, module_id: str, table_name: str) -> None:
        path = self._table_path(system_id, module_id, table_name)
        if not path.exists():
            raise FileNotFoundError("Table file not found: {}".format(path))
        path.unlink()
        self._invalidate_module_cache(system_id, module_id)

    def move_table(self, system_id: str, from_module: str, to_module: str, table_name: str) -> None:
        src = self._table_path(system_id, from_module, table_name)
        if not src.exists():
            raise FileNotFoundError("Source table not found: {}".format(src))
        dst_dir = self._module_path(system_id, to_module)
        dst_dir.mkdir(parents=True, exist_ok=True)
        dst = self._table_path(system_id, to_module, table_name)
        if dst.exists():
            raise ValueError("Table already exists in target module: {}".format(dst))
        shutil.move(str(src), str(dst))
        self._invalidate_module_cache(system_id, from_module)
        self._invalidate_module_cache(system_id, to_module)

    def ensure_module(self, system_id: str, module_id: str, module_name: str = "") -> None:
        data = self._read_systems_json()
        sys_entry = None
        for s in data.get("systems", []):
            if s["system_id"] == system_id:
                sys_entry = s
                break
        if sys_entry is None:
            raise ValueError("System not found: {}".format(system_id))
        existing = [m for m in sys_entry.get("modules", []) if m["module_id"] == module_id]
        if existing:
            return
        sys_entry.setdefault("modules", []).append({
            "module_id": module_id,
            "module_name": module_name or module_id,
        })
        self._write_systems_json(data)
        self._module_path(system_id, module_id).mkdir(parents=True, exist_ok=True)

    # ------------------------------------------------------------------ #
    # Queries
    # ------------------------------------------------------------------ #

    def read_queries(self, system_id: str, module_id: str) -> ReadResult:
        path = self._queries_path(system_id, module_id)
        if not path.exists():
            return (None, ["queries.json not found at {}".format(path)])
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            return (data, [])
        except json.JSONDecodeError as e:
            return (None, ["Parse error in queries.json: {}".format(e)])

    def save_queries(self, system_id: str, module_id: str, data: dict) -> None:
        from core.validation import validate_queries

        errs = validate_queries(data)
        if errs:
            raise ValueError("Validation failed: {}".format("; ".join(errs)))
        mod_dir = self._module_path(system_id, module_id)
        mod_dir.mkdir(parents=True, exist_ok=True)
        path = self._queries_path(system_id, module_id)
        path.write_text(
            json.dumps(data, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )

    # ------------------------------------------------------------------ #
    # Catalog / Lookup Values
    # ------------------------------------------------------------------ #

    def list_values(self, system_id: str, module_id: str, table_name: str) -> List[str]:
        path = self._values_path(system_id, module_id, table_name)
        if not path.exists():
            return []
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            return []
        table_raw, _ = self.read_table(system_id, module_id, table_name)
        key_column = resolve_key_column(table_raw)
        if not key_column:
            return []
        return [str(r.get(key_column, "")) for r in data.get("values", []) if r.get(key_column)]

    def get_values(self, system_id: str, module_id: str, table_name: str) -> "LookupValueSet":
        from core.models import LookupValueSet

        empty = LookupValueSet(system_id=system_id, module_id=module_id,
                               table_name=table_name, values=[])
        path = self._values_path(system_id, module_id, table_name)
        if not path.exists():
            return empty
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as e:
            raise WorkspaceError("Parse error in {}: {}".format(path.name, e))
        from core.validation import validate_values
        table_raw, _ = self.read_table(system_id, module_id, table_name)
        key_column = resolve_key_column(table_raw)
        errs = validate_values(
            data,
            columns=(table_raw or {}).get("columns"),
            key_column=key_column,
        )
        if errs:
            raise WorkspaceError("Invalid values file {}: {}".format(path.name, "; ".join(errs)))
        # Normalise identity fields to the on-disk location in case the file
        # was hand-edited with stale values.
        data["system_id"] = system_id
        data["module_id"] = module_id
        data["table_name"] = table_name
        return LookupValueSet.from_dict(data, key_column=key_column)

    def save_values(self, value_set: "LookupValueSet") -> None:
        from core.validation import validate_values

        if not _RE_SYSTEM_ID.match(value_set.system_id):
            raise ValueError("system_id '{}' does not match pattern ^[a-z0-9_-]+$".format(value_set.system_id))
        if not _RE_SYSTEM_ID.match(value_set.module_id):
            raise ValueError("module_id '{}' does not match pattern ^[a-z0-9_-]+$".format(value_set.module_id))

        table_raw, _ = self.read_table(
            value_set.system_id, value_set.module_id, value_set.table_name
        )
        if table_raw is None:
            raise WorkspaceError(
                "Table '{}' not found; values require the sibling table definition".format(
                    value_set.table_name
                )
            )
        key_column = resolve_key_column(table_raw)
        if not key_column:
            raise WorkspaceError(
                "Cannot resolve a key column for table '{}'".format(value_set.table_name)
            )

        seen: set = set()
        for v in value_set.values:
            key = v.data.get(key_column)
            if key in seen:
                raise WorkspaceError(
                    "Duplicate key '{}' in values for column '{}'".format(key, key_column)
                )
            seen.add(key)

        data = value_set.to_dict()
        errs = validate_values(
            data,
            columns=table_raw.get("columns"),
            key_column=key_column,
        )
        if errs:
            raise WorkspaceError("Values validation failed: {}".format("; ".join(errs)))

        mod_dir = self._module_path(value_set.system_id, value_set.module_id)
        mod_dir.mkdir(parents=True, exist_ok=True)
        path = self._values_path(value_set.system_id, value_set.module_id, value_set.table_name)
        # Atomic write: write to a sibling temp file, then os.replace.
        tmp = path.with_suffix(path.suffix + ".tmp")
        tmp.write_text(
            json.dumps(data, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )
        os.replace(str(tmp), str(path))

    # ------------------------------------------------------------------ #
    # System Metadata
    # ------------------------------------------------------------------ #

    def read_system_metadata(self, system_id: str) -> ReadResult:
        path = self._metadata_path(system_id)
        if not path.exists():
            return (None, ["metadata.json not found at {}".format(path)])
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            return (data, [])
        except json.JSONDecodeError as e:
            return (None, ["Parse error in metadata.json: {}".format(e)])

    def save_system_metadata(self, system_id: str, data: dict) -> None:
        sys_dir = self._system_path(system_id)
        sys_dir.mkdir(parents=True, exist_ok=True)
        path = self._metadata_path(system_id)
        path.write_text(
            json.dumps(data, indent=2, ensure_ascii=False) + "\n",
            encoding="utf-8",
        )

    # ------------------------------------------------------------------ #
    # System & Module Management
    # ------------------------------------------------------------------ #

    def rename_system(self, system_id: str, new_name: str) -> None:
        data = self._read_systems_json()
        for s in data.get("systems", []):
            if s["system_id"] == system_id:
                s["system_name"] = new_name
        self._write_systems_json(data)

    # ------------------------------------------------------------------ #
    # Typed API (UI should use these instead of raw-dict methods)
    # ------------------------------------------------------------------ #

    def get_systems(self) -> "List[SystemInfo]":
        from core.models import SystemInfo
        data = self._read_systems_json()
        return [SystemInfo(s["system_id"], s["system_name"]) for s in data.get("systems", [])]

    def get_modules(self, system_id: str) -> "List[ModuleInfo]":
        from core.models import ModuleInfo
        data = self._read_systems_json()
        for s in data.get("systems", []):
            if s["system_id"] == system_id:
                return [ModuleInfo(m["module_id"], m["module_name"]) for m in s.get("modules", [])]
        raise ValueError("System not found: {}".format(system_id))

    def get_system(self, system_id: str) -> "SystemInfo":
        from core.models import SystemInfo
        for s in self.get_systems():
            if s.system_id == system_id:
                return s
        raise ValueError("System not found: {}".format(system_id))

    def get_operation_id_policy(self, system_id: str) -> "OperationIdPolicy":
        """Return the operation-id propagation policy for `system_id`.

        Resolution order: per-system `metadata.json` wins over the
        workspace-level `systems.json` block. Missing blocks return the
        default `OperationIdPolicy` (header `X-Operation-Id`, not required).
        """
        from core.models import OperationIdPolicy
        if system_id in self._op_policy_cache:
            return self._op_policy_cache[system_id]

        policy: Optional[OperationIdPolicy] = None

        meta_path = self._metadata_path(system_id)
        if meta_path.exists():
            try:
                meta_raw = json.loads(meta_path.read_text(encoding="utf-8"))
            except (json.JSONDecodeError, OSError):
                meta_raw = None
            if isinstance(meta_raw, dict) and isinstance(meta_raw.get("operation_id"), dict):
                policy = OperationIdPolicy.from_dict(meta_raw["operation_id"])

        if policy is None:
            sys_data = self._read_systems_json()
            for s in sys_data.get("systems", []):
                if s.get("system_id") == system_id:
                    op = s.get("operation_id")
                    if isinstance(op, dict):
                        policy = OperationIdPolicy.from_dict(op)
                    break

        if policy is None:
            policy = OperationIdPolicy()

        self._op_policy_cache[system_id] = policy
        return policy

    def get_table(self, system_id: str, module_id: str, table_name: str) -> "Optional[TableData]":
        from core.models import TableData
        raw, _ = self.read_table(system_id, module_id, table_name)
        if raw is None:
            return None
        return TableData.from_dict(raw)

    def put_table(self, td: "TableData") -> None:
        self.save_table(td.system_id, td.module_id, td.to_dict())

    # ------------------------------------------------------------------ #
    # Relationship resolution
    # ------------------------------------------------------------------ #

    def get_table_relations(self, system_id: str, module_id: str,
                            table_name: str) -> TableRelations:
        from core.identifier_routing import (
            resolve_fk_target_column,
            matched_identifier_kind,
        )
        td = self.get_table(system_id, module_id, table_name)
        dependencies: List[RelationEdge] = []
        if td is not None:
            for fk in td.foreign_keys:
                target = self._resolve_target_info(
                    fk.target_system, fk.target_module, fk.target_table
                )
                if target is None:
                    continue
                target_td = self.get_table(
                    fk.target_system, fk.target_module, fk.target_table
                )
                resolved = None
                kind = None
                if target_td is not None:
                    resolved = resolve_fk_target_column(target_td, fk.target_columns)
                    kind = matched_identifier_kind(target_td, resolved)
                dependencies.append(RelationEdge(
                    constraint_name=fk.constraint_name,
                    columns=list(fk.columns),
                    target_columns=list(fk.target_columns),
                    table=target,
                    resolved_target_column=resolved,
                    matched_identifier_kind=kind,
                ))

        reverse = self._get_reverse_index()
        target_key = self._cache_key(system_id, module_id, table_name)
        dependents = list(reverse.get(target_key, []))

        return TableRelations(
            system_id=system_id,
            module_id=module_id,
            table_name=table_name,
            dependencies=dependencies,
            dependents=dependents,
            kingdom=td.kingdom if td is not None else None,
            description=td.description if td is not None else "",
        )

    def get_module_relations(self, system_id: str, module_id: str,
                             allowed_tables: "Optional[set]" = None) -> "ModuleRelations":
        """Module-wide FK graph restricted to the visible in-module tables.

        Nodes are exactly the tables in `allowed_tables` (case-insensitive) that
        exist in the module; `allowed_tables is None` means "all tables in the
        module". An edge is emitted only when BOTH endpoints are visible nodes
        (an internal FK between two shown tables). Foreign keys pointing outside
        the module, to a filtered-out table, or to a missing table are skipped,
        so the graph only ever shows boxes that appear in the left-side list.
        """
        from core.models import ModuleEdge, ModuleRelations

        module_tables = self.list_tables(system_id, module_id)
        module_info_by_name = {t.table_name.lower(): t for t in module_tables}
        if allowed_tables is None:
            allowed = set(module_info_by_name.keys())
        else:
            allowed = {t.lower() for t in allowed_tables} & set(module_info_by_name.keys())

        nodes: Dict[str, TableInfo] = {}

        def _node(info: TableInfo) -> TableInfo:
            if info.table_name not in nodes:
                nodes[info.table_name] = TableInfo(
                    table_name=info.table_name,
                    description=info.description,
                    kingdom=info.kingdom,
                    system_id=system_id,
                    module_id=module_id,
                )
            return nodes[info.table_name]

        # every visible table is a node, even with no relations
        for lname in allowed:
            _node(module_info_by_name[lname])

        edges: List[ModuleEdge] = []
        for lname in allowed:
            tinfo = module_info_by_name[lname]
            td = self.get_table(system_id, module_id, tinfo.table_name)
            if td is None:
                continue
            for fk in td.foreign_keys:
                # both endpoints must be visible in-module tables
                if fk.target_system != system_id or fk.target_module != module_id:
                    continue
                target_lname = fk.target_table.lower()
                if target_lname not in allowed:
                    continue
                edges.append(ModuleEdge(
                    source=_node(tinfo),
                    target=_node(module_info_by_name[target_lname]),
                    constraint_name=fk.constraint_name,
                    local_columns=list(fk.columns),
                    target_columns=list(fk.target_columns),
                    direction="internal",
                ))

        return ModuleRelations(
            system_id=system_id, module_id=module_id,
            nodes=list(nodes.values()), edges=edges,
        )

    def _resolve_target_info(self, target_system: str, target_module: str,
                             target_table: str) -> Optional[TableInfo]:
        if not target_system or not target_module or not target_table:
            return None
        path = self._table_path(target_system, target_module, target_table)
        if not path.exists():
            return None
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            return None
        kingdom = data.get("kingdom")
        if kingdom is not None and kingdom not in KINGDOM_LABELS:
            kingdom = None
        return TableInfo(
            table_name=target_table,
            description=data.get("description", ""),
            kingdom=kingdom,
            system_id=target_system,
            module_id=target_module,
        )

    def _get_reverse_index(self) -> Dict[str, List[RelationEdge]]:
        if self._reverse_fk_cache is not None:
            return self._reverse_fk_cache

        from core.models import TableData

        index: Dict[str, List[RelationEdge]] = {}
        for sys_entry in self.list_systems():
            sid = sys_entry["system_id"]
            try:
                modules = self.list_modules(sid)
            except ValueError:
                continue
            for mod_entry in modules:
                mid = mod_entry["module_id"]
                for tinfo in self.list_tables(sid, mid):
                    td = self.get_table(sid, mid, tinfo.table_name)
                    if td is None:
                        continue
                    for fk in td.foreign_keys:
                        if not fk.target_system or not fk.target_module or not fk.target_table:
                            continue
                        if not self._table_path(fk.target_system, fk.target_module, fk.target_table).exists():
                            continue
                        target = self._resolve_target_info(
                            fk.target_system, fk.target_module, fk.target_table
                        )
                        if target is None:
                            continue
                        from core.identifier_routing import (
                            resolve_fk_target_column,
                            matched_identifier_kind,
                        )
                        resolved = resolve_fk_target_column(td, fk.target_columns)
                        kind = matched_identifier_kind(td, resolved)
                        key = self._cache_key(fk.target_system, fk.target_module, fk.target_table)
                        index.setdefault(key, []).append(RelationEdge(
                            constraint_name=fk.constraint_name,
                            columns=list(fk.columns),
                            target_columns=list(fk.target_columns),
                            table=TableInfo(
                                table_name=td.table_name,
                                description=td.description,
                                kingdom=td.kingdom,
                                system_id=sid,
                                module_id=mid,
                            ),
                            resolved_target_column=resolved,
                            matched_identifier_kind=kind,
                        ))
        self._reverse_fk_cache = index
        return index

    def get_queries(self, system_id: str, module_id: str) -> "Optional[QuerySet]":
        from core.models import QuerySet
        raw, _ = self.read_queries(system_id, module_id)
        if raw is None:
            return QuerySet(system_id=system_id, module_id=module_id, queries=[])
        return QuerySet.from_dict(system_id, module_id, raw)

    def put_queries(self, qs: "QuerySet") -> None:
        self.save_queries(qs.system_id, qs.module_id, qs.to_dict())

    def add_system(self, system_id: str, system_name: str) -> None:
        if not _RE_SYSTEM_ID.match(system_id):
            raise ValueError("system_id '{}' does not match pattern ^[a-z0-9_-]+$".format(system_id))

        data = self._read_systems_json()
        for s in data["systems"]:
            if s["system_id"] == system_id:
                raise ValueError("System already exists: {}".format(system_id))

        data["systems"].append({
            "system_id": system_id,
            "system_name": system_name,
            "modules": [],
        })
        self._write_systems_json(data)
        self._system_path(system_id).mkdir(parents=True, exist_ok=True)

    def remove_system(self, system_id: str) -> None:
        if not _RE_SYSTEM_ID.match(system_id):
            raise ValueError("system_id '{}' does not match pattern ^[a-z0-9_-]+$".format(system_id))

        data = self._read_systems_json()
        old_len = len(data["systems"])
        data["systems"] = [s for s in data["systems"] if s["system_id"] != system_id]
        if len(data["systems"]) == old_len:
            raise ValueError("System not found: {}".format(system_id))
        self._write_systems_json(data)
        sys_dir = self._system_path(system_id)
        if sys_dir.exists():
            shutil.rmtree(sys_dir)

    def add_module(self, system_id: str, module_id: str, module_name: str) -> None:
        if not _RE_SYSTEM_ID.match(system_id):
            raise ValueError("system_id '{}' does not match pattern ^[a-z0-9_-]+$".format(system_id))
        if not _RE_SYSTEM_ID.match(module_id):
            raise ValueError("module_id '{}' does not match pattern ^[a-z0-9_-]+$".format(module_id))

        data = self._read_systems_json()
        found = False
        for sys_entry in data.get("systems", []):
            if sys_entry["system_id"] == system_id:
                for m in sys_entry.get("modules", []):
                    if m["module_id"] == module_id:
                        raise ValueError("Module already exists: {} in system {}".format(module_id, system_id))
                sys_entry.setdefault("modules", []).append({
                    "module_id": module_id,
                    "module_name": module_name,
                })
                found = True
                break

        if not found:
            raise ValueError("System not found: {}".format(system_id))

        self._write_systems_json(data)
        self._module_path(system_id, module_id).mkdir(parents=True, exist_ok=True)

    def remove_module(self, system_id: str, module_id: str) -> None:
        if not _RE_SYSTEM_ID.match(system_id):
            raise ValueError("system_id '{}' does not match pattern ^[a-z0-9_-]+$".format(system_id))
        if not _RE_SYSTEM_ID.match(module_id):
            raise ValueError("module_id '{}' does not match pattern ^[a-z0-9_-]+$".format(module_id))

        data = self._read_systems_json()
        found_system = False
        found_module = False
        for sys_entry in data.get("systems", []):
            if sys_entry["system_id"] == system_id:
                found_system = True
                modules = sys_entry.get("modules", [])
                new_modules = [m for m in modules if m["module_id"] != module_id]
                if len(new_modules) < len(modules):
                    found_module = True
                sys_entry["modules"] = new_modules
                break

        if not found_system:
            raise ValueError("System not found: {}".format(system_id))
        if not found_module:
            raise ValueError("Module not found: {} in system {}".format(module_id, system_id))

        self._write_systems_json(data)
        mod_dir = self._module_path(system_id, module_id)
        if mod_dir.exists():
            shutil.rmtree(mod_dir)
