import unittest
from core.validation import validate_table, validate_queries, validate_systems


class TestValidateTable(unittest.TestCase):

    def setUp(self):
        self.valid_table = {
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

    def test_valid_table_returns_no_errors(self):
        errors = validate_table(self.valid_table)
        self.assertEqual(errors, [])

    def test_missing_required_field(self):
        data = {"table_name": "CUSTOMERS"}
        errors = validate_table(data)
        self.assertTrue(any("missing required" in e for e in errors))
        self.assertIn("description", " ".join(errors))

    def test_invalid_table_name_pattern(self):
        data = dict(self.valid_table)
        data["table_name"] = "my table"
        errors = validate_table(data)
        self.assertTrue(any("table_name" in e for e in errors))

    def test_invalid_system_id_pattern(self):
        data = dict(self.valid_table)
        data["system_id"] = "My System"
        errors = validate_table(data)
        self.assertTrue(any("system_id" in e for e in errors))

    def test_invalid_column_type(self):
        data = dict(self.valid_table)
        data["columns"] = [{"name": "X", "type": "INVALID", "nullable": False, "is_hidden": False}]
        errors = validate_table(data)
        self.assertTrue(any("must be one of" in e for e in errors))
        self.assertTrue(any("INVALID" in e for e in errors))

    def test_valid_column_types(self):
        for t in ("CHAR", "VARCHAR2", "NUMBER", "DATE", "TIMESTAMP", "CLOB", "BLOB", "BOOLEAN"):
            data = dict(self.valid_table)
            data["columns"] = [{"name": "X", "type": t, "nullable": False, "is_hidden": False}]
            errors = validate_table(data)
            self.assertEqual(errors, [], "type {} should be valid".format(t))

    def test_incomplete_foreign_key(self):
        data = dict(self.valid_table)
        data["foreign_keys"] = [{"constraint_name": "FK_BAD"}]
        errors = validate_table(data)
        self.assertTrue(any("missing required" in e and "foreign_keys" in e for e in errors))

    def test_valid_foreign_key(self):
        data = dict(self.valid_table)
        data["foreign_keys"] = [{
            "constraint_name": "FK_CUST_REGION",
            "columns": ["REGION_ID"],
            "target_system": "crm_system",
            "target_module": "mod_refs",
            "target_table": "REGIONS",
            "target_columns": ["ID"],
        }]
        errors = validate_table(data)
        self.assertEqual(errors, [])

    def test_bad_index_order(self):
        data = dict(self.valid_table)
        data["indexes"] = [{
            "index_name": "IDX",
            "is_unique": False,
            "columns": [{"column_name": "ID", "order": "WRONG"}],
        }]
        errors = validate_table(data)
        self.assertTrue(any("order" in e for e in errors))

    def test_valid_index(self):
        data = dict(self.valid_table)
        data["indexes"] = [{
            "index_name": "IDX_NAME",
            "is_unique": True,
            "columns": [{"column_name": "NAME", "order": "ASC"}],
        }]
        errors = validate_table(data)
        self.assertEqual(errors, [])

    def test_is_unique_must_be_bool(self):
        data = dict(self.valid_table)
        data["indexes"] = [{
            "index_name": "IDX",
            "is_unique": "yes",
            "columns": [{"column_name": "ID", "order": "ASC"}],
        }]
        errors = validate_table(data)
        self.assertTrue(any("boolean" in e for e in errors))

    def test_column_name_pattern(self):
        data = dict(self.valid_table)
        data["columns"] = [{"name": "lower_case", "type": "NUMBER", "nullable": False, "is_hidden": False}]
        errors = validate_table(data)
        self.assertTrue(any("column" in e and "name" in e for e in errors))

    def test_primary_key_must_be_strings(self):
        data = dict(self.valid_table)
        data["primary_key"] = [123]
        errors = validate_table(data)
        self.assertTrue(any("primary_key" in e for e in errors))

    def test_columns_objects_not_strings(self):
        data = dict(self.valid_table)
        data["columns"] = ["not_an_object"]
        errors = validate_table(data)
        self.assertTrue(any("columns" in e for e in errors))

    def test_foreign_keys_objects_not_strings(self):
        data = dict(self.valid_table)
        data["foreign_keys"] = ["not_an_object"]
        errors = validate_table(data)
        self.assertTrue(any("foreign_keys" in e for e in errors))

    def test_indexes_objects_not_strings(self):
        data = dict(self.valid_table)
        data["indexes"] = ["not_an_object"]
        errors = validate_table(data)
        self.assertTrue(any("indexes" in e for e in errors))

    def test_extra_fields_rejected_when_additional_properties_false(self):
        data = dict(self.valid_table)
        data["unknown_field"] = "should fail"
        errors = validate_table(data)
        self.assertTrue(any("unexpected" in e for e in errors))

    def test_column_extra_fields_rejected(self):
        data = dict(self.valid_table)
        data["columns"] = [{"name": "ID", "type": "NUMBER", "nullable": False, "is_hidden": False, "extra": True}]
        errors = validate_table(data)
        self.assertTrue(any("unexpected" in e for e in errors))

    def test_fk_extra_fields_rejected(self):
        data = dict(self.valid_table)
        data["foreign_keys"] = [{
            "constraint_name": "FK",
            "columns": ["ID"],
            "target_system": "sys",
            "target_module": "mod",
            "target_table": "T",
            "target_columns": ["ID"],
            "extra": "bad",
        }]
        errors = validate_table(data)
        self.assertTrue(any("unexpected" in e for e in errors))


class TestValidateQueries(unittest.TestCase):

    def test_valid_queries(self):
        data = {"queries": [
            {"target_table": "CUSTOMERS", "query_name": "q1", "sql_text": "SELECT 1", "description": "test"},
        ]}
        errors = validate_queries(data)
        self.assertEqual(errors, [])

    def test_empty_queries_array(self):
        data = {"queries": []}
        errors = validate_queries(data)
        self.assertEqual(errors, [])

    def test_missing_queries_field(self):
        errors = validate_queries({"bad": "data"})
        self.assertTrue(any("missing required" in e for e in errors))

    def test_query_item_missing_fields(self):
        data = {"queries": [{"target_table": "CUSTOMERS"}]}
        errors = validate_queries(data)
        self.assertTrue(any("missing required" in e for e in errors))

    def test_query_item_not_object(self):
        data = {"queries": ["string"]}
        errors = validate_queries(data)
        self.assertTrue(any("queries[0]" in e for e in errors))


class TestValidateSystems(unittest.TestCase):

    def test_valid_systems(self):
        data = {"systems": [
            {"system_id": "crm_system", "system_name": "CRM", "modules": [
                {"module_id": "mod_customers", "module_name": "Customers"},
            ]},
        ]}
        errors = validate_systems(data)
        self.assertEqual(errors, [])

    def test_empty_systems(self):
        errors = validate_systems({"systems": []})
        self.assertEqual(errors, [])

    def test_systems_not_list(self):
        errors = validate_systems({"systems": "not_list"})
        self.assertTrue(any("array" in e for e in errors))

    def test_system_missing_fields(self):
        data = {"systems": [{"system_id": "crm_system"}]}
        errors = validate_systems(data)
        self.assertTrue(any("missing required" in e for e in errors))

    def test_invalid_system_id(self):
        data = {"systems": [{"system_id": "Bad-ID", "system_name": "Bad", "modules": []}]}
        errors = validate_systems(data)
        self.assertTrue(any("system_id" in e for e in errors))

    def test_invalid_module_id(self):
        data = {"systems": [{"system_id": "sys", "system_name": "Sys", "modules": [
            {"module_id": "Bad-Mod", "module_name": "Bad"},
        ]}]}
        errors = validate_systems(data)
        self.assertTrue(any("module_id" in e for e in errors))

    def test_module_missing_fields(self):
        data = {"systems": [{"system_id": "sys", "system_name": "Sys", "modules": [
            {"module_id": "mod_a"},
        ]}]}
        errors = validate_systems(data)
        self.assertTrue(any("missing required" in e for e in errors))


if __name__ == "__main__":
    unittest.main()
