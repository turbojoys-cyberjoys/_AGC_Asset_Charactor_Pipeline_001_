
import copy
import unittest

from Pipeline.Validation.GeometryValidationHandlers import (
    validate_mesh_manifest_consistency,
)
from Pipeline.Validation.ValidationRule import ValidationRule


class TestGeometryManifestConsistency(unittest.TestCase):

    def setUp(self):
        # Create a rule matching the Geometry.json configuration.
        self.rule = ValidationRule(
            rule_id="GEO_MESH_MANIFEST_CONSISTENT",
            category="Geometry",
            validator="ValidateMeshManifestConsistency",
            severity="error",
            enabled=True,
            parameters={},
        )

        # Create a representative manifest mesh registry.
        self.manifest = {
            "geometry": {
                "meshes": [
                    {
                        "meshId": "MSH_001",
                        "sourceFileId": "FILE_001",
                        "deformable": True,
                        "vertexCount": 1200,
                        "triangleCount": 800,
                    },
                    {
                        "meshId": "MSH_002",
                        "sourceFileId": "FILE_002",
                        "deformable": False,
                    },
                ]
            }
        }

        # Create runtime statistics for both registered meshes.
        self.context = {
            "manifest": self.manifest,
            "geometry": {
                "meshStatistics": [
                    {
                        "meshId": "MSH_001",
                        "vertexCount": 1200,
                        "triangleCount": 800,
                    },
                    {
                        "meshId": "MSH_002",
                        "vertexCount": 500,
                        "triangleCount": 300,
                    },
                ]
            },
        }

    def test_matching_meshes_pass(self):
        # Act: compare matching manifest and runtime records.
        result = validate_mesh_manifest_consistency(
            None,
            self.rule,
            self.context,
        )

        # Assert: all registered meshes have matching statistics.
        self.assertEqual(result.status, "passed")
        self.assertIn("2 mesh record(s)", result.message)

    def test_optional_manifest_counts_are_not_required(self):
        # Arrange: remove optional counts from the manifest record.
        self.manifest["geometry"]["meshes"][0].pop("vertexCount")
        self.manifest["geometry"]["meshes"][0].pop("triangleCount")

        # Act: compare the available records.
        result = validate_mesh_manifest_consistency(
            None,
            self.rule,
            self.context,
        )

        # Assert: absent optional metadata is not treated as an error.
        self.assertEqual(result.status, "passed")

    def test_manifest_vertex_count_mismatch_fails(self):
        # Arrange: change the manifest's recorded vertex count.
        self.manifest["geometry"]["meshes"][0]["vertexCount"] = 999

        # Act: compare the records.
        result = validate_mesh_manifest_consistency(
            None,
            self.rule,
            self.context,
        )

        # Assert: the mismatch is reported.
        self.assertEqual(result.status, "failed")
        self.assertIn("vertexCount mismatch", result.message)

    def test_manifest_triangle_count_mismatch_fails(self):
        # Arrange: change the manifest's recorded triangle count.
        self.manifest["geometry"]["meshes"][0]["triangleCount"] = 999

        # Act: compare the records.
        result = validate_mesh_manifest_consistency(
            None,
            self.rule,
            self.context,
        )

        # Assert: the mismatch is reported.
        self.assertEqual(result.status, "failed")
        self.assertIn("triangleCount mismatch", result.message)

    def test_missing_runtime_mesh_fails(self):
        # Arrange: remove a registered mesh from runtime statistics.
        self.context["geometry"]["meshStatistics"].pop()

        # Act: compare the registries.
        result = validate_mesh_manifest_consistency(
            None,
            self.rule,
            self.context,
        )

        # Assert: missing runtime statistics are reported.
        self.assertEqual(result.status, "failed")
        self.assertIn("has no runtime statistics", result.message)

    def test_unregistered_runtime_mesh_fails(self):
        # Arrange: add runtime statistics for an unknown mesh.
        self.context["geometry"]["meshStatistics"].append({
            "meshId": "MSH_UNKNOWN",
            "vertexCount": 100,
            "triangleCount": 50,
        })

        # Act: compare the registries.
        result = validate_mesh_manifest_consistency(
            None,
            self.rule,
            self.context,
        )

        # Assert: the unregistered mesh is reported.
        self.assertEqual(result.status, "failed")
        self.assertIn("unregistered mesh", result.message)

    def test_duplicate_manifest_mesh_ids_fail(self):
        # Arrange: duplicate a manifest mesh record.
        self.manifest["geometry"]["meshes"].append(
            copy.deepcopy(self.manifest["geometry"]["meshes"][0])
        )

        # Act: validate the registries.
        result = validate_mesh_manifest_consistency(
            None,
            self.rule,
            self.context,
        )

        # Assert: duplicate manifest identifiers are rejected.
        self.assertEqual(result.status, "failed")
        self.assertIn("duplicate meshId", result.message)

    def test_duplicate_runtime_mesh_ids_fail(self):
        # Arrange: duplicate a runtime statistics record.
        self.context["geometry"]["meshStatistics"].append(
            copy.deepcopy(
                self.context["geometry"]["meshStatistics"][0]
            )
        )

        # Act: validate the registries.
        result = validate_mesh_manifest_consistency(
            None,
            self.rule,
            self.context,
        )

        # Assert: duplicate runtime identifiers are rejected.
        self.assertEqual(result.status, "failed")
        self.assertIn("duplicate meshId", result.message)

    def test_missing_manifest_context_fails(self):
        # Arrange: remove the manifest from the context.
        context = {
            "geometry": self.context["geometry"],
        }

        # Act: execute without the manifest.
        result = validate_mesh_manifest_consistency(
            None,
            self.rule,
            context,
        )

        # Assert: the missing manifest is reported.
        self.assertEqual(result.status, "failed")
        self.assertIn("missing 'manifest'", result.message)

    def test_missing_geometry_context_fails(self):
        # Arrange: remove the runtime geometry section.
        context = {
            "manifest": self.manifest,
        }

        # Act: execute without runtime geometry.
        result = validate_mesh_manifest_consistency(
            None,
            self.rule,
            context,
        )

        # Assert: the missing section is reported.
        self.assertEqual(result.status, "failed")
        self.assertIn("missing 'geometry'", result.message)

    def test_invalid_manifest_root_fails(self):
        # Arrange: provide an invalid manifest root.
        context = copy.deepcopy(self.context)
        context["manifest"] = []

        # Act: execute the consistency check.
        result = validate_mesh_manifest_consistency(
            None,
            self.rule,
            context,
        )

        # Assert: the invalid root is rejected.
        self.assertEqual(result.status, "failed")

    def test_invalid_geometry_registry_fails(self):
        # Arrange: provide an invalid geometry registry.
        context = copy.deepcopy(self.context)
        context["manifest"]["geometry"] = []

        # Act: execute the consistency check.
        result = validate_mesh_manifest_consistency(
            None,
            self.rule,
            context,
        )

        # Assert: the invalid registry is rejected.
        self.assertEqual(result.status, "failed")

    def test_invalid_manifest_mesh_list_fails(self):
        # Arrange: replace the mesh list with an invalid value.
        context = copy.deepcopy(self.context)
        context["manifest"]["geometry"]["meshes"] = {}

        # Act: execute the consistency check.
        result = validate_mesh_manifest_consistency(
            None,
            self.rule,
            context,
        )

        # Assert: the invalid mesh collection is rejected.
        self.assertEqual(result.status, "failed")

    def test_invalid_runtime_statistics_list_fails(self):
        # Arrange: replace runtime statistics with an invalid value.
        context = copy.deepcopy(self.context)
        context["geometry"]["meshStatistics"] = {}

        # Act: execute the consistency check.
        result = validate_mesh_manifest_consistency(
            None,
            self.rule,
            context,
        )

        # Assert: the invalid collection is rejected.
        self.assertEqual(result.status, "failed")

    def test_invalid_manifest_vertex_count_fails(self):
        # Arrange: provide an invalid optional manifest count.
        self.manifest["geometry"]["meshes"][0]["vertexCount"] = True

        # Act: compare the records.
        result = validate_mesh_manifest_consistency(
            None,
            self.rule,
            self.context,
        )

        # Assert: boolean counts are rejected.
        self.assertEqual(result.status, "failed")
        self.assertIn("invalid vertexCount", result.message)

    def test_negative_manifest_triangle_count_fails(self):
        # Arrange: provide a negative optional manifest count.
        self.manifest["geometry"]["meshes"][0]["triangleCount"] = -1

        # Act: compare the records.
        result = validate_mesh_manifest_consistency(
            None,
            self.rule,
            self.context,
        )

        # Assert: negative counts are rejected.
        self.assertEqual(result.status, "failed")
        self.assertIn("invalid triangleCount", result.message)

    def test_empty_registries_are_skipped(self):
        # Arrange: provide empty manifest and runtime mesh collections.
        context = {
            "manifest": {
                "geometry": {
                    "meshes": [],
                }
            },
            "geometry": {
                "meshStatistics": [],
            },
        }

        # Act: validate the empty collections.
        result = validate_mesh_manifest_consistency(
            None,
            self.rule,
            context,
        )

        # Assert: an empty asset is skipped rather than failed.
        self.assertEqual(result.status, "skipped")

    def test_manifest_is_not_modified(self):
        # Arrange: preserve the original manifest.
        original_manifest = copy.deepcopy(self.manifest)

        # Act: execute the consistency check.
        validate_mesh_manifest_consistency(
            None,
            self.rule,
            self.context,
        )

        # Assert: validation does not mutate manifest data.
        self.assertEqual(self.manifest, original_manifest)

    def test_runtime_statistics_are_not_modified(self):
        # Arrange: preserve the original runtime statistics.
        original_statistics = copy.deepcopy(
            self.context["geometry"]["meshStatistics"]
        )

        # Act: execute the consistency check.
        validate_mesh_manifest_consistency(
            None,
            self.rule,
            self.context,
        )

        # Assert: validation does not mutate runtime data.
        self.assertEqual(
            self.context["geometry"]["meshStatistics"],
            original_statistics,
        )


if __name__ == "__main__":
    unittest.main()
