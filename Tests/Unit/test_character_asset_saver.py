
import json
import tempfile
import unittest
from pathlib import Path

from CharacterAssetInitializer import initialize_character_asset
from CharacterAssetSaver import save_character_asset
from ManifestLoader import ManifestValidationError


class TestCharacterAssetSaver(unittest.TestCase):

    def setUp(self):
        # Create an isolated temporary directory for each test.
        self.temp_dir = tempfile.TemporaryDirectory()
        self.asset_root = Path(self.temp_dir.name) / "CHR_Test_001"

        # Create a valid character asset for the test cases.
        self.manifest = initialize_character_asset(
            asset_root=self.asset_root,
            asset_id="CHR_TEST_001",
            display_name="Test Character",
            asset_type="Character",
            character_type="Humanoid",
            art_style="Stylized",
            description="Character asset saver test.",
        )

    def tearDown(self):
        # Remove temporary test files and directories.
        self.temp_dir.cleanup()

    def test_save_returns_same_manifest_object(self):
        # Act: save the existing in-memory manifest.
        saved_manifest = save_character_asset(
            self.asset_root,
            self.manifest,
        )

        # Assert: the original manifest object is returned.
        self.assertIs(saved_manifest, self.manifest)

    def test_save_creates_manifest_file(self):
        # Act: save the character asset.
        save_character_asset(
            self.asset_root,
            self.manifest,
        )

        # Assert: the standard manifest file exists.
        manifest_path = self.asset_root / "CharacterManifest.json"
        self.assertTrue(manifest_path.is_file())

    def test_save_writes_valid_json(self):
        # Act: save the character asset.
        save_character_asset(
            self.asset_root,
            self.manifest,
        )

        # Assert: the saved file contains valid JSON.
        manifest_path = self.asset_root / "CharacterManifest.json"

        with manifest_path.open("r", encoding="utf-8") as file:
            loaded_manifest = json.load(file)

        self.assertIsInstance(loaded_manifest, dict)

    def test_save_persists_manifest_data(self):
        # Arrange: modify an existing manifest field.
        self.manifest["identity"]["description"] = (
            "Updated character description."
        )

        # Act: save the character asset.
        save_character_asset(
            self.asset_root,
            self.manifest,
        )

        # Assert: the modified data is persisted.
        manifest_path = self.asset_root / "CharacterManifest.json"

        with manifest_path.open("r", encoding="utf-8") as file:
            loaded_manifest = json.load(file)

        self.assertEqual(
            loaded_manifest["identity"]["description"],
            "Updated character description.",
        )

    def test_save_updates_manifest_timestamp(self):
        # Arrange: record the original update timestamp.
        original_timestamp = self.manifest["metadata"]["updatedAt"]

        # Act: save the character asset.
        save_character_asset(
            self.asset_root,
            self.manifest,
        )

        # Assert: the updated timestamp is persisted.
        updated_timestamp = self.manifest["metadata"]["updatedAt"]

        self.assertNotEqual(
            updated_timestamp,
            original_timestamp,
        )

        manifest_path = self.asset_root / "CharacterManifest.json"

        with manifest_path.open("r", encoding="utf-8") as file:
            loaded_manifest = json.load(file)

        self.assertEqual(
            loaded_manifest["metadata"]["updatedAt"],
            updated_timestamp,
        )

    def test_save_accepts_string_asset_root(self):
        # Act: save using a string asset root.
        saved_manifest = save_character_asset(
            str(self.asset_root),
            self.manifest,
        )

        # Assert: the string path is accepted.
        self.assertIs(saved_manifest, self.manifest)

        manifest_path = self.asset_root / "CharacterManifest.json"
        self.assertTrue(manifest_path.is_file())

    def test_save_rejects_empty_asset_root(self):
        # Act and assert: empty asset roots are rejected.
        with self.assertRaises(ValueError):
            save_character_asset("", self.manifest)

        with self.assertRaises(ValueError):
            save_character_asset("   ", self.manifest)

    def test_save_rejects_invalid_asset_root_types(self):
        # Arrange: define unsupported asset root values.
        invalid_roots = [
            None,
            123,
            [],
            {},
        ]

        # Act and assert: unsupported types raise TypeError.
        for asset_root in invalid_roots:
            with self.subTest(asset_root=asset_root):
                with self.assertRaises(TypeError):
                    save_character_asset(
                        asset_root,
                        self.manifest,
                    )

    def test_save_rejects_missing_asset_directory(self):
        # Arrange: define a directory that does not exist.
        missing_root = self.asset_root.parent / "MissingAsset"

        # Act and assert: a missing directory raises FileNotFoundError.
        with self.assertRaises(FileNotFoundError):
            save_character_asset(
                missing_root,
                self.manifest,
            )

    def test_save_rejects_file_as_asset_root(self):
        # Arrange: create a file where an asset directory is expected.
        file_root = self.asset_root.parent / "NotADirectory"
        file_root.write_text("test", encoding="utf-8")

        # Act and assert: a file root raises NotADirectoryError.
        with self.assertRaises(NotADirectoryError):
            save_character_asset(
                file_root,
                self.manifest,
            )

    def test_save_rejects_invalid_manifest(self):
        # Arrange: preserve the existing manifest file content.
        manifest_path = self.asset_root / "CharacterManifest.json"
        original_content = manifest_path.read_bytes()

        # Make the in-memory manifest structurally invalid.
        self.manifest["identity"]["displayName"] = ""

        # Act and assert: invalid manifests cannot be saved.
        with self.assertRaises(ManifestValidationError):
            save_character_asset(
                self.asset_root,
                self.manifest,
            )

        # Assert: the existing manifest file remains unchanged.
        self.assertEqual(
            manifest_path.read_bytes(),
            original_content,
        )

    def test_save_preserves_unrelated_manifest_data(self):
        # Arrange: add custom data to the manifest.
        self.manifest["metadata"]["customTestField"] = "Preserved"

        # Act: save the character asset.
        save_character_asset(
            self.asset_root,
            self.manifest,
        )

        # Assert: custom data remains in the saved manifest.
        manifest_path = self.asset_root / "CharacterManifest.json"

        with manifest_path.open("r", encoding="utf-8") as file:
            loaded_manifest = json.load(file)

        self.assertEqual(
            loaded_manifest["metadata"]["customTestField"],
            "Preserved",
        )


if __name__ == "__main__":
    unittest.main()
