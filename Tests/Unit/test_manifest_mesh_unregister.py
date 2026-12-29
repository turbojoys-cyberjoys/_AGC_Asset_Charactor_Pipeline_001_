
import copy
import unittest

from ManifestMeshUnregister import unregister_manifest_mesh


class TestManifestMeshUnregister(unittest.TestCase):

    def setUp(self):
        # Create a manifest containing two registered meshes.
        self.manifest = {
            "geometry": {
                "meshes": [
                    {
                        "meshId": "MSH_001",
                        "sourceFileId": "SRC_001",
                        "deformable": True
                    },
                    {
                        "meshId": "MSH_002",
                        "sourceFileId": "SRC_002",
                        "deformable": False
                    }
                ]
            }
        }

    def test_unregister_existing_mesh(self):
        # Verify that an unreferenced mesh can be removed.
        result = unregister_manifest_mesh(
            self.manifest,
            "MSH_001"
        )

        self.assertEqual(result["meshId"], "MSH_001")
        self.assertEqual(
            len(self.manifest["geometry"]["meshes"]),
            1
        )
        self.assertEqual(
            self.manifest["geometry"]["meshes"][0]["meshId"],
            "MSH_002"
        )

    def test_returns_removed_mesh_record(self):
        # Verify that the complete removed record is returned.
        result = unregister_manifest_mesh(
            self.manifest,
            "MSH_001"
        )

        self.assertEqual(
            result,
            {
                "meshId": "MSH_001",
                "sourceFileId": "SRC_001",
                "deformable": True
            }
        )

    def test_returns_deep_copy(self):
        # Verify that modifying the returned record cannot affect
        # other manifest data or recreate the removed registry entry.
        self.manifest["geometry"]["meshes"][0]["metadata"] = {
            "tags": ["character"]
        }

        result = unregister_manifest_mesh(
            self.manifest,
            "MSH_001"
        )

        result["metadata"]["tags"].append("modified")

        self.assertEqual(
            self.manifest["geometry"]["meshes"],
            [
                {
                    "meshId": "MSH_002",
                    "sourceFileId": "SRC_002",
                    "deformable": False
                }
            ]
        )

    def test_preserves_other_meshes(self):
        # Verify that removing one mesh leaves other records unchanged.
        original_second_mesh = copy.deepcopy(
            self.manifest["geometry"]["meshes"][1]
        )

        unregister_manifest_mesh(self.manifest, "MSH_001")

        self.assertEqual(
            self.manifest["geometry"]["meshes"][0],
            original_second_mesh
        )

    def test_rejects_missing_mesh(self):
        # Verify that an unknown mesh ID is rejected.
        with self.assertRaises(ValueError):
            unregister_manifest_mesh(self.manifest, "MSH_UNKNOWN")

    def test_rejects_empty_mesh_id(self):
        # Verify that an empty mesh ID is rejected.
        with self.assertRaises(ValueError):
            unregister_manifest_mesh(self.manifest, "")

    def test_rejects_non_string_mesh_id(self):
        # Verify that a non-string mesh ID is rejected.
        with self.assertRaises(ValueError):
            unregister_manifest_mesh(self.manifest, 123)

    def test_rejects_non_dictionary_manifest(self):
        # Verify that an invalid manifest root is rejected.
        with self.assertRaises(ValueError):
            unregister_manifest_mesh([], "MSH_001")

    def test_rejects_invalid_mesh_registry(self):
        # Verify that a malformed mesh registry is rejected.
        manifest = {
            "geometry": {
                "meshes": {}
            }
        }

        with self.assertRaises(ValueError):
            unregister_manifest_mesh(manifest, "MSH_001")

    def test_rejects_duplicate_mesh_ids(self):
        # Verify that duplicate IDs cannot cause an ambiguous removal.
        self.manifest["geometry"]["meshes"].append(
            copy.deepcopy(self.manifest["geometry"]["meshes"][0])
        )

        original = copy.deepcopy(self.manifest)

        with self.assertRaises(ValueError):
            unregister_manifest_mesh(self.manifest, "MSH_001")

        self.assertEqual(self.manifest, original)

    def test_rejects_mesh_referenced_by_binding(self):
        # Verify that a mesh used by a rig binding cannot be removed.
        self.manifest["rig"] = {
            "meshBindings": [
                {
                    "skeletonId": "SKL_001",
                    "meshId": "MSH_001"
                }
            ]
        }

        original = copy.deepcopy(self.manifest)

        with self.assertRaises(ValueError):
            unregister_manifest_mesh(self.manifest, "MSH_001")

        self.assertEqual(self.manifest, original)

    def test_rejects_mesh_referenced_by_version_snapshot(self):
        # Verify that a mesh in a version snapshot cannot be removed.
        self.manifest["assetVersioning"] = {
            "currentVersionId": "VER_001",
            "versions": [
                {
                    "versionId": "VER_001",
                    "snapshot": {
                        "meshIds": ["MSH_001"]
                    }
                }
            ]
        }

        original = copy.deepcopy(self.manifest)

        with self.assertRaises(ValueError):
            unregister_manifest_mesh(self.manifest, "MSH_001")

        self.assertEqual(self.manifest, original)

    def test_rejects_mesh_referenced_by_historical_version(self):
        # Verify that historical snapshots also protect mesh references.
        self.manifest["assetVersioning"] = {
            "currentVersionId": "VER_002",
            "versions": [
                {
                    "versionId": "VER_001",
                    "snapshot": {
                        "meshIds": ["MSH_001"]
                    }
                },
                {
                    "versionId": "VER_002",
                    "snapshot": {
                        "meshIds": ["MSH_002"]
                    }
                }
            ]
        }

        original = copy.deepcopy(self.manifest)

        with self.assertRaises(ValueError):
            unregister_manifest_mesh(self.manifest, "MSH_001")

        self.assertEqual(self.manifest, original)

    def test_allows_removal_when_other_mesh_is_referenced(self):
        # Verify that references to another mesh do not block removal.
        self.manifest["rig"] = {
            "meshBindings": [
                {
                    "skeletonId": "SKL_002",
                    "meshId": "MSH_002"
                }
            ]
        }

        result = unregister_manifest_mesh(
            self.manifest,
            "MSH_001"
        )

        self.assertEqual(result["meshId"], "MSH_001")
        self.assertEqual(
            self.manifest["geometry"]["meshes"][0]["meshId"],
            "MSH_002"
        )

    def test_does_not_modify_manifest_when_reference_query_fails(self):
        # Verify that malformed reference data prevents removal safely.
        self.manifest["rig"] = {
            "meshBindings": {}
        }

        original = copy.deepcopy(self.manifest)

        with self.assertRaises(ValueError):
            unregister_manifest_mesh(self.manifest, "MSH_001")

        self.assertEqual(self.manifest, original)


if __name__ == "__main__":
    unittest.main()
