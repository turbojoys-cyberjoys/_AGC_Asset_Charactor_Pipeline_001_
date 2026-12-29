
import json
import tempfile
import unittest

from pathlib import Path

from Pipeline.Validation.ValidationRule import ValidationRule
from Pipeline.Validation.ValidationRuleConfigLoader import (
    ValidationRuleConfigError,
    load_validation_rules,
    load_validation_rule_directory,
)
from Pipeline.Validation.ValidationRuleRegistry import (
    ValidationRuleRegistry,
    ValidationRuleRegistryError,
)


def make_rule(
    rule_id="GEO_001",
    category="geometry",
    validator="geometry.test",
    enabled=True,
):
    """Create a validation rule for registry tests."""

    return ValidationRule(
        rule_id=rule_id,
        category=category,
        validator=validator,
        enabled=enabled,
    )


def make_config(rules=None):
    """Create a valid rule configuration document."""

    return {
        "schemaVersion": "1.0",
        "rules": rules if rules is not None else [],
    }


def make_config_rule(
    rule_id="GEO_001",
    validator="geometry.test",
    **overrides
):
    """Create a JSON rule definition."""

    rule = {
        "ruleId": rule_id,
        "validator": validator,
    }

    rule.update(overrides)

    return rule


class TestValidationRuleConfigLoader(unittest.TestCase):

    def setUp(self):
        self.temp_directory = tempfile.TemporaryDirectory()
        self.directory = Path(self.temp_directory.name)

    def tearDown(self):
        self.temp_directory.cleanup()

    def write_config(self, filename, config):
        """Write a temporary JSON configuration."""

        path = self.directory / filename

        with path.open("w", encoding="utf-8") as config_file:
            json.dump(config, config_file)

        return path

    def test_load_empty_configuration(self):
        path = self.write_config(
            "Geometry.json",
            make_config(),
        )

        rules = load_validation_rules(path)

        self.assertEqual(rules, [])

    def test_load_rule_with_default_values(self):
        path = self.write_config(
            "Geometry.json",
            make_config([
                make_config_rule(),
            ]),
        )

        rules = load_validation_rules(path)

        self.assertEqual(len(rules), 1)
        self.assertEqual(rules[0].rule_id, "GEO_001")
        self.assertEqual(rules[0].category, "geometry")
        self.assertEqual(rules[0].severity, "error")
        self.assertTrue(rules[0].enabled)
        self.assertEqual(rules[0].parameters, {})

    def test_filename_determines_default_category(self):
        path = self.write_config(
            "Skeleton.json",
            make_config([
                make_config_rule(
                    rule_id="SKL_001",
                    validator="skeleton.test",
                ),
            ]),
        )

        rules = load_validation_rules(path)

        self.assertEqual(rules[0].category, "skeleton")

    def test_explicit_category_overrides_filename(self):
        path = self.write_config(
            "Geometry.json",
            make_config([
                make_config_rule(
                    category="custom_geometry",
                ),
            ]),
        )

        rules = load_validation_rules(path)

        self.assertEqual(
            rules[0].category,
            "custom_geometry",
        )

    def test_explicit_default_category_is_supported(self):
        path = self.write_config(
            "Custom.json",
            make_config([
                make_config_rule(),
            ]),
        )

        rules = load_validation_rules(
            path,
            category="geometry",
        )

        self.assertEqual(rules[0].category, "geometry")

    def test_load_custom_severity(self):
        path = self.write_config(
            "Geometry.json",
            make_config([
                make_config_rule(severity="warning"),
            ]),
        )

        rules = load_validation_rules(path)

        self.assertEqual(rules[0].severity, "warning")

    def test_load_disabled_rule(self):
        path = self.write_config(
            "Geometry.json",
            make_config([
                make_config_rule(enabled=False),
            ]),
        )

        rules = load_validation_rules(path)

        self.assertFalse(rules[0].enabled)

    def test_load_rule_parameters(self):
        path = self.write_config(
            "Geometry.json",
            make_config([
                make_config_rule(
                    parameters={"minimumCount": 100}
                ),
            ]),
        )

        rules = load_validation_rules(path)

        self.assertEqual(
            rules[0].parameters,
            {"minimumCount": 100},
        )

    def test_missing_configuration_file_raises_error(self):
        path = self.directory / "Missing.json"

        with self.assertRaises(ValidationRuleConfigError):
            load_validation_rules(path)

    def test_invalid_json_raises_error(self):
        path = self.directory / "Geometry.json"
        path.write_text("{ invalid json", encoding="utf-8")

        with self.assertRaises(ValidationRuleConfigError):
            load_validation_rules(path)

    def test_non_object_root_is_rejected(self):
        path = self.write_config("Geometry.json", [])

        with self.assertRaises(ValidationRuleConfigError):
            load_validation_rules(path)

    def test_missing_schema_version_is_rejected(self):
        path = self.write_config(
            "Geometry.json",
            {"rules": []},
        )

        with self.assertRaises(ValidationRuleConfigError):
            load_validation_rules(path)

    def test_unsupported_schema_version_is_rejected(self):
        path = self.write_config(
            "Geometry.json",
            {
                "schemaVersion": "2.0",
                "rules": [],
            },
        )

        with self.assertRaises(ValidationRuleConfigError):
            load_validation_rules(path)

    def test_unknown_root_field_is_rejected(self):
        path = self.write_config(
            "Geometry.json",
            {
                "schemaVersion": "1.0",
                "rules": [],
                "unknown": True,
            },
        )

        with self.assertRaises(ValidationRuleConfigError):
            load_validation_rules(path)

    def test_missing_rules_field_is_rejected(self):
        path = self.write_config(
            "Geometry.json",
            {"schemaVersion": "1.0"},
        )

        with self.assertRaises(ValidationRuleConfigError):
            load_validation_rules(path)

    def test_rules_must_be_array(self):
        path = self.write_config(
            "Geometry.json",
            {
                "schemaVersion": "1.0",
                "rules": {},
            },
        )

        with self.assertRaises(ValidationRuleConfigError):
            load_validation_rules(path)

    def test_rule_definition_must_be_object(self):
        path = self.write_config(
            "Geometry.json",
            make_config(["invalid"]),
        )

        with self.assertRaises(ValidationRuleConfigError):
            load_validation_rules(path)

    def test_missing_rule_id_is_rejected(self):
        path = self.write_config(
            "Geometry.json",
            make_config([
                {"validator": "geometry.test"},
            ]),
        )

        with self.assertRaises(ValidationRuleConfigError):
            load_validation_rules(path)

    def test_missing_validator_is_rejected(self):
        path = self.write_config(
            "Geometry.json",
            make_config([
                {"ruleId": "GEO_001"},
            ]),
        )

        with self.assertRaises(ValidationRuleConfigError):
            load_validation_rules(path)

    def test_unknown_rule_field_is_rejected(self):
        path = self.write_config(
            "Geometry.json",
            make_config([
                make_config_rule(unknown=True),
            ]),
        )

        with self.assertRaises(ValidationRuleConfigError):
            load_validation_rules(path)

    def test_invalid_severity_is_rejected(self):
        path = self.write_config(
            "Geometry.json",
            make_config([
                make_config_rule(severity="critical"),
            ]),
        )

        with self.assertRaises(ValidationRuleConfigError):
            load_validation_rules(path)

    def test_non_boolean_enabled_is_rejected(self):
        path = self.write_config(
            "Geometry.json",
            make_config([
                make_config_rule(enabled="yes"),
            ]),
        )

        with self.assertRaises(ValidationRuleConfigError):
            load_validation_rules(path)

    def test_non_object_parameters_are_rejected(self):
        path = self.write_config(
            "Geometry.json",
            make_config([
                make_config_rule(parameters=[]),
            ]),
        )

        with self.assertRaises(ValidationRuleConfigError):
            load_validation_rules(path)

    def test_load_directory_combines_configurations(self):
        self.write_config(
            "Geometry.json",
            make_config([
                make_config_rule("GEO_001"),
            ]),
        )

        self.write_config(
            "Skeleton.json",
            make_config([
                make_config_rule(
                    "SKL_001",
                    "skeleton.test",
                ),
            ]),
        )

        rules = load_validation_rule_directory(self.directory)

        self.assertEqual(
            [rule.rule_id for rule in rules],
            ["GEO_001", "SKL_001"],
        )

        self.assertEqual(
            [rule.category for rule in rules],
            ["geometry", "skeleton"],
        )

    def test_load_directory_rejects_missing_directory(self):
        missing = self.directory / "Missing"

        with self.assertRaises(ValidationRuleConfigError):
            load_validation_rule_directory(missing)


class TestValidationRuleRegistry(unittest.TestCase):

    def setUp(self):
        self.registry = ValidationRuleRegistry()

    def test_register_one_rule(self):
        self.registry.register_rule(make_rule())

        self.assertEqual(self.registry.count(), 1)

    def test_register_multiple_rules(self):
        self.registry.register_rules([
            make_rule("GEO_001"),
            make_rule("GEO_002"),
        ])

        self.assertEqual(self.registry.count(), 2)

    def test_register_rejects_invalid_type(self):
        with self.assertRaises(ValidationRuleRegistryError):
            self.registry.register_rule({})

    def test_register_rejects_duplicate_existing_id(self):
        self.registry.register_rule(make_rule())

        with self.assertRaises(ValidationRuleRegistryError):
            self.registry.register_rule(make_rule())

        self.assertEqual(self.registry.count(), 1)

    def test_register_rejects_duplicate_ids_in_batch(self):
        with self.assertRaises(ValidationRuleRegistryError):
            self.registry.register_rules([
                make_rule("GEO_001"),
                make_rule("GEO_001"),
            ])

        self.assertEqual(self.registry.count(), 0)

    def test_bulk_registration_is_atomic(self):
        self.registry.register_rule(make_rule("GEO_001"))

        with self.assertRaises(ValidationRuleRegistryError):
            self.registry.register_rules([
                make_rule("GEO_002"),
                make_rule("GEO_001"),
            ])

        self.assertEqual(self.registry.count(), 1)
        self.assertIsNone(self.registry.get_rule("GEO_002"))

    def test_get_registered_rule(self):
        self.registry.register_rule(make_rule())

        rule = self.registry.get_rule("GEO_001")

        self.assertIsNotNone(rule)
        self.assertEqual(rule.rule_id, "GEO_001")

    def test_get_unknown_rule_returns_none(self):
        self.assertIsNone(self.registry.get_rule("UNKNOWN"))

    def test_get_rule_returns_copy(self):
        original = make_rule()
        original.parameters["value"] = 10

        self.registry.register_rule(original)

        retrieved = self.registry.get_rule("GEO_001")
        retrieved.parameters["value"] = 100

        self.assertEqual(
            self.registry.get_rule("GEO_001").parameters["value"],
            10,
        )

    def test_list_all_rules(self):
        self.registry.register_rules([
            make_rule("GEO_001"),
            make_rule("SKL_001", category="skeleton"),
        ])

        self.assertEqual(
            len(self.registry.list_rules()),
            2,
        )

    def test_list_rules_by_category(self):
        self.registry.register_rules([
            make_rule("GEO_001"),
            make_rule("SKL_001", category="skeleton"),
        ])

        rules = self.registry.list_rules(category="skeleton")

        self.assertEqual(
            [rule.rule_id for rule in rules],
            ["SKL_001"],
        )

    def test_list_enabled_rules_only(self):
        self.registry.register_rules([
            make_rule("GEO_001", enabled=True),
            make_rule("GEO_002", enabled=False),
        ])

        rules = self.registry.list_rules(enabled_only=True)

        self.assertEqual(
            [rule.rule_id for rule in rules],
            ["GEO_001"],
        )

    def test_list_rules_returns_copies(self):
        self.registry.register_rule(make_rule())

        rules = self.registry.list_rules()
        rules[0].parameters["value"] = 100

        self.assertNotIn(
            "value",
            self.registry.get_rule("GEO_001").parameters,
        )

    def test_unregister_rule(self):
        self.registry.register_rule(make_rule())

        self.assertTrue(
            self.registry.unregister_rule("GEO_001")
        )

        self.assertEqual(self.registry.count(), 0)

    def test_unregister_unknown_rule_returns_false(self):
        self.assertFalse(
            self.registry.unregister_rule("UNKNOWN")
        )

    def test_clear_registry(self):
        self.registry.register_rules([
            make_rule("GEO_001"),
            make_rule("GEO_002"),
        ])

        self.registry.clear()

        self.assertEqual(self.registry.count(), 0)

    def test_empty_bulk_registration_is_valid(self):
        self.registry.register_rules([])

        self.assertEqual(self.registry.count(), 0)


if __name__ == "__main__":
    unittest.main()
