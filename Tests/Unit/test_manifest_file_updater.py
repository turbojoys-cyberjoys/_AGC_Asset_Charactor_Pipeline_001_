
import copy
import unittest

from ManifestFileUpdater import update_manifest_file


class TestManifestFileUpdater(unittest.TestCase):

    def setUp(self):
        # Prepare a manifest containing two registered file records.
        self.manifest = {
            "files": [
                {
                    "fileId": "FILE_001",
                    "role": "SourceMesh",
                    "path": "02_Source/CHR_Test_001.fbx",
                    "format": "FBX",
                    "dccApp": "Maya",
                },
                {
                    "fileId": "FILE_002",
                    "role": "SourceTexture",
                    "path": "02_Source/TEX_Body_001.png",
                    "format": "PNG",
                },
            ]
        }

    def test_update_file_path(self):
        # Update the physical path while preserving other metadata.
        result = update_manifest_file(
            self.manifest,
            "FILE_001",
            {"path": "03_Working/CHR_Test_001.fbx"},
        )

        self.assertEqual(
            result["path"],
            "03_Working/CHR_Test_001.fbx",
        )
        self.assertEqual(result["role"], "SourceMesh")
        self.assertEqual(result["dccApp"], "Maya")

    def test_update_multiple_fields(self):
        # Apply multiple changes in one update operation.
        result = update_manifest_file(
            self.manifest,
            "FILE_001",
            {
                "role": "WorkingMesh",
                "path": "03_Working/CHR_Test_001.fbx",
                "dccVersion": "2026",
            },
        )

        self.assertEqual(result["role"], "WorkingMesh")
        self.assertEqual(result["path"], "03_Working/CHR_Test_001.fbx")
        self.assertEqual(result["dccVersion"], "2026")

    def test_update_preserves_file_id(self):
        # Ensure the original registry identifier remains unchanged.
        result = update_manifest_file(
            self.manifest,
            "FILE_001",
            {"role": "WorkingMesh"},
        )

        self.assertEqual(result["fileId"], "FILE_001")
        self.assertEqual(
            self.manifest["files"][0]["fileId"],
            "FILE_001",
        )

    def test_update_rejects_file_id_change(self):
        # Prevent changing the stable file identifier.
        with self.assertRaises(ValueError):
            update_manifest_file(
                self.manifest,
                "FILE_001",
                {"fileId": "FILE_003"},
            )

        self.assertEqual(
            self.manifest["files"][0]["fileId"],
            "FILE_001",
        )

    def test_update_rejects_empty_updates(self):
        # Require at least one field to update.
        with self.assertRaises(ValueError):
            update_manifest_file(
                self.manifest,
                "FILE_001",
                {},
            )

    def test_update_rejects_non_dictionary_updates(self):
        # Reject update payloads with an unsupported type.
        with self.assertRaises(TypeError):
            update_manifest_file(
                self.manifest,
                "FILE_001",
                [],
            )

    def test_update_rejects_empty_required_field(self):
        # Ensure an invalid merged record is never committed.
        original = copy.deepcopy(self.manifest)

        with self.assertRaises(ValueError):
            update_manifest_file(
                self.manifest,
                "FILE_001",
                {"path": " "},
            )

        self.assertEqual(self.manifest, original)

    def test_update_rejects_invalid_required_field_type(self):
        # Ensure required metadata retains its string type.
        original = copy.deepcopy(self.manifest)

        with self.assertRaises(ValueError):
            update_manifest_file(
                self.manifest,
                "FILE_001",
                {"format": None},
            )

        self.assertEqual(self.manifest, original)

    def test_update_missing_file_raises_value_error(self):
        # Reject updates for IDs that are not registered.
        with self.assertRaises(ValueError):
            update_manifest_file(
                self.manifest,
                "FILE_MISSING",
                {"role": "WorkingMesh"},
            )

    def test_update_returns_independent_copy(self):
        # Ensure changing the returned record cannot alter the registry.
        result = update_manifest_file(
            self.manifest,
            "FILE_001",
            {"role": "WorkingMesh"},
        )

        result["role"] = "ChangedRole"

        self.assertEqual(
            self.manifest["files"][0]["role"],
            "WorkingMesh",
        )

    def test_update_does_not_modify_other_records(self):
        # Confirm the update affects only the selected registry entry.
        original_second_record = copy.deepcopy(
            self.manifest["files"][1]
        )

        update_manifest_file(
            self.manifest,
            "FILE_001",
            {"role": "WorkingMesh"},
        )

        self.assertEqual(
            self.manifest["files"][1],
            original_second_record,
        )

    def test_update_invalid_manifest_root_raises_type_error(self):
        # Reject a manifest root with an unsupported type.
        with self.assertRaises(TypeError):
            update_manifest_file(
                [],
                "FILE_001",
                {"role": "WorkingMesh"},
            )

    def test_update_invalid_file_registry_raises_value_error(self):
        # Reject a registry that is not a list.
        with self.assertRaises(ValueError):
            update_manifest_file(
                {"files": {}},
                "FILE_001",
                {"role": "WorkingMesh"},
            )

    def test_update_rejects_empty_file_id(self):
        # Require a usable file identifier.
        with self.assertRaises(ValueError):
            update_manifest_file(
                self.manifest,
                "",
                {"role": "WorkingMesh"},
            )


if __name__ == "__main__":
    unittest.main()
