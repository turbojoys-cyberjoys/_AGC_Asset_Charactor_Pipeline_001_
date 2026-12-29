
import json
import tempfile
import unittest
from pathlib import Path

from ManifestIO import load_manifest, ManifestLoadError
from ManifestLoader import (
    ManifestValidationError,
    load_and_validate_manifest,
    validate_manifest_report,
)

from ManifestValidator import validate_manifest


class TestManifestLoaderEdgeCases(unittest.TestCase):

    def test_missing_manifest_file_raises_load_error(self):
        # Verify that ManifestIO wraps missing-file errors.
        with tempfile.TemporaryDirectory() as temp_dir:
            manifest_path = Path(temp_dir) / "MissingManifest.json"

            with self.assertRaises(ManifestLoadError) as context:
                load_manifest(manifest_path)

            self.assertIn("does not exist", str(context.exception))

    def test_invalid_json_raises_load_error(self):
        # Verify that invalid JSON is reported as a manifest loading error.
        with tempfile.TemporaryDirectory() as temp_dir:
            manifest_path = Path(temp_dir) / "CharacterManifest.json"
            manifest_path.write_text(
                '{"metadata": invalid json}',
                encoding="utf-8",
            )

            with self.assertRaises(ManifestLoadError) as context:
                load_manifest(manifest_path)

            self.assertIn("Invalid JSON", str(context.exception))

    def test_empty_manifest_file_raises_load_error(self):
        # Verify that an empty file is treated as invalid JSON.
        with tempfile.TemporaryDirectory() as temp_dir:
            manifest_path = Path(temp_dir) / "CharacterManifest.json"
            manifest_path.write_text("", encoding="utf-8")

            with self.assertRaises(ManifestLoadError) as context:
                load_manifest(manifest_path)

            self.assertIn("Invalid JSON", str(context.exception))

    def test_load_and_validate_propagates_missing_file_error(self):
        # Verify that ManifestLoader preserves the ManifestIO exception.
        with tempfile.TemporaryDirectory() as temp_dir:
            manifest_path = Path(temp_dir) / "MissingManifest.json"

            with self.assertRaises(ManifestLoadError) as context:
                load_and_validate_manifest(manifest_path)

            self.assertIn("does not exist", str(context.exception))

    def test_load_and_validate_propagates_json_decode_error(self):
        # Verify that invalid JSON fails before manifest validation begins.
        with tempfile.TemporaryDirectory() as temp_dir:
            manifest_path = Path(temp_dir) / "CharacterManifest.json"
            manifest_path.write_text(
                '{"identity": ',
                encoding="utf-8",
            )

            with self.assertRaises(ManifestLoadError) as context:
                load_and_validate_manifest(manifest_path)

            self.assertIn("Invalid JSON", str(context.exception))

    def test_validation_report_does_not_raise_for_invalid_manifest(self):
        # Verify that an empty manifest produces validation issues.
        report = validate_manifest_report({})

        self.assertFalse(report.is_valid)
        self.assertGreater(len(report.errors), 0)

    def test_load_and_validate_raises_validation_error_for_invalid_structure(self):
        # Verify that valid JSON with an invalid structure reaches manifest validation.
        with tempfile.TemporaryDirectory() as temp_dir:
            manifest_path = Path(temp_dir) / "CharacterManifest.json"
            manifest_path.write_text(
                json.dumps({}),
                encoding="utf-8",
            )

            with self.assertRaises(ManifestValidationError) as context:
                load_and_validate_manifest(manifest_path)

            self.assertIsNotNone(context.exception.report)
            self.assertGreater(len(context.exception.errors), 0)


    def test_non_object_manifest_root_is_rejected(self):
        # Verify that a list cannot be used as a manifest root.
        errors = validate_manifest([])

        self.assertTrue(errors)
        self.assertIn("Manifest root must be a JSON object.", errors)

    def test_validation_report_handles_non_object_root(self):
        # Verify that report generation stops safely for a non-object root.
        report = validate_manifest_report([])

        self.assertFalse(report.is_valid)
        self.assertTrue(
            any("Manifest root must be a JSON object." in error
                for error in report.errors)
        )


    def test_load_and_validate_rejects_json_array_root(self):
        # Verify that ManifestIO rejects a JSON array before validation.
        with tempfile.TemporaryDirectory() as temp_dir:
            manifest_path = Path(temp_dir) / "CharacterManifest.json"
            manifest_path.write_text("[]", encoding="utf-8")

            with self.assertRaises(ManifestLoadError) as context:
                load_and_validate_manifest(manifest_path)

            self.assertIn(
                "Manifest root must be a JSON object",
                str(context.exception),
            )



if __name__ == "__main__":
    unittest.main()
