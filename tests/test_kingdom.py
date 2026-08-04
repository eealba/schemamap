import json
import tempfile
import unittest
from pathlib import Path

from core.models import TableData
from core.validation import validate_table
from core.workspace import (
    Workspace,
    KINGDOM_LABELS,
    UNCLASSIFIED_LABEL,
    kingdom_label,
)
from ui.table_list import _kingdom_bucket


def _valid_table(overrides=None):
    data = {
        "table_name": "CUSTOMERS",
        "description": "Customer master",
        "system_id": "crm_system",
        "module_id": "mod_customers",
        "columns": [
            {"name": "ID", "type": "NUMBER", "nullable": False, "is_hidden": False},
        ],
        "primary_key": ["ID"],
        "foreign_keys": [],
        "indexes": [],
    }
    if overrides:
        data.update(overrides)
    return data


def _make_workspace():
    tmp = Path(tempfile.mkdtemp(suffix="_schemamap_kingdom_test"))
    (tmp / "systems.json").write_text(json.dumps({
        "systems": [
            {
                "system_id": "crm_system",
                "system_name": "CRM",
                "modules": [
                    {"module_id": "mod_customers", "module_name": "Customers"},
                ],
            },
        ],
    }) + "\n")
    (tmp / "crm_system").mkdir()
    (tmp / "crm_system" / "mod_customers").mkdir()
    return tmp


class TestTableDataKingdom(unittest.TestCase):

    def test_round_trip_kingdom_1(self):
        td = TableData.from_dict(_valid_table({"kingdom": 1}))
        self.assertEqual(td.kingdom, 1)
        self.assertEqual(td.to_dict()["kingdom"], 1)

    def test_round_trip_kingdom_2(self):
        td = TableData.from_dict(_valid_table({"kingdom": 2}))
        self.assertEqual(td.kingdom, 2)
        self.assertEqual(td.to_dict()["kingdom"], 2)

    def test_round_trip_kingdom_3(self):
        td = TableData.from_dict(_valid_table({"kingdom": 3}))
        self.assertEqual(td.kingdom, 3)
        self.assertEqual(td.to_dict()["kingdom"], 3)

    def test_unset_kingdom_omits_key(self):
        td = TableData.from_dict(_valid_table())
        self.assertIsNone(td.kingdom)
        self.assertNotIn("kingdom", td.to_dict())

    def test_explicit_none_kingdom_omits_key(self):
        td = TableData.from_dict(_valid_table({"kingdom": None}))
        self.assertIsNone(td.kingdom)
        self.assertNotIn("kingdom", td.to_dict())


class TestKingdomSchema(unittest.TestCase):

    def test_valid_kingdom_1(self):
        self.assertEqual(validate_table(_valid_table({"kingdom": 1})), [])

    def test_valid_kingdom_2(self):
        self.assertEqual(validate_table(_valid_table({"kingdom": 2})), [])

    def test_valid_kingdom_3(self):
        self.assertEqual(validate_table(_valid_table({"kingdom": 3})), [])

    def test_rejects_kingdom_4(self):
        errs = validate_table(_valid_table({"kingdom": 4}))
        self.assertTrue(any("kingdom" in e for e in errs))

    def test_rejects_kingdom_zero(self):
        errs = validate_table(_valid_table({"kingdom": 0}))
        self.assertTrue(any("kingdom" in e for e in errs))

    def test_rejects_kingdom_string(self):
        errs = validate_table(_valid_table({"kingdom": "two"}))
        self.assertTrue(any("kingdom" in e for e in errs))

    def test_no_kingdom_is_valid(self):
        self.assertEqual(validate_table(_valid_table()), [])


class TestListTablesKingdom(unittest.TestCase):

    def setUp(self):
        self.tmp = _make_workspace()
        self.ws = Workspace(str(self.tmp))

    def tearDown(self):
        import shutil
        shutil.rmtree(str(self.tmp))

    def test_returns_kingdom_when_set(self):
        self.ws.save_table("crm_system", "mod_customers", _valid_table({"kingdom": 2}))
        tables = self.ws.list_tables("crm_system", "mod_customers")
        self.assertEqual(len(tables), 1)
        self.assertEqual(tables[0].kingdom, 2)

    def test_returns_none_for_unclassified(self):
        self.ws.save_table("crm_system", "mod_customers", _valid_table())
        tables = self.ws.list_tables("crm_system", "mod_customers")
        self.assertEqual(len(tables), 1)
        self.assertIsNone(tables[0].kingdom)

    def test_rejects_invalid_kingdom_on_save(self):
        with self.assertRaises(ValueError):
            self.ws.save_table("crm_system", "mod_customers", _valid_table({"kingdom": 99}))


class TestKingdomLabel(unittest.TestCase):

    def test_label_for_1(self):
        self.assertEqual(kingdom_label(1), "Kingdom 1 \u2014 Entities")

    def test_label_for_2(self):
        self.assertEqual(kingdom_label(2), "Kingdom 2 \u2014 Roles/Associations")

    def test_label_for_3(self):
        self.assertEqual(kingdom_label(3), "Kingdom 3 \u2014 Catalogs/Lookups")

    def test_label_for_none(self):
        self.assertEqual(kingdom_label(None), UNCLASSIFIED_LABEL)


class TestKingdomBucket(unittest.TestCase):

    def test_known_kingdom(self):
        self.assertEqual(_kingdom_bucket(1), 1)
        self.assertEqual(_kingdom_bucket(2), 2)
        self.assertEqual(_kingdom_bucket(3), 3)

    def test_unknown_kingdom_is_unclassified(self):
        self.assertIsNone(_kingdom_bucket(4))
        self.assertIsNone(_kingdom_bucket(None))


def _apply_filter_rows(rows, name_q="", checked_buckets=None, show_all_kingdoms=None):
    if show_all_kingdoms is None:
        show_all_kingdoms = not checked_buckets
    sorted_rows = sorted(rows, key=lambda r: r["table_name"].lower())
    visible = []
    for row in sorted_rows:
        if name_q and not row["table_name"].lower().startswith(name_q.lower()):
            continue
        bucket = _kingdom_bucket(row["kingdom"])
        if not show_all_kingdoms and bucket not in (checked_buckets or set()):
            continue
        visible.append(row)
    return [r["table_name"] for r in visible]


class TestGridFilterLogic(unittest.TestCase):

    ROWS = [
        {"table_name": "entidad", "kingdom": 1},
        {"table_name": "entidad_correo", "kingdom": 1},
        {"table_name": "entidad_documento", "kingdom": 1},
        {"table_name": "entidad_domicilio", "kingdom": 1},
        {"table_name": "entidad_telefono", "kingdom": 1},
        {"table_name": "domicilio", "kingdom": 1},
        {"table_name": "cliente", "kingdom": 2},
        {"table_name": "relacion_entidad", "kingdom": 2},
        {"table_name": "cat_genero", "kingdom": 3},
        {"table_name": "cat_pais", "kingdom": 3},
        {"table_name": "cat_tipo_documento", "kingdom": 3},
        {"table_name": "cat_tipo_entidad", "kingdom": 3},
        {"table_name": "cat_tipo_relacion", "kingdom": 3},
        {"table_name": "cat_tipo_uso", "kingdom": 3},
        {"table_name": "unclassified_a", "kingdom": None},
        {"table_name": "unclassified_b", "kingdom": None},
    ]

    def test_alphabetical_sort(self):
        names = _apply_filter_rows(self.ROWS)
        self.assertEqual(names, sorted(self.ROWS, key=lambda r: r["table_name"].lower()) and [r["table_name"] for r in sorted(self.ROWS, key=lambda r: r["table_name"].lower())])
        self.assertEqual(names[0], "cat_genero")
        self.assertEqual(names[-1], "unclassified_b")

    def test_filter_kingdom_1(self):
        names = _apply_filter_rows(self.ROWS, checked_buckets={1})
        self.assertEqual(set(names), {"entidad", "entidad_correo", "entidad_documento", "entidad_domicilio", "entidad_telefono", "domicilio"})

    def test_filter_kingdom_2(self):
        names = _apply_filter_rows(self.ROWS, checked_buckets={2})
        self.assertEqual(set(names), {"cliente", "relacion_entidad"})

    def test_filter_kingdom_3(self):
        names = _apply_filter_rows(self.ROWS, checked_buckets={3})
        self.assertEqual(set(names), {"cat_genero", "cat_pais", "cat_tipo_documento", "cat_tipo_entidad", "cat_tipo_relacion", "cat_tipo_uso"})

    def test_filter_unclassified(self):
        names = _apply_filter_rows(self.ROWS, checked_buckets={None})
        self.assertEqual(set(names), {"unclassified_a", "unclassified_b"})

    def test_filter_kingdom_1_and_2_combined(self):
        names = _apply_filter_rows(self.ROWS, checked_buckets={1, 2})
        self.assertEqual(set(names), {"entidad", "entidad_correo", "entidad_documento", "entidad_domicilio", "entidad_telefono", "domicilio", "cliente", "relacion_entidad"})

    def test_no_filter_shows_all(self):
        names = _apply_filter_rows(self.ROWS, checked_buckets=set())
        self.assertEqual(len(names), len(self.ROWS))

    def test_name_prefix_filter(self):
        names = _apply_filter_rows(self.ROWS, name_q="entidad")
        self.assertEqual(set(names), {"entidad", "entidad_correo", "entidad_documento", "entidad_domicilio", "entidad_telefono"})

    def test_name_prefix_narrows(self):
        wider = _apply_filter_rows(self.ROWS, name_q="entidad")
        narrower = _apply_filter_rows(self.ROWS, name_q="entidad_documento")
        self.assertGreater(len(wider), len(narrower))
        self.assertEqual(narrower, ["entidad_documento"])

    def test_name_prefix_case_insensitive(self):
        names = _apply_filter_rows(self.ROWS, name_q="ENTIDAD")
        self.assertEqual(set(names), {"entidad", "entidad_correo", "entidad_documento", "entidad_domicilio", "entidad_telefono"})

    def test_name_and_kingdom_combined(self):
        names = _apply_filter_rows(self.ROWS, name_q="entidad", checked_buckets={1})
        self.assertEqual(set(names), {"entidad", "entidad_correo", "entidad_documento", "entidad_domicilio", "entidad_telefono"})
        names2 = _apply_filter_rows(self.ROWS, name_q="entidad", checked_buckets={2})
        self.assertEqual(names2, [])

    def test_name_and_unclassified_combined(self):
        names = _apply_filter_rows(self.ROWS, name_q="unclassified", checked_buckets={None})
        self.assertEqual(set(names), {"unclassified_a", "unclassified_b"})


if __name__ == "__main__":
    unittest.main()
