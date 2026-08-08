import json
import os
import tempfile
import unittest
from pathlib import Path

from core.workspace import Workspace, WorkspaceError, TableInfo
from core.validation import validate_table


def _make_workspace():
    """Create a temporary workspace with a basic systems.json."""
    tmp = Path(tempfile.mkdtemp(suffix="_schemamap_test"))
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


class TestWorkspaceInit(unittest.TestCase):

    def test_valid_workspace(self):
        tmp = _make_workspace()
        ws = Workspace(str(tmp))
        self.assertIsNotNone(ws)
        import shutil
        shutil.rmtree(str(tmp))

    def test_root_does_not_exist(self):
        with self.assertRaises(WorkspaceError):
            Workspace("/nonexistent/path")

    def test_root_is_file_not_dir(self):
        tmp = Path(tempfile.mkdtemp(suffix="_schemamap_test"))
        (tmp / "file.txt").write_text("hello")
        with self.assertRaises(WorkspaceError):
            Workspace(str(tmp / "file.txt"))
        (tmp / "file.txt").unlink()
        tmp.rmdir()

    def test_missing_systems_json(self):
        tmp = Path(tempfile.mkdtemp(suffix="_schemamap_test"))
        with self.assertRaises(WorkspaceError):
            Workspace(str(tmp))
        tmp.rmdir()

    def test_malformed_systems_json(self):
        tmp = _make_workspace()
        (tmp / "systems.json").write_text("{invalid json}")
        with self.assertRaises(WorkspaceError):
            Workspace(str(tmp))
        import shutil
        shutil.rmtree(str(tmp))

    def test_no_systems_array(self):
        tmp = Path(tempfile.mkdtemp(suffix="_schemamap_test"))
        (tmp / "systems.json").write_text(json.dumps({"not_systems": []}))
        with self.assertRaises(WorkspaceError):
            Workspace(str(tmp))
        import shutil
        shutil.rmtree(str(tmp))


class TestWorkspaceDiscovery(unittest.TestCase):

    def setUp(self):
        self.tmp = _make_workspace()
        self.ws = Workspace(str(self.tmp))

    def tearDown(self):
        import shutil
        shutil.rmtree(str(self.tmp))

    def test_list_systems(self):
        systems = self.ws.list_systems()
        self.assertEqual(len(systems), 1)
        self.assertEqual(systems[0]["system_id"], "crm_system")
        self.assertEqual(systems[0]["system_name"], "CRM")

    def test_list_systems_includes_reconciled(self):
        import shutil
        (self.tmp / "new_system").mkdir()
        (self.tmp / "new_system" / "mod_x").mkdir()
        changes = self.ws.detect_changes()
        self.ws.reconcile({
            "orphans": [{"action": "integrate", "system_id": "new_system", "module_id": "mod_x", "module_name": "Mod X"}],
            "broken_refs": [],
        })
        systems = self.ws.list_systems()
        self.assertEqual(len(systems), 2)

    def test_list_modules(self):
        modules = self.ws.list_modules("crm_system")
        self.assertEqual(len(modules), 2)
        mod_ids = [m["module_id"] for m in modules]
        self.assertIn("mod_customers", mod_ids)
        self.assertIn("mod_billing", mod_ids)

    def test_list_modules_unknown_system(self):
        with self.assertRaises(ValueError):
            self.ws.list_modules("nonexistent")

    def test_list_tables_returns_empty_for_empty_module(self):
        tables = self.ws.list_tables("crm_system", "mod_billing")
        self.assertEqual(tables, [])

    def test_list_tables_returns_table_info(self):
        self.ws.save_table("crm_system", "mod_customers", _valid_table())
        tables = self.ws.list_tables("crm_system", "mod_customers")
        self.assertEqual(len(tables), 1)
        self.assertIsInstance(tables[0], TableInfo)
        self.assertEqual(tables[0].table_name, "CUSTOMERS")
        self.assertEqual(tables[0].description, "Customer master")

    def test_list_tables_excludes_queries_and_metadata(self):
        self.ws.save_table("crm_system", "mod_customers", _valid_table())
        (self.tmp / "crm_system" / "mod_customers" / "queries.json").write_text("{}")
        (self.tmp / "crm_system" / "mod_customers" / "metadata.json").write_text("{}")
        tables = self.ws.list_tables("crm_system", "mod_customers")
        self.assertEqual(len(tables), 1)

    def test_list_tables_excludes_values_sidecars(self):
        self.ws.save_table("crm_system", "mod_customers", _valid_table())
        (self.tmp / "crm_system" / "mod_customers" / "cat_pais.values.json").write_text("{}")
        tables = self.ws.list_tables("crm_system", "mod_customers")
        names = [t.table_name for t in tables]
        self.assertEqual(names, ["CUSTOMERS"])

    def test_list_tables_nonexistent_module_returns_empty(self):
        tables = self.ws.list_tables("crm_system", "mod_missing")
        self.assertEqual(tables, [])


class TestWorkspaceTableCRUD(unittest.TestCase):

    def setUp(self):
        self.tmp = _make_workspace()
        self.ws = Workspace(str(self.tmp))

    def tearDown(self):
        import shutil
        shutil.rmtree(str(self.tmp))

    def test_save_and_read_table(self):
        data = _valid_table()
        self.ws.save_table("crm_system", "mod_customers", data)
        result, warnings = self.ws.read_table("crm_system", "mod_customers", "CUSTOMERS")
        self.assertEqual(result["table_name"], "CUSTOMERS")
        self.assertEqual(warnings, [])

    def test_save_table_creates_module_dir(self):
        data = _valid_table({"module_id": "mod_new"})
        self.ws.save_table("crm_system", "mod_new", data)
        self.assertTrue((self.tmp / "crm_system" / "mod_new" / "CUSTOMERS.json").exists())

    def test_read_nonexistent_table(self):
        result, warnings = self.ws.read_table("crm_system", "mod_customers", "NONEXISTENT")
        self.assertIsNone(result)
        self.assertTrue(any("not found" in w for w in warnings))

    def test_read_corrupt_table(self):
        path = self.tmp / "crm_system" / "mod_customers" / "CORRUPT.json"
        path.write_text("{invalid json")
        result, warnings = self.ws.read_table("crm_system", "mod_customers", "CORRUPT")
        self.assertIsNone(result)
        self.assertTrue(any("Parse error" in w for w in warnings))

    def test_delete_table(self):
        self.ws.save_table("crm_system", "mod_customers", _valid_table())
        self.ws.delete_table("crm_system", "mod_customers", "CUSTOMERS")
        self.assertFalse((self.tmp / "crm_system" / "mod_customers" / "CUSTOMERS.json").exists())

    def test_delete_nonexistent_table_raises(self):
        with self.assertRaises(FileNotFoundError):
            self.ws.delete_table("crm_system", "mod_customers", "NONEXISTENT")

    def test_save_table_validates_on_write(self):
        with self.assertRaises(ValueError):
            self.ws.save_table("crm_system", "mod_customers", {"table_name": "BAD"})

    def test_save_table_rejects_invalid_system_id(self):
        with self.assertRaises(ValueError):
            self.ws.save_table("Bad System", "mod_customers", _valid_table())

    def test_save_table_rejects_invalid_module_id(self):
        with self.assertRaises(ValueError):
            self.ws.save_table("crm_system", "Bad Module", _valid_table())

    def test_save_table_only_writes_one_file(self):
        before = set(os.listdir(self.tmp / "crm_system" / "mod_customers"))
        self.ws.save_table("crm_system", "mod_customers", _valid_table())
        after = set(os.listdir(self.tmp / "crm_system" / "mod_customers"))
        new_files = after - before
        self.assertEqual(new_files, {"CUSTOMERS.json"})

    def test_cache_invalidation_on_save(self):
        self.ws.save_table("crm_system", "mod_customers", _valid_table())
        self.ws.list_tables("crm_system", "mod_customers")
        key = self.ws._cache_key("crm_system", "mod_customers", "CUSTOMERS")
        self.assertIn(key, self.ws._table_cache)
        self.ws.save_table("crm_system", "mod_customers", _valid_table())
        self.assertNotIn(key, self.ws._table_cache)

    def test_cache_invalidation_on_delete(self):
        self.ws.save_table("crm_system", "mod_customers", _valid_table({"table_name": "T1S"}))
        self.ws.save_table("crm_system", "mod_customers", _valid_table({"table_name": "T2S"}))
        self.ws.list_tables("crm_system", "mod_customers")
        self.ws.delete_table("crm_system", "mod_customers", "T1S")
        self.assertEqual(self.ws._table_cache, {})

    def test_read_table_uses_cache(self):
        self.ws.save_table("crm_system", "mod_customers", _valid_table())
        self.ws.list_tables("crm_system", "mod_customers")
        key = self.ws._cache_key("crm_system", "mod_customers", "CUSTOMERS")
        # Modify cached data directly
        self.ws._table_cache[key]["data"]["description"] = "MODIFIED IN CACHE"
        result, _ = self.ws.read_table("crm_system", "mod_customers", "CUSTOMERS")
        self.assertEqual(result["description"], "MODIFIED IN CACHE")

    def test_save_table_mismatched_system_id_raises(self):
        with self.assertRaises(ValueError):
            self.ws.save_table("crm_system", "mod_customers", _valid_table({"system_id": "other_system"}))

    def test_save_table_mismatched_module_id_raises(self):
        with self.assertRaises(ValueError):
            self.ws.save_table("crm_system", "mod_customers", _valid_table({"module_id": "mod_other"}))

    def test_cache_stores_warnings_and_reuses(self):
        self.ws.save_table("crm_system", "mod_customers", _valid_table())
        self.ws.list_tables("crm_system", "mod_customers")
        key = self.ws._cache_key("crm_system", "mod_customers", "CUSTOMERS")
        self.assertIn("data", self.ws._table_cache[key])
        self.assertIn("warnings", self.ws._table_cache[key])
        # second read returns cached without re-running validation
        result, warnings = self.ws.read_table("crm_system", "mod_customers", "CUSTOMERS")
        self.assertEqual(result["table_name"], "CUSTOMERS")
        self.assertEqual(warnings, [])

    def test_cache_handles_corrupt_file(self):
        path = self.tmp / "crm_system" / "mod_customers" / "BROKEN.json"
        path.write_text("{bad")
        tables = self.ws.list_tables("crm_system", "mod_customers")
        key = self.ws._cache_key("crm_system", "mod_customers", "BROKEN")
        self.assertEqual(self.ws._table_cache[key]["data"], {})
        self.assertTrue(any("Parse error" in w for w in self.ws._table_cache[key]["warnings"]))


class TestWorkspaceQueries(unittest.TestCase):

    def setUp(self):
        self.tmp = _make_workspace()
        self.ws = Workspace(str(self.tmp))

    def tearDown(self):
        import shutil
        shutil.rmtree(str(self.tmp))

    def test_read_queries_nonexistent(self):
        result, warnings = self.ws.read_queries("crm_system", "mod_customers")
        self.assertIsNone(result)
        self.assertTrue(any("not found" in w for w in warnings))

    def test_save_and_read_queries(self):
        data = {"queries": [{"target_table": "CUSTOMERS", "query_name": "q1", "sql_text": "SELECT 1", "description": "test"}]}
        self.ws.save_queries("crm_system", "mod_customers", data)
        result, warnings = self.ws.read_queries("crm_system", "mod_customers")
        self.assertEqual(result["queries"][0]["query_name"], "q1")
        self.assertEqual(warnings, [])

    def test_save_queries_creates_module_dir(self):
        self.ws.save_queries("crm_system", "mod_new", {"queries": []})
        self.assertTrue((self.tmp / "crm_system" / "mod_new" / "queries.json").exists())

    def test_save_queries_validates(self):
        with self.assertRaises(ValueError):
            self.ws.save_queries("crm_system", "mod_customers", {"bad": "data"})


class TestWorkspaceSystemMetadata(unittest.TestCase):

    def setUp(self):
        self.tmp = _make_workspace()
        self.ws = Workspace(str(self.tmp))

    def tearDown(self):
        import shutil
        shutil.rmtree(str(self.tmp))

    def test_read_metadata_nonexistent(self):
        result, warnings = self.ws.read_system_metadata("crm_system")
        self.assertIsNone(result)
        self.assertTrue(any("not found" in w for w in warnings))

    def test_save_and_read_metadata(self):
        self.ws.save_system_metadata("crm_system", {"description": "CRM system"})
        result, warnings = self.ws.read_system_metadata("crm_system")
        self.assertEqual(result["description"], "CRM system")
        self.assertEqual(warnings, [])

    def test_save_metadata_creates_system_dir(self):
        self.ws.save_system_metadata("new_system", {"description": "new"})
        self.assertTrue((self.tmp / "new_system" / "metadata.json").exists())


class TestWorkspaceSystemModuleManagement(unittest.TestCase):

    def setUp(self):
        self.tmp = _make_workspace()
        self.ws = Workspace(str(self.tmp))

    def tearDown(self):
        import shutil
        shutil.rmtree(str(self.tmp))

    def test_add_system(self):
        self.ws.add_system("inv_system", "Inventory")
        sys_ids = {s["system_id"] for s in self.ws.list_systems()}
        self.assertIn("inv_system", sys_ids)
        self.assertTrue((self.tmp / "inv_system").is_dir())

    def test_add_system_duplicate_raises(self):
        self.ws.add_system("inv_system", "Inventory")
        with self.assertRaises(ValueError):
            self.ws.add_system("inv_system", "Duplicate")

    def test_add_system_invalid_id_raises(self):
        with self.assertRaises(ValueError):
            self.ws.add_system("INVALID", "bad")

    def test_remove_system(self):
        self.ws.add_system("inv_system", "Inventory")
        self.ws.remove_system("inv_system")
        sys_ids = {s["system_id"] for s in self.ws.list_systems()}
        self.assertNotIn("inv_system", sys_ids)

    def test_remove_system_nonexistent_raises(self):
        with self.assertRaises(ValueError):
            self.ws.remove_system("nonexistent")

    def test_add_module(self):
        self.ws.add_system("inv_system", "Inventory")
        self.ws.add_module("inv_system", "mod_products", "Products")
        mods = self.ws.list_modules("inv_system")
        self.assertEqual(len(mods), 1)
        self.assertEqual(mods[0]["module_id"], "mod_products")

    def test_add_module_nonexistent_system_raises(self):
        with self.assertRaises(ValueError):
            self.ws.add_module("nonexistent", "mod_x", "X")

    def test_add_module_duplicate_raises(self):
        self.ws.add_system("inv_system", "Inventory")
        self.ws.add_module("inv_system", "mod_x", "X")
        with self.assertRaises(ValueError):
            self.ws.add_module("inv_system", "mod_x", "X again")

    def test_add_module_invalid_id_raises(self):
        self.ws.add_system("inv_system", "Inventory")
        with self.assertRaises(ValueError):
            self.ws.add_module("inv_system", "INVALID", "bad")

    def test_remove_module(self):
        self.ws.add_system("inv_system", "Inventory")
        self.ws.add_module("inv_system", "mod_x", "X")
        self.ws.remove_module("inv_system", "mod_x")
        mods = self.ws.list_modules("inv_system")
        self.assertEqual(len(mods), 0)

    def test_remove_module_nonexistent_raises(self):
        self.ws.add_system("inv_system", "Inventory")
        with self.assertRaises(ValueError):
            self.ws.remove_module("inv_system", "mod_x")

    def test_remove_module_nonexistent_system_raises(self):
        with self.assertRaises(ValueError):
            self.ws.remove_module("nonexistent", "mod_x")


class TestWorkspaceDetectChanges(unittest.TestCase):

    def setUp(self):
        self.tmp = _make_workspace()
        self.ws = Workspace(str(self.tmp))

    def tearDown(self):
        import shutil
        shutil.rmtree(str(self.tmp))

    def test_no_changes(self):
        changes = self.ws.detect_changes()
        self.assertEqual(changes["broken_refs"], [])
        self.assertEqual(changes["orphans"], [])

    def test_detects_orphan_module(self):
        (self.tmp / "crm_system" / "mod_orphan").mkdir()
        changes = self.ws.detect_changes()
        orphan_mods = {(o["system_id"], o["module_id"]) for o in changes["orphans"]}
        self.assertIn(("crm_system", "mod_orphan"), orphan_mods)

    def test_detects_orphan_system(self):
        (self.tmp / "orphan_system").mkdir()
        (self.tmp / "orphan_system" / "mod_x").mkdir()
        changes = self.ws.detect_changes()
        orphan_mods = {(o["system_id"], o["module_id"]) for o in changes["orphans"]}
        self.assertIn(("orphan_system", "mod_x"), orphan_mods)

    def test_detects_broken_ref(self):
        # Remove a module directory that's declared in systems.json
        import shutil
        shutil.rmtree(str(self.tmp / "crm_system" / "mod_billing"))
        changes = self.ws.detect_changes()
        broken_ids = {(b["system_id"], b["module_id"]) for b in changes["broken_refs"]}
        self.assertIn(("crm_system", "mod_billing"), broken_ids)

    def test_reconcile_integrates_orphan(self):
        (self.tmp / "crm_system" / "mod_orphan").mkdir()
        changes = self.ws.detect_changes()
        self.ws.reconcile({
            "orphans": [{"action": "integrate", "system_id": "crm_system", "module_id": "mod_orphan", "module_name": "Orphan"}],
            "broken_refs": [],
        })
        mods = self.ws.list_modules("crm_system")
        mod_ids = [m["module_id"] for m in mods]
        self.assertIn("mod_orphan", mod_ids)

    def test_reconcile_removes_broken_ref(self):
        import shutil
        shutil.rmtree(str(self.tmp / "crm_system" / "mod_billing"))
        changes = self.ws.detect_changes()
        self.ws.reconcile({
            "orphans": [],
            "broken_refs": [{"action": "remove", "system_id": "crm_system", "module_id": "mod_billing"}],
        })
        mods = self.ws.list_modules("crm_system")
        mod_ids = [m["module_id"] for m in mods]
        self.assertNotIn("mod_billing", mod_ids)

    def test_remove_system_deletes_directory(self):
        """remove_system deletes the system directory and its contents."""
        self.ws.remove_system("crm_system")
        self.assertFalse((self.tmp / "crm_system").exists())

    def test_remove_module_deletes_directory(self):
        """remove_module deletes the module directory and its contents."""
        self.ws.remove_module("crm_system", "mod_customers")
        self.assertFalse((self.tmp / "crm_system" / "mod_customers").exists())


class TestTableInfoDataclass(unittest.TestCase):

    def test_table_info_creation(self):
        info = TableInfo(table_name="CUSTOMERS", description="Customer master")
        self.assertEqual(info.table_name, "CUSTOMERS")
        self.assertEqual(info.description, "Customer master")

    def test_table_info_empty_description(self):
        info = TableInfo(table_name="CUSTOMERS", description="")
        self.assertEqual(info.description, "")


class TestValidationModule(unittest.TestCase):
    """Sanity checks that validation.py is importable and works standalone."""

    def test_validate_table_function_exists(self):
        from core.validation import validate_table
        self.assertTrue(callable(validate_table))

    def test_validate_queries_function_exists(self):
        from core.validation import validate_queries
        self.assertTrue(callable(validate_queries))

    def test_validate_systems_function_exists(self):
        from core.validation import validate_systems
        self.assertTrue(callable(validate_systems))


if __name__ == "__main__":
    unittest.main()
