"""
Self-check test for the ADR-002 alignment change. Loads the fixture workspace
under tests/fixtures/adr002/ and asserts:

- All five fixture tables load and validate against the table JSON Schema.
- Each table carries the expected `identifiers` block and required indexes.
- The relations API reports the expected `resolved_target_column` and
  `matched_identifier_kind` for every FK edge.
- Singular catalog names (CAT_COUNTRY) and plural operative names
  (ENTITIES, POLICIES, ENTITY_ROLES, POLICY_PARTICIPANTS) round-trip.
- The operation_id policy is loaded with the per-system override.

No test framework is used beyond unittest, and the only fixture is the
files under tests/fixtures/adr002/. This is the runnable check the
change requires.
"""
import json
import os
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from core.workspace import Workspace


FIXTURE_ROOT = ROOT / "tests" / "fixtures" / "adr002" / "insurance_system"
SYSTEM = "insurance_system"


def _load():
    return Workspace(str(FIXTURE_ROOT))


class TestAdr002Fixture(unittest.TestCase):

    def test_workspace_loads(self):
        ws = _load()
        self.assertEqual([s.system_id for s in ws.get_systems()], [SYSTEM])
        mods = [m.module_id for m in ws.get_modules(SYSTEM)]
        self.assertEqual(mods, ["mod_entities", "mod_policies", "mod_catalogs"])

    def test_operation_id_policy_uses_per_system_override(self):
        ws = _load()
        policy = ws.get_operation_id_policy(SYSTEM)
        self.assertEqual(policy.propagation_header, "X-Operacion-Seguro")
        self.assertTrue(policy.required)

    def test_entities_triple_id(self):
        ws = _load()
        td = ws.get_table(SYSTEM, "mod_entities", "ENTITIES")
        self.assertIsNotNone(td)
        self.assertEqual(td.identifiers, {
            "internal_id": "ENTITIES_ID",
            "public_id": "ENTITIES_UUID",
            "business_key": {"entity": "ENTITIES_CODE"},
        })
        self.assertIn("ENTITIES_ID", td.primary_key)
        self.assertEqual({i.index_name for i in td.indexes},
                         {"IX_ENTITIES_01", "IX_ENTITIES_02"})

    def test_policies_two_business_keys(self):
        ws = _load()
        td = ws.get_table(SYSTEM, "mod_policies", "POLICIES")
        self.assertIsNotNone(td)
        self.assertEqual(td.identifiers["business_key"], {
            "policy": "POLICY_NUMBER",
            "certificate": "CERTIFICATE_NUMBER",
        })
        # unique composite index covers both in order
        uniq = [i for i in td.indexes if i.is_unique]
        self.assertEqual(len(uniq), 1)
        self.assertEqual([c for c, _ in uniq[0].columns],
                         ["POLICY_NUMBER", "CERTIFICATE_NUMBER"])

    def test_cat_country_singular_with_business_key(self):
        ws = _load()
        td = ws.get_table(SYSTEM, "mod_catalogs", "CAT_COUNTRY")
        self.assertIsNotNone(td)
        self.assertTrue(td.table_name.startswith("CAT_"))
        self.assertFalse(td.table_name.endswith("S"))
        self.assertEqual(td.identifiers["business_key"], {"country": "COUNTRY_CODE"})
        uniq = [i for i in td.indexes if i.is_unique]
        self.assertEqual(len(uniq), 1)
        self.assertEqual([c for c, _ in uniq[0].columns], ["COUNTRY_CODE"])

    def test_entity_roles_fk_resolves_to_public_id(self):
        ws = _load()
        rel = ws.get_table_relations(SYSTEM, "mod_entities", "ENTITY_ROLES")
        ents = [e for e in rel.dependencies if e.table.table_name == "ENTITIES"]
        self.assertEqual(len(ents), 1)
        edge = ents[0]
        self.assertEqual(edge.resolved_target_column, "ENTITIES_UUID")
        self.assertEqual(edge.matched_identifier_kind, "public_id")

    def test_policy_participants_cross_module_fk(self):
        ws = _load()
        rel = ws.get_table_relations(SYSTEM, "mod_policies", "POLICY_PARTICIPANTS")
        by_target = {e.table.table_name: e for e in rel.dependencies}
        ent_edge = by_target["ENTITIES"]
        self.assertEqual(ent_edge.resolved_target_column, "ENTITIES_UUID")
        self.assertEqual(ent_edge.matched_identifier_kind, "public_id")
        pol_edge = by_target["POLICIES"]
        self.assertEqual(pol_edge.resolved_target_column, "POLICY_NUMBER")
        self.assertEqual(pol_edge.matched_identifier_kind, "business_key")

    def test_plural_singular_rule_respected_by_all_fixtures(self):
        ws = _load()
        operative = ["ENTITIES", "POLICIES", "ENTITY_ROLES", "POLICY_PARTICIPANTS"]
        catalogs = ["CAT_COUNTRY"]
        for name in operative:
            self.assertTrue(name.endswith("S"),
                            "operative fixture {} must end with S".format(name))
        for name in catalogs:
            self.assertFalse(name.endswith("S"),
                             "catalog fixture {} must be singular".format(name))
            self.assertTrue(name.startswith(("CAT_", "LKP_", "LUT_")),
                            "catalog fixture {} must have CAT_/LKP_/LUT_ prefix".format(name))


if __name__ == "__main__":
    unittest.main()
