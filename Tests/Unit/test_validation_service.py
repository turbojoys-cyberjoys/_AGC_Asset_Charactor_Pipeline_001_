
import json
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path

from Pipeline.Validation.ValidationHistoryRecorder import (
    ValidationHistoryRecorder,
)
from Pipeline.Validation.ValidationRequest import ValidationRequest
from Pipeline.Validation.ValidationRule import ValidationRule
from Pipeline.Validation.ValidationRuleResult import ValidationRuleResult
from Pipeline.Validation.ValidationService import (
    ValidationService,
    ValidationServiceError,
)


def make_manifest():
    return {
        "files": [
            {
                "fileId": "SRC_001",
                "role": "source",
                "path": "02_Source/character.fbx",
                "format": "fbx",
            },
        ],
        "assetVersioning": {
            "currentVersionId": "VER_001",
            "versions": [
                {"versionId": "VER_001"},
            ],
        },
        "production": {
            "validationHistory": [],
        },
    }


def make_request():
    return ValidationRequest(
        target_version_id="VER_001",
        rule_ids=(),
        categories=(),
        target_file_ids=("SRC_001",),
    )


def fixed_clock():
    return datetime(
        2026, 12, 29, 10, 0, 0,
        tzinfo=timezone.utc,
    )


class FakeProcessor:

    def __init__(self, results=None):
        self.results = results or []
        self.calls = []
        self.handlers = {}

    def register_handler(self, validator_name, handler):
        if validator_name in self.handlers:
            raise ValueError("Handler already registered.")

        self.handlers[validator_name] = handler
        return handler

    def unregister_handler(self, validator_name):
        return self.handlers.pop(validator_name, None)

    def execute(self, request, rules, context=None):
        self.calls.append({
            "request": request,
            "rules": rules,
            "context": context,
        })

        return list(self.results)


class TestValidationService(unittest.TestCase):

    def setUp(self):
        # Create an isolated directory for rule configuration files.
        self.temp_directory = tempfile.TemporaryDirectory()
        self.config_directory = Path(self.temp_directory.name)

        self.processor = FakeProcessor()

        self.recorder = ValidationHistoryRecorder(
            id_factory=lambda: "VAL_SERVICE_001",
            clock=fixed_clock,
        )

        self.service = ValidationService(
            config_directory=self.config_directory,
            processor=self.processor,
            history_recorder=self.recorder,
            clock=fixed_clock,
        )

    def tearDown(self):
        # Remove temporary configuration files after each test.
        self.temp_directory.cleanup()

    def write_config(self, filename, rules):
        # Write a complete versioned validation rule configuration.
        config = {
            "schemaVersion": "1.0",
            "rules": rules,
        }

        path = self.config_directory / filename

        with path.open("w", encoding="utf-8") as file:
            json.dump(config, file)

        return path

    def make_rule_data(
        self,
        rule_id="GEO_001",
        category="geometry",
        validator="GeometryValidator",
    ):
        return {
            "ruleId": rule_id,
            "category": category,
            "validator": validator,
            "severity": "error",
            "enabled": True,
            "parameters": {},
        }

    def test_rejects_empty_config_directory_path(self):
        with self.assertRaises(ValueError):
            ValidationService("", self.processor)

    def test_rejects_invalid_processor(self):
        with self.assertRaises(ValueError):
            ValidationService(self.config_directory, object())

    def test_rejects_missing_config_directory(self):
        missing_directory = self.config_directory / "missing"

        service = ValidationService(
            missing_directory,
            self.processor,
        )

        with self.assertRaises(ValidationServiceError):
            service.load_rules()

    def test_rejects_file_as_config_directory(self):
        config_file = self.config_directory / "rules.json"
        config_file.write_text("{}", encoding="utf-8")

        service = ValidationService(
            config_file,
            self.processor,
        )

        with self.assertRaises(ValidationServiceError):
            service.load_rules()

    def test_requires_rules_to_be_loaded_before_execution(self):
        with self.assertRaises(ValidationServiceError):
            self.service.execute(
                make_manifest(),
                make_request(),
            )

        self.assertEqual(self.processor.calls, [])

    def test_loads_rules_from_multiple_configuration_files(self):
        self.write_config(
            "Geometry.json",
            [self.make_rule_data("GEO_001", "geometry")],
        )

        self.write_config(
            "Animation.json",
            [self.make_rule_data("AN_001", "animation")],
        )

        rules = self.service.load_rules()

        self.assertEqual(len(rules), 2)
        self.assertEqual(self.service.rule_count(), 2)

    def test_derives_category_from_configuration_filename(self):
        rule_data = self.make_rule_data()
        rule_data.pop("category")

        self.write_config("Geometry.json", [rule_data])

        rules = self.service.load_rules()

        self.assertEqual(rules[0].category, "geometry")

    def test_lists_rules_by_category(self):
        self.write_config(
            "Geometry.json",
            [
                self.make_rule_data("GEO_001", "geometry"),
                self.make_rule_data("GEO_002", "geometry"),
            ],
        )

        self.write_config(
            "Animation.json",
            [self.make_rule_data("AN_001", "animation")],
        )

        self.service.load_rules()

        geometry_rules = self.service.list_rules(
            category="geometry"
        )

        self.assertEqual(len(geometry_rules), 2)
        self.assertTrue(
            all(rule.category == "geometry" for rule in geometry_rules)
        )

    def test_get_rule_returns_registered_rule(self):
        self.write_config(
            "Geometry.json",
            [self.make_rule_data()],
        )

        self.service.load_rules()

        rule = self.service.get_rule("GEO_001")

        self.assertIsInstance(rule, ValidationRule)
        self.assertEqual(rule.rule_id, "GEO_001")

    def test_get_rule_returns_none_for_unknown_id(self):
        self.write_config(
            "Geometry.json",
            [self.make_rule_data()],
        )

        self.service.load_rules()

        self.assertIsNone(self.service.get_rule("UNKNOWN"))

    def test_load_rules_replaces_previous_registry(self):
        self.write_config(
            "Geometry.json",
            [self.make_rule_data("GEO_001")],
        )

        self.service.load_rules()

        self.write_config(
            "Geometry.json",
            [self.make_rule_data("GEO_002")],
        )

        rules = self.service.load_rules()

        self.assertEqual(len(rules), 1)
        self.assertEqual(rules[0].rule_id, "GEO_002")
        self.assertIsNone(self.service.get_rule("GEO_001"))

    def test_failed_reload_preserves_previous_registry(self):
        self.write_config(
            "Geometry.json",
            [self.make_rule_data("GEO_001")],
        )

        self.service.load_rules()

        # Introduce a duplicate rule ID across two files.
        self.write_config(
            "Animation.json",
            [self.make_rule_data("GEO_001", "animation")],
        )

        with self.assertRaises(ValidationServiceError):
            self.service.load_rules()

        self.assertEqual(self.service.rule_count(), 1)
        self.assertIsNotNone(self.service.get_rule("GEO_001"))

    def test_rejects_execution_when_no_rules_are_configured(self):
        self.service.load_rules()

        with self.assertRaises(ValidationServiceError):
            self.service.execute(
                make_manifest(),
                make_request(),
            )

        self.assertEqual(self.processor.calls, [])

    def test_executes_loaded_rules(self):
        self.write_config(
            "Geometry.json",
            [self.make_rule_data()],
        )

        self.service.load_rules()

        result = ValidationRuleResult(
            rule_id="GEO_001",
            severity="error",
            status="passed",
        )

        self.processor.results = [result]

        execution = self.service.execute(
            make_manifest(),
            make_request(),
            context={"source": "unit-test"},
        )

        self.assertEqual(len(self.processor.calls), 1)
        self.assertEqual(len(execution.results), 1)
        self.assertEqual(execution.history_record["status"], "Passed")

    def test_passes_all_registered_rules_to_processor(self):
        self.write_config(
            "Geometry.json",
            [
                self.make_rule_data("GEO_001"),
                self.make_rule_data("GEO_002"),
            ],
        )

        self.service.load_rules()

        self.service.execute(
            make_manifest(),
            make_request(),
        )

        passed_rules = self.processor.calls[0]["rules"]

        self.assertEqual(
            {rule.rule_id for rule in passed_rules},
            {"GEO_001", "GEO_002"},
        )

    def test_registers_handler_through_service(self):
        def handler(request, rule, context):
            return ValidationRuleResult(
                rule_id=rule.rule_id,
                severity=rule.severity,
                status="passed",
            )

        self.service.register_handler(
            "GeometryValidator",
            handler,
        )

        self.assertIn(
            "GeometryValidator",
            self.processor.handlers,
        )

    def test_unregisters_handler_through_service(self):
        def handler(request, rule, context):
            return ValidationRuleResult(
                rule_id=rule.rule_id,
                severity=rule.severity,
                status="passed",
            )

        self.service.register_handler(
            "GeometryValidator",
            handler,
        )

        removed = self.service.unregister_handler(
            "GeometryValidator"
        )

        self.assertIs(removed, handler)
        self.assertNotIn(
            "GeometryValidator",
            self.processor.handlers,
        )


if __name__ == "__main__":
    unittest.main()
