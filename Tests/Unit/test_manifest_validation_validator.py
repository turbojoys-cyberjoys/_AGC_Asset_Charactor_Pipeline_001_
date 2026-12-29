
import unittest

from ManifestValidationValidator import validate_manifest_validation
from ManifestLoader import validate_manifest_report


def make_validation(validation_id="VAL_001"):
    return {
        "validationId": validation_id,
        "validator": "CharacterValidator",
        "status": "Failed",
        "startedAt": "2026-12-25T09:00:00Z",
        "completedAt": "2026-12-25T09:00:03Z",
        "targetVersionId": "VER_001",
        "targetFileIds": ["SRC_001"],
        "summary": {
            "total": 2,
            "passed": 1,
            "failed": 1,
            "warnings": 0,
        },
        "results": [
            {
                "ruleId": "RIG_001",
                "severity": "error",
                "status": "failed",
                "message": "Required spine bone is missing.",
            },
            {
                "ruleId": "GEO_001",
                "severity": "warning",
                "status": "passed",
                "message": "Mesh contains unused vertices.",
            },
        ],
    }


def make_manifest(history=None):
    if history is None:
        history = [make_validation()]

    return {
        "files": [
            {"fileId": "SRC_001", "path": "02_Source/character.fbx"},
        ],
        "assetVersioning": {
            "currentVersionId": "VER_001",
            "versions": [
                {
                    "versionId": "VER_001",
                    "parentVersionId": None,
                    "createdAt": "2026-12-25T08:00:00Z",
                    "changeType": "Initial",
                    "description": "Initial version",
                    "snapshot": {
                        "fileIds": ["SRC_001"],
                        "meshIds": [],
                        "skeletonIds": [],
                        "animationIds": [],
                        "materialIds": [],
                        "textureIds": [],
                    },
                }
            ],
        },
        "production": {
            "validationHistory": history,
        },
    }


class TestManifestValidationValidator(unittest.TestCase):

    def test_valid_validation_record(self):
        errors = validate_manifest_validation(make_manifest())
        self.assertEqual(errors, [])

    def test_missing_required_field_is_reported(self):
        validation = make_validation()
        del validation["validator"]

        errors = validate_manifest_validation(
            make_manifest([validation])
        )

        self.assertTrue(
            any("validator is required" in error for error in errors)
        )

    def test_invalid_start_timestamp_is_reported(self):
        validation = make_validation()
        validation["startedAt"] = "not-a-date"

        errors = validate_manifest_validation(
            make_manifest([validation])
        )

        self.assertTrue(
            any("startedAt must be a valid" in error for error in errors)
        )

    def test_completion_before_start_is_reported(self):
        validation = make_validation()
        validation["completedAt"] = "2026-12-25T08:00:00Z"

        errors = validate_manifest_validation(
            make_manifest([validation])
        )

        self.assertTrue(
            any("must not be earlier than startedAt" in error
                for error in errors)
        )

    def test_unknown_version_id_is_reported(self):
        validation = make_validation()
        validation["targetVersionId"] = "VER_UNKNOWN"

        errors = validate_manifest_validation(
            make_manifest([validation])
        )

        self.assertTrue(
            any("unknown version ID 'VER_UNKNOWN'" in error
                for error in errors)
        )

    def test_unknown_target_file_id_is_reported(self):
        validation = make_validation()
        validation["targetFileIds"] = ["SRC_UNKNOWN"]

        errors = validate_manifest_validation(
            make_manifest([validation])
        )

        self.assertTrue(
            any("unknown file ID 'SRC_UNKNOWN'" in error
                for error in errors)
        )

    def test_duplicate_validation_ids_are_reported(self):
        errors = validate_manifest_validation(
            make_manifest([
                make_validation("VAL_001"),
                make_validation("VAL_001"),
            ])
        )

        self.assertTrue(
            any("Duplicate validationId" in error for error in errors)
        )

    def test_invalid_result_severity_is_reported(self):
        validation = make_validation()
        validation["results"][0]["severity"] = "critical"

        errors = validate_manifest_validation(
            make_manifest([validation])
        )

        self.assertTrue(
            any("severity must be one of" in error for error in errors)
        )

    def test_invalid_result_status_is_reported(self):
        validation = make_validation()
        validation["results"][0]["status"] = "unknown"

        errors = validate_manifest_validation(
            make_manifest([validation])
        )

        self.assertTrue(
            any("status must be one of" in error for error in errors)
        )

    def test_summary_counts_must_match_results(self):
        validation = make_validation()
        validation["summary"]["failed"] = 0

        errors = validate_manifest_validation(
            make_manifest([validation])
        )

        self.assertTrue(
            any("counts must add up to total" in error for error in errors)
        )

    def test_summary_total_must_match_result_count(self):
        validation = make_validation()
        validation["summary"]["total"] = 3
        validation["summary"]["passed"] = 2

        errors = validate_manifest_validation(
            make_manifest([validation])
        )

        self.assertTrue(
            any("summary.total must match" in error for error in errors)
        )

    def test_empty_results_are_valid(self):
        validation = make_validation()
        validation["results"] = []
        validation["summary"] = {
            "total": 0,
            "passed": 0,
            "failed": 0,
            "warnings": 0,
        }

        errors = validate_manifest_validation(
            make_manifest([validation])
        )

        self.assertEqual(errors, [])

    def test_loader_report_includes_validation_category(self):
        validation = make_validation()
        validation["targetVersionId"] = "VER_UNKNOWN"

        report = validate_manifest_report(
            make_manifest([validation])
        )

        validation_issues = [
            issue
            for issue in report.issues
            if issue.category == "validation"
        ]

        self.assertTrue(validation_issues)
        self.assertFalse(report.is_valid)


if __name__ == "__main__":
    unittest.main()
