
import unittest

from ManifestApprovalValidator import validate_manifest_approval
from ManifestLoader import validate_manifest_report


def make_approval(approval_id="APR_001"):
    return {
        "approvalId": approval_id,
        "stage": "Rigging",
        "decision": "Rejected",
        "reviewer": "Artist_001",
        "timestamp": "2026-12-25T10:00:00Z",
        "targetVersionId": "VER_001",
        "comments": "The shoulder deformation needs improvement.",
    }


def make_manifest(history=None):
    if history is None:
        history = [make_approval()]

    return {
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
                        "fileIds": [],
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
            "approvalHistory": history,
        },
    }


class TestManifestApprovalValidator(unittest.TestCase):

    def test_valid_approval_record(self):
        errors = validate_manifest_approval(make_manifest())
        self.assertEqual(errors, [])

    def test_missing_required_field_is_reported(self):
        approval = make_approval()
        del approval["reviewer"]

        errors = validate_manifest_approval(
            make_manifest([approval])
        )

        self.assertTrue(
            any("reviewer is required" in error for error in errors)
        )

    def test_empty_required_string_is_reported(self):
        approval = make_approval()
        approval["reviewer"] = "  "

        errors = validate_manifest_approval(
            make_manifest([approval])
        )

        self.assertTrue(
            any("reviewer must be a non-empty string" in error
                for error in errors)
        )

    def test_invalid_stage_is_reported(self):
        approval = make_approval()
        approval["stage"] = "Lighting"

        errors = validate_manifest_approval(
            make_manifest([approval])
        )

        self.assertTrue(
            any("stage must be one of" in error for error in errors)
        )

    def test_invalid_decision_is_reported(self):
        approval = make_approval()
        approval["decision"] = "Maybe"

        errors = validate_manifest_approval(
            make_manifest([approval])
        )

        self.assertTrue(
            any("decision must be one of" in error for error in errors)
        )

    def test_invalid_timestamp_is_reported(self):
        approval = make_approval()
        approval["timestamp"] = "not-a-date"

        errors = validate_manifest_approval(
            make_manifest([approval])
        )

        self.assertTrue(
            any("timestamp must be a valid ISO 8601 timestamp" in error
                for error in errors)
        )

    def test_unknown_version_id_is_reported(self):
        approval = make_approval()
        approval["targetVersionId"] = "VER_UNKNOWN"

        errors = validate_manifest_approval(
            make_manifest([approval])
        )

        self.assertTrue(
            any("unknown version ID 'VER_UNKNOWN'" in error
                for error in errors)
        )

    def test_duplicate_approval_ids_are_reported(self):
        errors = validate_manifest_approval(
            make_manifest([
                make_approval("APR_001"),
                make_approval("APR_001"),
            ])
        )

        self.assertTrue(
            any("Duplicate approvalId" in error for error in errors)
        )

    def test_comments_must_be_a_string(self):
        approval = make_approval()
        approval["comments"] = ["Needs more work"]

        errors = validate_manifest_approval(
            make_manifest([approval])
        )

        self.assertTrue(
            any("comments must be a string" in error for error in errors)
        )

    def test_loader_report_includes_approval_category(self):
        approval = make_approval()
        approval["targetVersionId"] = "VER_UNKNOWN"

        report = validate_manifest_report(
            make_manifest([approval])
        )

        approval_issues = [
            issue
            for issue in report.issues
            if issue.category == "approval"
        ]

        self.assertTrue(approval_issues)
        self.assertFalse(report.is_valid)


if __name__ == "__main__":
    unittest.main()
