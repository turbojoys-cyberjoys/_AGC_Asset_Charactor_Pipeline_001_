
import copy
import unittest

from Pipeline.Validation.TextureValidationHandlers import (
    register_texture_validation_handlers,
    validate_texture_manifest_consistency,
    validate_texture_metadata,
)
from Pipeline.Validation.ValidationRule import ValidationRule


class FakeValidationService:

    def __init__(self):
        self.handlers = {}

    def register_handler(self, name, handler):
        if name in self.handlers:
            raise ValueError(
                "Handler already registered: {}".format(name)
            )

        self.handlers[name] = handler


def make_texture(texture_id="TEX_001"):
    return {
        "textureId": texture_id,
        "assetName": "TEX_Test",
        "channel": "baseColor",
        "path": "Textures/test.png",
        "resolution": [2048, 2048],
        "format": "PNG",
        "colorSpace": "sRGB",
    }


def make_manifest():
    return {
        "textures": [
            make_texture(),
        ],
        "materials": [],
        "assetVersioning": {
            "currentVersionId": None,
            "versions": [],
        },
    }


class TestTextureManifestConsistency(unittest.TestCase):

    def setUp(self):
        # Create the rule matching Textures.json.
        self.rule = ValidationRule(
            rule_id="TEX_MANIFEST_CONSISTENT",
            category="textures",
            validator="ValidateTextureManifestConsistency",
            severity="error",
            enabled=True,
            parameters={},
        )

        # Create a representative texture manifest.
        self.manifest = make_manifest()

        # Supply the manifest through the validation context.
        self.context = {
            "manifest": self.manifest,
        }

    def validate(self, context=None):
        # Execute the texture manifest consistency handler.
        return validate_texture_manifest_consistency(
            None,
            self.rule,
            self.context if context is None else context,
        )

    def test_valid_texture_registry_passes(self):
        # A unique texture record should pass.
        result = self.validate()

        self.assertEqual(result.status, "passed")
        self.assertIn("1 texture record(s)", result.message)

    def test_missing_texture_registry_without_references_is_skipped(self):
        # A character may not have entered texture production.
        manifest = {
            "materials": [],
        }

        result = self.validate({"manifest": manifest})

        self.assertEqual(result.status, "skipped")

    def test_empty_texture_registry_without_references_is_skipped(self):
        # An empty registry without references has nothing to validate.
        self.manifest["textures"] = []

        result = self.validate()

        self.assertEqual(result.status, "skipped")

    def test_missing_texture_registry_with_material_reference_fails(self):
        # Material bindings cannot resolve without a texture registry.
        manifest = {
            "materials": [
                {
                    "materialId": "MAT_001",
                    "textureBindings": {
                        "baseColor": "TEX_001",
                    },
                }
            ],
        }

        result = self.validate({"manifest": manifest})

        self.assertEqual(result.status, "failed")
        self.assertIn("textures is missing", result.message)

    def test_missing_texture_registry_with_snapshot_reference_fails(self):
        # Historical references cannot resolve without a texture registry.
        manifest = {
            "assetVersioning": {
                "versions": [
                    {
                        "versionId": "VER_001",
                        "snapshot": {
                            "textureIds": ["TEX_001"],
                        },
                    }
                ],
            },
        }

        result = self.validate({"manifest": manifest})

        self.assertEqual(result.status, "failed")
        self.assertIn("textures is missing", result.message)

    def test_non_list_texture_registry_fails(self):
        # Reject an invalid texture registry container.
        self.manifest["textures"] = {}

        result = self.validate()

        self.assertEqual(result.status, "failed")
        self.assertIn("textures must be a list", result.message)

    def test_non_dictionary_texture_record_fails(self):
        # Every texture registry entry must be an object.
        self.manifest["textures"] = ["invalid"]

        result = self.validate()

        self.assertEqual(result.status, "failed")
        self.assertIn("must be a dictionary", result.message)

    def test_missing_texture_id_fails(self):
        # Require a stable logical texture identifier.
        del self.manifest["textures"][0]["textureId"]

        result = self.validate()

        self.assertEqual(result.status, "failed")
        self.assertIn("textureId", result.message)

    def test_empty_texture_id_fails(self):
        # Reject an empty logical texture identifier.
        self.manifest["textures"][0]["textureId"] = " "

        result = self.validate()

        self.assertEqual(result.status, "failed")

    def test_duplicate_texture_ids_fail(self):
        # Duplicate texture IDs make references ambiguous.
        self.manifest["textures"].append(
            copy.deepcopy(self.manifest["textures"][0])
        )

        result = self.validate()

        self.assertEqual(result.status, "failed")
        self.assertIn("duplicate textureId", result.message)

    def test_non_list_material_registry_fails(self):
        # Material references must be stored in a list.
        self.manifest["materials"] = {}

        result = self.validate()

        self.assertEqual(result.status, "failed")
        self.assertIn("materials must be a list", result.message)

    def test_non_dictionary_material_fails(self):
        # Every material registry entry must be an object.
        self.manifest["materials"] = ["invalid"]

        result = self.validate()

        self.assertEqual(result.status, "failed")
        self.assertIn("must be a dictionary", result.message)

    def test_missing_material_id_fails(self):
        # Material records need stable identifiers.
        self.manifest["materials"] = [
            {
                "textureBindings": {},
            }
        ]

        result = self.validate()

        self.assertEqual(result.status, "failed")
        self.assertIn("materialId", result.message)

    def test_duplicate_material_ids_fail(self):
        # Duplicate material IDs make reference reporting ambiguous.
        material = {
            "materialId": "MAT_001",
            "textureBindings": {},
        }

        self.manifest["materials"] = [
            copy.deepcopy(material),
            copy.deepcopy(material),
        ]

        result = self.validate()

        self.assertEqual(result.status, "failed")
        self.assertIn("duplicate materialId", result.message)

    def test_non_dictionary_texture_bindings_fail(self):
        # Texture channel bindings must be stored in a dictionary.
        self.manifest["materials"] = [
            {
                "materialId": "MAT_001",
                "textureBindings": [],
            }
        ]

        result = self.validate()

        self.assertEqual(result.status, "failed")
        self.assertIn("textureBindings must be a dictionary", result.message)

    def test_empty_texture_binding_channel_fails(self):
        # Reject an empty material texture channel.
        self.manifest["materials"] = [
            {
                "materialId": "MAT_001",
                "textureBindings": {
                    "": "TEX_001",
                },
            }
        ]

        result = self.validate()

        self.assertEqual(result.status, "failed")
        self.assertIn("invalid texture channel", result.message)

    def test_non_string_texture_binding_fails(self):
        # Binding values must be texture ID strings.
        self.manifest["materials"] = [
            {
                "materialId": "MAT_001",
                "textureBindings": {
                    "baseColor": 123,
                },
            }
        ]

        result = self.validate()

        self.assertEqual(result.status, "failed")
        self.assertIn("non-empty texture ID", result.message)

    def test_empty_texture_binding_id_fails(self):
        # Reject empty texture references.
        self.manifest["materials"] = [
            {
                "materialId": "MAT_001",
                "textureBindings": {
                    "baseColor": " ",
                },
            }
        ]

        result = self.validate()

        self.assertEqual(result.status, "failed")

    def test_unknown_material_texture_reference_fails(self):
        # Reject material bindings to unregistered textures.
        self.manifest["materials"] = [
            {
                "materialId": "MAT_001",
                "textureBindings": {
                    "baseColor": "TEX_UNKNOWN",
                },
            }
        ]

        result = self.validate()

        self.assertEqual(result.status, "failed")
        self.assertIn("unregistered texture", result.message)

    def test_valid_material_texture_reference_passes(self):
        # A material may reference a registered texture.
        self.manifest["materials"] = [
            {
                "materialId": "MAT_001",
                "textureBindings": {
                    "baseColor": "TEX_001",
                },
            }
        ]

        result = self.validate()

        self.assertEqual(result.status, "passed")

    def test_non_dictionary_asset_versioning_fails(self):
        # Version history must be stored in a dictionary.
        self.manifest["assetVersioning"] = []

        result = self.validate()

        self.assertEqual(result.status, "failed")
        self.assertIn("assetVersioning must be a dictionary", result.message)

    def test_non_list_versions_fails(self):
        # Version history must use a list.
        self.manifest["assetVersioning"]["versions"] = {}

        result = self.validate()

        self.assertEqual(result.status, "failed")
        self.assertIn("versions must be a list", result.message)

    def test_non_dictionary_version_fails(self):
        # Every version entry must be an object.
        self.manifest["assetVersioning"]["versions"] = ["invalid"]

        result = self.validate()

        self.assertEqual(result.status, "failed")
        self.assertIn("must be a dictionary", result.message)

    def test_missing_version_id_fails(self):
        # Version snapshots require a stable version identifier.
        self.manifest["assetVersioning"]["versions"] = [
            {
                "snapshot": {
                    "textureIds": [],
                },
            }
        ]

        result = self.validate()

        self.assertEqual(result.status, "failed")
        self.assertIn("versionId", result.message)

    def test_non_dictionary_snapshot_fails(self):
        # A supplied snapshot must be an object.
        self.manifest["assetVersioning"]["versions"] = [
            {
                "versionId": "VER_001",
                "snapshot": [],
            }
        ]

        result = self.validate()

        self.assertEqual(result.status, "failed")
        self.assertIn("snapshot must be a dictionary", result.message)

    def test_non_list_snapshot_texture_ids_fail(self):
        # Snapshot texture references must be stored in a list.
        self.manifest["assetVersioning"]["versions"] = [
            {
                "versionId": "VER_001",
                "snapshot": {
                    "textureIds": {},
                },
            }
        ]

        result = self.validate()

        self.assertEqual(result.status, "failed")
        self.assertIn("textureIds must be a list", result.message)

    def test_empty_snapshot_texture_id_fails(self):
        # Reject empty historical texture identifiers.
        self.manifest["assetVersioning"]["versions"] = [
            {
                "versionId": "VER_001",
                "snapshot": {
                    "textureIds": [" "],
                },
            }
        ]

        result = self.validate()

        self.assertEqual(result.status, "failed")

    def test_unknown_snapshot_texture_reference_fails(self):
        # Historical snapshots must resolve to registered textures.
        self.manifest["assetVersioning"]["versions"] = [
            {
                "versionId": "VER_001",
                "snapshot": {
                    "textureIds": ["TEX_UNKNOWN"],
                },
            }
        ]

        result = self.validate()

        self.assertEqual(result.status, "failed")
        self.assertIn("unregistered texture", result.message)

    def test_valid_snapshot_texture_reference_passes(self):
        # A historical snapshot may reference a registered texture.
        self.manifest["assetVersioning"]["versions"] = [
            {
                "versionId": "VER_001",
                "snapshot": {
                    "textureIds": ["TEX_001"],
                },
            }
        ]

        result = self.validate()

        self.assertEqual(result.status, "passed")

    def test_non_dictionary_context_fails(self):
        # Reject an invalid validation context root.
        result = self.validate([])

        self.assertEqual(result.status, "failed")

    def test_missing_manifest_context_fails(self):
        # Require a manifest in the validation context.
        result = self.validate({})

        self.assertEqual(result.status, "failed")
        self.assertIn("missing 'manifest'", result.message)

    def test_non_dictionary_manifest_fails(self):
        # Reject an invalid manifest root.
        result = self.validate({"manifest": []})

        self.assertEqual(result.status, "failed")

    def test_validation_does_not_modify_manifest(self):
        # Preserve the manifest before executing validation.
        original = copy.deepcopy(self.manifest)

        self.validate()

        # Verify that validation is read-only.
        self.assertEqual(self.manifest, original)

    def test_material_without_texture_bindings_is_valid(self):
        # A material may exist before texture bindings are assigned.
        self.manifest["materials"] = [
            {
                "materialId": "MAT_001",
            }
        ]

        result = self.validate()

        self.assertEqual(result.status, "passed")


class TestTextureMetadataValidation(unittest.TestCase):

    def setUp(self):
        # Create the rule matching Textures.json.
        self.rule = ValidationRule(
            rule_id="TEX_METADATA_VALID",
            category="textures",
            validator="ValidateTextureMetadata",
            severity="error",
            enabled=True,
            parameters={},
        )

        # Create a representative texture manifest.
        self.manifest = make_manifest()

        # Supply the manifest through the validation context.
        self.context = {
            "manifest": self.manifest,
        }

    def validate(self, context=None):
        # Execute the optional texture metadata handler.
        return validate_texture_metadata(
            None,
            self.rule,
            self.context if context is None else context,
        )

    def test_missing_texture_section_is_skipped(self):
        # A manifest without textures has no metadata to validate.
        result = self.validate({"manifest": {}})

        self.assertEqual(result.status, "skipped")

    def test_empty_texture_registry_is_skipped(self):
        # An empty registry has no metadata to validate.
        self.manifest["textures"] = []

        result = self.validate()

        self.assertEqual(result.status, "skipped")

    def test_absent_optional_metadata_is_skipped(self):
        # Texture records require only textureId.
        self.manifest["textures"] = [
            {
                "textureId": "TEX_001",
            }
        ]

        result = self.validate()

        self.assertEqual(result.status, "skipped")

    def test_valid_optional_metadata_passes(self):
        # Validate the representative optional texture fields.
        result = self.validate()

        self.assertEqual(result.status, "passed")
        self.assertIn("1 texture record(s)", result.message)

    def test_empty_asset_name_fails(self):
        # A supplied asset name must be non-empty.
        self.manifest["textures"][0]["assetName"] = " "

        result = self.validate()

        self.assertEqual(result.status, "failed")
        self.assertIn("assetName", result.message)

    def test_empty_channel_fails(self):
        # A supplied channel name must be non-empty.
        self.manifest["textures"][0]["channel"] = ""

        result = self.validate()

        self.assertEqual(result.status, "failed")
        self.assertIn("channel", result.message)

    def test_empty_path_fails(self):
        # A supplied texture path must be non-empty.
        self.manifest["textures"][0]["path"] = ""

        result = self.validate()

        self.assertEqual(result.status, "failed")
        self.assertIn("path", result.message)

    def test_empty_format_fails(self):
        # A supplied texture format must be non-empty.
        self.manifest["textures"][0]["format"] = ""

        result = self.validate()

        self.assertEqual(result.status, "failed")
        self.assertIn("format", result.message)

    def test_empty_color_space_fails(self):
        # A supplied color space must be non-empty.
        self.manifest["textures"][0]["colorSpace"] = ""

        result = self.validate()

        self.assertEqual(result.status, "failed")
        self.assertIn("colorSpace", result.message)

    def test_non_list_resolution_fails(self):
        # Resolution must use the established two-value list shape.
        self.manifest["textures"][0]["resolution"] = "2048x2048"

        result = self.validate()

        self.assertEqual(result.status, "failed")
        self.assertIn("resolution must be a list", result.message)

    def test_resolution_with_wrong_length_fails(self):
        # Resolution must contain exactly width and height.
        self.manifest["textures"][0]["resolution"] = [2048]

        result = self.validate()

        self.assertEqual(result.status, "failed")
        self.assertIn("width and height", result.message)

    def test_boolean_resolution_dimension_fails(self):
        # Python booleans must not be accepted as integer dimensions.
        self.manifest["textures"][0]["resolution"] = [True, 2048]

        result = self.validate()

        self.assertEqual(result.status, "failed")
        self.assertIn("width must be an integer", result.message)

    def test_zero_resolution_dimension_fails(self):
        # Texture dimensions must be greater than zero.
        self.manifest["textures"][0]["resolution"] = [0, 2048]

        result = self.validate()

        self.assertEqual(result.status, "failed")
        self.assertIn("greater than zero", result.message)

    def test_negative_resolution_dimension_fails(self):
        # Negative texture dimensions are invalid.
        self.manifest["textures"][0]["resolution"] = [2048, -1]

        result = self.validate()

        self.assertEqual(result.status, "failed")
        self.assertIn("greater than zero", result.message)

    def test_non_dictionary_texture_record_fails(self):
        # Every metadata record must be an object.
        self.manifest["textures"] = ["invalid"]

        result = self.validate()

        self.assertEqual(result.status, "failed")
        self.assertIn("must be a dictionary", result.message)

    def test_non_list_texture_registry_fails(self):
        # Reject an invalid texture registry container.
        self.manifest["textures"] = {}

        result = self.validate()

        self.assertEqual(result.status, "failed")
        self.assertIn("textures must be a list", result.message)


class TestTextureValidationHandlerRegistration(unittest.TestCase):

    def test_registers_both_texture_handlers(self):
        # Register the handlers through the validation service.
        service = FakeValidationService()

        register_texture_validation_handlers(service)

        self.assertEqual(
            sorted(service.handlers.keys()),
            [
                "ValidateTextureManifestConsistency",
                "ValidateTextureMetadata",
            ],
        )

        self.assertIs(
            service.handlers["ValidateTextureManifestConsistency"],
            validate_texture_manifest_consistency,
        )

        self.assertIs(
            service.handlers["ValidateTextureMetadata"],
            validate_texture_metadata,
        )

    def test_rejects_none_service(self):
        # Reject a missing service integration point.
        with self.assertRaises(TypeError):
            register_texture_validation_handlers(None)

    def test_rejects_service_without_register_handler(self):
        # Require the service registration interface.
        with self.assertRaises(TypeError):
            register_texture_validation_handlers(object())

    def test_propagates_duplicate_handler_registration(self):
        # Preserve the service's duplicate-registration behavior.
        service = FakeValidationService()

        register_texture_validation_handlers(service)

        with self.assertRaises(ValueError):
            register_texture_validation_handlers(service)


if __name__ == "__main__":
    unittest.main()
