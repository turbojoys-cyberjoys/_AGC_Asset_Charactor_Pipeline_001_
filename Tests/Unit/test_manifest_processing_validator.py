
import unittest

from ManifestProcessingValidator import validate_manifest_processing
from ManifestLoader import validate_manifest_report


def make_processing(processing_id="PROC_001"):
    return {
        "processingId": processing_id,
        "processor": "GeometryProcessor",
        "operation": "MeshOptimization",
        "status": "Completed",
        "startedAt": "2026-12-25T09:00:00Z",
        "completedAt": "2026-12-25T09:05:00Z",
        "inputFileIds": ["SRC_001"],
        "outputFileIds": ["SRC_002"],
        "parameters": {
            "removeUnusedVertices": True,
        },
    }


def make_manifest(history=None):
    if history is None:
        history = [make_processing()]

    return {
        "files": [
            {"fileId": "SRC_001", "path": "02_Source/input.fbx"},
            {"fileId": "SRC_002", "path": "03_Working/output.fbx"},
        ],
        "production": {
            "processingHistory": history,
        },
    }


class TestManifestProcessingValidator(unittest.TestCase):

    def test_valid_processing_record(self):
        errors = validate_manifest_processing(make_manifest())
        self.assertEqual(errors, [])

    def test_missing_required_field_is_reported(self):
        processing = make_processing()
        del processing["processor"]

        errors = validate_manifest_processing(
            make_manifest([processing])
        )

        self.assertTrue(
            any("processor is required" in error for error in errors)
        )

    def test_invalid_start_timestamp_is_reported(self):
        processing = make_processing()
        processing["startedAt"] = "not-a-date"

        errors = validate_manifest_processing(
            make_manifest([processing])
        )

        self.assertTrue(
            any("startedAt must be a valid" in error for error in errors)
        )

    def test_completion_before_start_is_reported(self):
        processing = make_processing()
        processing["completedAt"] = "2026-12-25T08:00:00Z"

        errors = validate_manifest_processing(
            make_manifest([processing])
        )

        self.assertTrue(
            any(
                "must not be earlier than startedAt" in error
                for error in errors
            )
        )

    def test_unknown_input_file_id_is_reported(self):
        processing = make_processing()
        processing["inputFileIds"] = ["SRC_UNKNOWN"]

        errors = validate_manifest_processing(
            make_manifest([processing])
        )

        self.assertTrue(
            any(
                "unknown file ID 'SRC_UNKNOWN'" in error
                for error in errors
            )
        )

    def test_unknown_output_file_id_is_reported(self):
        processing = make_processing()
        processing["outputFileIds"] = ["SRC_UNKNOWN"]

        errors = validate_manifest_processing(
            make_manifest([processing])
        )

        self.assertTrue(
            any(
                "unknown file ID 'SRC_UNKNOWN'" in error
                for error in errors
            )
        )

    def test_duplicate_processing_ids_are_reported(self):
        errors = validate_manifest_processing(
            make_manifest([
                make_processing("PROC_001"),
                make_processing("PROC_001"),
            ])
        )

        self.assertTrue(
            any("Duplicate processingId" in error for error in errors)
        )

    def test_invalid_parameters_type_is_reported(self):
        processing = make_processing()
        processing["parameters"] = ["invalid"]

        errors = validate_manifest_processing(
            make_manifest([processing])
        )

        self.assertTrue(
            any("parameters must be an object" in error for error in errors)
        )

    def test_failed_processing_can_have_no_output_files(self):
        processing = make_processing()
        processing["status"] = "Failed"
        processing["outputFileIds"] = []

        errors = validate_manifest_processing(
            make_manifest([processing])
        )

        self.assertEqual(errors, [])

    def test_loader_report_includes_processing_category(self):
        processing = make_processing()
        processing["outputFileIds"] = ["SRC_UNKNOWN"]

        report = validate_manifest_report(
            make_manifest([processing])
        )

        processing_issues = [
            issue
            for issue in report.issues
            if issue.category == "processing"
        ]

        self.assertTrue(processing_issues)
        self.assertFalse(report.is_valid)


if __name__ == "__main__":
    unittest.main()
