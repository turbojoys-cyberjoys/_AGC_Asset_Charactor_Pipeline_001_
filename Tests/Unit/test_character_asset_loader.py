
import json
import tempfile
import unittest
from pathlib import Path

from CharacterAssetInitializer import initialize_character_asset
from CharacterAssetLoader import open_character_asset
from ManifestIO import ManifestLoadError
from ManifestLoader import ManifestValidationError


class TestCharacterAssetLoader(unittest.TestCase):

    def setUp(self):
        # Create an isolated temporary directory for each test.
        self.temp_dir = tempfile.TemporaryDirectory()
        self.asset_root = Path(self.temp_dir.name) / "CHR_Test_001"

    def tearDown(self):
        # Remove temporary test files and directories.
        self.temp_dir.cleanup()

    def _create_valid_asset(self):
        # Create an initialized asset with all required identity fields.
        return initialize_character_asset(
            asset_root=self.asset_root,
            asset_id="CHR_TEST_001",
            display_name="Test Character",
            asset_type="Character",
            character_type="Humanoid",
            art_style="Stylized",
            description="Character asset loader test.",
        )

    def _write_manifest(self, manifest):
        # Write a supplied manifest to the standard manifest location.
        self.asset_root.mkdir(parents=True, exist_ok=True)

        manifest_path = self.asset_root / "CharacterManifest.json"

        with manifest_path.open("w", encoding="utf-8") as file:
            json.dump(manifest, file, indent=4)

        return manifest_path

    def test_open_returns_manifest_dictionary(self):
        # Arrange: create a valid character asset.
        self._create_valid_asset()

        # Act: open the character asset.
        manifest = open_character_asset(self.asset_root)

        # Assert: the loader returns the manifest dictionary.
        self.assertIsInstance(manifest, dict)
        self.assertIn("metadata", manifest)
        self.assertIn("identity", manifest)

    def test_open_loads_existing_character_asset(self):
        # Arrange: create a valid character asset.
        created_manifest = self._create_valid_asset()

        # Act: open the existing asset.
        loaded_manifest = open_character_asset(self.asset_root)

        # Assert: the loaded manifest contains the original identity.
        self.assertEqual(
            loaded_manifest["identity"]["assetId"],
            created_manifest["identity"]["assetId"],
        )

        self.assertEqual(
            loaded_manifest["identity"]["displayName"],
            "Test Character",
        )

    def test_open_accepts_string_asset_root(self):
        # Arrange: create a valid character asset.
        self._create_valid_asset()

        # Act: provide the asset root as a string.
        manifest = open_character_asset(str(self.asset_root))

        # Assert: the loader accepts the string path.
        self.assertIsInstance(manifest, dict)
        self.assertEqual(
            manifest["identity"]["displayName"],
            "Test Character",
        )

    def test_open_validates_manifest_structure(self):
        # Arrange: create an asset root with an invalid manifest.
        self.asset_root.mkdir(parents=True, exist_ok=True)
        self._write_manifest({})

        # Act and assert: invalid structure raises a validation error.
        with self.assertRaises(ManifestValidationError):
            open_character_asset(self.asset_root)

    def test_open_validation_error_contains_report(self):
        # Arrange: create an asset root with an invalid manifest.
        self.asset_root.mkdir(parents=True, exist_ok=True)
        self._write_manifest({})

        # Act and assert: the validation exception contains its report.
        with self.assertRaises(ManifestValidationError) as context:
            open_character_asset(self.asset_root)

        self.assertIsNotNone(context.exception.report)
        self.assertGreater(len(context.exception.errors), 0)

    def test_open_missing_manifest_raises_load_error(self):
        # Arrange: create an asset root without a manifest.
        self.asset_root.mkdir(parents=True, exist_ok=True)

        # Act and assert: the missing manifest raises a load error.
        with self.assertRaises(ManifestLoadError) as context:
            open_character_asset(self.asset_root)

        self.assertIn("does not exist", str(context.exception))

    def test_open_invalid_json_raises_load_error(self):
        # Arrange: create a manifest containing invalid JSON.
        self.asset_root.mkdir(parents=True, exist_ok=True)

        manifest_path = self.asset_root / "CharacterManifest.json"
        manifest_path.write_text("{ invalid json }", encoding="utf-8")

        # Act and assert: invalid JSON raises a load error.
        with self.assertRaises(ManifestLoadError) as context:
            open_character_asset(self.asset_root)

        self.assertIn("Invalid JSON", str(context.exception))

    def test_open_rejects_empty_asset_root(self):
        # Act and assert: an empty asset root is rejected.
        with self.assertRaises(ValueError):
            open_character_asset("")

        with self.assertRaises(ValueError):
            open_character_asset("   ")

    def test_open_rejects_invalid_asset_root_types(self):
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
                    open_character_asset(asset_root)

    def test_open_does_not_modify_manifest_file(self):
        # Arrange: create a valid character asset.
        self._create_valid_asset()

        manifest_path = self.asset_root / "CharacterManifest.json"
        original_content = manifest_path.read_bytes()

        # Act: open the character asset.
        open_character_asset(self.asset_root)

        # Assert: loading does not modify the manifest file.
        updated_content = manifest_path.read_bytes()
        self.assertEqual(updated_content, original_content)

    def test_open_preserves_existing_manifest_data(self):
        # Arrange: create a valid asset and add additional manifest data.
        manifest = self._create_valid_asset()

        manifest["identity"]["description"] = (
            "Additional test description."
        )

        manifest["metadata"]["customTestField"] = "Preserved"

        manifest_path = self._write_manifest(manifest)
        original_content = manifest_path.read_bytes()

        # Act: open the character asset.
        loaded_manifest = open_character_asset(self.asset_root)

        # Assert: existing manifest data is preserved.
        self.assertEqual(
            loaded_manifest["identity"]["description"],
            "Additional test description.",
        )

        self.assertEqual(
            loaded_manifest["metadata"]["customTestField"],
            "Preserved",
        )

        self.assertEqual(
            manifest_path.read_bytes(),
            original_content,
        )

    def test_open_accepts_empty_asset_collections(self):
        # Arrange: create a valid asset with empty asset collections.
        manifest = initialize_character_asset(
            asset_root=self.asset_root,
            asset_id="CHR_EMPTY_001",
            display_name="Empty Character",
            asset_type="Character",
            character_type="Humanoid",
            art_style="Stylized",
        )

        # Confirm that the asset collections are initially empty.
        self.assertEqual(manifest["files"], [])
        self.assertEqual(manifest["geometry"]["meshes"], [])
        self.assertEqual(manifest["rig"]["skeletons"], [])
        self.assertEqual(manifest["animations"], [])
        self.assertEqual(manifest["materials"], [])
        self.assertEqual(manifest["textures"], [])
        self.assertEqual(manifest["exports"], [])

        # Act: open the asset with empty collections.
        loaded_manifest = open_character_asset(self.asset_root)

        # Assert: the loader accepts the empty collections.
        self.assertEqual(loaded_manifest["files"], [])
        self.assertEqual(loaded_manifest["geometry"]["meshes"], [])
        self.assertEqual(loaded_manifest["rig"]["skeletons"], [])
        self.assertEqual(loaded_manifest["animations"], [])
        self.assertEqual(loaded_manifest["materials"], [])
        self.assertEqual(loaded_manifest["textures"], [])
        self.assertEqual(loaded_manifest["exports"], [])


if __name__ == "__main__":
    unittest.main()
