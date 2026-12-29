
import json
import tempfile
import unittest

from pathlib import Path

from ManifestLoader import (
    ManifestValidationError,
    load_and_validate_manifest,
    validate_manifest_report,
)


def make_manifest():
    """Build a complete, minimal character manifest for integration tests."""
    return {
        "metadata": {
            "manifestSchemaVersion": "1.0",
            "createdAt": "2026-12-25T08:00:00Z",
            "updatedAt": "2026-12-25T08:00:00Z",
            "pipelineVersion": "0.1.0",
        },
        "identity": {
            "assetId": "CHR_Warrior_001",
            "displayName": "Warrior",
            "assetType": "Character",
            "characterType": "Humanoid",
            "artStyle": "Stylized",
            "description": "Integration test character",
        },
        "profile": {},
        "assetVersioning": {
            "currentVersionId": "VER_001",
            "versions": [
                {
                    "versionId": "VER_001",
                    "parentVersionId": None,
                    "createdAt": "2026-12-25T08:00:00Z",
                    "changeType": "Initial",
                    "description": "Initial character version",
                    "snapshot": {
                        "fileIds": ["SRC_001"],
                        "meshIds": ["MSH_001"],
                        "skeletonIds": ["SKL_001"],
                        "animationIds": [],
                        "materialIds": [],
                        "textureIds": [],
                    },
                }
            ],
        },
        "files": [
            {
                "fileId": "SRC_001",
                "role": "SourceModel",
                "path": "02_Source/character.fbx",
                "format": "FBX",
            }
        ],
        "geometry": {
            "meshes": [
                {
                    "meshId": "MSH_001",
                    "sourceFileId": "SRC_001",
                }
            ]
        },
        "rig": {
            "skeletons": [
                {
                    "skeletonId": "SKL_001",
                    "sourceFileId": "SRC_001",
                }
            ],
            "meshBindings": [
                {
                    "meshId": "MSH_001",
                    "skeletonId": "SKL_001",
                }
            ],
        },
        "animations": [],
        "materials": [],
        "textures": [],
        "targets": {},
        "exports": [],
        "production": {
            "status": "InProgress",
            "currentStage": "Geometry",
            "generationHistory": [],
            "processingHistory": [],
            "validationHistory": [],
            "approvalHistory": [],
        },
    }


def make_processing_record():
    return {
        "processingId": "PROC_001",
        "processor": "GeometryProcessor",
        "operation": "MeshOptimization",
        "status": "Completed",
        "startedAt": "2026-12-25T09:00:00Z",
        "completedAt": "2026-12-25T09:05:00Z",
        "inputFileIds": ["SRC_001"],
        "outputFileIds": ["SRC_001"],
        "parameters": {},
    }


def make_approval_record():
    return {
        "approvalId": "APR_001",
        "stage": "Rigging",
        "decision": "Approved",
        "reviewer": "Artist_001",
        "timestamp": "2026-12-25T10:00:00Z",
        "targetVersionId": "VER_001",
        "comments": "Rigging approved.",
    }


def write_manifest(asset_root, manifest):
    """Write the manifest and create its expected source file."""
    asset_root = Path(asset_root)

    source_file = asset_root / "02_Source" / "character.fbx"
    source_file.parent.mkdir(parents=True, exist_ok=True)
    source_file.write_bytes(b"integration test placeholder")

    manifest_path = asset_root / "CharacterManifest.json"

    with manifest_path.open("w", encoding="utf-8") as file:
        json.dump(manifest, file, indent=4)

    return manifest_path


class TestManifestIntegration(unittest.TestCase):

    def test_complete_manifest_passes_all_validation_stages(self):
        manifest = make_manifest()

        report = validate_manifest_report(manifest)

        self.assertTrue(
            report.is_valid,
            msg="\n".join(report.errors),
        )
        self.assertEqual(report.errors, [])

    def test_multiple_independent_errors_are_collected(self):
        manifest = make_manifest()

        # Introduce an invalid processing file reference.
        manifest["production"]["processingHistory"] = [
            make_processing_record()
        ]
        manifest["production"]["processingHistory"][0][
            "inputFileIds"
        ] = ["SRC_UNKNOWN"]

        # Introduce an invalid approval version reference.
        manifest["production"]["approvalHistory"] = [
            make_approval_record()
        ]
        manifest["production"]["approvalHistory"][0][
            "targetVersionId"
        ] = "VER_UNKNOWN"

        report = validate_manifest_report(manifest)

        self.assertFalse(report.is_valid)

        categories = {
            issue.category
            for issue in report.issues
        }

        self.assertIn("processing", categories)
        self.assertIn("approval", categories)

        self.assertTrue(
            any("SRC_UNKNOWN" in error for error in report.errors)
        )
        self.assertTrue(
            any("VER_UNKNOWN" in error for error in report.errors)
        )

    def test_structural_and_history_errors_are_collected_together(self):
        manifest = make_manifest()

        # Introduce a structural identity error.
        manifest["identity"]["displayName"] = ""

        # Introduce a specialized processing history error.
        manifest["production"]["processingHistory"] = [
            make_processing_record()
        ]
        manifest["production"]["processingHistory"][0][
            "processor"
        ] = ""

        report = validate_manifest_report(manifest)

        self.assertFalse(report.is_valid)

        categories = {
            issue.category
            for issue in report.issues
        }

        self.assertIn("structure", categories)
        self.assertIn("processing", categories)

    def test_physical_file_validation_passes_for_existing_files(self):
        manifest = make_manifest()

        with tempfile.TemporaryDirectory() as temp_dir:
            asset_root = Path(temp_dir)

            # Create the physical file referenced by the manifest.
            source_file = asset_root / "02_Source" / "character.fbx"
            source_file.parent.mkdir(parents=True, exist_ok=True)
            source_file.write_bytes(b"integration test placeholder")

            report = validate_manifest_report(
                manifest,
                asset_root=asset_root,
            )

            self.assertTrue(
                report.is_valid,
                msg="\n".join(report.errors),
            )

    def test_physical_file_validation_reports_missing_files(self):
        manifest = make_manifest()

        with tempfile.TemporaryDirectory() as temp_dir:
            # The asset root exists, but the referenced source file does not.
            report = validate_manifest_report(
                manifest,
                asset_root=temp_dir,
            )

            self.assertFalse(report.is_valid)

            file_issues = [
                issue
                for issue in report.issues
                if issue.category == "file"
            ]

            self.assertTrue(file_issues)

    def test_load_and_validate_manifest_loads_valid_asset(self):
        manifest = make_manifest()

        with tempfile.TemporaryDirectory() as temp_dir:
            asset_root = Path(temp_dir)
            manifest_path = write_manifest(asset_root, manifest)

            # Load the JSON and validate both its structure and physical files.
            loaded_manifest = load_and_validate_manifest(
                manifest_path,
                asset_root=asset_root,
            )

            self.assertEqual(
                loaded_manifest["identity"]["assetId"],
                "CHR_Warrior_001",
            )

    def test_invalid_manifest_error_contains_validation_report(self):
        manifest = make_manifest()

        # Introduce a reference error that the processing validator catches.
        manifest["production"]["processingHistory"] = [
            make_processing_record()
        ]
        manifest["production"]["processingHistory"][0][
            "outputFileIds"
        ] = ["SRC_UNKNOWN"]

        with tempfile.TemporaryDirectory() as temp_dir:
            asset_root = Path(temp_dir)
            manifest_path = write_manifest(asset_root, manifest)

            # Loading an invalid manifest should raise an exception
            # while preserving the complete validation report.
            with self.assertRaises(ManifestValidationError) as context:
                load_and_validate_manifest(
                    manifest_path,
                    asset_root=asset_root,
                )

            exception = context.exception

            self.assertIsNotNone(exception.report)
            self.assertFalse(exception.report.is_valid)
            self.assertTrue(exception.errors)

    def test_export_validation_errors_are_added_to_report(self):
        manifest = make_manifest()

        # Keep the collection structurally valid but introduce an invalid record.
        manifest["exports"] = [
            {
                "exportId": "EXP_BAD",
            }
        ]

        # Run the complete manifest validation pipeline.
        report = validate_manifest_report(manifest)

        self.assertFalse(report.is_valid)

        # Confirm the export validator contributes its own category.
        export_issues = [
            issue
            for issue in report.issues
            if issue.category == "export"
        ]

        self.assertTrue(export_issues)

        # Confirm the missing engine field is reported.
        self.assertTrue(
            any(
                "exports[0].engine" in issue.message
                for issue in export_issues
            )
        )

    def test_load_and_validate_rejects_invalid_export_history(self):
        manifest = make_manifest()

        # Keep the collection structurally valid but introduce an invalid record.
        manifest["exports"] = [
            {
                "exportId": "EXP_BAD",
            }
        ]

        with tempfile.TemporaryDirectory() as temp_dir:
            asset_root = Path(temp_dir)
            manifest_path = write_manifest(asset_root, manifest)

            # Loading an invalid export history must raise an exception.
            with self.assertRaises(ManifestValidationError) as context:
                load_and_validate_manifest(
                    manifest_path,
                    asset_root=asset_root,
                )

            exception = context.exception

            # Confirm the complete validation report is preserved.
            self.assertIsNotNone(exception.report)
            self.assertFalse(exception.report.is_valid)

            # Confirm the export validation error reaches the exception.
            self.assertTrue(
                any(
                    "exports[0].engine" in error
                    for error in exception.errors
                )
            )

            # Confirm the export category is present in the report.
            export_issues = [
                issue
                for issue in exception.report.issues
                if issue.category == "export"
            ]

            self.assertTrue(export_issues)


if __name__ == "__main__":
    unittest.main()
