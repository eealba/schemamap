"""
Self-check test for the ADR-002 alignment change. Loads the fixture workspace
under tests/fixtures/adr002/ and asserts:

- All five fixture tables load and validate against the table JSON Schema.
- Each table carries the expected `identifiers` block and required indexes.
- The relations API reports the expected `resolved_target_column` and
  `matched_identifier_kind` for every FK edge.
- Singular catalog names (cat_country) and plural operative names
  (entities, policies, entity_roles, policy_participants) round-trip.
- The operation_id policy is loaded with the per-system override.

The fixture names are in lowercase snake_case. SchemaMap v0.9.0+
is case-agnostic; older versions required uppercase and the test
will fail against them.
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
        td = ws.get_table(SYSTEM, "mod_entities", "entities")
        self.assertIsNotNone(td)
        self.assertEqual(td.identifiers, {
            "internal_id": "entity_id",
            "public_id": "entity_uuid",
            "business_key": {"entity": "entity_code"},
        })
        self.assertIn("entity_id", td.primary_key)
        self.assertEqual({i.index_name for i in td.indexes},
                         {"ix_entities_01", "ix_entities_02"})

    def test_policies_two_business_keys(self):
        ws = _load()
        td = ws.get_table(SYSTEM, "mod_policies", "policies")
        self.assertIsNotNone(td)
        self.assertEqual(td.identifiers["business_key"], {
            "policy": "policy_number",
            "certificate": "certificate_number",
        })
        uniq = [i for i in td.indexes if i.is_unique]
        self.assertEqual(len(uniq), 1)
        self.assertEqual([c for c, _ in uniq[0].columns],
                         ["policy_number", "certificate_number"])

    def test_cat_country_singular_with_business_key(self):
        ws = _load()
        td = ws.get_table(SYSTEM, "mod_catalogs", "cat_country")
        self.assertIsNotNone(td)
        self.assertTrue(td.table_name.startswith("cat_"))
        self.assertFalse(td.table_name.endswith("s"))
        self.assertEqual(td.identifiers["business_key"], {"code": "country_code"})
        self.assertEqual(td.identifiers["internal_id"], "country_code")
        self.assertIn("country_code", td.primary_key)
        uniq = [i for i in td.indexes if i.is_unique]
        self.assertEqual(len(uniq), 1)
        self.assertEqual([c for c, _ in uniq[0].columns], ["country_code"])

    def test_entity_roles_fk_resolves_to_public_id(self):
        ws = _load()
        rel = ws.get_table_relations(SYSTEM, "mod_entities", "entity_roles")
        ents = [e for e in rel.dependencies if e.table.table_name == "entities"]
        self.assertEqual(len(ents), 1)
        edge = ents[0]
        self.assertEqual(edge.resolved_target_column, "entity_uuid")
        self.assertEqual(edge.matched_identifier_kind, "public_id")

    def test_policy_participants_cross_module_fk(self):
        ws = _load()
        rel = ws.get_table_relations(SYSTEM, "mod_policies", "policy_participants")
        by_target = {e.table.table_name: e for e in rel.dependencies}
        ent_edge = by_target["entities"]
        self.assertEqual(ent_edge.resolved_target_column, "entity_uuid")
        self.assertEqual(ent_edge.matched_identifier_kind, "public_id")
        pol_edge = by_target["policies"]
        self.assertEqual(pol_edge.resolved_target_column, "policy_number")
        self.assertEqual(pol_edge.matched_identifier_kind, "business_key")

    def test_workspace_round_trip(self):
        """Lowercase + snake_case names should be loadable AND saveable
        without any case-related rejection. Exercises the relaxed
        validation in SchemaMap v0.9.0+.
        """
        import tempfile
        from core.workspace import Workspace
        with tempfile.TemporaryDirectory() as tmp:
            shutil_path = Path(tmp)
            (shutil_path / "systems.json").write_text(json.dumps({
                "systems": [{
                    "system_id": SYSTEM,
                    "system_name": "Insurance System",
                    "modules": [
                        {"module_id": "mod_entities", "module_name": "Entities"},
                    ],
                }]
            }))
            (shutil_path / SYSTEM).mkdir()
            (shutil_path / SYSTEM / "metadata.json").write_text(json.dumps({
                "system_id": SYSTEM,
                "operation_id": {"propagation_header": "X-Id", "required": False},
            }))
            mod_dir = shutil_path / SYSTEM / "mod_entities"
            mod_dir.mkdir()
            # Copy a fixture in and try saving it back.
            src = FIXTURE_ROOT / "insurance_system" / "mod_entities" / "entities.json"
            dst = mod_dir / "entities.json"
            dst.write_text(src.read_text(encoding="utf-8"), encoding="utf-8")
            ws = Workspace(str(shutil_path))
            ws.save_table(SYSTEM, "mod_entities", json.loads(dst.read_text(encoding="utf-8")))


if __name__ == "__main__":
    unittest.main()
