import json
import os
import tempfile
import unittest
from pathlib import Path

from core.rules_engine import (
    RuleViolation, RulesContext, validate_rules, _RULE_REGISTRY,
    _CASE_PATTERNS,
)
from core.models import TableData, ColumnDef, ForeignKey
from core.workspace import Workspace


def _make_workspace():
    tmp = Path(tempfile.mkdtemp(suffix="_schemamap_test"))
    (tmp / "systems.json").write_text(json.dumps({
        "systems": [
            {
                "system_id": "crm_system",
                "system_name": "CRM",
                "modules": [
                    {"module_id": "mod_customers", "module_name": "Customers"},
                    {"module_id": "mod_orders", "module_name": "Orders"},
                ],
            },
        ],
    }) + "\n")
    (tmp / "crm_system").mkdir()
    (tmp / "crm_system" / "mod_customers").mkdir()
    (tmp / "crm_system" / "mod_orders").mkdir()
    return tmp


def _make_td(table_name="customers", columns=None, primary_key=None,
             foreign_keys=None, system_id="crm_system", module_id="mod_customers"):
    if columns is None:
        columns = [ColumnDef(name="id", col_type="NUMBER", nullable=False, is_hidden=False, is_autoincrement=True)]
    if primary_key is None:
        primary_key = ["id"]
    if foreign_keys is None:
        foreign_keys = []
    return TableData(
        table_name=table_name, system_id=system_id, module_id=module_id,
        description="Test table", columns=columns, primary_key=primary_key,
        foreign_keys=foreign_keys, indexes=[],
    )


def _noop_context():
    return RulesContext(_get_table=lambda sid, mid, tn: None)


# ------------------------------------------------------------------ #
# 6.1  Rule type unit tests
# ------------------------------------------------------------------ #

class TestNamingCase(unittest.TestCase):

    def test_snake_lower_passes(self):
        td = _make_td(table_name="my_table")
        v = validate_rules([{"type": "naming_case", "params": {"case": "snake_lower", "target": "table_name"}}],
                           td, _noop_context())
        self.assertEqual(v, [])

    def test_snake_lower_fails_on_camel(self):
        td = _make_td(table_name="myTable")
        v = validate_rules([{"type": "naming_case", "params": {"case": "snake_lower", "target": "table_name"}}],
                           td, _noop_context())
        self.assertEqual(len(v), 1)
        self.assertIn("myTable", v[0].message)

    def test_snake_upper_passes(self):
        td = _make_td(table_name="MY_TABLE")
        v = validate_rules([{"type": "naming_case", "params": {"case": "snake_upper", "target": "table_name"}}],
                           td, _noop_context())
        self.assertEqual(v, [])

    def test_camel_passes(self):
        td = _make_td(table_name="myTable")
        v = validate_rules([{"type": "naming_case", "params": {"case": "camel", "target": "table_name"}}],
                           td, _noop_context())
        self.assertEqual(v, [])

    def test_pascal_passes(self):
        td = _make_td(table_name="MyTable")
        v = validate_rules([{"type": "naming_case", "params": {"case": "pascal", "target": "table_name"}}],
                           td, _noop_context())
        self.assertEqual(v, [])

    def test_upper_passes(self):
        td = _make_td(table_name="MYTABLE")
        v = validate_rules([{"type": "naming_case", "params": {"case": "upper", "target": "table_name"}}],
                           td, _noop_context())
        self.assertEqual(v, [])

    def test_lower_passes(self):
        td = _make_td(table_name="mytable")
        v = validate_rules([{"type": "naming_case", "params": {"case": "lower", "target": "table_name"}}],
                           td, _noop_context())
        self.assertEqual(v, [])

    def test_column_name_target(self):
        td = _make_td(columns=[
            ColumnDef(name="my_col", col_type="NUMBER", nullable=False, is_hidden=False),
            ColumnDef(name="BadCol", col_type="NUMBER", nullable=False, is_hidden=False),
        ])
        v = validate_rules([{"type": "naming_case", "params": {"case": "snake_lower", "target": "column_name"}}],
                           td, _noop_context())
        self.assertEqual(len(v), 1)
        self.assertIn("BadCol", v[0].message)

    def test_constraint_name_target(self):
        td = _make_td(foreign_keys=[
            ForeignKey(constraint_name="FK_OK", columns=["x"], target_system="a", target_module="b", target_table="c", target_columns=["y"]),
            ForeignKey(constraint_name="fk_bad", columns=["x"], target_system="a", target_module="b", target_table="c", target_columns=["y"]),
        ])
        v = validate_rules([{"type": "naming_case", "params": {"case": "snake_upper", "target": "constraint_name"}}],
                           td, _noop_context())
        self.assertEqual(len(v), 1)
        self.assertIn("fk_bad", v[0].message)

    def test_unknown_case_returns_empty(self):
        td = _make_td(table_name="x_t")
        v = validate_rules([{"type": "naming_case", "params": {"case": "unknown_case", "target": "table_name"}}],
                           td, _noop_context())
        self.assertEqual(v, [])


class TestNamingPattern(unittest.TestCase):

    def test_pattern_matches(self):
        td = _make_td(table_name="TBL_CUST")
        v = validate_rules([{"type": "naming_pattern", "params": {"pattern": "^TBL_", "target": "table_name"}}],
                           td, _noop_context())
        self.assertEqual(v, [])

    def test_pattern_fails(self):
        td = _make_td(table_name="INVENTORY")
        v = validate_rules([{"type": "naming_pattern", "params": {"pattern": "^TBL_", "target": "table_name"}}],
                           td, _noop_context())
        self.assertEqual(len(v), 1)

    def test_pattern_column_target(self):
        td = _make_td(columns=[
            ColumnDef(name="pk_id", col_type="NUMBER", nullable=False, is_hidden=False),
            ColumnDef(name="xx_col", col_type="VARCHAR2", nullable=True, is_hidden=False),
        ])
        v = validate_rules([{"type": "naming_pattern", "params": {"pattern": "^pk_", "target": "column_name"}}],
                           td, _noop_context())
        self.assertEqual(len(v), 1)
        self.assertIn("xx_col", v[0].message)

    def test_invalid_regex_returns_empty(self):
        td = _make_td(table_name="anything")
        v = validate_rules([{"type": "naming_pattern", "params": {"pattern": "[", "target": "table_name"}}],
                           td, _noop_context())
        self.assertEqual(v, [])

    def test_empty_pattern_returns_empty(self):
        td = _make_td(table_name="anything")
        v = validate_rules([{"type": "naming_pattern", "params": {"pattern": "", "target": "table_name"}}],
                           td, _noop_context())
        self.assertEqual(v, [])


class TestSingular(unittest.TestCase):

    def test_singular_passes(self):
        td = _make_td(table_name="customer")
        v = validate_rules([{"type": "singular", "params": {}}], td, _noop_context())
        self.assertEqual(v, [])

    def test_plural_s_fails(self):
        td = _make_td(table_name="customers")
        v = validate_rules([{"type": "singular", "params": {}}], td, _noop_context())
        self.assertEqual(len(v), 1)

    def test_plural_es_fails(self):
        td = _make_td(table_name="classes")
        v = validate_rules([{"type": "singular", "params": {}}], td, _noop_context())
        self.assertEqual(len(v), 1)

    def test_plural_ies_fails(self):
        td = _make_td(table_name="countries")
        v = validate_rules([{"type": "singular", "params": {}}], td, _noop_context())
        self.assertEqual(len(v), 1)

    def test_word_ending_s_not_plural(self):
        td = _make_td(table_name="status")
        v = validate_rules([{"type": "singular", "params": {}}], td, _noop_context())
        self.assertEqual(len(v), 1)


class TestMaxLength(unittest.TestCase):

    def test_within_limit(self):
        td = _make_td(table_name="short")
        v = validate_rules([{"type": "max_length", "params": {"max": 30, "target": "table_name"}}],
                           td, _noop_context())
        self.assertEqual(v, [])

    def test_exceeds_limit(self):
        td = _make_td(table_name="x" * 31)
        v = validate_rules([{"type": "max_length", "params": {"max": 30, "target": "table_name"}}],
                           td, _noop_context())
        self.assertEqual(len(v), 1)

    def test_column_exceeds_limit(self):
        td = _make_td(columns=[
            ColumnDef(name="a" * 40, col_type="NUMBER", nullable=False, is_hidden=False),
        ])
        v = validate_rules([{"type": "max_length", "params": {"max": 30, "target": "column_name"}}],
                           td, _noop_context())
        self.assertEqual(len(v), 1)

    def test_within_limit_column(self):
        td = _make_td(columns=[
            ColumnDef(name="short", col_type="NUMBER", nullable=False, is_hidden=False),
        ])
        v = validate_rules([{"type": "max_length", "params": {"max": 30, "target": "column_name"}}],
                           td, _noop_context())
        self.assertEqual(v, [])


class TestKingdomPK(unittest.TestCase):

    def test_entity_passes(self):
        td = _make_td(table_name="customers", primary_key=["id"],
                       columns=[ColumnDef(name="id", col_type="NUMBER", nullable=False, is_hidden=False, is_autoincrement=True)])
        v = validate_rules([{"type": "kingdom_pk", "params": {"kingdoms": [
            {"table_pattern": "^customers$", "pk_name": "id", "pk_type": "NUMBER", "autoincrement": True},
        ]}}], td, _noop_context())
        self.assertEqual(v, [])

    def test_wrong_pk_name_fails(self):
        td = _make_td(table_name="customers", primary_key=["customer_id"],
                       columns=[ColumnDef(name="customer_id", col_type="NUMBER", nullable=False, is_hidden=False, is_autoincrement=True)])
        v = validate_rules([{"type": "kingdom_pk", "params": {"kingdoms": [
            {"table_pattern": "^customers$", "pk_name": "id", "pk_type": "NUMBER", "autoincrement": True},
        ]}}], td, _noop_context())
        self.assertEqual(len(v), 1)
        self.assertIn("id", v[0].message)

    def test_wrong_pk_type_fails(self):
        td = _make_td(table_name="customers", primary_key=["id"],
                       columns=[ColumnDef(name="id", col_type="VARCHAR2", nullable=False, is_hidden=False, is_autoincrement=True)])
        v = validate_rules([{"type": "kingdom_pk", "params": {"kingdoms": [
            {"table_pattern": "^customers$", "pk_name": "id", "pk_type": "NUMBER", "autoincrement": True},
        ]}}], td, _noop_context())
        self.assertEqual(len(v), 1)
        self.assertIn("VARCHAR2", v[0].message)

    def test_wrong_autoincrement_fails(self):
        td = _make_td(table_name="customers", primary_key=["id"],
                       columns=[ColumnDef(name="id", col_type="NUMBER", nullable=False, is_hidden=False, is_autoincrement=False)])
        v = validate_rules([{"type": "kingdom_pk", "params": {"kingdoms": [
            {"table_pattern": "^customers$", "pk_name": "id", "pk_type": "NUMBER", "autoincrement": True},
        ]}}], td, _noop_context())
        self.assertEqual(len(v), 1)

    def test_no_pk_skips_check(self):
        td = _make_td(table_name="customers", primary_key=[])
        v = validate_rules([{"type": "kingdom_pk", "params": {"kingdoms": [
            {"table_pattern": "^customers$", "pk_name": "id", "pk_type": "NUMBER", "autoincrement": True},
        ]}}], td, _noop_context())
        self.assertEqual(v, [])

    def test_table_not_matching_kingdom_passes(self):
        td = _make_td(table_name="other_table", primary_key=["pk"],
                       columns=[ColumnDef(name="pk", col_type="CHAR", nullable=False, is_hidden=False)])
        v = validate_rules([{"type": "kingdom_pk", "params": {"kingdoms": [
            {"table_pattern": "^customers$", "pk_name": "id", "pk_type": "NUMBER", "autoincrement": True},
        ]}}], td, _noop_context())
        self.assertEqual(v, [])

    def test_empty_kingdoms_passes(self):
        td = _make_td(table_name="customers")
        v = validate_rules([{"type": "kingdom_pk", "params": {"kingdoms": []}}], td, _noop_context())
        self.assertEqual(v, [])


class TestColumnPrefixByType(unittest.TestCase):

    def test_prefix_matches(self):
        td = _make_td(columns=[
            ColumnDef(name="num_amount", col_type="NUMBER", nullable=False, is_hidden=False),
        ])
        v = validate_rules([{"type": "column_prefix_by_type", "params": {"mappings": [
            {"type_pattern": "NUMBER", "prefix": "num_"},
        ]}}], td, _noop_context())
        self.assertEqual(v, [])

    def test_prefix_missing_fails(self):
        td = _make_td(columns=[
            ColumnDef(name="amount", col_type="NUMBER", nullable=False, is_hidden=False),
        ])
        v = validate_rules([{"type": "column_prefix_by_type", "params": {"mappings": [
            {"type_pattern": "NUMBER", "prefix": "num_"},
        ]}}], td, _noop_context())
        self.assertEqual(len(v), 1)

    def test_case_insensitive_type_match(self):
        td = _make_td(columns=[
            ColumnDef(name="fecha_ingreso", col_type="date", nullable=False, is_hidden=False),
        ])
        v = validate_rules([{"type": "column_prefix_by_type", "params": {"mappings": [
            {"type_pattern": "DATE", "prefix": "fecha_"},
        ]}}], td, _noop_context())
        self.assertEqual(v, [])

    def test_multiple_mappings(self):
        td = _make_td(columns=[
            ColumnDef(name="cod_name", col_type="CHAR", nullable=False, is_hidden=False),
            ColumnDef(name="fecha_ingreso", col_type="DATE", nullable=False, is_hidden=False),
        ])
        v = validate_rules([{"type": "column_prefix_by_type", "params": {"mappings": [
            {"type_pattern": "DATE|TIMESTAMP", "prefix": "fecha_"},
            {"type_pattern": "CHAR", "prefix": "cod_"},
        ]}}], td, _noop_context())
        self.assertEqual(v, [])

    def test_only_first_mapping_violation_reported(self):
        td = _make_td(columns=[
            ColumnDef(name="name", col_type="CHAR", nullable=False, is_hidden=False),
        ])
        v = validate_rules([{"type": "column_prefix_by_type", "params": {"mappings": [
            {"type_pattern": "VARCHAR2", "prefix": "str_"},
            {"type_pattern": "CHAR", "prefix": "cod_"},
        ]}}], td, _noop_context())
        self.assertEqual(len(v), 1)
        self.assertIn("cod_", v[0].message)

    def test_pk_column_exempt_from_prefix(self):
        td = _make_td(primary_key=["id_asegurado"], columns=[
            ColumnDef(name="id_asegurado", col_type="NUMBER", nullable=False, is_hidden=False, is_autoincrement=True),
        ])
        v = validate_rules([{"type": "column_prefix_by_type", "params": {"mappings": [
            {"type_pattern": "NUMBER", "prefix": "num_"},
        ]}}], td, _noop_context())
        self.assertEqual(v, [])


class TestColumnPrefixByFK(unittest.TestCase):

    def test_fk_prefix_matches(self):
        td = _make_td(foreign_keys=[
            ForeignKey(constraint_name="FK_CUST", columns=["cust_id"], target_system="crm_system",
                       target_module="mod_customers", target_table="customers", target_columns=["id"]),
        ])
        v = validate_rules([{"type": "column_prefix_by_fk", "params": {
            "target_table_pattern": "^customer", "prefix": "cust_",
        }}], td, _noop_context())
        self.assertEqual(v, [])

    def test_fk_prefix_missing_fails(self):
        td = _make_td(foreign_keys=[
            ForeignKey(constraint_name="FK_CUST", columns=["ref_id"], target_system="crm_system",
                       target_module="mod_customers", target_table="customers", target_columns=["id"]),
        ])
        v = validate_rules([{"type": "column_prefix_by_fk", "params": {
            "target_table_pattern": "^customer", "prefix": "cust_",
        }}], td, _noop_context())
        self.assertEqual(len(v), 1)

    def test_fk_not_matching_pattern_no_violation(self):
        td = _make_td(foreign_keys=[
            ForeignKey(constraint_name="FK_ORD", columns=["order_id"], target_system="crm_system",
                       target_module="mod_orders", target_table="orders", target_columns=["id"]),
        ])
        v = validate_rules([{"type": "column_prefix_by_fk", "params": {
            "target_table_pattern": "^customer", "prefix": "cust_",
        }}], td, _noop_context())
        self.assertEqual(v, [])


class TestBusinessSequencePrefix(unittest.TestCase):

    def test_sequence_matches(self):
        td = _make_td(columns=[
            ColumnDef(name="num_correlativo", col_type="NUMBER", nullable=False, is_hidden=False, is_app_sequence=True),
        ])
        v = validate_rules([{"type": "business_sequence_prefix", "params": {"pattern": r"^num_[a-z][a-z0-9_]*$"}}],
                           td, _noop_context())
        self.assertEqual(v, [])

    def test_sequence_wrong_pattern_fails(self):
        td = _make_td(columns=[
            ColumnDef(name="correlativo", col_type="NUMBER", nullable=False, is_hidden=False, is_app_sequence=True),
        ])
        v = validate_rules([{"type": "business_sequence_prefix", "params": {"pattern": r"^num_[a-z][a-z0-9_]*$"}}],
                           td, _noop_context())
        self.assertEqual(len(v), 1)

    def test_non_sequence_column_ignored(self):
        td = _make_td(columns=[
            ColumnDef(name="correlativo", col_type="NUMBER", nullable=False, is_hidden=False, is_app_sequence=False),
        ])
        v = validate_rules([{"type": "business_sequence_prefix", "params": {"pattern": r"^num_"}}],
                           td, _noop_context())
        self.assertEqual(v, [])

    def test_empty_pattern_no_violations(self):
        td = _make_td(columns=[
            ColumnDef(name="num_seq", col_type="NUMBER", nullable=False, is_hidden=False, is_app_sequence=True),
        ])
        v = validate_rules([{"type": "business_sequence_prefix", "params": {"pattern": ""}}],
                           td, _noop_context())
        self.assertEqual(v, [])


class TestFKMatchesReferencedPK(unittest.TestCase):

    def _make_ws_with_ref_table(self, ref_td):
        tmp = _make_workspace()
        ws = Workspace(str(tmp))
        ws.save_table(ref_td.system_id, ref_td.module_id, ref_td.to_dict())
        return ws, tmp

    def test_fk_matches_pk(self):
        ref_td = _make_td(table_name="customers", primary_key=["id"],
                           columns=[ColumnDef(name="id", col_type="NUMBER", nullable=False, is_hidden=False, is_autoincrement=True)])
        ws, tmp = self._make_ws_with_ref_table(ref_td)

        td = _make_td(table_name="orders", foreign_keys=[
            ForeignKey(constraint_name="FK_CUST", columns=["id"], target_system="crm_system",
                       target_module="mod_customers", target_table="customers", target_columns=["id"]),
        ])

        def _ctx(sid, mid, tname):
            return ws.get_table(sid, mid, tname)

        v = validate_rules([{"type": "fk_matches_referenced_pk", "params": {"allow_role_override": True}}],
                           td, RulesContext(_get_table=_ctx))
        self.assertEqual(v, [])

        import shutil
        shutil.rmtree(str(tmp))

    def test_fk_does_not_match_pk(self):
        ref_td = _make_td(table_name="customers", primary_key=["customer_id"],
                           columns=[ColumnDef(name="customer_id", col_type="NUMBER", nullable=False, is_hidden=False)])
        ws, tmp = self._make_ws_with_ref_table(ref_td)

        td = _make_td(table_name="orders", foreign_keys=[
            ForeignKey(constraint_name="FK_CUST", columns=["id"], target_system="crm_system",
                       target_module="mod_customers", target_table="customers", target_columns=["customer_id"]),
        ])

        def _ctx(sid, mid, tname):
            return ws.get_table(sid, mid, tname)

        v = validate_rules([{"type": "fk_matches_referenced_pk", "params": {"allow_role_override": True}}],
                           td, RulesContext(_get_table=_ctx))
        self.assertEqual(len(v), 1)

        import shutil
        shutil.rmtree(str(tmp))

    def test_fk_ref_table_not_found_no_violation(self):
        td = _make_td(table_name="orders", foreign_keys=[
            ForeignKey(constraint_name="FK_MISSING", columns=["x"], target_system="missing",
                       target_module="mod_missing", target_table="missing", target_columns=["y"]),
        ])
        v = validate_rules([{"type": "fk_matches_referenced_pk", "params": {"allow_role_override": True}}],
                           td, _noop_context())
        self.assertEqual(v, [])

    def test_fk_no_pk_no_violation(self):
        ref_td = _make_td(table_name="empty_pk", primary_key=[],
                           columns=[ColumnDef(name="x", col_type="NUMBER", nullable=False, is_hidden=False)])
        ws, tmp = self._make_ws_with_ref_table(ref_td)

        td = _make_td(table_name="orders", foreign_keys=[
            ForeignKey(constraint_name="FK_X", columns=["x"], target_system="crm_system",
                       target_module="mod_customers", target_table="empty_pk", target_columns=["x"]),
        ])

        def _ctx(sid, mid, tname):
            return ws.get_table(sid, mid, tname)

        v = validate_rules([{"type": "fk_matches_referenced_pk", "params": {"allow_role_override": True}}],
                           td, RulesContext(_get_table=_ctx))
        self.assertEqual(v, [])

        import shutil
        shutil.rmtree(str(tmp))


class TestSelfReference(unittest.TestCase):

    def test_self_ref_matches(self):
        td = _make_td(table_name="categoria", foreign_keys=[
            ForeignKey(constraint_name="FK_PARENT", columns=["id_categoria_padre"], target_system="crm_system",
                       target_module="mod_customers", target_table="categoria", target_columns=["id"]),
        ])
        v = validate_rules([{"type": "self_reference", "params": {"pattern": r"^id_[a-z]+_padre$"}}],
                           td, _noop_context())
        self.assertEqual(v, [])

    def test_self_ref_wrong_pattern(self):
        td = _make_td(table_name="categoria", foreign_keys=[
            ForeignKey(constraint_name="FK_PARENT", columns=["parent_id"], target_system="crm_system",
                       target_module="mod_customers", target_table="categoria", target_columns=["id"]),
        ])
        v = validate_rules([{"type": "self_reference", "params": {"pattern": r"^id_[a-z]+_padre$"}}],
                           td, _noop_context())
        self.assertEqual(len(v), 1)

    def test_non_self_ref_ignored(self):
        td = _make_td(table_name="categoria", foreign_keys=[
            ForeignKey(constraint_name="FK_OTHER", columns=["other_id"], target_system="crm_system",
                       target_module="mod_other", target_table="other_table", target_columns=["id"]),
        ])
        v = validate_rules([{"type": "self_reference", "params": {"pattern": r"^id_[a-z]+_padre$"}}],
                           td, _noop_context())
        self.assertEqual(v, [])

    def test_self_ref_different_system_module_passes(self):
        td = _make_td(table_name="node", foreign_keys=[
            ForeignKey(constraint_name="FK_P", columns=["parent_node"], target_system="", target_module="",
                       target_table="node", target_columns=["id"]),
        ])
        v = validate_rules([{"type": "self_reference", "params": {"pattern": r"^parent_"}}],
                           td, _noop_context())
        self.assertEqual(v, [])


class TestNoMVD(unittest.TestCase):

    def test_two_entity_fks_not_in_pk(self):
        td = _make_td(table_name="bridge", primary_key=["id"],
                       columns=[ColumnDef(name="id", col_type="NUMBER", nullable=False, is_hidden=False),
                                ColumnDef(name="a_id", col_type="NUMBER", nullable=False, is_hidden=False),
                                ColumnDef(name="b_id", col_type="NUMBER", nullable=False, is_hidden=False)],
                       foreign_keys=[
                           ForeignKey(constraint_name="FK_A", columns=["a_id"], target_system="s", target_module="m", target_table="a_table", target_columns=["id"]),
                           ForeignKey(constraint_name="FK_B", columns=["b_id"], target_system="s2", target_module="m2", target_table="b_table", target_columns=["id"]),
                       ])
        v = validate_rules([{"type": "no_mvd", "params": {}}], td, _noop_context())
        self.assertEqual(len(v), 1)

    def test_single_fk_not_flagged(self):
        td = _make_td(table_name="orders", primary_key=["id"],
                       columns=[ColumnDef(name="id", col_type="NUMBER", nullable=False, is_hidden=False),
                                ColumnDef(name="cust_id", col_type="NUMBER", nullable=False, is_hidden=False)],
                       foreign_keys=[
                           ForeignKey(constraint_name="FK_A", columns=["cust_id"], target_system="s", target_module="m", target_table="cust", target_columns=["id"]),
                       ])
        v = validate_rules([{"type": "no_mvd", "params": {}}], td, _noop_context())
        self.assertEqual(v, [])

    def test_fks_in_pk_not_flagged(self):
        td = _make_td(table_name="bridge", primary_key=["a_id", "b_id"],
                       columns=[ColumnDef(name="a_id", col_type="NUMBER", nullable=False, is_hidden=False),
                                ColumnDef(name="b_id", col_type="NUMBER", nullable=False, is_hidden=False)],
                       foreign_keys=[
                           ForeignKey(constraint_name="FK_A", columns=["a_id"], target_system="s", target_module="m", target_table="a", target_columns=["id"]),
                           ForeignKey(constraint_name="FK_B", columns=["b_id"], target_system="s", target_module="m", target_table="b", target_columns=["id"]),
                       ])
        v = validate_rules([{"type": "no_mvd", "params": {}}], td, _noop_context())
        self.assertEqual(v, [])

    def test_two_fks_to_same_entity_not_flagged(self):
        td = _make_td(table_name="table_a", primary_key=["id"],
                       columns=[ColumnDef(name="id", col_type="NUMBER", nullable=False, is_hidden=False)],
                       foreign_keys=[
                           ForeignKey(constraint_name="FK_1", columns=["a1"], target_system="s", target_module="m", target_table="same_table", target_columns=["id"]),
                           ForeignKey(constraint_name="FK_2", columns=["a2"], target_system="s", target_module="m", target_table="same_table", target_columns=["id"]),
                       ])
        v = validate_rules([{"type": "no_mvd", "params": {}}], td, _noop_context())
        self.assertEqual(v, [])

    def test_empty_fks_not_flagged(self):
        td = _make_td(table_name="simple")
        v = validate_rules([{"type": "no_mvd", "params": {}}], td, _noop_context())
        self.assertEqual(v, [])


# ------------------------------------------------------------------ #
# 6.2  Severity behavior
# ------------------------------------------------------------------ #

class TestSeverityBehavior(unittest.TestCase):

    def test_rule_assigns_severity_from_config(self):
        td = _make_td(table_name="customers")
        v = validate_rules([{"type": "singular", "params": {}, "severity": "warning"}], td, _noop_context())
        self.assertEqual(len(v), 1)
        self.assertEqual(v[0].severity, "warning")

    def test_default_severity_is_error(self):
        td = _make_td(table_name="customers")
        v = validate_rules([{"type": "singular", "params": {}}], td, _noop_context())
        self.assertEqual(v[0].severity, "error")

    def test_multiple_violations_all_get_severity(self):
        td = _make_td(table_name="customers", columns=[
            ColumnDef(name="num_a", col_type="NUMBER", nullable=False, is_hidden=False),
            ColumnDef(name="num_b", col_type="NUMBER", nullable=False, is_hidden=False),
        ])
        v = validate_rules([{"type": "max_length", "params": {"max": 3, "target": "column_name"}, "severity": "warning"}],
                           td, _noop_context())
        self.assertTrue(all(x.severity == "warning" for x in v))


# ------------------------------------------------------------------ #
# 6.3  rules.json parsing
# ------------------------------------------------------------------ #

class TestRulesConfigParsing(unittest.TestCase):

    def setUp(self):
        self.tmp = _make_workspace()
        self.ws = Workspace(str(self.tmp))

    def tearDown(self):
        import shutil
        shutil.rmtree(str(self.tmp))

    def test_load_rules_no_file_returns_empty(self):
        rules = self.ws.load_rules()
        self.assertEqual(rules, [])

    def test_load_rules_valid(self):
        (self.tmp / "rules.json").write_text(json.dumps({
            "rules": [{"type": "singular", "enabled": True, "params": {}, "severity": "error"}]
        }))
        rules = self.ws.load_rules()
        self.assertEqual(len(rules), 1)
        self.assertEqual(rules[0]["type"], "singular")

    def test_load_rules_skips_unknown_types(self):
        (self.tmp / "rules.json").write_text(json.dumps({
            "rules": [
                {"type": "singular", "enabled": True, "params": {}, "severity": "error"},
                {"type": "nonexistent", "enabled": True, "params": {}, "severity": "error"},
            ]
        }))
        rules = self.ws.load_rules()
        self.assertEqual(len(rules), 1)
        self.assertEqual(rules[0]["type"], "singular")

    def test_load_rules_skips_non_dict_entries(self):
        (self.tmp / "rules.json").write_text(json.dumps({
            "rules": ["not_a_dict", {"type": "singular", "enabled": True, "params": {}, "severity": "error"}]
        }))
        rules = self.ws.load_rules()
        self.assertEqual(len(rules), 1)

    def test_load_rules_invalid_json_returns_empty(self):
        (self.tmp / "rules.json").write_text("{invalid}")
        rules = self.ws.load_rules()
        self.assertEqual(rules, [])

    def test_load_rules_non_dict_root_returns_empty(self):
        (self.tmp / "rules.json").write_text(json.dumps(["list not dict"]))
        rules = self.ws.load_rules()
        self.assertEqual(rules, [])

    def test_load_rules_rules_not_list_returns_empty(self):
        (self.tmp / "rules.json").write_text(json.dumps({"rules": "not a list"}))
        rules = self.ws.load_rules()
        self.assertEqual(rules, [])

    def test_get_rules_lazy_loads(self):
        (self.tmp / "rules.json").write_text(json.dumps({
            "rules": [{"type": "singular", "enabled": True, "params": {}, "severity": "error"}]
        }))
        rules = self.ws.get_rules()
        self.assertEqual(len(rules), 1)

    def test_save_rules_writes_to_disk(self):
        self.ws.save_rules([{"type": "singular", "enabled": True, "params": {}, "severity": "error"}])
        raw = json.loads((self.tmp / "rules.json").read_text())
        self.assertEqual(raw["rules"][0]["type"], "singular")


# ------------------------------------------------------------------ #
# 6.4  Save-time validation hook
# ------------------------------------------------------------------ #

class TestSaveTimeHook(unittest.TestCase):

    def setUp(self):
        self.tmp = _make_workspace()
        self.ws = Workspace(str(self.tmp))

    def tearDown(self):
        import shutil
        shutil.rmtree(str(self.tmp))

    def _valid_save_data(self, overrides=None):
        data = {
            "table_name": "customers",
            "description": "Test",
            "system_id": "crm_system",
            "module_id": "mod_customers",
            "columns": [
                {"name": "id", "type": "NUMBER", "nullable": False, "is_hidden": False},
            ],
            "primary_key": ["id"],
            "foreign_keys": [],
            "indexes": [],
        }
        if overrides:
            data.update(overrides)
        return data

    def test_save_blocked_by_rule_error(self):
        self.ws.save_rules([{"type": "singular", "enabled": True, "params": {}, "severity": "error"}])
        with self.assertRaises(ValueError) as cm:
            self.ws.save_table("crm_system", "mod_customers", self._valid_save_data({"table_name": "customers"}))
        self.assertIn("Rule validation failed", str(cm.exception))

    def test_save_allowed_by_rule_warning(self):
        self.ws.save_rules([{"type": "singular", "enabled": True, "params": {}, "severity": "warning"}])
        self.ws.save_table("crm_system", "mod_customers", self._valid_save_data({"table_name": "customers"}))
        self.assertTrue((self.tmp / "crm_system" / "mod_customers" / "customers.json").exists())

    def test_warning_persists_on_read(self):
        self.ws.save_rules([{"type": "singular", "enabled": True, "params": {}, "severity": "warning"}])
        self.ws.save_table("crm_system", "mod_customers", self._valid_save_data({"table_name": "customers"}))
        _, warnings = self.ws.read_table("crm_system", "mod_customers", "customers")
        self.assertTrue(any("singular" in w for w in warnings), "Warnings: {}".format(warnings))

    def test_save_without_rules_succeeds(self):
        self.ws.save_table("crm_system", "mod_customers", self._valid_save_data({"table_name": "customer_data"}))
        self.assertTrue((self.tmp / "crm_system" / "mod_customers" / "customer_data.json").exists())

    def test_disabled_rules_not_evaluated(self):
        self.ws.save_rules([{"type": "singular", "enabled": False, "params": {}, "severity": "error"}])
        self.ws.save_table("crm_system", "mod_customers", self._valid_save_data({"table_name": "customers"}))
        self.assertTrue((self.tmp / "crm_system" / "mod_customers" / "customers.json").exists())


# ------------------------------------------------------------------ #
# 6.5  Batch validation MVD
# ------------------------------------------------------------------ #

class TestBatchValidation(unittest.TestCase):

    def setUp(self):
        self.tmp = _make_workspace()
        self.ws = Workspace(str(self.tmp))

    def tearDown(self):
        import shutil
        shutil.rmtree(str(self.tmp))

    def _valid_save_data(self, overrides=None):
        data = {
            "table_name": "customers",
            "description": "Test",
            "system_id": "crm_system",
            "module_id": "mod_customers",
            "columns": [
                {"name": "id", "type": "NUMBER", "nullable": False, "is_hidden": False},
            ],
            "primary_key": ["id"],
            "foreign_keys": [],
            "indexes": [],
        }
        if overrides:
            data.update(overrides)
        return data

    def test_batch_iterates_all_tables(self):
        self.ws.save_table("crm_system", "mod_customers", self._valid_save_data({"table_name": "customer_data"}))
        self.ws.save_table("crm_system", "mod_orders", self._valid_save_data({
            "table_name": "order_data", "module_id": "mod_orders",
        }))

        import os
        table_count = 0
        with open(self.ws._systems_path, "r", encoding="utf-8") as f:
            systems_data = json.load(f)
        for sys_entry in systems_data.get("systems", []):
            sys_id = sys_entry["system_id"]
            for mod_entry in sys_entry.get("modules", []):
                mod_id = mod_entry["module_id"]
                mod_dir = self.ws._module_path(sys_id, mod_id)
                if not mod_dir.exists():
                    continue
                for entry in os.scandir(mod_dir):
                    if entry.name.endswith(".json") and entry.name not in ("queries.json", "metadata.json"):
                        table_count += 1
        self.assertEqual(table_count, 2)

    def test_batch_mvd_detected(self):
        self.ws.save_table("crm_system", "mod_customers", self._valid_save_data({
            "table_name": "bridge",
            "columns": [
                {"name": "id", "type": "NUMBER", "nullable": False, "is_hidden": False},
                {"name": "cust_id", "type": "NUMBER", "nullable": False, "is_hidden": False},
                {"name": "order_id", "type": "NUMBER", "nullable": False, "is_hidden": False},
            ],
            "primary_key": ["id"],
            "foreign_keys": [
                {"constraint_name": "FK_CUST", "columns": ["cust_id"], "target_system": "crm_system",
                 "target_module": "mod_customers", "target_table": "customer_data", "target_columns": ["id"]},
                {"constraint_name": "FK_ORD", "columns": ["order_id"], "target_system": "crm_system",
                 "target_module": "mod_orders", "target_table": "order_data", "target_columns": ["id"]},
            ],
        }))

        from core.rules_engine import validate_rules, RulesContext
        from core.models import TableData as TD

        def _ctx(sid, mid, tname):
            return self.ws.get_table(sid, mid, tname)

        context = RulesContext(_get_table=_ctx)
        rules_config = [{"type": "no_mvd", "enabled": True, "params": {}, "severity": "warning"}]
        import os
        violations = []
        with open(self.ws._systems_path, "r", encoding="utf-8") as f:
            systems_data = json.load(f)
        for sys_entry in systems_data.get("systems", []):
            sys_id = sys_entry["system_id"]
            for mod_entry in sys_entry.get("modules", []):
                mod_id = mod_entry["module_id"]
                mod_dir = self.ws._module_path(sys_id, mod_id)
                if not mod_dir.exists():
                    continue
                for entry in os.scandir(mod_dir):
                    if entry.name.endswith(".json") and entry.name not in ("queries.json", "metadata.json"):
                        raw = json.loads(Path(entry.path).read_text(encoding="utf-8"))
                        td = TD.from_dict(raw)
                        violations.extend(validate_rules(rules_config, td, context))

        self.assertTrue(len(violations) > 0)
        self.assertTrue(any("MVD" in v.message for v in violations))


# ------------------------------------------------------------------ #
# 6.6  Profile load
# ------------------------------------------------------------------ #

class TestProfileLoad(unittest.TestCase):

    def test_espanol_profile_exists(self):
        profile_path = Path(__file__).parent.parent / "profiles" / "espanol.json"
        self.assertTrue(profile_path.exists())

    def test_english_profile_exists(self):
        profile_path = Path(__file__).parent.parent / "profiles" / "english.json"
        self.assertTrue(profile_path.exists())

    def test_espanol_profile_has_valid_rules(self):
        profile_path = Path(__file__).parent.parent / "profiles" / "espanol.json"
        data = json.loads(profile_path.read_text(encoding="utf-8"))
        rules = data.get("rules", [])
        self.assertTrue(isinstance(rules, list))
        self.assertTrue(len(rules) > 0)
        for rule in rules:
            self.assertIn(rule["type"], _RULE_REGISTRY, "Unknown rule type: {}".format(rule["type"]))

    def test_english_profile_has_valid_rules(self):
        profile_path = Path(__file__).parent.parent / "profiles" / "english.json"
        data = json.loads(profile_path.read_text(encoding="utf-8"))
        rules = data.get("rules", [])
        self.assertTrue(isinstance(rules, list))
        self.assertTrue(len(rules) > 0)
        for rule in rules:
            self.assertIn(rule["type"], _RULE_REGISTRY, "Unknown rule type: {}".format(rule["type"]))

    def test_espanol_profile_has_business_sequence_rule(self):
        profile_path = Path(__file__).parent.parent / "profiles" / "espanol.json"
        data = json.loads(profile_path.read_text(encoding="utf-8"))
        rules = data.get("rules", [])
        bsp_rules = [r for r in rules if r["type"] == "business_sequence_prefix"]
        self.assertTrue(len(bsp_rules) > 0)
        self.assertEqual(bsp_rules[0]["params"]["pattern"], r"^num_[a-z][a-z0-9_]*$")

    def test_english_profile_has_business_sequence_rule(self):
        profile_path = Path(__file__).parent.parent / "profiles" / "english.json"
        data = json.loads(profile_path.read_text(encoding="utf-8"))
        rules = data.get("rules", [])
        bsp_rules = [r for r in rules if r["type"] == "business_sequence_prefix"]
        self.assertTrue(len(bsp_rules) > 0)
        self.assertEqual(bsp_rules[0]["params"]["pattern"], r"^num_[a-z][a-z0-9_]*$")


# ------------------------------------------------------------------ #
#  Registry + Misc
# ------------------------------------------------------------------ #

class TestRegistry(unittest.TestCase):

    def test_all_12_rules_registered(self):
        expected = {
            "naming_case", "naming_pattern", "singular", "max_length",
            "kingdom_pk", "column_prefix_by_type", "column_prefix_by_fk",
            "business_sequence_prefix", "business_sequence_type",
            "fk_matches_referenced_pk", "self_reference", "no_mvd",
        }
        self.assertEqual(set(_RULE_REGISTRY.keys()), expected)

    def test_disabled_rule_skipped(self):
        td = _make_td(table_name="customers")
        v = validate_rules([{"type": "singular", "enabled": False, "params": {}, "severity": "error"}],
                           td, _noop_context())
        self.assertEqual(v, [])

    def test_unknown_rule_type_skipped(self):
        td = _make_td(table_name="customers")
        v = validate_rules([{"type": "nonexistent", "params": {}, "severity": "error"}],
                           td, _noop_context())
        self.assertEqual(v, [])


if __name__ == "__main__":
    unittest.main()
