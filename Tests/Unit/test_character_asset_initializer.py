
import json
import tempfile
import unittest
from pathlib import Path

from CharacterAssetInitializer import initialize_character_asset
from Pipeline.Core.AssetDefinition import AssetDefinition


def initialize_valid_asset(asset_root, **overrides):
    # Supply valid required identity fields for normal initialization tests.
    arguments = {
        "display_name": "Test Character",
        "art_style": "Unspecified",
    }
    arguments.update(overrides)

    return initialize_character_asset(asset_root, **arguments)


class TestCharacterAssetInitializer(unittest.TestCase):

    def test_initialize_creates_asset_root(self):
        # Verify that the asset root is created.
        with tempfile.TemporaryDirectory() as temp_dir:
            asset_root = Path(temp_dir) / "CHR_Warrior_001"

            initialize_valid_asset(
                asset_root,
                asset_id="CHR_Warrior_001",
                display_name="Warrior",
            )

            self.assertTrue(asset_root.is_dir())

    def test_initialize_creates_standard_directories(self):
        # Verify that all standard asset directories are created.
        with tempfile.TemporaryDirectory() as temp_dir:
            asset_root = Path(temp_dir) / "CHR_Warrior_001"

            initialize_valid_asset(asset_root)

            expected_directories = [
                "00_Reference",
                "01_Generation",
                "02_Source",
                "03_Working",
                "04_Rigging",
                "05_Animation",
                "06_Export",
                "07_Engine",
                "07_Engine/Unity",
                "07_Engine/Unreal",
                "08_Reports",
            ]

            for relative_path in expected_directories:
                with self.subTest(directory=relative_path):
                    self.assertTrue(
                        (asset_root / relative_path).is_dir()
                    )

    def test_initialize_creates_manifest_file(self):
        # Verify that the initial manifest is saved to disk.
        with tempfile.TemporaryDirectory() as temp_dir:
            asset_root = Path(temp_dir) / "CHR_Warrior_001"

            initialize_valid_asset(asset_root)

            manifest_path = asset_root / "CharacterManifest.json"
            self.assertTrue(manifest_path.is_file())

    def test_initialize_saves_valid_json(self):
        # Verify that the saved manifest contains valid JSON.
        with tempfile.TemporaryDirectory() as temp_dir:
            asset_root = Path(temp_dir) / "CHR_Warrior_001"

            initialize_valid_asset(asset_root)

            manifest_path = asset_root / "CharacterManifest.json"

            with manifest_path.open("r", encoding="utf-8") as file:
                manifest = json.load(file)

            self.assertIsInstance(manifest, dict)

    def test_initialize_returns_manifest(self):
        # Verify that the returned manifest matches the saved manifest.
        with tempfile.TemporaryDirectory() as temp_dir:
            asset_root = Path(temp_dir) / "CHR_Warrior_001"

            result = initialize_valid_asset(
                asset_root,
                asset_id="CHR_Warrior_001",
                display_name="Warrior",
            )

            with (asset_root / "CharacterManifest.json").open(
                "r",
                encoding="utf-8",
            ) as file:
                saved_manifest = json.load(file)

            self.assertEqual(result, saved_manifest)

    def test_initialize_uses_supplied_identity(self):
        # Verify that caller-supplied identity fields reach the manifest.
        with tempfile.TemporaryDirectory() as temp_dir:
            asset_root = Path(temp_dir) / "CHR_Warrior_001"

            manifest = initialize_character_asset(
                asset_root,
                asset_id="CHR_Warrior_001",
                display_name="Warrior",
                character_type="Humanoid",
                art_style="Stylized",
                description="Fantasy warrior.",
            )

            identity = manifest["identity"]

            self.assertEqual(identity["assetId"], "CHR_Warrior_001")
            self.assertEqual(identity["displayName"], "Warrior")
            self.assertEqual(identity["characterType"], "Humanoid")
            self.assertEqual(identity["artStyle"], "Stylized")
            self.assertEqual(identity["description"], "Fantasy warrior.")

    def test_initialize_generates_asset_id_when_omitted(self):
        # Verify that the factory generates an identifier automatically.
        with tempfile.TemporaryDirectory() as temp_dir:
            asset_root = Path(temp_dir) / "CHR_NewCharacter"

            manifest = initialize_valid_asset(asset_root)

            self.assertTrue(
                manifest["identity"]["assetId"].startswith("CHR_")
            )

    def test_initialize_accepts_asset_definition(self):
        # Verify that AssetDefinition supplies the manifest identity.
        with tempfile.TemporaryDirectory() as temp_dir:
            asset_root = Path(temp_dir) / "CHR_Warrior_001"

            definition = AssetDefinition(
                asset_id="CHR_Warrior_001",
                display_name="Warrior",
                asset_type="Character",
                character_type="Humanoid",
                art_style="Stylized",
                description="Fantasy warrior.",
            )

            manifest = initialize_character_asset(
                asset_root,
                asset_definition=definition,
                pipeline_version="2.0.0",
                manifest_schema_version="1.1",
            )

            identity = manifest["identity"]

            self.assertEqual(identity["assetId"], "CHR_Warrior_001")
            self.assertEqual(identity["displayName"], "Warrior")
            self.assertEqual(identity["assetType"], "Character")
            self.assertEqual(identity["characterType"], "Humanoid")
            self.assertEqual(identity["artStyle"], "Stylized")
            self.assertEqual(identity["description"], "Fantasy warrior.")

            # Verify that manifest settings remain independently configurable.
            self.assertEqual(
                manifest["metadata"]["pipelineVersion"],
                "2.0.0",
            )
            self.assertEqual(
                manifest["metadata"]["manifestSchemaVersion"],
                "1.1",
            )

    def test_initialize_generates_asset_id_from_definition_when_omitted(self):
        # Verify that an AssetDefinition can leave ID generation to the factory.
        with tempfile.TemporaryDirectory() as temp_dir:
            asset_root = Path(temp_dir) / "CHR_NewCharacter"

            definition = AssetDefinition(
                display_name="New Character",
                art_style="Stylized",
            )

            manifest = initialize_character_asset(
                asset_root,
                asset_definition=definition,
            )

            self.assertTrue(
                manifest["identity"]["assetId"].startswith("CHR_")
            )

    def test_initialize_rejects_invalid_asset_definition_type(self):
        # Verify that an unsupported definition object is rejected.
        with tempfile.TemporaryDirectory() as temp_dir:
            asset_root = Path(temp_dir) / "InvalidAsset"

            with self.assertRaises(TypeError):
                initialize_character_asset(
                    asset_root,
                    asset_definition={"display_name": "Warrior"},
                )

            # Verify that invalid input cannot create an asset directory.
            self.assertFalse(asset_root.exists())

    def test_initialize_rejects_mixed_definition_and_identity_arguments(self):
        # Verify that two competing identity sources cannot be supplied.
        with tempfile.TemporaryDirectory() as temp_dir:
            asset_root = Path(temp_dir) / "InvalidAsset"

            definition = AssetDefinition(
                display_name="Warrior",
                art_style="Stylized",
            )

            with self.assertRaises(ValueError):
                initialize_character_asset(
                    asset_root,
                    asset_definition=definition,
                    display_name="Different Warrior",
                )

            # Verify that ambiguous input cannot create an asset directory.
            self.assertFalse(asset_root.exists())

    def test_initialize_rejects_existing_manifest(self):
        # Verify that an existing manifest is never overwritten.
        with tempfile.TemporaryDirectory() as temp_dir:
            asset_root = Path(temp_dir) / "CHR_Warrior_001"
            asset_root.mkdir()

            manifest_path = asset_root / "CharacterManifest.json"
            manifest_path.write_text(
                '{"existing": true}',
                encoding="utf-8",
            )

            with self.assertRaises(FileExistsError):
                initialize_valid_asset(asset_root)

            self.assertEqual(
                manifest_path.read_text(encoding="utf-8"),
                '{"existing": true}',
            )

    def test_initialize_rejects_empty_asset_root(self):
        # Verify that an empty root path is rejected.
        with self.assertRaises(ValueError):
            initialize_character_asset("")

    def test_initialize_rejects_invalid_asset_root_type(self):
        # Verify that unsupported root path types are rejected.
        with self.assertRaises(TypeError):
            initialize_character_asset(123)

    def test_initialize_rejects_invalid_identity_before_creating_directories(self):
        # Verify that invalid identity data cannot leave a partial asset.
        with tempfile.TemporaryDirectory() as temp_dir:
            invalid_cases = [
                {
                    "display_name": "",
                    "art_style": "Stylized",
                },
                {
                    "display_name": "Warrior",
                    "art_style": "",
                },
            ]

            for index, arguments in enumerate(invalid_cases):
                with self.subTest(arguments=arguments):
                    asset_root = (
                        Path(temp_dir) / "InvalidAsset_{}".format(index)
                    )

                    with self.assertRaises(ValueError):
                        initialize_character_asset(
                            asset_root,
                            **arguments
                        )

                    self.assertFalse(asset_root.exists())


if __name__ == "__main__":
    unittest.main()
