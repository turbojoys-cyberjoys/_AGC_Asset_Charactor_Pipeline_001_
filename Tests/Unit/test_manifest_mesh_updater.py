
import copy
import unittest

from ManifestMeshUpdater import update_manifest_mesh


class TestManifestMeshUpdater(unittest.TestCase):

    def setUp(self):
        # Create a manifest containing one registered mesh.
        self.manifest = {
            "geometry": {
                "meshes": [
                    {
                        "meshId": "MSH_001",
                        "sourceFileId": "SRC_001",
                        "deformable": True,
                        "vertexCount": 1200,
                        "materialAssignments": ["MAT_001"]
                    }
                ]
            }
        }

    def test_update_source_file_id(self):
        # Verify that the source file reference can be updated.
        result = update_manifest_mesh(
            self.manifest,
            "MSH_001",
            {"sourceFileId": "SRC_002"}
        )

        self.assertEqual(result["sourceFileId"], "SRC_002")

    def test_update_deformable(self):
        # Verify that the deformable flag can be updated.
        result = update_manifest_mesh(
            self.manifest,
            "MSH_001",
            {"deformable": False}
        )

        self.assertFalse(result["deformable"])

    def test_update_multiple_fields(self):
        # Verify that multiple fields can be updated together.
        result = update_manifest_mesh(
            self.manifest,
            "MSH_001",
            {
                "sourceFileId": "SRC_002",
                "deformable": False,
                "vertexCount": 2400
            }
        )

        self.assertEqual(result["sourceFileId"], "SRC_002")
        self.assertFalse(result["deformable"])
        self.assertEqual(result["vertexCount"], 2400)

    def test_preserves_unmodified_fields(self):
        # Verify that fields not included in the update remain unchanged.
        result = update_manifest_mesh(
            self.manifest,
            "MSH_001",
            {"deformable": False}
        )

        self.assertEqual(result["vertexCount"], 1200)
        self.assertEqual(
            result["materialAssignments"],
            ["MAT_001"]
        )

    def test_update_optional_metadata(self):
        # Verify that optional mesh metadata can be updated.
        result = update_manifest_mesh(
            self.manifest,
            "MSH_001",
            {"vertexCount": 5000}
        )

        self.assertEqual(result["vertexCount"], 5000)

    def test_add_optional_metadata(self):
        # Verify that additional optional fields can be added.
        result = update_manifest_mesh(
            self.manifest,
            "MSH_001",
            {"triangleCount": 800}
        )

        self.assertEqual(result["triangleCount"], 800)

    def test_returns_deep_copy(self):
        # Verify that modifying the returned record cannot affect the manifest.
        result = update_manifest_mesh(
            self.manifest,
            "MSH_001",
            {"deformable": False}
        )

        result["materialAssignments"].append("MAT_002")

        self.assertEqual(
            self.manifest["geometry"]["meshes"][0]["materialAssignments"],
            ["MAT_001"]
        )

    def test_does_not_modify_update_payload(self):
        # Verify that nested update data is not retained by reference.
        updates = {
            "materialAssignments": ["MAT_002"]
        }

        update_manifest_mesh(
            self.manifest,
            "MSH_001",
            updates
        )

        updates["materialAssignments"].append("MAT_003")

        self.assertEqual(
            self.manifest["geometry"]["meshes"][0]["materialAssignments"],
            ["MAT_002"]
        )

    def test_rejects_empty_mesh_id(self):
        # Verify that an empty mesh ID is rejected.
        with self.assertRaises(ValueError):
            update_manifest_mesh(self.manifest, "", {"deformable": False})

    def test_rejects_non_string_mesh_id(self):
        # Verify that a non-string mesh ID is rejected.
        with self.assertRaises(ValueError):
            update_manifest_mesh(self.manifest, 123, {"deformable": False})

    def test_rejects_non_dictionary_updates(self):
        # Verify that update payloads must be dictionaries.
        with self.assertRaises(TypeError):
            update_manifest_mesh(self.manifest, "MSH_001", [])

    def test_rejects_mesh_id_update(self):
        # Verify that the mesh identity cannot be changed.
        with self.assertRaises(ValueError):
            update_manifest_mesh(
                self.manifest,
                "MSH_001",
                {"meshId": "MSH_002"}
            )

    def test_rejects_unknown_mesh(self):
        # Verify that updating an unregistered mesh is rejected.
        with self.assertRaises(ValueError):
            update_manifest_mesh(
                self.manifest,
                "MSH_UNKNOWN",
                {"deformable": False}
            )

    def test_rejects_invalid_source_file_id(self):
        # Verify that an invalid merged source reference is rejected.
        original = copy.deepcopy(self.manifest)

        with self.assertRaises(ValueError):
            update_manifest_mesh(
                self.manifest,
                "MSH_001",
                {"sourceFileId": ""}
            )

        self.assertEqual(self.manifest, original)

    def test_rejects_invalid_deformable_type(self):
        # Verify that deformable must remain a boolean.
        original = copy.deepcopy(self.manifest)

        with self.assertRaises(ValueError):
            update_manifest_mesh(
                self.manifest,
                "MSH_001",
                {"deformable": "true"}
            )

        self.assertEqual(self.manifest, original)


if __name__ == "__main__":
    unittest.main()
