
import unittest

from ManifestProductionValidator import validate_manifest_production
from ManifestLoader import validate_manifest_report


class TestManifestProductionValidator(unittest.TestCase):

    def test_empty_production_is_valid(self):
        errors = validate_manifest_production({
            "production": {},
        })

        self.assertEqual(errors, [])

    def test_missing_production_is_skipped(self):
        errors = validate_manifest_production({})

        self.assertEqual(errors, [])

    def test_all_four_history_collections_accept_object_records(self):
        errors = validate_manifest_production({
            "production": {
                "generationHistory": [
                    {"provider": "TestProvider"},
                ],
                "processingHistory": [
                    {"processor": "TestProcessor"},
                ],
                "validationHistory": [
                    {"validator": "TestValidator"},
                ],
                "approvalHistory": [
                    {"reviewer": "TestReviewer"},
                ],
            },
        })

        self.assertEqual(errors, [])

    def test_generation_history_rejects_non_object_record(self):
        errors = validate_manifest_production({
            "production": {
                "generationHistory": [
                    {"provider": "TestProvider"},
                    "invalid record",
                ],
            },
        })

        self.assertEqual(
            errors,
            [
                "production.generationHistory[1] must be an object."
            ],
        )

    def test_processing_history_rejects_non_object_record(self):
        errors = validate_manifest_production({
            "production": {
                "processingHistory": [None],
            },
        })

        self.assertEqual(
            errors,
            [
                "production.processingHistory[0] must be an object."
            ],
        )

    def test_validation_history_rejects_non_object_record(self):
        errors = validate_manifest_production({
            "production": {
                "validationHistory": [123],
            },
        })

        self.assertEqual(
            errors,
            [
                "production.validationHistory[0] must be an object."
            ],
        )

    def test_approval_history_rejects_non_object_record(self):
        errors = validate_manifest_production({
            "production": {
                "approvalHistory": [True],
            },
        })

        self.assertEqual(
            errors,
            [
                "production.approvalHistory[0] must be an object."
            ],
        )

    def test_loader_report_includes_production_category(self):
        manifest = {
            "production": {
                "generationHistory": [
                    "invalid record",
                ],
            },
        }

        report = validate_manifest_report(manifest)

        production_issues = [
            issue
            for issue in report.issues
            if issue.category == "production"
        ]

        self.assertEqual(len(production_issues), 1)
        self.assertEqual(
            production_issues[0].message,
            "production.generationHistory[0] must be an object.",
        )
        self.assertFalse(report.is_valid)


if __name__ == "__main__":
    unittest.main()
