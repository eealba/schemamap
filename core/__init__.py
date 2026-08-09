__version__ = "0.10.0"

from core.fk_naming import (
    generate_fk_constraint_name,
    generate_index_name,
    all_fk_names_for,
    all_index_names_for,
)
from core.identifier_routing import (
    resolve_fk_target_column,
    matched_identifier_kind,
)
from core.workspace import Workspace, WorkspaceError, ReadResult
from core.models import (
    SystemInfo, ModuleInfo, TableInfo, TableData, ColumnDef,
    ForeignKey, IndexDef, Query, QuerySet,
    RelationEdge, TableRelations, ModuleEdge, ModuleRelations,
    LookupValue, LookupValueSet,
    OperationIdPolicy,
)

__all__ = [
    "Workspace", "WorkspaceError", "ReadResult",
    "SystemInfo", "ModuleInfo", "TableInfo", "TableData", "ColumnDef",
    "ForeignKey", "IndexDef", "Query", "QuerySet",
    "RelationEdge", "TableRelations", "ModuleEdge", "ModuleRelations",
    "LookupValue", "LookupValueSet",
    "OperationIdPolicy",
    "generate_fk_constraint_name", "generate_index_name",
    "all_fk_names_for", "all_index_names_for",
    "resolve_fk_target_column", "matched_identifier_kind",
]
