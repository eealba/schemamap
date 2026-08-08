import json
import shutil
import tempfile
import unittest
from pathlib import Path

from core.workspace import Workspace


def _make_workspace():
    tmp = Path(tempfile.mkdtemp(suffix="_schemamap_relations_test"))
    (tmp / "systems.json").write_text(json.dumps({
        "systems": [
            {
                "system_id": "crm_system",
                "system_name": "CRM",
                "modules": [
                    {"module_id": "mod_customers", "module_name": "Customers"},
                    {"module_id": "mod_billing", "module_name": "Billing"},
                ],
            },
        ],
    }) + "\n")
    (tmp / "crm_system").mkdir()
    (tmp / "crm_system" / "mod_customers").mkdir()
    (tmp / "crm_system" / "mod_billing").mkdir()
    return tmp


def _table(table_name, mod_id, fks=None, kingdom=None, pk_col="ID"):
    data = {
        "table_name": table_name,
        "description": "{} table".format(table_name),
        "system_id": "crm_system",
        "module_id": mod_id,
        "columns": [
            {"name": pk_col, "type": "NUMBER", "nullable": False, "is_hidden": False},
        ],
        "primary_key": [pk_col],
        "foreign_keys": fks or [],
        "indexes": [],
    }
    if kingdom is not None:
        data["kingdom"] = kingdom
    return data


class TestGetTableRelations(unittest.TestCase):

    def setUp(self):
        self.tmp = _make_workspace()
        self.ws = Workspace(str(self.tmp))

    def tearDown(self):
        shutil.rmtree(str(self.tmp))

    def test_resolves_dependencies_and_dependents(self):
        cat_pais = _table("CAT_COUNTRY", "mod_customers", kingdom=3)
        cat_tipo = _table("CAT_ENTITY_TYPE", "mod_customers", kingdom=3)
        self.ws.save_table("crm_system", "mod_customers", cat_pais)
        self.ws.save_table("crm_system", "mod_customers", cat_tipo)

        entidad = _table("ENTITIES", "mod_customers", kingdom=1, pk_col="ID", fks=[
            {"constraint_name": "FK_ENT_PAIS",
             "columns": ["COUNTRY_ID"], "target_columns": ["ID"],
             "target_system": "crm_system", "target_module": "mod_customers",
             "target_table": "CAT_COUNTRY"},
            {"constraint_name": "FK_ENT_TIPO",
             "columns": ["TIPO_ID"], "target_columns": ["ID"],
             "target_system": "crm_system", "target_module": "mod_customers",
             "target_table": "CAT_ENTITY_TYPE"},
        ])
        # add COUNTRY_ID + TIPO_ID columns
        entidad["columns"].extend([
            {"name": "COUNTRY_ID", "type": "NUMBER", "nullable": False, "is_hidden": False},
            {"name": "TIPO_ID", "type": "NUMBER", "nullable": False, "is_hidden": False},
        ])
        self.ws.save_table("crm_system", "mod_customers", entidad)

        # A table in a different module that references ENTITIES
        invoice = _table("INVOICES", "mod_billing", kingdom=1, fks=[
            {"constraint_name": "FK_INV_ENT",
             "columns": ["ENTITIES_ID"], "target_columns": ["ID"],
             "target_system": "crm_system", "target_module": "mod_customers",
             "target_table": "ENTITIES"},
        ])
        invoice["columns"].append(
            {"name": "ENTITIES_ID", "type": "NUMBER", "nullable": False, "is_hidden": False}
        )
        self.ws.save_table("crm_system", "mod_billing", invoice)

        rel = self.ws.get_table_relations("crm_system", "mod_customers", "ENTITIES")

        self.assertEqual(rel.table_name, "ENTITIES")
        self.assertEqual({e.table.table_name for e in rel.dependencies},
                         {"CAT_COUNTRY", "CAT_ENTITY_TYPE"})
        self.assertEqual({e.table.kingdom for e in rel.dependencies}, {3})
        for e in rel.dependencies:
            self.assertEqual(e.target_columns, ["ID"])
        self.assertEqual(len(rel.dependents), 1)
        self.assertEqual(rel.dependents[0].table.table_name, "INVOICES")
        self.assertEqual(rel.dependents[0].constraint_name, "FK_INV_ENT")
        self.assertEqual(rel.dependents[0].columns, ["ENTITIES_ID"])
        self.assertEqual(rel.dependents[0].target_columns, ["ID"])
        self.assertEqual(rel.dependents[0].table.kingdom, 1)

    def test_no_dependencies_or_dependents(self):
        lonely = _table("LONELIES", "mod_customers", kingdom=1)
        self.ws.save_table("crm_system", "mod_customers", lonely)

        rel = self.ws.get_table_relations("crm_system", "mod_customers", "LONELIES")
        self.assertEqual(rel.dependencies, [])
        self.assertEqual(rel.dependents, [])

    def test_dangling_fk_target_is_skipped(self):
        entidad = _table("ENTITIES", "mod_customers", fks=[
            {"constraint_name": "FK_MISSING",
             "columns": ["X_ID"], "target_columns": ["ID"],
             "target_system": "crm_system", "target_module": "mod_customers",
             "target_table": "GHOST_TABLE"},
        ])
        entidad["columns"].append(
            {"name": "X_ID", "type": "NUMBER", "nullable": True, "is_hidden": False}
        )
        self.ws.save_table("crm_system", "mod_customers", entidad)

        rel = self.ws.get_table_relations("crm_system", "mod_customers", "ENTITIES")
        self.assertEqual(rel.dependencies, [])
        self.assertEqual(rel.dependents, [])

    def test_reverse_index_invalidated_on_save(self):
        cat = _table("CAT_X", "mod_customers", kingdom=3)
        self.ws.save_table("crm_system", "mod_customers", cat)

        rel_empty = self.ws.get_table_relations("crm_system", "mod_customers", "CAT_X")
        self.assertEqual(rel_empty.dependents, [])

        ent = _table("ENTITIES", "mod_customers", fks=[
            {"constraint_name": "FK_ENT_X",
             "columns": ["X_ID"], "target_columns": ["ID"],
             "target_system": "crm_system", "target_module": "mod_customers",
             "target_table": "CAT_X"},
        ])
        ent["columns"].append(
            {"name": "X_ID", "type": "NUMBER", "nullable": True, "is_hidden": False}
        )
        self.ws.save_table("crm_system", "mod_customers", ent)

        rel_after = self.ws.get_table_relations("crm_system", "mod_customers", "CAT_X")
        self.assertEqual(len(rel_after.dependents), 1)
        self.assertEqual(rel_after.dependents[0].table.table_name, "ENTITIES")
