
import unittest

from ManifestFactory import create_manifest
from ManifestValidator import validate_manifest


def create_valid_manifest(**overrides):
    # Supply valid required identity fields for normal factory tests.
    arguments = {
        "display_name": "Test Character",
        "art_style": "Unspecified",
    }
    arguments.update(overrides)

    return create_manifest(**arguments)


class TestManifestFactory(unittest.TestCase):

    def test_create_manifest_returns_dictionary(self):
        # Verify that the factory returns a dictionary.
        manifest = create_valid_manifest()

        self.assertIsInstance(manifest, dict)

    def test_create_manifest_contains_required_sections(self):
        # Verify that all required top-level sections are created.
        manifest = create_valid_manifest()

        required_sections = {
            "metadata",
            "identity",
            "profile",
            "assetVersioning",
            "files",
            "geometry",
            "rig",
            "animations",
            "materials",
            "textures",
            "targets",
            "exports",
            "production",
        }

        self.assertEqual(set(manifest.keys()), required_sections)

    def test_create_manifest_has_valid_structure(self):
        # Verify that the factory output passes structural validation.
        manifest = create_manifest(
            asset_id="CHR_Warrior_001",
            display_name="Warrior",
            character_type="Humanoid",
            art_style="Stylized",
        )

        errors = validate_manifest(manifest)

        self.assertEqual(errors, [])

    def test_create_manifest_uses_supplied_identity(self):
        # Verify that caller-supplied identity fields are preserved.
        manifest = create_manifest(
            asset_id="CHR_Warrior_001",
            display_name="Warrior",
            asset_type="Character",
            character_type="Humanoid",
            art_style="Stylized",
            description="A stylized fantasy warrior.",
        )

        identity = manifest["identity"]

        self.assertEqual(identity["assetId"], "CHR_Warrior_001")
        self.assertEqual(identity["displayName"], "Warrior")
        self.assertEqual(identity["assetType"], "Character")
        self.assertEqual(identity["characterType"], "Humanoid")
        self.assertEqual(identity["artStyle"], "Stylized")
        self.assertEqual(
            identity["description"],
            "A stylized fantasy warrior.",
        )

    def test_create_manifest_generates_asset_id_when_omitted(self):
        # Verify that an identifier is generated when none is supplied.
        manifest = create_valid_manifest()

        asset_id = manifest["identity"]["assetId"]

        self.assertTrue(asset_id.startswith("CHR_"))
        self.assertGreater(len(asset_id), len("CHR_"))

    def test_create_manifest_generates_unique_asset_ids(self):
        # Verify that separate factory calls generate different identifiers.
        first_manifest = create_valid_manifest()
        second_manifest = create_valid_manifest()

        self.assertNotEqual(
            first_manifest["identity"]["assetId"],
            second_manifest["identity"]["assetId"],
        )

    def test_create_manifest_initializes_timestamps(self):
        # Verify that creation and update timestamps are initialized.
        metadata = create_valid_manifest()["metadata"]

        self.assertIsInstance(metadata["createdAt"], str)
        self.assertEqual(metadata["createdAt"], metadata["updatedAt"])
        self.assertTrue(metadata["createdAt"].endswith("Z"))

    def test_create_manifest_uses_supplied_versions(self):
        # Verify that caller-supplied version values are preserved.
        manifest = create_valid_manifest(
            pipeline_version="2.1.0",
            manifest_schema_version="1.2",
        )

        metadata = manifest["metadata"]

        self.assertEqual(metadata["pipelineVersion"], "2.1.0")
        self.assertEqual(metadata["manifestSchemaVersion"], "1.2")

    def test_create_manifest_initializes_empty_asset_collections(self):
        # Verify that new asset collections start empty.
        manifest = create_valid_manifest()

        self.assertEqual(manifest["files"], [])
        self.assertEqual(manifest["geometry"]["meshes"], [])
        self.assertEqual(manifest["rig"]["skeletons"], [])
        self.assertEqual(manifest["rig"]["meshBindings"], [])
        self.assertEqual(manifest["animations"], [])
        self.assertEqual(manifest["materials"], [])
        self.assertEqual(manifest["textures"], [])
        self.assertEqual(manifest["exports"], [])

    def test_create_manifest_initializes_versioning(self):
        # Verify that versioning starts without a current version.
        versioning = create_valid_manifest()["assetVersioning"]

        self.assertIsNone(versioning["currentVersionId"])
        self.assertEqual(versioning["versions"], [])

    def test_create_manifest_initializes_production_state(self):
        # Verify that production starts in its initial state.
        production = create_valid_manifest()["production"]

        self.assertEqual(production["status"], "NotStarted")
        self.assertEqual(production["currentStage"], "Reference")
        self.assertEqual(production["generationHistory"], [])
        self.assertEqual(production["processingHistory"], [])
        self.assertEqual(production["validationHistory"], [])
        self.assertEqual(production["approvalHistory"], [])

    def test_create_manifest_instances_are_independent(self):
        # Verify that changes to one manifest do not affect another.
        first_manifest = create_valid_manifest()
        second_manifest = create_valid_manifest()

        first_manifest["files"].append({"fileId": "FILE_001"})
        first_manifest["geometry"]["meshes"].append(
            {"meshId": "MSH_001"}
        )
        first_manifest["production"]["generationHistory"].append(
            {"generationId": "GEN_001"}
        )

        self.assertEqual(second_manifest["files"], [])
        self.assertEqual(second_manifest["geometry"]["meshes"], [])
        self.assertEqual(
            second_manifest["production"]["generationHistory"],
            [],
        )

    def test_create_manifest_rejects_invalid_asset_id(self):
        # Verify that empty or invalid asset identifiers are rejected.
        invalid_values = ["", "   ", 123]

        for value in invalid_values:
            with self.subTest(asset_id=value):
                with self.assertRaises((TypeError, ValueError)):
                    create_valid_manifest(asset_id=value)

    def test_create_manifest_rejects_invalid_display_name(self):
        # Verify that display names must be non-empty strings.
        with self.assertRaises(TypeError):
            create_valid_manifest(display_name=123)

        with self.assertRaises(ValueError):
            create_valid_manifest(display_name="")

        with self.assertRaises(ValueError):
            create_valid_manifest(display_name="   ")

    def test_create_manifest_rejects_invalid_asset_type(self):
        # Verify that asset types must be non-empty strings.
        with self.assertRaises(ValueError):
            create_valid_manifest(asset_type="")

    def test_create_manifest_rejects_invalid_character_type(self):
        # Verify that character types must be non-empty strings.
        with self.assertRaises(ValueError):
            create_valid_manifest(character_type="")

    def test_create_manifest_rejects_invalid_art_style(self):
        # Verify that art styles must be non-empty strings.
        with self.assertRaises(TypeError):
            create_valid_manifest(art_style=123)

        with self.assertRaises(ValueError):
            create_valid_manifest(art_style="")

        with self.assertRaises(ValueError):
            create_valid_manifest(art_style="   ")

    def test_create_manifest_requires_display_name_and_art_style(self):
        # Verify that the factory cannot create an incomplete identity.
        with self.assertRaises(ValueError):
            create_manifest()

        with self.assertRaises(ValueError):
            create_manifest(display_name="Test Character")

        with self.assertRaises(ValueError):
            create_manifest(art_style="Stylized")

    def test_create_manifest_rejects_invalid_description(self):
        # Verify that descriptions must be strings.
        with self.assertRaises(TypeError):
            create_valid_manifest(description=123)

    def test_create_manifest_rejects_invalid_pipeline_version(self):
        # Verify that pipeline versions must be non-empty strings.
        with self.assertRaises(ValueError):
            create_valid_manifest(pipeline_version="")

    def test_create_manifest_rejects_invalid_schema_version(self):
        # Verify that schema versions must be non-empty strings.
        with self.assertRaises(ValueError):
            create_valid_manifest(manifest_schema_version="")


if __name__ == "__main__":
    unittest.main()
