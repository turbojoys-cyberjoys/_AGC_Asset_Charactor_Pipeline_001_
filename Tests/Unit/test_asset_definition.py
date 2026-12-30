
import unittest

from Pipeline.Core.AssetDefinition import AssetDefinition


class TestAssetDefinition(unittest.TestCase):

    # Create a valid definition for tests that need a baseline.
    def create_valid_definition(self, **overrides):
        values = {
            "display_name": "Test Character",
            "art_style": "Stylized",
        }

        values.update(overrides)
        return AssetDefinition(**values)

    # Verify the default optional values.
    def test_default_optional_values(self):
        definition = self.create_valid_definition()

        self.assertIsNone(definition.asset_id)
        self.assertEqual(definition.asset_type, "Character")
        self.assertEqual(definition.character_type, "Humanoid")
        self.assertEqual(definition.description, "")

    # Verify that explicitly supplied identity values are preserved.
    def test_accepts_explicit_asset_id(self):
        definition = self.create_valid_definition(
            asset_id="CHR_TEST_001"
        )

        self.assertEqual(definition.asset_id, "CHR_TEST_001")

    def test_accepts_custom_asset_type(self):
        definition = self.create_valid_definition(
            asset_type="Prop"
        )

        self.assertEqual(definition.asset_type, "Prop")

    def test_accepts_custom_character_type(self):
        definition = self.create_valid_definition(
            character_type="Creature"
        )

        self.assertEqual(definition.character_type, "Creature")

    def test_accepts_description(self):
        definition = self.create_valid_definition(
            description="A test asset."
        )

        self.assertEqual(definition.description, "A test asset.")

    # Verify conversion to the existing manifest factory contract.
    def test_to_manifest_kwargs(self):
        definition = self.create_valid_definition(
            asset_id="CHR_TEST_001",
            asset_type="Character",
            character_type="Humanoid",
            description="Test description.",
        )

        self.assertEqual(
            definition.to_manifest_kwargs(),
            {
                "asset_id": "CHR_TEST_001",
                "display_name": "Test Character",
                "asset_type": "Character",
                "character_type": "Humanoid",
                "art_style": "Stylized",
                "description": "Test description.",
            },
        )

    def test_to_manifest_kwargs_preserves_generated_id_option(self):
        definition = self.create_valid_definition()

        self.assertIsNone(
            definition.to_manifest_kwargs()["asset_id"]
        )

    def test_to_manifest_kwargs_returns_independent_dictionary(self):
        definition = self.create_valid_definition()

        first = definition.to_manifest_kwargs()
        first["display_name"] = "Modified"

        second = definition.to_manifest_kwargs()

        self.assertEqual(
            second["display_name"],
            "Test Character",
        )

    # Verify that the definition cannot be modified after construction.
    def test_definition_is_immutable(self):
        definition = self.create_valid_definition()

        with self.assertRaises(AttributeError):
            definition.display_name = "Modified Character"

    # Verify display name validation.
    def test_rejects_non_string_display_name(self):
        with self.assertRaises(TypeError):
            self.create_valid_definition(display_name=123)

    def test_rejects_empty_display_name(self):
        with self.assertRaises(ValueError):
            self.create_valid_definition(display_name="")

    def test_rejects_whitespace_display_name(self):
        with self.assertRaises(ValueError):
            self.create_valid_definition(display_name="   ")

    # Verify art style validation.
    def test_rejects_non_string_art_style(self):
        with self.assertRaises(TypeError):
            self.create_valid_definition(art_style=123)

    def test_rejects_empty_art_style(self):
        with self.assertRaises(ValueError):
            self.create_valid_definition(art_style="")

    def test_rejects_whitespace_art_style(self):
        with self.assertRaises(ValueError):
            self.create_valid_definition(art_style="   ")

    # Verify asset category validation.
    def test_rejects_invalid_asset_type(self):
        with self.assertRaises(ValueError):
            self.create_valid_definition(asset_type=123)

    def test_rejects_empty_asset_type(self):
        with self.assertRaises(ValueError):
            self.create_valid_definition(asset_type="")

    # Verify character classification validation.
    def test_rejects_invalid_character_type(self):
        with self.assertRaises(ValueError):
            self.create_valid_definition(character_type=123)

    def test_rejects_empty_character_type(self):
        with self.assertRaises(ValueError):
            self.create_valid_definition(character_type="")

    # Verify optional description validation.
    def test_rejects_non_string_description(self):
        with self.assertRaises(TypeError):
            self.create_valid_definition(description=123)

    # Verify optional asset identifier validation.
    def test_rejects_invalid_asset_id_type(self):
        with self.assertRaises(ValueError):
            self.create_valid_definition(asset_id=123)

    def test_rejects_empty_asset_id(self):
        with self.assertRaises(ValueError):
            self.create_valid_definition(asset_id="")

    def test_rejects_whitespace_asset_id(self):
        with self.assertRaises(ValueError):
            self.create_valid_definition(asset_id="   ")


if __name__ == "__main__":
    unittest.main()
