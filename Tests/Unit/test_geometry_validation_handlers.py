
import copy
import json
import unittest
from pathlib import Path

from Pipeline.Validation.GeometryValidationHandlers import (
    register_geometry_validation_handlers,
    validate_mesh_statistics,
)
from Pipeline.Validation.ValidationRule import ValidationRule


class FakeValidationService:

    def __init__(self):
        self.handlers = {}

    def register_handler(self, name, handler):
        if name in self.handlers:
            raise ValueError("Handler already registered: {}".format(name))

        self.handlers[name] = handler


class TestGeometryValidationHandlers(unittest.TestCase):

    def setUp(self):
        # Create a representative geometry validation rule.
        self.rule = ValidationRule(
            rule_id="GEO_MESH_STATISTICS_VALID",
            category="Geometry",
            validator="ValidateMeshStatistics",
            severity="error",
            enabled=True,
            parameters={},
        )

        # Create a valid runtime geometry context.
        self.context = {
            "geometry": {
                "meshStatistics": [
                    {
                        "meshId": "MSH_001",
                        "vertexCount": 1200,
                        "triangleCount": 800,
                    }
                ]
            }
        }

    def test_valid_mesh_statistics_pass(self):
        # Act: validate one valid mesh record.
        result = validate_mesh_statistics(
            None,
            self.rule,
            self.context,
        )

        # Assert: the validation succeeds.
        self.assertEqual(result.status, "passed")
        self.assertEqual(result.rule_id, self.rule.rule_id)
        self.assertEqual(result.severity, "error")

    def test_multiple_valid_meshes_pass(self):
        # Arrange: provide multiple independent mesh records.
        self.context["geometry"]["meshStatistics"].append({
            "meshId": "MSH_002",
            "vertexCount": 500,
            "triangleCount": 300,
        })

        # Act: validate all mesh records.
        result = validate_mesh_statistics(
            None,
            self.rule,
            self.context,
        )

        # Assert: both records pass.
        self.assertEqual(result.status, "passed")
        self.assertIn("2 mesh record(s)", result.message)

    def test_zero_geometry_counts_are_accepted(self):
        # Arrange: provide zero counts without assuming a topology policy.
        self.context["geometry"]["meshStatistics"][0].update({
            "vertexCount": 0,
            "triangleCount": 0,
        })

        # Act: validate the statistics.
        result = validate_mesh_statistics(
            None,
            self.rule,
            self.context,
        )

        # Assert: zero is a valid non-negative integer.
        self.assertEqual(result.status, "passed")

    def test_missing_context_is_skipped(self):
        # Act: execute without runtime geometry context.
        result = validate_mesh_statistics(
            None,
            self.rule,
            None,
        )

        # Assert: unavailable data is reported as skipped.
        self.assertEqual(result.status, "skipped")

    def test_missing_geometry_section_is_skipped(self):
        # Act: execute with unrelated runtime context.
        result = validate_mesh_statistics(
            None,
            self.rule,
            {"other": {}},
        )

        # Assert: the geometry rule is skipped.
        self.assertEqual(result.status, "skipped")

    def test_empty_mesh_statistics_is_skipped(self):
        # Arrange: provide an empty statistics collection.
        context = {
            "geometry": {
                "meshStatistics": [],
            }
        }

        # Act: execute the rule.
        result = validate_mesh_statistics(
            None,
            self.rule,
            context,
        )

        # Assert: no mesh records are reported as skipped.
        self.assertEqual(result.status, "skipped")

    def test_non_dictionary_context_fails(self):
        # Act: provide an invalid context root.
        result = validate_mesh_statistics(
            None,
            self.rule,
            [],
        )

        # Assert: invalid context structure fails.
        self.assertEqual(result.status, "failed")

    def test_non_dictionary_geometry_section_fails(self):
        # Act: provide an invalid geometry section.
        result = validate_mesh_statistics(
            None,
            self.rule,
            {"geometry": []},
        )

        # Assert: invalid geometry structure fails.
        self.assertEqual(result.status, "failed")

    def test_missing_mesh_statistics_fails(self):
        # Act: omit the required statistics collection.
        result = validate_mesh_statistics(
            None,
            self.rule,
            {"geometry": {}},
        )

        # Assert: the missing collection is reported.
        self.assertEqual(result.status, "failed")

    def test_non_list_mesh_statistics_fails(self):
        # Act: provide the wrong collection type.
        result = validate_mesh_statistics(
            None,
            self.rule,
            {
                "geometry": {
                    "meshStatistics": {},
                }
            },
        )

        # Assert: the collection type is rejected.
        self.assertEqual(result.status, "failed")

    def test_non_dictionary_mesh_record_fails(self):
        # Arrange: insert an invalid mesh record.
        self.context["geometry"]["meshStatistics"] = ["invalid"]

        # Act: validate the context.
        result = validate_mesh_statistics(
            None,
            self.rule,
            self.context,
        )

        # Assert: the invalid record is reported.
        self.assertEqual(result.status, "failed")

    def test_missing_mesh_id_fails(self):
        # Arrange: remove the mesh identifier.
        del self.context["geometry"]["meshStatistics"][0]["meshId"]

        # Act: validate the context.
        result = validate_mesh_statistics(
            None,
            self.rule,
            self.context,
        )

        # Assert: the missing identifier is reported.
        self.assertEqual(result.status, "failed")

    def test_empty_mesh_id_fails(self):
        # Arrange: provide an empty identifier.
        self.context["geometry"]["meshStatistics"][0]["meshId"] = " "

        # Act: validate the context.
        result = validate_mesh_statistics(
            None,
            self.rule,
            self.context,
        )

        # Assert: empty identifiers are rejected.
        self.assertEqual(result.status, "failed")

    def test_duplicate_mesh_ids_fail(self):
        # Arrange: duplicate the first mesh record.
        self.context["geometry"]["meshStatistics"].append(
            copy.deepcopy(
                self.context["geometry"]["meshStatistics"][0]
            )
        )

        # Act: validate the context.
        result = validate_mesh_statistics(
            None,
            self.rule,
            self.context,
        )

        # Assert: duplicate identifiers are rejected.
        self.assertEqual(result.status, "failed")
        self.assertIn("duplicate meshId", result.message)

    def test_missing_vertex_count_fails(self):
        # Arrange: remove the vertex count.
        del self.context["geometry"]["meshStatistics"][0]["vertexCount"]

        # Act: validate the context.
        result = validate_mesh_statistics(
            None,
            self.rule,
            self.context,
        )

        # Assert: the missing count is reported.
        self.assertEqual(result.status, "failed")
        self.assertIn("vertexCount is required", result.message)

    def test_missing_triangle_count_fails(self):
        # Arrange: remove the triangle count.
        del self.context["geometry"]["meshStatistics"][0]["triangleCount"]

        # Act: validate the context.
        result = validate_mesh_statistics(
            None,
            self.rule,
            self.context,
        )

        # Assert: the missing count is reported.
        self.assertEqual(result.status, "failed")
        self.assertIn("triangleCount is required", result.message)

    def test_boolean_vertex_count_fails(self):
        # Arrange: use a boolean where an integer count is required.
        self.context["geometry"]["meshStatistics"][0]["vertexCount"] = True

        # Act: validate the context.
        result = validate_mesh_statistics(
            None,
            self.rule,
            self.context,
        )

        # Assert: booleans are not accepted as counts.
        self.assertEqual(result.status, "failed")

    def test_boolean_triangle_count_fails(self):
        # Arrange: use a boolean where an integer count is required.
        self.context["geometry"]["meshStatistics"][0]["triangleCount"] = False

        # Act: validate the context.
        result = validate_mesh_statistics(
            None,
            self.rule,
            self.context,
        )

        # Assert: booleans are not accepted as counts.
        self.assertEqual(result.status, "failed")

    def test_float_vertex_count_fails(self):
        # Arrange: use a floating-point count.
        self.context["geometry"]["meshStatistics"][0]["vertexCount"] = 10.5

        # Act: validate the context.
        result = validate_mesh_statistics(
            None,
            self.rule,
            self.context,
        )

        # Assert: floating-point counts are rejected.
        self.assertEqual(result.status, "failed")

    def test_float_triangle_count_fails(self):
        # Arrange: use a floating-point count.
        self.context["geometry"]["meshStatistics"][0]["triangleCount"] = 10.5

        # Act: validate the context.
        result = validate_mesh_statistics(
            None,
            self.rule,
            self.context,
        )

        # Assert: floating-point counts are rejected.
        self.assertEqual(result.status, "failed")

    def test_negative_vertex_count_fails(self):
        # Arrange: provide a negative vertex count.
        self.context["geometry"]["meshStatistics"][0]["vertexCount"] = -1

        # Act: validate the context.
        result = validate_mesh_statistics(
            None,
            self.rule,
            self.context,
        )

        # Assert: negative counts are rejected.
        self.assertEqual(result.status, "failed")

    def test_negative_triangle_count_fails(self):
        # Arrange: provide a negative triangle count.
        self.context["geometry"]["meshStatistics"][0]["triangleCount"] = -1

        # Act: validate the context.
        result = validate_mesh_statistics(
            None,
            self.rule,
            self.context,
        )

        # Assert: negative counts are rejected.
        self.assertEqual(result.status, "failed")

    def test_result_preserves_rule_identity_and_severity(self):
        # Arrange: use a warning-level rule.
        warning_rule = ValidationRule(
            rule_id="GEO_TEST_WARNING",
            category="Geometry",
            validator="ValidateMeshStatistics",
            severity="warning",
            enabled=True,
            parameters={},
        )

        # Act: validate valid statistics.
        result = validate_mesh_statistics(
            None,
            warning_rule,
            self.context,
        )

        # Assert: result identity and severity match the configured rule.
        self.assertEqual(result.rule_id, "GEO_TEST_WARNING")
        self.assertEqual(result.severity, "warning")

    def test_handler_does_not_modify_context(self):
        # Arrange: preserve the original runtime context.
        original_context = copy.deepcopy(self.context)

        # Act: execute the handler.
        validate_mesh_statistics(
            None,
            self.rule,
            self.context,
        )

        # Assert: the supplied context remains unchanged.
        self.assertEqual(self.context, original_context)

    def test_registration_adds_geometry_handler(self):
        # Arrange: create a validation service stub.
        service = FakeValidationService()

        # Act: register the geometry handlers.
        register_geometry_validation_handlers(service)

        # Assert: the configured handler name is available.
        self.assertIn("ValidateMeshStatistics", service.handlers)
        self.assertIs(
            service.handlers["ValidateMeshStatistics"],
            validate_mesh_statistics,
        )

    def test_registration_rejects_none_service(self):
        # Act and assert: None is not a valid service.
        with self.assertRaises(TypeError):
            register_geometry_validation_handlers(None)

    def test_registration_rejects_service_without_handler_api(self):
        # Act and assert: an unsupported service is rejected.
        with self.assertRaises(TypeError):
            register_geometry_validation_handlers(object())

    def test_geometry_rule_configuration(self):
        # Arrange: locate and load the geometry validation configuration.
        config_path = (
            Path(__file__).resolve().parents[2]
            / "Config"
            / "ValidationRules"
            / "Geometry.json"
        )

        with open(config_path, "r", encoding="utf-8") as config_file:
            config = json.load(config_file)

        # Assert: both geometry validation rules are configured.
        self.assertEqual(len(config["rules"]), 2)

        rule_ids = {
            rule["ruleId"]
            for rule in config["rules"]
        }

        self.assertEqual(
            rule_ids,
            {
                "GEO_MESH_STATISTICS_VALID",
                "GEO_MESH_MANIFEST_CONSISTENT",
            },
        )


if __name__ == "__main__":
    unittest.main()
