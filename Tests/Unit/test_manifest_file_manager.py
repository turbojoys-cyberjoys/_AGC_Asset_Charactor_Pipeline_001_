
import copy
import unittest

from ManifestFileManager import (
    register_manifest_file,
    get_manifest_file,
    list_manifest_files,
)


class TestManifestFileManager(unittest.TestCase):

    def setUp(self):
        # Prepare a manifest with an initialized file registry.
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
                    "role": "WorkingMesh",
                    "path": "03_Working/CHR_Test_001.blend",
                    "format": "BLEND",
                },
                {
                    "fileId": "FILE_003",
                    "role": "SourceTexture",
                    "path": "02_Source/TEX_Body_001.png",
                    "format": "PNG",
                },
            ]
        }

        # Prepare a valid record for registration tests.
        self.new_file = {
            "fileId": "FILE_004",
            "role": "ExportMesh",
            "path": "06_Export/CHR_Test_001.fbx",
            "format": "FBX",
        }

    def test_register_manifest_file(self):
        # Register a new record and verify that it enters the registry.
        result = register_manifest_file(self.manifest, self.new_file)

        self.assertEqual(len(self.manifest["files"]), 4)
        self.assertEqual(result["fileId"], "FILE_004")
        self.assertEqual(
            self.manifest["files"][-1]["path"],
            "06_Export/CHR_Test_001.fbx",
        )

    def test_register_returns_registered_record_copy(self):
        # Ensure changing the returned record does not alter the registry.
        result = register_manifest_file(self.manifest, self.new_file)
        result["role"] = "ChangedRole"

        self.assertEqual(
            self.manifest["files"][-1]["role"],
            "ExportMesh",
        )

    def test_register_copies_input_record(self):
        # Ensure later changes to the input record do not affect the registry.
        input_record = copy.deepcopy(self.new_file)

        register_manifest_file(self.manifest, input_record)
        input_record["path"] = "Changed/Path.fbx"

        self.assertEqual(
            self.manifest["files"][-1]["path"],
            "06_Export/CHR_Test_001.fbx",
        )

    def test_register_duplicate_file_id_raises_value_error(self):
        # Prevent two registry records from sharing the same file ID.
        duplicate = {
            "fileId": "FILE_001",
            "role": "AnotherRole",
            "path": "Other/File.fbx",
            "format": "FBX",
        }

        with self.assertRaises(ValueError):
            register_manifest_file(self.manifest, duplicate)

    def test_register_invalid_record_type_raises_type_error(self):
        # Reject records that are not dictionaries.
        with self.assertRaises(TypeError):
            register_manifest_file(self.manifest, [])

    def test_register_missing_required_field_raises_value_error(self):
        # Reject records that omit required metadata.
        invalid_record = {
            "fileId": "FILE_004",
            "role": "ExportMesh",
            "path": "06_Export/File.fbx",
        }

        with self.assertRaises(ValueError):
            register_manifest_file(self.manifest, invalid_record)

    def test_register_empty_required_field_raises_value_error(self):
        # Reject required fields containing empty strings.
        invalid_record = {
            "fileId": "FILE_004",
            "role": "ExportMesh",
            "path": " ",
            "format": "FBX",
        }

        with self.assertRaises(ValueError):
            register_manifest_file(self.manifest, invalid_record)

    def test_get_manifest_file_returns_matching_record(self):
        # Retrieve a record by its registered file ID.
        result = get_manifest_file(self.manifest, "FILE_002")

        self.assertEqual(result["role"], "WorkingMesh")
        self.assertEqual(
            result["path"],
            "03_Working/CHR_Test_001.blend",
        )

    def test_get_manifest_file_returns_none_when_missing(self):
        # Return None when no record matches the requested ID.
        result = get_manifest_file(self.manifest, "FILE_MISSING")

        self.assertIsNone(result)

    def test_get_manifest_file_returns_copy(self):
        # Ensure callers cannot modify the stored record through a query.
        result = get_manifest_file(self.manifest, "FILE_001")
        result["role"] = "ChangedRole"

        self.assertEqual(
            self.manifest["files"][0]["role"],
            "SourceMesh",
        )

    def test_get_manifest_file_rejects_empty_id(self):
        # Require a non-empty file identifier.
        with self.assertRaises(ValueError):
            get_manifest_file(self.manifest, "")

    def test_list_manifest_files_returns_all_records(self):
        # Retrieve the complete file registry.
        result = list_manifest_files(self.manifest)

        self.assertEqual(len(result), 3)
        self.assertEqual(
            [record["fileId"] for record in result],
            ["FILE_001", "FILE_002", "FILE_003"],
        )

    def test_list_manifest_files_filters_by_role(self):
        # Retrieve only records matching the requested role.
        result = list_manifest_files(
            self.manifest,
            role="SourceMesh",
        )

        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["fileId"], "FILE_001")

    def test_list_manifest_files_returns_empty_list_when_no_match(self):
        # Return an empty collection when no record matches the role.
        result = list_manifest_files(
            self.manifest,
            role="Animation",
        )

        self.assertEqual(result, [])

    def test_list_manifest_files_returns_independent_records(self):
        # Ensure modifications to query results do not affect the registry.
        result = list_manifest_files(self.manifest)
        result[0]["path"] = "Changed/Path.fbx"

        self.assertEqual(
            self.manifest["files"][0]["path"],
            "02_Source/CHR_Test_001.fbx",
        )

    def test_invalid_manifest_registry_raises_value_error(self):
        # Reject a manifest whose file registry has the wrong type.
        invalid_manifest = {"files": {}}

        with self.assertRaises(ValueError):
            list_manifest_files(invalid_manifest)

    def test_missing_manifest_registry_raises_value_error(self):
        # Reject manifests that do not contain the file registry.
        with self.assertRaises(ValueError):
            list_manifest_files({})


if __name__ == "__main__":
    unittest.main()
