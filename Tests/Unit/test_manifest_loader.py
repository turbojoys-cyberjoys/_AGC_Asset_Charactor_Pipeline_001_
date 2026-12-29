
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from ManifestLoader import (
    load_and_validate_manifest,
    ManifestValidationError,
)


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
                "role": "SourceMesh",
                "path": "02_Source/Warrior.fbx",
                "format": "FBX",
            },
            {
                "fileId": "SRC_002",
                "role": "SourceAnimation",
                "path": "05_Animation/Warrior_Idle.fbx",
                "format": "FBX",
            },
        ],
        "geometry": {
            "meshes": [
                {
                    "meshId": "MSH_Body",
                    "sourceFileId": "SRC_001",
                }
            ]
        },
        "rig": {
            "skeletons": [
                {
                    "skeletonId": "SKL_Humanoid_2",
                    "sourceFileId": "SRC_002",
                }
            ],
            "meshBindings": [
                {
                    "meshId": "MSH_Body",
                    "skeletonId": "SKL_Humanoid_2",
                }
            ],
        },
        "animations": [
            {
                "animationId": "AN_Idle",
                "skeletonId": "SKL_Humanoid_2",
                "sourceFileId": "SRC_002",
            }
        ],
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


class ManifestLoaderTests(unittest.TestCase):

    @patch("ManifestLoader.load_manifest")
    def test_valid_manifest_is_returned(self, mock_load):
        manifest = make_valid_manifest()
        mock_load.return_value = manifest

        result = load_and_validate_manifest("test_manifest.json")

        self.assertIs(result, manifest)
        mock_load.assert_called_once_with("test_manifest.json")

    @patch("ManifestLoader.load_manifest")
    def test_invalid_manifest_raises_validation_error(self, mock_load):
        manifest = make_valid_manifest()
        manifest["identity"]["assetId"] = ""

        mock_load.return_value = manifest

        with self.assertRaises(ManifestValidationError) as context:
            load_and_validate_manifest("test_manifest.json")

        self.assertIn(
            "identity.assetId must be a non-empty string.",
            context.exception.errors,
        )

    @patch("ManifestLoader.load_manifest")
    def test_all_structural_errors_are_preserved(self, mock_load):
        manifest = make_valid_manifest()
        manifest["identity"]["assetId"] = ""
        manifest["files"].append({
            "fileId": "SRC_003"
        })

        mock_load.return_value = manifest

        with self.assertRaises(ManifestValidationError) as context:
            load_and_validate_manifest("test_manifest.json")

        errors = context.exception.errors

        self.assertIn(
            "identity.assetId must be a non-empty string.",
            errors,
        )

        self.assertIn(
            "files[2].role must be a non-empty string.",
            errors,
        )

        self.assertIn(
            "files[2].path must be a non-empty string.",
            errors,
        )

    @patch("ManifestLoader.load_manifest")
    def test_reference_errors_are_reported(self, mock_load):
        manifest = make_valid_manifest()
        manifest["geometry"]["meshes"][0]["sourceFileId"] = "SRC_MISSING"

        mock_load.return_value = manifest

        with self.assertRaises(ManifestValidationError) as context:
            load_and_validate_manifest("test_manifest.json")

        self.assertIn(
            "geometry.meshes[0].sourceFileId references unknown ID "
            "'SRC_MISSING'.",
            context.exception.errors,
        )

    @patch("ManifestLoader.load_manifest")
    def test_structural_and_reference_errors_are_combined(self, mock_load):
        manifest = make_valid_manifest()

        manifest["identity"]["assetId"] = ""
        manifest["geometry"]["meshes"][0]["sourceFileId"] = "SRC_MISSING"

        mock_load.return_value = manifest

        with self.assertRaises(ManifestValidationError) as context:
            load_and_validate_manifest("test_manifest.json")

        errors = context.exception.errors

        self.assertIn(
            "identity.assetId must be a non-empty string.",
            errors,
        )

        self.assertIn(
            "geometry.meshes[0].sourceFileId references unknown ID "
            "'SRC_MISSING'.",
            errors,
        )

    @patch("ManifestLoader.load_manifest")
    def test_loading_errors_are_propagated(self, mock_load):
        expected_error = FileNotFoundError("Manifest not found")
        mock_load.side_effect = expected_error

        with self.assertRaises(FileNotFoundError) as context:
            load_and_validate_manifest("missing_manifest.json")

        self.assertIs(context.exception, expected_error)

    @patch("ManifestLoader.validate_manifest_files")
    @patch("ManifestLoader.load_manifest")
    def test_physical_validation_is_skipped_without_asset_root(
        self,
        mock_load,
        mock_file_validator,
    ):
        manifest = make_valid_manifest()
        mock_load.return_value = manifest

        result = load_and_validate_manifest("test_manifest.json")

        self.assertIs(result, manifest)
        mock_file_validator.assert_not_called()

    @patch("ManifestLoader.load_manifest")
    def test_physical_validation_passes_when_files_exist(self, mock_load):
        manifest = make_valid_manifest()
        mock_load.return_value = manifest

        with tempfile.TemporaryDirectory() as temp_dir:
            asset_root = Path(temp_dir)

            for relative_path in (
                "02_Source/Warrior.fbx",
                "05_Animation/Warrior_Idle.fbx",
            ):
                file_path = asset_root / relative_path
                file_path.parent.mkdir(parents=True, exist_ok=True)
                file_path.write_text("test", encoding="utf-8")

            result = load_and_validate_manifest(
                "test_manifest.json",
                asset_root=asset_root,
            )

        self.assertIs(result, manifest)

    @patch("ManifestLoader.load_manifest")
    def test_missing_physical_file_raises_validation_error(self, mock_load):
        manifest = make_valid_manifest()
        mock_load.return_value = manifest

        with tempfile.TemporaryDirectory() as temp_dir:
            asset_root = Path(temp_dir)

            # Create the mesh file, but leave the animation file missing.
            mesh_file = asset_root / "02_Source/Warrior.fbx"
            mesh_file.parent.mkdir(parents=True, exist_ok=True)
            mesh_file.write_text("test", encoding="utf-8")

            with self.assertRaises(ManifestValidationError) as context:
                load_and_validate_manifest(
                    "test_manifest.json",
                    asset_root=asset_root,
                )

        self.assertTrue(
            any(
                "SRC_002" in error and "does not exist" in error
                for error in context.exception.errors
            )
        )


if __name__ == "__main__":
    unittest.main(verbosity=2)
