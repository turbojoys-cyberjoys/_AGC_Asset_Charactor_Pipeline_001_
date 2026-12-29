
import unittest

from ManifestValidator import validate_manifest


def make_valid_manifest():
    return {
        "metadata": {
            "manifestSchemaVersion": "1.0.0"
        },
        "identity": {
            "assetId": "CHR_Warrior_001",
            "displayName": "Warrior",
            "assetType": "Character",
            "characterType": "Humanoid",
            "artStyle": "Stylized",
        },
        "profile": {},
        "assetVersioning": {},
        "files": [
            {
                "fileId": "SRC_001",
                "role": "ReferenceImage",
                "path": "00_Reference/Warrior.png",
                "format": "PNG",
            }
        ],
        "geometry": {},
        "rig": {},
        "animations": [],
        "materials": [],
        "textures": [],
        "targets": {},
        "exports": [],
        "production": {
            "status": "InProgress",
            "currentStage": "Generation",
            "generationHistory": [],
            "processingHistory": [],
            "validationHistory": [],
            "approvalHistory": [],
        },
    }


class ManifestValidatorTests(unittest.TestCase):

    def test_valid_manifest_has_no_errors(self):
        self.assertEqual(
            validate_manifest(make_valid_manifest()),
            [],
        )

    def test_non_object_root_is_rejected(self):
        self.assertEqual(
            validate_manifest([]),
            ["Manifest root must be a JSON object."],
        )

    def test_missing_top_level_section_is_reported(self):
        manifest = make_valid_manifest()
        del manifest["geometry"]

        errors = validate_manifest(manifest)

        self.assertIn(
            "Missing required top-level section: 'geometry'.",
            errors,
        )

    def test_wrong_top_level_type_is_reported(self):
        manifest = make_valid_manifest()
        manifest["files"] = {}

        errors = validate_manifest(manifest)

        self.assertIn(
            "Section 'files' must be a list.",
            errors,
        )

    def test_required_identity_field_is_reported(self):
        manifest = make_valid_manifest()
        manifest["identity"]["assetId"] = ""

        errors = validate_manifest(manifest)

        self.assertIn(
            "identity.assetId must be a non-empty string.",
            errors,
        )

    def test_duplicate_file_ids_are_reported(self):
        manifest = make_valid_manifest()
        manifest["files"].append(
            dict(manifest["files"][0])
        )

        errors = validate_manifest(manifest)

        self.assertIn(
            "Duplicate fileId 'SRC_001' in files.",
            errors,
        )

    def test_incomplete_file_record_is_reported(self):
        manifest = make_valid_manifest()
        manifest["files"].append({
            "fileId": "SRC_002"
        })

        errors = validate_manifest(manifest)

        self.assertIn(
            "files[1].role must be a non-empty string.",
            errors,
        )

        self.assertIn(
            "files[1].path must be a non-empty string.",
            errors,
        )

        self.assertIn(
            "files[1].format must be a non-empty string.",
            errors,
        )

    def test_production_history_must_be_arrays_when_present(self):
        manifest = make_valid_manifest()
        manifest["production"]["validationHistory"] = {}

        errors = validate_manifest(manifest)

        self.assertIn(
            "production.validationHistory must be an array.",
            errors,
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
