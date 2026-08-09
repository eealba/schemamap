import unittest
from core.validation import validate_table, validate_table_rules, validate_queries, validate_systems
from core.models import ColumnDef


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

    def test_table_name_accepts_any_string(self):
        data = dict(self.valid_table)
        data["table_name"] = "my table"
        errors = validate_table(data)
        self.assertEqual(errors, [])

    def test_system_id_accepts_any_string(self):
        data = dict(self.valid_table)
        data["system_id"] = "My System"
        errors = validate_table(data)
        self.assertEqual(errors, [])

    def test_invalid_column_type(self):
        data = dict(self.valid_table)
        data["columns"] = [{"name": "X", "type": "INVALID", "nullable": False, "is_hidden": False}]
        errors = validate_table(data)
        self.assertTrue(any("must be one of" in e for e in errors))
        self.assertTrue(any("INVALID" in e for e in errors))

    def test_valid_column_types(self):
        for t in ("CHAR", "VARCHAR2", "NUMBER", "DATE", "TIMESTAMP", "CLOB", "BLOB", "BOOLEAN", "UUID"):
            data = dict(self.valid_table)
            data["columns"] = [{"name": "X", "type": t, "nullable": False, "is_hidden": False}]
            errors = validate_table(data)
            self.assertEqual(errors, [], "type {} should be valid".format(t))
        data = dict(self.valid_table)
        data["columns"] = [{"name": "X", "type": "VIRTUAL", "nullable": False, "is_hidden": False, "expression": "CASE WHEN 1=1 THEN 'a' ELSE 'b' END"}]
        errors = validate_table(data)
        self.assertEqual(errors, [], "type VIRTUAL with expression should be valid")

    def test_virtual_column_requires_expression(self):
        cases = [
            {"name": "X", "type": "VIRTUAL", "nullable": False, "is_hidden": False},
            {"name": "X", "type": "VIRTUAL", "nullable": False, "is_hidden": False, "expression": ""},
            {"name": "X", "type": "VIRTUAL", "nullable": False, "is_hidden": False, "expression": "   "},
        ]
        for col in cases:
            data = dict(self.valid_table)
            data["columns"] = [col]
            errors = validate_table_rules(data)
            self.assertTrue(any("VIRTUAL" in e and "expression" in e for e in errors),
                            "expected expression error for {!r}".format(col))

    def test_expression_rejected_on_non_virtual_column(self):
        data = dict(self.valid_table)
        data["columns"] = [{"name": "X", "type": "VARCHAR2", "nullable": False, "is_hidden": False, "expression": "CASE WHEN 1=1 THEN 'a' END"}]
        errors = validate_table_rules(data)
        self.assertTrue(any("expression" in e for e in errors))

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

    def test_column_name_accepts_any_string(self):
        data = dict(self.valid_table)
        data["columns"] = [{"name": "lower_case", "type": "NUMBER", "nullable": False, "is_hidden": False}]
        errors = validate_table(data)
        self.assertEqual(errors, [])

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

    def _with_identifiers(self, identifiers, columns=None, indexes=None):
        data = dict(self.valid_table)
        data["columns"] = columns or [
            {"name": "ID", "type": "NUMBER", "nullable": False, "is_hidden": False},
            {"name": "CUST_UUID", "type": "VARCHAR2", "nullable": False, "is_hidden": False, "role": "public_id"},
        ]
        data["primary_key"] = ["ID"]
        data["identifiers"] = identifiers
        data["indexes"] = indexes or []
        return data

    def test_public_id_covered_by_index(self):
        data = self._with_identifiers(
            {"internal_id": "ID", "public_id": "CUST_UUID"},
            indexes=[{
                "index_name": "IX_CUST_UUID",
                "is_unique": False,
                "columns": [{"column_name": "CUST_UUID", "order": "ASC"}],
            }],
        )
        self.assertEqual(validate_table_rules(data), [])

    def test_public_id_covered_by_unique_constraint_without_index(self):
        data = self._with_identifiers({"internal_id": "ID", "public_id": "CUST_UUID"})
        data["columns"][1]["unique_constraint"] = True
        self.assertEqual(validate_table_rules(data), [])

    def test_public_id_uncovered_rejected(self):
        data = self._with_identifiers({"internal_id": "ID", "public_id": "CUST_UUID"})
        errors = validate_table_rules(data)
        self.assertTrue(any("public_id" in e and "unique constraint or an index" in e for e in errors))


class TestColumnDefRoundTrip(unittest.TestCase):

    def test_virtual_column_expression_round_trip(self):
        expr = "CASE WHEN entity_type_code = 'LEGAL' THEN legal_name ELSE TRIM(NVL2(name, name || ' ', '') || NVL2(first_surname, first_surname || ' ', '') || NVL(second_surname, '')) END"
        col = ColumnDef(name="FULL_NAME", col_type="VIRTUAL", nullable=False, is_hidden=False, expression=expr)
        d = col.to_dict()
        self.assertEqual(d["type"], "VIRTUAL")
        self.assertEqual(d["expression"], expr)
        back = ColumnDef.from_dict(d)
        self.assertEqual(back.col_type, "VIRTUAL")
        self.assertEqual(back.expression, expr)

    def test_non_virtual_column_has_no_expression_in_dict(self):
        col = ColumnDef(name="ID", col_type="NUMBER", nullable=False, is_hidden=False, expression=None)
        self.assertNotIn("expression", col.to_dict())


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

    def test_system_id_accepts_any_string(self):
        data = {"systems": [{"system_id": "Bad-ID", "system_name": "Bad", "modules": []}]}
        errors = validate_systems(data)
        self.assertEqual(errors, [])

    def test_module_id_accepts_any_string(self):
        data = {"systems": [{"system_id": "sys", "system_name": "Sys", "modules": [
            {"module_id": "Bad-Mod", "module_name": "Bad"},
        ]}]}
        errors = validate_systems(data)
        self.assertEqual(errors, [])

    def test_module_missing_fields(self):
        data = {"systems": [{"system_id": "sys", "system_name": "Sys", "modules": [
            {"module_id": "mod_a"},
        ]}]}
        errors = validate_systems(data)
        self.assertTrue(any("missing required" in e for e in errors))


if __name__ == "__main__":
    unittest.main()
