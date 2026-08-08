"""Tests for the catalog / lookup values sidecar.

Runs entirely without a Tk window. Covers the core API contract:
- round-trip persistence
- duplicate-code rejection
- file isolation (other files untouched)
- naming-pattern helper
- absent-file behaviour
- self-check against the seeded ISO 3166 cat_pais file
"""
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), os.pardir))

from core import LookupValue, LookupValueSet, Workspace
from core.workspace import WorkspaceError, is_lookup_table_name


def _make_workspace() -> "tuple[Workspace, str]":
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
    return Workspace(tmp), tmp


class IsLookupTableNameTests(unittest.TestCase):
    def test_positive(self):
        for name in ("cat_pais", "lkp_channel", "lut_doc_type"):
            self.assertTrue(is_lookup_table_name(name), name)

    def test_negative(self):
        for name in ("customer", "order_item", "fact_sales", "lkp", "CAT_COUNTRY", ""):
            self.assertFalse(is_lookup_table_name(name), name)


class ValuesRoundTripTests(unittest.TestCase):
    def test_round_trip(self):
        ws, tmp = _make_workspace()
        original = LookupValueSet(
            system_id="s", module_id="m", table_name="cat_pais",
            values=[
                LookupValue(code="ES", descriptions={"es": "España", "en": "Spain"}),
                LookupValue(code="US", descriptions={"es": "Estados Unidos", "en": "United States"}),
                LookupValue(code="AR", descriptions={"es": "Argentina", "en": "Argentina"}),
            ],
        )
        ws.save_values(original)

        loaded = ws.get_values("s", "m", "cat_pais")
        self.assertEqual([v.code for v in loaded.values], ["ES", "US", "AR"])
        self.assertEqual(loaded.values[0].descriptions["es"], "España")
        self.assertEqual(loaded.values[0].descriptions["en"], "Spain")
        self.assertEqual(loaded.table_name, "cat_pais")

    def test_duplicate_code_rejected(self):
        ws, _ = _make_workspace()
        bad = LookupValueSet(
            system_id="s", module_id="m", table_name="cat_pais",
            values=[LookupValue(code="ES"), LookupValue(code="ES")],
        )
        with self.assertRaises(WorkspaceError) as ctx:
            ws.save_values(bad)
        self.assertIn("Duplicate code", str(ctx.exception))

    def test_non_lookup_rejected(self):
        ws, _ = _make_workspace()
        with self.assertRaises(WorkspaceError):
            ws.save_values(LookupValueSet("s", "m", "customer", []))

    def test_empty_code_rejected_by_schema(self):
        ws, _ = _make_workspace()
        bad = LookupValueSet(
            system_id="s", module_id="m", table_name="cat_pais",
            values=[LookupValue(code="")],
        )
        with self.assertRaises(WorkspaceError) as ctx:
            ws.save_values(bad)
        self.assertIn("validation", str(ctx.exception).lower())

    def test_write_isolation(self):
        """save_values must touch only the one sidecar file."""
        ws, tmp = _make_workspace()
        # Plant a sibling file we should never overwrite
        queries_path = os.path.join(tmp, "s", "m", "queries.json")
        sentinel = {"queries": [{"name": "k", "sql": "SELECT 1"}]}
        with open(queries_path, "w", encoding="utf-8") as f:
            json.dump(sentinel, f)
        before = os.path.getmtime(queries_path)

        ws.save_values(LookupValueSet("s", "m", "cat_pais", [LookupValue("ES")]))
        after = os.path.getmtime(queries_path)
        self.assertEqual(before, after, "queries.json must not be touched")
        # And the values file is the only new file in the dir
        files = sorted(os.listdir(os.path.join(tmp, "s", "m")))
        self.assertEqual(files, ["cat_pais.values.json", "queries.json"])

    def test_absent_file_returns_empty(self):
        ws, _ = _make_workspace()
        empty = ws.get_values("s", "m", "cat_pais")
        self.assertEqual(empty.values, [])
        self.assertEqual(ws.list_values("s", "m", "cat_pais"), [])

    def test_atomic_write_no_tmp_leftover(self):
        ws, tmp = _make_workspace()
        ws.save_values(LookupValueSet("s", "m", "cat_pais", [LookupValue("ES")]))
        files = os.listdir(os.path.join(tmp, "s", "m"))
        self.assertNotIn("cat_pais.values.json.tmp", files)


class SeededCatPaisSelfCheck(unittest.TestCase):
    """One runnable self-check against the real seeded file.

    Skips if the data workspace is not present (this test is for the
    implementer / reviewer; it is not a unit test of the core layer).
    """

    DATA_WORKSPACE = os.path.expanduser(
        "~/git/schemamap-insurance-pension-core"
    )
    SYSTEM_ID = "insurance_pension_core"
    MODULE_ID = "mod_entidades"
    TABLE_NAME = "cat_pais"

    def test_cat_pais_has_about_250_unique_alpha2_codes(self):
        values_path = os.path.join(
            self.DATA_WORKSPACE, "schema",
            self.SYSTEM_ID, self.MODULE_ID,
            "{}.values.json".format(self.TABLE_NAME),
        )
        if not os.path.exists(values_path):
            self.skipTest("seeded cat_pais.values.json not present at {}".format(values_path))

        with open(values_path, encoding="utf-8") as f:
            data = json.load(f)
        codes = [row["code"] for row in data.get("values", [])]
        self.assertGreater(len(codes), 200, "expected ~250 countries")
        self.assertEqual(len(codes), len(set(codes)), "codes must be unique")
        self.assertTrue(all(len(c) == 2 and c.isalpha() and c.isupper() for c in codes),
                        "all codes must be ISO 3166-1 alpha-2 uppercase")


if __name__ == "__main__":
    unittest.main()
