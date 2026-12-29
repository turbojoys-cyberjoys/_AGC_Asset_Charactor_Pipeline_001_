
import copy
import unittest

from ManifestFileUnregister import unregister_manifest_file


class TestManifestFileUnregister(unittest.TestCase):

    def setUp(self):
        # Prepare a manifest with registered files and known references.
        self.manifest = {
            "files": [
                {
                    "fileId": "FILE_001",
                    "role": "SourceMesh",
                    "path": "02_Source/CHR_Test_001.fbx",
                    "format": "FBX",
                },
                {
                    "fileId": "FILE_002",
                    "role": "UnusedReference",
                    "path": "02_Source/Unused.fbx",
                    "format": "FBX",
                },
                {
                    "fileId": "FILE_003",
                    "role": "SourceTexture",
                    "path": "02_Source/TEX_Body_001.png",
                    "format": "PNG",
                },
            ],
            "geometry": {
                "meshes": [
                    {
                        "meshId": "MSH_001",
                        "sourceFileId": "FILE_001",
                    },
                ],
            },
            "rig": {
                "skeletons": [],
            },
            "animations": [],
            "production": {
                "generationHistory": [],
                "processingHistory": [],
                "validationHistory": [],
            },
        }

    def test_unregister_unreferenced_file(self):
        # Remove a registered file that has no known references.
        result = unregister_manifest_file(
            self.manifest,
            "FILE_002",
        )

        self.assertEqual(result["fileId"], "FILE_002")
        self.assertEqual(
            [record["fileId"] for record in self.manifest["files"]],
            ["FILE_001", "FILE_003"],
        )

    def test_unregister_returns_independent_record(self):
        # Ensure changes to the returned record do not affect the manifest.
        result = unregister_manifest_file(
            self.manifest,
            "FILE_002",
        )

        result["role"] = "ChangedRole"

        self.assertNotIn(
            "FILE_002",
            [
                record["fileId"]
                for record in self.manifest["files"]
            ],
        )

    def test_unregister_referenced_geometry_file_raises_value_error(self):
        # Prevent removal of a file referenced by a geometry mesh.
        original = copy.deepcopy(self.manifest)

        with self.assertRaises(ValueError):
            unregister_manifest_file(
                self.manifest,
                "FILE_001",
            )

        self.assertEqual(self.manifest, original)

    def test_unregister_missing_file_raises_value_error(self):
        # Reject an ID that is not registered.
        with self.assertRaises(ValueError):
            unregister_manifest_file(
                self.manifest,
                "FILE_MISSING",
            )

    def test_unregister_empty_file_id_raises_value_error(self):
        # Require a non-empty file identifier.
        with self.assertRaises(ValueError):
            unregister_manifest_file(
                self.manifest,
                "",
            )

    def test_unregister_invalid_manifest_root_raises_type_error(self):
        # Reject unsupported manifest root types.
        with self.assertRaises(TypeError):
            unregister_manifest_file(
                [],
                "FILE_002",
            )

    def test_unregister_missing_registry_raises_value_error(self):
        # Reject manifests without a file registry.
        with self.assertRaises(ValueError):
            unregister_manifest_file(
                {},
                "FILE_002",
            )

    def test_unregister_invalid_registry_type_raises_value_error(self):
        # Reject a registry that is not a list.
        with self.assertRaises(ValueError):
            unregister_manifest_file(
                {"files": {}},
                "FILE_002",
            )

    def test_unregister_invalid_registry_record_raises_value_error(self):
        # Reject malformed records rather than risking an incorrect removal.
        broken_manifest = {
            "files": [
                None,
                {
                    "fileId": "FILE_002",
                    "role": "Unused",
                    "path": "Unused.fbx",
                    "format": "FBX",
                },
            ],
        }

        with self.assertRaises(ValueError):
            unregister_manifest_file(
                broken_manifest,
                "FILE_002",
            )

    def test_unregister_duplicate_file_id_raises_value_error(self):
        # Reject ambiguous registries containing duplicate file IDs.
        self.manifest["files"].append({
            "fileId": "FILE_002",
            "role": "AnotherRole",
            "path": "Another.fbx",
            "format": "FBX",
        })

        original = copy.deepcopy(self.manifest)

        with self.assertRaises(ValueError):
            unregister_manifest_file(
                self.manifest,
                "FILE_002",
            )

        self.assertEqual(self.manifest, original)

    def test_unregister_generation_referenced_file_raises_value_error(self):
        # Protect files referenced by generation history.
        self.manifest["production"]["generationHistory"].append({
            "generationId": "GEN_001",
            "referenceFileIds": ["FILE_002"],
            "outputFileIds": [],
        })

        original = copy.deepcopy(self.manifest)

        with self.assertRaises(ValueError):
            unregister_manifest_file(
                self.manifest,
                "FILE_002",
            )

        self.assertEqual(self.manifest, original)

    def test_unregister_processing_referenced_file_raises_value_error(self):
        # Protect files referenced by processing history.
        self.manifest["production"]["processingHistory"].append({
            "processingId": "PROC_001",
            "inputFileIds": [],
            "outputFileIds": ["FILE_002"],
        })

        original = copy.deepcopy(self.manifest)

        with self.assertRaises(ValueError):
            unregister_manifest_file(
                self.manifest,
                "FILE_002",
            )

        self.assertEqual(self.manifest, original)

    def test_unregister_validation_referenced_file_raises_value_error(self):
        # Protect files referenced by validation history.
        self.manifest["production"]["validationHistory"].append({
            "validationId": "VAL_001",
            "targetFileIds": ["FILE_002"],
        })

        original = copy.deepcopy(self.manifest)

        with self.assertRaises(ValueError):
            unregister_manifest_file(
                self.manifest,
                "FILE_002",
            )

        self.assertEqual(self.manifest, original)

    def test_unregister_invalid_reference_data_does_not_modify_manifest(self):
        # Reject malformed reference data before modifying the registry.
        self.manifest["production"]["generationHistory"] = {}

        original = copy.deepcopy(self.manifest)

        with self.assertRaises(ValueError):
            unregister_manifest_file(
                self.manifest,
                "FILE_002",
            )

        self.assertEqual(self.manifest, original)

    def test_unregister_preserves_other_records(self):
        # Verify that removing one record leaves unrelated records unchanged.
        original_first = copy.deepcopy(self.manifest["files"][0])
        original_last = copy.deepcopy(self.manifest["files"][2])

        unregister_manifest_file(
            self.manifest,
            "FILE_002",
        )

        self.assertEqual(self.manifest["files"][0], original_first)
        self.assertEqual(self.manifest["files"][1], original_last)


if __name__ == "__main__":
    unittest.main()
