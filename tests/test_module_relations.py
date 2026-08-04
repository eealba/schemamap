import json
import shutil
import tempfile
import unittest
from pathlib import Path

from core.workspace import Workspace


def _make_workspace():
    tmp = Path(tempfile.mkdtemp(suffix="_schemamap_modrel_test"))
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


def _fk(name, cols, target_mod, target_table, target_cols=None):
    return {
        "constraint_name": name,
        "columns": cols,
        "target_columns": target_cols or ["ID"],
        "target_system": "crm_system",
        "target_module": target_mod,
        "target_table": target_table,
    }


class TestGetModuleRelations(unittest.TestCase):

    def setUp(self):
        self.tmp = _make_workspace()
        self.ws = Workspace(str(self.tmp))
        # mod_customers: CAT_PAIS (lookup), ENTIDAD (FK -> CAT_PAIS internal)
        self.ws.save_table("crm_system", "mod_customers",
                           _table("CAT_PAIS", "mod_customers", kingdom=3))
        entidad = _table("ENTIDAD", "mod_customers", kingdom=1,
                         fks=[_fk("FK_ENT_PAIS", ["PAIS_ID"], "mod_customers", "CAT_PAIS")])
        entidad["columns"].append(
            {"name": "PAIS_ID", "type": "NUMBER", "nullable": False, "is_hidden": False})
        self.ws.save_table("crm_system", "mod_customers", entidad)
        # mod_billing: INVOICE FK -> ENTIDAD (external, points into mod_customers)
        invoice = _table("INVOICE", "mod_billing", kingdom=1,
                         fks=[_fk("FK_INV_ENT", ["ENT_ID"], "mod_customers", "ENTIDAD")])
        invoice["columns"].append(
            {"name": "ENT_ID", "type": "NUMBER", "nullable": False, "is_hidden": False})
        self.ws.save_table("crm_system", "mod_billing", invoice)

    def tearDown(self):
        shutil.rmtree(str(self.tmp))

    def _edge_set(self, mrel):
        return {(e.source.table_name, e.target.table_name) for e in mrel.edges}

    def test_all_tables_only_visible_in_module_nodes(self):
        mrel = self.ws.get_module_relations("crm_system", "mod_customers", None)
        # only in-module tables are nodes; external INVOICE is NOT shown
        names = {n.table_name for n in mrel.nodes}
        self.assertEqual(names, {"ENTIDAD", "CAT_PAIS"})
        # only the internal edge is present (external FK dropped)
        self.assertEqual(self._edge_set(mrel), {("ENTIDAD", "CAT_PAIS")})
        self.assertTrue(all(e.direction == "internal" for e in mrel.edges))

    def test_filter_shows_only_visible_boxes(self):
        # Only ENTIDAD visible -> single box, no edges (CAT_PAIS filtered out).
        mrel = self.ws.get_module_relations("crm_system", "mod_customers", {"ENTIDAD"})
        self.assertEqual({n.table_name for n in mrel.nodes}, {"ENTIDAD"})
        self.assertEqual(mrel.edges, [])

        # Only CAT_PAIS visible -> single box, no edges (source filtered out).
        mrel2 = self.ws.get_module_relations("crm_system", "mod_customers", {"CAT_PAIS"})
        self.assertEqual({n.table_name for n in mrel2.nodes}, {"CAT_PAIS"})
        self.assertEqual(mrel2.edges, [])

        # Both visible -> edge appears.
        mrel3 = self.ws.get_module_relations("crm_system", "mod_customers",
                                             {"CAT_PAIS", "ENTIDAD"})
        self.assertEqual(self._edge_set(mrel3), {("ENTIDAD", "CAT_PAIS")})

    def test_empty_filter_yields_nothing(self):
        mrel = self.ws.get_module_relations("crm_system", "mod_customers", set())
        self.assertEqual(mrel.edges, [])
        self.assertEqual(mrel.nodes, [])

    def test_dangling_fk_skipped(self):
        ghost = _table("GHOSTLY", "mod_customers",
                       fks=[_fk("FK_GHOST", ["X_ID"], "mod_customers", "NOPE")])
        ghost["columns"].append(
            {"name": "X_ID", "type": "NUMBER", "nullable": True, "is_hidden": False})
        self.ws.save_table("crm_system", "mod_customers", ghost)
        mrel = self.ws.get_module_relations("crm_system", "mod_customers", None)
        self.assertNotIn("NOPE", {n.table_name for n in mrel.nodes})
        # GHOSTLY still shows as a node (it is a visible in-module table)
        self.assertIn("GHOSTLY", {n.table_name for n in mrel.nodes})

    def test_external_fk_target_not_shown(self):
        # mod_billing INVOICE FKs into mod_customers -> external target dropped.
        mrel = self.ws.get_module_relations("crm_system", "mod_billing", None)
        self.assertEqual({n.table_name for n in mrel.nodes}, {"INVOICE"})
        self.assertEqual(mrel.edges, [])


if __name__ == "__main__":
    unittest.main()
