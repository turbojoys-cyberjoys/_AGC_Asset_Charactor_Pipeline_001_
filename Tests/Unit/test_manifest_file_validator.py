
import tempfile
import unittest

from pathlib import Path

from ManifestFileValidator import validate_manifest_files


class ManifestFileValidatorTests(unittest.TestCase):

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.asset_root = Path(self.temp_dir.name)

    def tearDown(self):
        self.temp_dir.cleanup()

    def make_manifest(self, path):
        return {
            "files": [
                {
                    "fileId": "SRC_001",
                    "path": path,
                }
            ]
        }

    def create_file(self, relative_path):
        file_path = self.asset_root / relative_path
        file_path.parent.mkdir(parents=True, exist_ok=True)
        file_path.write_text("test content", encoding="utf-8")
        return file_path

    def test_existing_file_has_no_errors(self):
        self.create_file("02_Source/Warrior.fbx")

        errors = validate_manifest_files(
            self.make_manifest("02_Source/Warrior.fbx"),
            self.asset_root,
        )

        self.assertEqual(errors, [])

    def test_missing_file_is_reported(self):
        errors = validate_manifest_files(
            self.make_manifest("02_Source/Missing.fbx"),
            self.asset_root,
        )

        self.assertEqual(len(errors), 1)
        self.assertIn("does not exist", errors[0])

    def test_directory_is_not_accepted_as_file(self):
        (self.asset_root / "02_Source").mkdir()

        errors = validate_manifest_files(
            self.make_manifest("02_Source"),
            self.asset_root,
        )

        self.assertEqual(len(errors), 1)
        self.assertIn("is not a file", errors[0])

    def test_absolute_windows_path_is_rejected(self):
        errors = validate_manifest_files(
            self.make_manifest(r"C:\External\Warrior.fbx"),
            self.asset_root,
        )

        self.assertEqual(len(errors), 1)
        self.assertIn("must be a relative path", errors[0])

    def test_absolute_posix_path_is_rejected(self):
        errors = validate_manifest_files(
            self.make_manifest("/External/Warrior.fbx"),
            self.asset_root,
        )

        self.assertEqual(len(errors), 1)
        self.assertIn("must be a relative path", errors[0])

    def test_parent_directory_traversal_is_rejected(self):
        errors = validate_manifest_files(
            self.make_manifest("../External/Warrior.fbx"),
            self.asset_root,
        )

        self.assertEqual(len(errors), 1)
        self.assertIn("traversal components", errors[0])

    def test_missing_asset_root_is_reported(self):
        missing_root = self.asset_root / "MissingRoot"

        errors = validate_manifest_files(
            self.make_manifest("Warrior.fbx"),
            missing_root,
        )

        self.assertEqual(len(errors), 1)
        self.assertIn("Asset root directory does not exist", errors[0])

    def test_multiple_file_errors_are_reported(self):
        manifest = {
            "files": [
                {
                    "fileId": "SRC_001",
                    "path": "MissingA.fbx",
                },
                {
                    "fileId": "SRC_002",
                    "path": "MissingB.fbx",
                },
            ]
        }

        errors = validate_manifest_files(manifest, self.asset_root)

        self.assertEqual(len(errors), 2)


if __name__ == "__main__":
    unittest.main(verbosity=2)
