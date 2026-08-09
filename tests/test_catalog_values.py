"""Tests for the table values sidecar.

Runs entirely without a Tk window. Covers the core API contract:
- round-trip persistence with a v2 table definition
- duplicate-key / unknown-column / missing-key rejection
- partial (subset) rows accepted
- values allowed for any table type (no lookup-name gate)
- file isolation (other files untouched)
- absent-file behaviour
- self-check against the seeded ISO 3166 cat_country file
"""
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), os.pardir))

from core import LookupValue, LookupValueSet, Workspace
from core.workspace import WorkspaceError


CAT_GENDER_TABLE = {
    "table_name": "cat_gender",
    "description": "Catálogo de géneros",
    "system_id": "s",
    "module_id": "m",
    "kingdom": 3,
    "identifiers": {
        "internal_id": "gender_code",
        "business_key": {"code": "gender_code"},
    },
    "columns": [
        {"name": "gender_code", "type": "VARCHAR2", "nullable": False},
        {"name": "description_es", "type": "VARCHAR2", "nullable": False},
        {"name": "description_en", "type": "VARCHAR2", "nullable": False},
        {"name": "is_active", "type": "BOOLEAN", "nullable": False},
    ],
    "primary_key": ["gender_code"],
    "foreign_keys": [],
    "indexes": [],
}

CUSTOMER_TABLE = {
    "table_name": "customer",
    "description": "Operational table",
    "system_id": "s",
    "module_id": "m",
    "kingdom": 1,
    "identifiers": {
        "internal_id": "customer_id",
        "public_id": "customer_uuid",
        "business_key": {"code": "customer_code"},
    },
    "columns": [
        {"name": "customer_id", "type": "NUMBER", "nullable": False, "role": "internal_id"},
        {"name": "customer_uuid", "type": "VARCHAR2", "nullable": False, "role": "public_id"},
        {"name": "customer_code", "type": "VARCHAR2", "nullable": False, "role": "business_key"},
        {"name": "is_active", "type": "BOOLEAN", "nullable": False},
    ],
    "primary_key": ["customer_id"],
    "foreign_keys": [],
    "indexes": [
        {"index_name": "ix_customer_01", "is_unique": True,
         "columns": [{"column_name": "customer_code", "order": "ASC"}]},
        {"index_name": "ix_customer_02", "is_unique": False,
         "columns": [{"column_name": "customer_uuid", "order": "ASC"}]},
    ],
}


def _make_workspace(table_def: dict = None) -> "tuple[Workspace, str]":
    tmp = tempfile.mkdtemp()
    systems = {
        "systems": [
            {
                "system_id": "s",
                "system_name": "S",
                "modules": [{"module_id": "m", "module_name": "M"}],
            }
        ]
    }
    with open(os.path.join(tmp, "systems.json"), "w", encoding="utf-8") as f:
        json.dump(systems, f)
    os.makedirs(os.path.join(tmp, "s", "m"))
    if table_def is not None:
        with open(os.path.join(tmp, "s", "m", table_def["table_name"] + ".json"),
                  "w", encoding="utf-8") as f:
            json.dump(table_def, f)
    return Workspace(tmp), tmp


class ValuesRoundTripTests(unittest.TestCase):
    def test_round_trip(self):
        ws, _ = _make_workspace(CAT_GENDER_TABLE)
        original = LookupValueSet(
            system_id="s", module_id="m", table_name="cat_gender",
            key_column="gender_code",
            values=[
                LookupValue(data={"gender_code": "MALE", "description_es": "Masculino", "is_active": True},
                            key_column="gender_code"),
                LookupValue(data={"gender_code": "FEMALE", "description_en": "Female"},
                            key_column="gender_code"),
            ],
        )
        ws.save_values(original)

        loaded = ws.get_values("s", "m", "cat_gender")
        self.assertEqual(loaded.key_column, "gender_code")
        self.assertEqual(loaded.codes(), ["MALE", "FEMALE"])
        self.assertEqual(loaded.values[0].data["is_active"], True)
        self.assertEqual(loaded.by_code("FEMALE").data["description_en"], "Female")
        self.assertEqual(loaded.table_name, "cat_gender")

    def test_partial_row_round_trips(self):
        ws, _ = _make_workspace(CAT_GENDER_TABLE)
        partial = LookupValueSet(
            system_id="s", module_id="m", table_name="cat_gender",
            key_column="gender_code",
            values=[LookupValue(data={"gender_code": "MALE", "description_es": "Masculino"},
                                key_column="gender_code")],
        )
        ws.save_values(partial)
        loaded = ws.get_values("s", "m", "cat_gender")
        self.assertEqual(loaded.values[0].data,
                         {"gender_code": "MALE", "description_es": "Masculino"})

    def test_duplicate_key_rejected(self):
        ws, _ = _make_workspace(CAT_GENDER_TABLE)
        bad = LookupValueSet(
            system_id="s", module_id="m", table_name="cat_gender",
            key_column="gender_code",
            values=[LookupValue(data={"gender_code": "MALE"}, key_column="gender_code"),
                    LookupValue(data={"gender_code": "MALE"}, key_column="gender_code")],
        )
        with self.assertRaises(WorkspaceError) as ctx:
            ws.save_values(bad)
        self.assertIn("Duplicate key", str(ctx.exception))

    def test_unknown_column_rejected(self):
        ws, _ = _make_workspace(CAT_GENDER_TABLE)
        bad = LookupValueSet(
            system_id="s", module_id="m", table_name="cat_gender",
            key_column="gender_code",
            values=[LookupValue(data={"gender_code": "MALE", "nope": "x"}, key_column="gender_code")],
        )
        with self.assertRaises(WorkspaceError) as ctx:
            ws.save_values(bad)
        self.assertIn("unknown column", str(ctx.exception))

    def test_missing_key_rejected(self):
        ws, _ = _make_workspace(CAT_GENDER_TABLE)
        bad = LookupValueSet(
            system_id="s", module_id="m", table_name="cat_gender",
            key_column="gender_code",
            values=[LookupValue(data={"description_es": "x"}, key_column="gender_code")],
        )
        with self.assertRaises(WorkspaceError) as ctx:
            ws.save_values(bad)
        self.assertIn("key column", str(ctx.exception))

    def test_type_mismatch_rejected(self):
        ws, _ = _make_workspace(CAT_GENDER_TABLE)
        bad = LookupValueSet(
            system_id="s", module_id="m", table_name="cat_gender",
            key_column="gender_code",
            values=[LookupValue(data={"gender_code": "MALE", "is_active": "yes"}, key_column="gender_code")],
        )
        with self.assertRaises(WorkspaceError) as ctx:
            ws.save_values(bad)
        self.assertIn("boolean", str(ctx.exception).lower())

    def test_missing_table_rejected(self):
        ws, _ = _make_workspace()  # no table definition
        with self.assertRaises(WorkspaceError) as ctx:
            ws.save_values(LookupValueSet("s", "m", "cat_gender", key_column="gender_code", values=[]))
        self.assertIn("not found", str(ctx.exception))

    def test_operational_table_values_allowed(self):
        ws, _ = _make_workspace(CUSTOMER_TABLE)
        value_set = LookupValueSet(
            system_id="s", module_id="m", table_name="customer",
            key_column="customer_code",
            values=[LookupValue(data={"customer_code": "C1", "is_active": True}, key_column="customer_code")],
        )
        ws.save_values(value_set)
        loaded = ws.get_values("s", "m", "customer")
        self.assertEqual(loaded.codes(), ["C1"])

    def test_write_isolation(self):
        """save_values must touch only the one sidecar file."""
        ws, tmp = _make_workspace(CAT_GENDER_TABLE)
        queries_path = os.path.join(tmp, "s", "m", "queries.json")
        sentinel = {"queries": [{"name": "k", "sql": "SELECT 1"}]}
        with open(queries_path, "w", encoding="utf-8") as f:
            json.dump(sentinel, f)
        before = os.path.getmtime(queries_path)

        ws.save_values(LookupValueSet(
            "s", "m", "cat_gender", key_column="gender_code",
            values=[LookupValue(data={"gender_code": "MALE"}, key_column="gender_code")],
        ))
        after = os.path.getmtime(queries_path)
        self.assertEqual(before, after, "queries.json must not be touched")
        files = sorted(os.listdir(os.path.join(tmp, "s", "m")))
        self.assertEqual(files, ["cat_gender.json", "cat_gender.values.json", "queries.json"])

    def test_absent_file_returns_empty(self):
        ws, _ = _make_workspace(CAT_GENDER_TABLE)
        empty = ws.get_values("s", "m", "cat_gender")
        self.assertEqual(empty.values, [])
        self.assertEqual(ws.list_values("s", "m", "cat_gender"), [])

    def test_atomic_write_no_tmp_leftover(self):
        ws, tmp = _make_workspace(CAT_GENDER_TABLE)
        ws.save_values(LookupValueSet(
            "s", "m", "cat_gender", key_column="gender_code",
            values=[LookupValue(data={"gender_code": "MALE"}, key_column="gender_code")],
        ))
        files = os.listdir(os.path.join(tmp, "s", "m"))
        self.assertNotIn("cat_gender.values.json.tmp", files)


class SeededCatCountrySelfCheck(unittest.TestCase):
    """One runnable self-check against the real seeded file.

    Skips if the data workspace is not present (this test is for the
    implementer / reviewer; it is not a unit test of the core layer).
    """

    DATA_WORKSPACE = os.path.expanduser(
        "~/git/schemamp-ws/schemamap-insurance-pension-core"
    )
    SYSTEM_ID = "insurance_pension_core"
    MODULE_ID = "mod_entities"
    TABLE_NAME = "cat_country"
    KEY_COLUMN = "country_code"

    def test_cat_country_has_about_250_unique_alpha2_codes(self):
        values_path = os.path.join(
            self.DATA_WORKSPACE, "schema",
            self.SYSTEM_ID, self.MODULE_ID,
            "{}.values.json".format(self.TABLE_NAME),
        )
        if not os.path.exists(values_path):
            self.skipTest("seeded cat_country.values.json not present at {}".format(values_path))

        with open(values_path, encoding="utf-8") as f:
            data = json.load(f)
        codes = [row[self.KEY_COLUMN] for row in data.get("values", [])
                 if row.get(self.KEY_COLUMN)]
        self.assertGreater(len(codes), 200, "expected ~250 countries")
        self.assertEqual(len(codes), len(set(codes)), "codes must be unique")
        self.assertTrue(all(len(c) == 2 and c.isalpha() and c.isupper() for c in codes),
                        "all codes must be ISO 3166-1 alpha-2 uppercase")


if __name__ == "__main__":
    unittest.main()
