
import unittest
from unittest.mock import patch

from ValidationReport import ValidationIssue, ValidationReport
from ManifestLoader import validate_manifest_report


class TestValidationReport(unittest.TestCase):

    def test_empty_report_is_valid(self):
        report = ValidationReport()

        self.assertTrue(report.is_valid)
        self.assertEqual(report.errors, [])
        self.assertEqual(report.warnings, [])
        self.assertEqual(
            report.summary,
            {
                "total": 0,
                "errors": 0,
                "warnings": 0,
            },
        )

    def test_error_issue_makes_report_invalid(self):
        report = ValidationReport()

        report.add_issues(
            "structure",
            ["Missing metadata section."],
        )

        self.assertFalse(report.is_valid)
        self.assertEqual(
            report.errors,
            ["Missing metadata section."],
        )

    def test_warning_does_not_make_report_invalid(self):
        report = ValidationReport()

        report.add_issues(
            "structure",
            ["Optional description is missing."],
            severity="warning",
        )

        self.assertTrue(report.is_valid)
        self.assertEqual(report.errors, [])
        self.assertEqual(
            report.warnings,
            ["Optional description is missing."],
        )

    def test_issues_preserve_categories(self):
        report = ValidationReport()

        report.add_issues(
            "structure",
            ["Invalid metadata."],
        )
        report.add_issues(
            "reference",
            ["Unknown source file ID."],
        )
        report.add_issues(
            "file",
            ["Physical file does not exist."],
        )

        categories = [
            issue.category
            for issue in report.issues
        ]

        self.assertEqual(
            categories,
            ["structure", "reference", "file"],
        )

    def test_summary_counts_errors_and_warnings(self):
        report = ValidationReport()

        report.add_issues(
            "structure",
            ["Error A", "Error B"],
        )
        report.add_issues(
            "reference",
            ["Warning A"],
            severity="warning",
        )

        self.assertEqual(
            report.summary,
            {
                "total": 3,
                "errors": 2,
                "warnings": 1,
            },
        )

    def test_to_dict_returns_serializable_structure(self):
        report = ValidationReport()

        report.add_issues(
            "reference",
            ["Unknown skeleton ID."],
        )

        result = report.to_dict()

        self.assertEqual(result["isValid"], False)
        self.assertEqual(
            result["summary"],
            {
                "total": 1,
                "errors": 1,
                "warnings": 0,
            },
        )
        self.assertEqual(
            result["issues"][0],
            {
                "category": "reference",
                "severity": "error",
                "message": "Unknown skeleton ID.",
            },
        )

    def test_validation_report_combines_all_categories(self):
        with patch(
            "ManifestLoader.validate_manifest",
            return_value=["Structural error."],
        ), patch(
            "ManifestLoader.validate_manifest_references",
            return_value=["Reference error."],
        ), patch(
            "ManifestLoader.validate_manifest_files",
            return_value=["File error."],
        ):

            report = validate_manifest_report(
                {},
                asset_root="unused",
            )

        self.assertFalse(report.is_valid)
        self.assertEqual(
            report.errors,
            [
                "Structural error.",
                "Reference error.",
                "File error.",
            ],
        )

        self.assertEqual(
            [
                issue.category
                for issue in report.issues
            ],
            ["structure", "reference", "file"],
        )

    def test_validation_report_skips_file_checks_without_asset_root(self):
        with patch(
            "ManifestLoader.validate_manifest",
            return_value=[],
        ), patch(
            "ManifestLoader.validate_manifest_references",
            return_value=[],
        ), patch(
            "ManifestLoader.validate_manifest_files",
        ) as mock_file_validator:

            report = validate_manifest_report({})

        mock_file_validator.assert_not_called()
        self.assertTrue(report.is_valid)


if __name__ == "__main__":
    unittest.main()
