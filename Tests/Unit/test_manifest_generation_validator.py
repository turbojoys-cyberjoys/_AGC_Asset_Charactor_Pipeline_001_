
import unittest

from ManifestGenerationValidator import validate_manifest_generation
from ManifestLoader import validate_manifest_report


def make_generation(generation_id="GEN_001"):
    return {
        "generationId": generation_id,
        "provider": "ExampleProvider",
        "model": "ExampleModel",
        "status": "Completed",
        "startedAt": "2026-12-25T09:00:00Z",
        "completedAt": "2026-12-25T09:05:00Z",
        "prompt": "Stylized fantasy warrior character",
        "referenceFileIds": ["REF_001"],
        "outputFileIds": ["SRC_001"],
        "parameters": {
            "seed": 12345,
        },
    }


def make_manifest(history=None):
    if history is None:
        history = [make_generation()]

    return {
        "files": [
            {"fileId": "REF_001", "path": "00_Reference/ref.png"},
            {"fileId": "SRC_001", "path": "02_Source/warrior.fbx"},
        ],
        "production": {
            "generationHistory": history,
        },
    }


class TestManifestGenerationValidator(unittest.TestCase):

    def test_valid_generation_record(self):
        errors = validate_manifest_generation(make_manifest())

        self.assertEqual(errors, [])

    def test_missing_required_field_is_reported(self):
        generation = make_generation()
        del generation["provider"]

        errors = validate_manifest_generation(
            make_manifest([generation])
        )

        self.assertTrue(
            any(
                "provider is required" in error
                for error in errors
            )
        )

    def test_invalid_start_timestamp_is_reported(self):
        generation = make_generation()
        generation["startedAt"] = "not-a-date"

        errors = validate_manifest_generation(
            make_manifest([generation])
        )

        self.assertTrue(
            any("startedAt must be a valid" in error for error in errors)
        )

    def test_completion_before_start_is_reported(self):
        generation = make_generation()
        generation["completedAt"] = "2026-12-25T08:00:00Z"

        errors = validate_manifest_generation(
            make_manifest([generation])
        )

        self.assertTrue(
            any("must not be earlier than startedAt" in error
                for error in errors)
        )

    def test_unknown_output_file_id_is_reported(self):
        generation = make_generation()
        generation["outputFileIds"] = ["SRC_UNKNOWN"]

        errors = validate_manifest_generation(
            make_manifest([generation])
        )

        self.assertTrue(
            any("unknown file ID 'SRC_UNKNOWN'" in error
                for error in errors)
        )

    def test_unknown_reference_file_id_is_reported(self):
        generation = make_generation()
        generation["referenceFileIds"] = ["REF_UNKNOWN"]

        errors = validate_manifest_generation(
            make_manifest([generation])
        )

        self.assertTrue(
            any("unknown file ID 'REF_UNKNOWN'" in error
                for error in errors)
        )

    def test_duplicate_generation_ids_are_reported(self):
        errors = validate_manifest_generation(
            make_manifest([
                make_generation("GEN_001"),
                make_generation("GEN_001"),
            ])
        )

        self.assertTrue(
            any("Duplicate generationId" in error for error in errors)
        )

    def test_invalid_parameters_type_is_reported(self):
        generation = make_generation()
        generation["parameters"] = ["invalid"]

        errors = validate_manifest_generation(
            make_manifest([generation])
        )

        self.assertTrue(
            any("parameters must be an object" in error
                for error in errors)
        )

    def test_failed_generation_can_have_no_output_files(self):
        generation = make_generation()
        generation["status"] = "Failed"
        generation["outputFileIds"] = []

        errors = validate_manifest_generation(
            make_manifest([generation])
        )

        self.assertEqual(errors, [])

    def test_loader_report_includes_generation_category(self):
        generation = make_generation()
        generation["outputFileIds"] = ["SRC_UNKNOWN"]

        report = validate_manifest_report(
            make_manifest([generation])
        )

        generation_issues = [
            issue
            for issue in report.issues
            if issue.category == "generation"
        ]

        self.assertTrue(generation_issues)
        self.assertFalse(report.is_valid)


if __name__ == "__main__":
    unittest.main()
