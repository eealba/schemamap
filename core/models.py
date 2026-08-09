"""
Domain model dataclasses.  The UI imports these; it never touches raw dicts.
"""
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional, Tuple


@dataclass
class SystemInfo:
    system_id: str
    system_name: str


@dataclass
class ModuleInfo:
    module_id: str
    module_name: str


@dataclass
class TableInfo:
    table_name: str
    description: str
    kingdom: Optional[int] = None
    system_id: Optional[str] = None
    module_id: Optional[str] = None
    identifiers: Optional[Dict[str, Any]] = None


_VALID_COLUMN_ROLES = {"internal_id", "public_id", "business_key"}


@dataclass
class OperationIdPolicy:
    propagation_header: str = "X-Operation-Id"
    required: bool = False

    @staticmethod
    def from_dict(d: Optional[Dict[str, Any]]) -> "OperationIdPolicy":
        if not d:
            return OperationIdPolicy()
        return OperationIdPolicy(
            propagation_header=str(d.get("propagation_header", "X-Operation-Id")),
            required=bool(d.get("required", False)),
        )

    def to_dict(self) -> Dict[str, Any]:
        return {
            "propagation_header": self.propagation_header,
            "required": self.required,
        }


@dataclass
class ColumnDef:
    name: str
    col_type: str
    nullable: bool
    is_hidden: bool
    length: Optional[int] = None
    precision: Optional[int] = None
    scale: Optional[int] = None
    is_autoincrement: bool = False
    is_app_sequence: bool = False
    sequence_format: Optional[str] = None
    timezone: Optional[str] = None   # only for TIMESTAMP WITH TIME ZONE
    unique_constraint: bool = False
    check_constraint: Optional[str] = None
    default_value: Optional[str] = None
    expression: Optional[str] = None  # only for VIRTUAL columns; opaque SQL text
    role: Optional[str] = None  # one of internal_id | public_id | business_key, or None

    @staticmethod
    def from_dict(d: dict) -> "ColumnDef":
        role = d.get("role")
        if role is not None and role not in _VALID_COLUMN_ROLES:
            raise ValueError(
                "Column '{}' has invalid role '{}'; must be one of {}".format(
                    d.get("name"), role, sorted(_VALID_COLUMN_ROLES)
                )
            )
        return ColumnDef(
            name=d["name"],
            col_type=d["type"],
            nullable=d.get("nullable", True),
            is_hidden=d.get("is_hidden", False),
            length=d.get("length"),
            precision=d.get("precision"),
            scale=d.get("scale"),
            is_autoincrement=d.get("is_autoincrement", False),
            is_app_sequence=d.get("is_app_sequence", False),
            sequence_format=d.get("sequence_format"),
            timezone=d.get("timezone"),
            unique_constraint=d.get("unique_constraint", False),
            check_constraint=d.get("check_constraint"),
            default_value=d.get("default_value"),
            expression=d.get("expression"),
            role=role,
        )

    def to_dict(self) -> dict:
        d: dict = {
            "name": self.name,
            "type": self.col_type,
            "nullable": self.nullable,
            "is_hidden": self.is_hidden,
        }
        if self.length is not None:
            d["length"] = self.length
        if self.precision is not None:
            d["precision"] = self.precision
        if self.scale is not None:
            d["scale"] = self.scale
        if self.is_autoincrement:
            d["is_autoincrement"] = True
        if self.is_app_sequence:
            d["is_app_sequence"] = True
        if self.sequence_format is not None:
            d["sequence_format"] = self.sequence_format
        if self.timezone is not None:
            d["timezone"] = self.timezone
        if self.unique_constraint:
            d["unique_constraint"] = True
        if self.check_constraint is not None:
            d["check_constraint"] = self.check_constraint
        if self.default_value is not None:
            d["default_value"] = self.default_value
        if self.expression is not None:
            d["expression"] = self.expression
        if self.role is not None:
            d["role"] = self.role
        return d


@dataclass
class ForeignKey:
    constraint_name: str
    columns: List[str]
    target_system: str
    target_module: str
    target_table: str
    target_columns: List[str]

    @staticmethod
    def from_dict(d: dict) -> "ForeignKey":
        return ForeignKey(
            constraint_name=d["constraint_name"],
            columns=d.get("columns", []),
            target_system=d.get("target_system", ""),
            target_module=d.get("target_module", ""),
            target_table=d.get("target_table", ""),
            target_columns=d.get("target_columns", []),
        )

    def to_dict(self) -> dict:
        return {
            "constraint_name": self.constraint_name,
            "columns": self.columns,
            "target_system": self.target_system,
            "target_module": self.target_module,
            "target_table": self.target_table,
            "target_columns": self.target_columns,
        }


@dataclass
class RelationEdge:
    constraint_name: str
    columns: List[str]
    target_columns: List[str]
    table: TableInfo
    resolved_target_column: Optional[str] = None
    matched_identifier_kind: Optional[str] = None  # "public_id" | "business_key" | None


@dataclass
class TableRelations:
    system_id: str
    module_id: str
    table_name: str
    dependencies: List[RelationEdge]
    dependents: List[RelationEdge]
    kingdom: Optional[int] = None
    description: str = ""


@dataclass
class ModuleEdge:
    source: TableInfo
    target: TableInfo
    constraint_name: str
    local_columns: List[str]
    target_columns: List[str]
    direction: str   # "internal" | "outgoing" | "incoming"


@dataclass
class ModuleRelations:
    system_id: str
    module_id: str
    nodes: List[TableInfo]
    edges: List[ModuleEdge]


@dataclass
class IndexDef:
    index_name: str
    is_unique: bool
    columns: List[Tuple[str, str]]   # (column_name, "ASC"|"DESC")

    @staticmethod
    def from_dict(d: dict) -> "IndexDef":
        raw_cols = d.get("columns", [])
        cols: List[Tuple[str, str]] = []
        for c in raw_cols:
            if isinstance(c, dict):
                cols.append((c.get("column_name", ""), c.get("order", "ASC")))
            else:
                cols.append((str(c), "ASC"))
        return IndexDef(
            index_name=d.get("index_name", ""),
            is_unique=d.get("is_unique", False),
            columns=cols,
        )

    def to_dict(self) -> dict:
        return {
            "index_name": self.index_name,
            "is_unique": self.is_unique,
            "columns": [{"column_name": c, "order": o} for c, o in self.columns],
        }


@dataclass
class TableData:
    table_name: str
    system_id: str
    module_id: str
    description: str
    columns: List[ColumnDef]
    primary_key: List[str]
    foreign_keys: List[ForeignKey]
    indexes: List[IndexDef]
    kingdom: Optional[int] = None
    identifiers: Optional[Dict[str, Any]] = None

    @staticmethod
    def from_dict(d: dict) -> "TableData":
        pk = d.get("primary_key") or []
        if isinstance(pk, str):
            pk = [pk]
        raw_identifiers = d.get("identifiers")
        if raw_identifiers is not None and not isinstance(raw_identifiers, dict):
            raise ValueError("identifiers must be an object")
        return TableData(
            table_name=d.get("table_name", ""),
            system_id=d.get("system_id", ""),
            module_id=d.get("module_id", ""),
            description=d.get("description", ""),
            columns=[ColumnDef.from_dict(c) for c in d.get("columns", [])],
            primary_key=pk,
            foreign_keys=[ForeignKey.from_dict(f) for f in d.get("foreign_keys", [])],
            indexes=[IndexDef.from_dict(i) for i in d.get("indexes", [])],
            kingdom=d.get("kingdom"),
            identifiers=raw_identifiers,
        )

    def to_dict(self) -> dict:
        d = {
            "table_name": self.table_name,
            "system_id": self.system_id,
            "module_id": self.module_id,
            "description": self.description,
            "columns": [c.to_dict() for c in self.columns],
            "primary_key": self.primary_key,
            "foreign_keys": [f.to_dict() for f in self.foreign_keys],
            "indexes": [i.to_dict() for i in self.indexes],
        }
        if self.kingdom is not None:
            d["kingdom"] = self.kingdom
        if self.identifiers is not None:
            d["identifiers"] = self.identifiers
        return d


@dataclass
class Query:
    name: str
    sql: str

    @staticmethod
    def from_dict(d: dict) -> "Query":
        return Query(name=d.get("name", ""), sql=d.get("sql", ""))

    def to_dict(self) -> dict:
        return {"name": self.name, "sql": self.sql}


@dataclass
class QuerySet:
    system_id: str
    module_id: str
    queries: List[Query]

    @staticmethod
    def from_dict(system_id: str, module_id: str, d: dict) -> "QuerySet":
        return QuerySet(
            system_id=system_id,
            module_id=module_id,
            queries=[Query.from_dict(q) for q in d.get("queries", [])],
        )

    def to_dict(self) -> dict:
        return {
            "system_id": self.system_id,
            "module_id": self.module_id,
            "queries": [q.to_dict() for q in self.queries],
        }


@dataclass
class LookupValue:
    """One row of a table's value set (seed data).

    `data` maps column names to JSON-native values (str / bool / int /
    float). Column membership and value types are validated at runtime
    against the sibling table definition; the owning `LookupValueSet`'s
    `key_column` selects the natural key used for lookup and dedup.
    """
    data: Dict[str, Any] = field(default_factory=dict)
    key_column: Optional[str] = None

    @staticmethod
    def from_dict(d: dict, key_column: Optional[str] = None) -> "LookupValue":
        if not isinstance(d, dict):
            raise ValueError("LookupValue row must be an object")
        return LookupValue(data=dict(d), key_column=key_column)

    def to_dict(self) -> dict:
        return dict(self.data)

    @property
    def code(self) -> Any:
        """Value of the set's key column for this row, if known."""
        if not self.key_column:
            return None
        return self.data.get(self.key_column)


@dataclass
class LookupValueSet:
    """All values for one table.

    Order is preserved (the grid renders in given order, sorted by
    key column at render time). `key_column` is the table's natural
    key column (business key / PK) used for dedup and lookup; codes
    are unique, enforced at save time and in `add`.
    """
    system_id: str
    module_id: str
    table_name: str
    key_column: Optional[str] = None
    values: List[LookupValue] = field(default_factory=list)

    @staticmethod
    def from_dict(d: dict, key_column: Optional[str] = None) -> "LookupValueSet":
        if not isinstance(d, dict):
            raise ValueError("LookupValueSet must be an object")
        return LookupValueSet(
            system_id=d.get("system_id", ""),
            module_id=d.get("module_id", ""),
            table_name=d.get("table_name", ""),
            key_column=key_column,
            values=[LookupValue.from_dict(r, key_column=key_column) for r in d.get("values", [])],
        )

    def to_dict(self) -> dict:
        return {
            "system_id": self.system_id,
            "module_id": self.module_id,
            "table_name": self.table_name,
            "values": [v.to_dict() for v in self.values],
        }

    def codes(self) -> List[Any]:
        if not self.key_column:
            return []
        return [v.data.get(self.key_column) for v in self.values]

    def by_code(self, code: Any) -> Optional[LookupValue]:
        if not self.key_column:
            return None
        for v in self.values:
            if v.data.get(self.key_column) == code:
                return v
        return None

    def add(self, value: LookupValue) -> None:
        if not self.key_column:
            raise ValueError("key_column not set; cannot dedupe rows")
        code = value.data.get(self.key_column)
        if self.by_code(code) is not None:
            raise ValueError("Duplicate key: {}".format(code))
        self.values.append(value)

    def remove(self, code: Any) -> bool:
        if not self.key_column:
            return False
        for i, v in enumerate(self.values):
            if v.data.get(self.key_column) == code:
                del self.values[i]
                return True
        return False
