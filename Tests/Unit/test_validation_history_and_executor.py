
import unittest
from copy import deepcopy
from datetime import datetime, timezone

from Pipeline.Core.ValidationReport import ValidationReport
from Pipeline.Validation.ValidationExecutor import (
    ValidationExecutor,
    ValidationExecutionResult,
)
from Pipeline.Validation.ValidationHistoryRecorder import (
    ValidationHistoryRecorder,
    ValidationHistoryRecorderError,
)
from Pipeline.Validation.ValidationRequest import ValidationRequest
from Pipeline.Validation.ValidationRule import ValidationRule
from Pipeline.Validation.ValidationRuleResult import ValidationRuleResult


def make_manifest():
    return {
        "files": [
            {"fileId": "SRC_001", "path": "02_Source/character.fbx"},
            {"fileId": "SRC_002", "path": "02_Source/character.obj"},
        ],
        "assetVersioning": {
            "currentVersionId": "VER_001",
            "versions": [
                {"versionId": "VER_001"},
                {"versionId": "VER_002"},
            ],
        },
        "production": {
            "validationHistory": [],
        },
    }


def make_request(
    target_version_id="VER_001",
    target_file_ids=("SRC_001",),
):
    return ValidationRequest(
        target_version_id=target_version_id,
        rule_ids=(),
        categories=(),
        target_file_ids=target_file_ids,
    )


def make_rule(
    rule_id="GEO_001",
    category="geometry",
    severity="error",
):
    return ValidationRule(
        rule_id=rule_id,
        category=category,
        validator="GeometryValidator",
        severity=severity,
    )


def make_result(
    rule_id="GEO_001",
    severity="error",
    status="passed",
    message="",
):
    return ValidationRuleResult(
        rule_id=rule_id,
        severity=severity,
        status=status,
        message=message,
    )


def fixed_clock():
    return datetime(2026, 12, 29, 10, 0, 0, tzinfo=timezone.utc)


class FakeProcessor:

    def __init__(self, results=None, error=None):
        self.results = results or []
        self.error = error
        self.calls = []

    def execute(self, request, rules, context=None):
        self.calls.append((request, rules, context))

        if self.error is not None:
            raise self.error

        return deepcopy(self.results)


class TestValidationHistoryRecorder(unittest.TestCase):

    def make_recorder(self, validation_id="VAL_TEST_001"):
        return ValidationHistoryRecorder(
            id_factory=lambda: validation_id,
            clock=fixed_clock,
        )

    def test_records_valid_history_record(self):
        manifest = make_manifest()
        recorder = self.make_recorder()

        record = recorder.record_validation(
            manifest,
            make_request(),
            [make_result()],
            started_at="2026-12-29T10:00:00Z",
            completed_at="2026-12-29T10:00:01Z",
        )

        self.assertEqual(record["validationId"], "VAL_TEST_001")
        self.assertEqual(record["validator"], "ValidationProcessor")
        self.assertEqual(record["status"], "Passed")
        self.assertEqual(record["targetVersionId"], "VER_001")
        self.assertEqual(record["targetFileIds"], ["SRC_001"])
        self.assertEqual(len(manifest["production"]["validationHistory"]), 1)

    def test_records_rule_results(self):
        manifest = make_manifest()
        recorder = self.make_recorder()

        result = make_result(
            status="failed",
            message="Mesh contains invalid geometry.",
        )

        record = recorder.record_validation(
            manifest,
            make_request(),
            [result],
        )

        self.assertEqual(
            record["results"],
            [{
                "ruleId": "GEO_001",
                "severity": "error",
                "status": "failed",
                "message": "Mesh contains invalid geometry.",
            }],
        )

    def test_summary_counts_result_statuses(self):
        manifest = make_manifest()
        recorder = self.make_recorder()

        results = [
            make_result("GEO_001", "error", "passed"),
            make_result("GEO_002", "error", "failed"),
            make_result("GEO_003", "warning", "warning"),
        ]

        record = recorder.record_validation(
            manifest,
            make_request(),
            results,
        )

        self.assertEqual(
            record["summary"],
            {
                "total": 3,
                "passed": 1,
                "failed": 1,
                "warnings": 1,
            },
        )
        self.assertEqual(record["status"], "Failed")

    def test_omits_summary_when_results_include_skipped(self):
        manifest = make_manifest()
        recorder = self.make_recorder()

        record = recorder.record_validation(
            manifest,
            make_request(),
            [
                make_result(status="passed"),
                make_result(rule_id="GEO_002", status="skipped"),
            ],
        )

        self.assertNotIn("summary", record)
        self.assertEqual(record["results"][1]["status"], "skipped")

    def test_records_warning_status(self):
        manifest = make_manifest()
        recorder = self.make_recorder()

        record = recorder.record_validation(
            manifest,
            make_request(),
            [make_result(severity="warning", status="warning")],
        )

        self.assertEqual(record["status"], "Warning")

    def test_records_all_skipped_status(self):
        manifest = make_manifest()
        recorder = self.make_recorder()

        record = recorder.record_validation(
            manifest,
            make_request(),
            [make_result(status="skipped")],
        )

        self.assertEqual(record["status"], "Skipped")

    def test_uses_passed_status_for_empty_results(self):
        manifest = make_manifest()
        recorder = self.make_recorder()

        record = recorder.record_validation(
            manifest,
            make_request(),
            [],
        )

        self.assertEqual(record["status"], "Passed")
        self.assertEqual(record["summary"]["total"], 0)

    def test_uses_custom_validator_name(self):
        manifest = make_manifest()
        recorder = self.make_recorder()

        record = recorder.record_validation(
            manifest,
            make_request(),
            [],
            validator="CharacterAssetValidator",
        )

        self.assertEqual(record["validator"], "CharacterAssetValidator")

    def test_omits_target_file_ids_when_not_requested(self):
        manifest = make_manifest()
        recorder = self.make_recorder()

        record = recorder.record_validation(
            manifest,
            make_request(target_file_ids=()),
            [],
        )

        self.assertNotIn("targetFileIds", record)

    def test_rejects_unknown_target_version(self):
        manifest = make_manifest()
        recorder = self.make_recorder()

        with self.assertRaises(ValidationHistoryRecorderError):
            recorder.record_validation(
                manifest,
                make_request(target_version_id="VER_UNKNOWN"),
                [],
            )

        self.assertEqual(manifest["production"]["validationHistory"], [])

    def test_rejects_unknown_target_file(self):
        manifest = make_manifest()
        recorder = self.make_recorder()

        with self.assertRaises(ValidationHistoryRecorderError):
            recorder.record_validation(
                manifest,
                make_request(target_file_ids=("SRC_UNKNOWN",)),
                [],
            )

        self.assertEqual(manifest["production"]["validationHistory"], [])

    def test_rejects_duplicate_validation_id(self):
        manifest = make_manifest()
        recorder = self.make_recorder()

        recorder.record_validation(manifest, make_request(), [])

        with self.assertRaises(ValidationHistoryRecorderError):
            recorder.record_validation(manifest, make_request(), [])

        self.assertEqual(len(manifest["production"]["validationHistory"]), 1)

    def test_rejects_invalid_result_type(self):
        manifest = make_manifest()
        recorder = self.make_recorder()

        with self.assertRaises(ValidationHistoryRecorderError):
            recorder.record_validation(
                manifest,
                make_request(),
                [{"ruleId": "GEO_001"}],
            )

    def test_rejects_invalid_manifest_type(self):
        recorder = self.make_recorder()

        with self.assertRaises(ValidationHistoryRecorderError):
            recorder.record_validation([], make_request(), [])

    def test_rejects_invalid_request_type(self):
        recorder = self.make_recorder()

        with self.assertRaises(ValidationHistoryRecorderError):
            recorder.record_validation(make_manifest(), {}, [])

    def test_rejects_invalid_timestamp(self):
        manifest = make_manifest()
        recorder = self.make_recorder()

        with self.assertRaises(ValidationHistoryRecorderError):
            recorder.record_validation(
                manifest,
                make_request(),
                [],
                started_at="not-a-date",
            )

    def test_rejects_completion_before_start(self):
        manifest = make_manifest()
        recorder = self.make_recorder()

        with self.assertRaises(ValidationHistoryRecorderError):
            recorder.record_validation(
                manifest,
                make_request(),
                [],
                started_at="2026-12-29T10:00:02Z",
                completed_at="2026-12-29T10:00:01Z",
            )

    def test_rejects_incompatible_timestamp_timezones(self):
        manifest = make_manifest()
        recorder = self.make_recorder()

        with self.assertRaises(ValidationHistoryRecorderError):
            recorder.record_validation(
                manifest,
                make_request(),
                [],
                started_at="2026-12-29T10:00:00",
                completed_at="2026-12-29T10:00:01Z",
            )

    def test_does_not_mutate_manifest_when_recording_fails(self):
        manifest = make_manifest()
        original = deepcopy(manifest)
        recorder = self.make_recorder()

        with self.assertRaises(ValidationHistoryRecorderError):
            recorder.record_validation(
                manifest,
                make_request(target_version_id="VER_UNKNOWN"),
                [],
            )

        self.assertEqual(manifest, original)

    def test_returns_a_defensive_copy(self):
        manifest = make_manifest()
        recorder = self.make_recorder()

        record = recorder.record_validation(
            manifest,
            make_request(),
            [],
        )

        record["results"].append({"unexpected": True})

        self.assertEqual(
            manifest["production"]["validationHistory"][0]["results"],
            [],
        )

    def test_generates_a_unique_id_when_existing_id_is_present(self):
        manifest = make_manifest()

        # Seed a complete, valid record so the full-history validator accepts it.
        existing_recorder = ValidationHistoryRecorder(
            id_factory=lambda: "VAL_EXISTING",
            clock=fixed_clock,
        )
        existing_recorder.record_validation(
            manifest,
            make_request(),
            [],
        )

        recorder = ValidationHistoryRecorder(
            id_factory=lambda: "VAL_NEW",
            clock=fixed_clock,
        )

        record = recorder.record_validation(
            manifest,
            make_request(),
            [],
        )

        self.assertEqual(record["validationId"], "VAL_NEW")
        self.assertEqual(len(manifest["production"]["validationHistory"]), 2)


class TestValidationExecutor(unittest.TestCase):

    def make_executor(self, processor):
        recorder = ValidationHistoryRecorder(
            id_factory=lambda: "VAL_EXEC_001",
            clock=fixed_clock,
        )

        return ValidationExecutor(
            processor=processor,
            history_recorder=recorder,
            validator_name="CharacterValidator",
            clock=fixed_clock,
        )

    def test_executes_processor(self):
        manifest = make_manifest()
        processor = FakeProcessor(results=[make_result()])
        executor = self.make_executor(processor)
        request = make_request()
        rules = [make_rule()]

        result = executor.execute(
            manifest,
            request,
            rules,
            context={"asset": "character"},
        )

        self.assertEqual(len(processor.calls), 1)
        self.assertIs(processor.calls[0][0], request)
        self.assertEqual(processor.calls[0][2], {"asset": "character"})
        self.assertIsInstance(result, ValidationExecutionResult)

    def test_returns_validation_execution_result(self):
        manifest = make_manifest()
        processor = FakeProcessor(results=[make_result()])
        executor = self.make_executor(processor)

        result = executor.execute(
            manifest,
            make_request(),
            [make_rule()],
        )

        self.assertEqual(result.validation_id, "VAL_EXEC_001")
        self.assertEqual(len(result.results), 1)
        self.assertIsInstance(result.report, ValidationReport)
        self.assertEqual(result.history_record["status"], "Passed")

    def test_records_history_after_successful_execution(self):
        manifest = make_manifest()
        processor = FakeProcessor(results=[make_result()])
        executor = self.make_executor(processor)

        executor.execute(manifest, make_request(), [make_rule()])

        history = manifest["production"]["validationHistory"]

        self.assertEqual(len(history), 1)
        self.assertEqual(history[0]["validator"], "CharacterValidator")

    def test_creates_report_for_failed_rule(self):
        manifest = make_manifest()
        processor = FakeProcessor(results=[
            make_result(
                status="failed",
                message="Required mesh is missing.",
            )
        ])
        executor = self.make_executor(processor)

        result = executor.execute(
            manifest,
            make_request(),
            [make_rule(category="geometry")],
        )

        self.assertFalse(result.report.is_valid)
        self.assertEqual(
            result.report.errors,
            ["Required mesh is missing."],
        )

    def test_creates_report_for_warning_rule(self):
        manifest = make_manifest()
        processor = FakeProcessor(results=[
            make_result(
                severity="warning",
                status="warning",
                message="Mesh has unused vertices.",
            )
        ])
        executor = self.make_executor(processor)

        result = executor.execute(
            manifest,
            make_request(),
            [make_rule(severity="warning")],
        )

        self.assertTrue(result.report.is_valid)
        self.assertEqual(
            result.report.warnings,
            ["Mesh has unused vertices."],
        )

    def test_preserves_rule_category_in_report(self):
        manifest = make_manifest()
        processor = FakeProcessor(results=[
            make_result(status="failed", message="Invalid geometry.")
        ])
        executor = self.make_executor(processor)

        result = executor.execute(
            manifest,
            make_request(),
            [make_rule(category="geometry")],
        )

        self.assertEqual(result.report.issues[0].category, "geometry")

    def test_does_not_add_passed_results_to_report(self):
        manifest = make_manifest()
        processor = FakeProcessor(results=[make_result()])
        executor = self.make_executor(processor)

        result = executor.execute(
            manifest,
            make_request(),
            [make_rule()],
        )

        self.assertEqual(result.report.issues, [])
        self.assertTrue(result.report.is_valid)

    def test_records_failed_validation_outcome(self):
        manifest = make_manifest()
        processor = FakeProcessor(results=[
            make_result(status="failed")
        ])
        executor = self.make_executor(processor)

        result = executor.execute(
            manifest,
            make_request(),
            [make_rule()],
        )

        self.assertEqual(result.history_record["status"], "Failed")
        self.assertEqual(
            manifest["production"]["validationHistory"][0]["summary"]["failed"],
            1,
        )

    def test_records_processor_exception_before_reraising(self):
        manifest = make_manifest()
        processor = FakeProcessor(error=RuntimeError("Handler failed"))
        executor = self.make_executor(processor)

        with self.assertRaisesRegex(RuntimeError, "Handler failed"):
            executor.execute(
                manifest,
                make_request(),
                [make_rule()],
            )

        history = manifest["production"]["validationHistory"]

        self.assertEqual(len(history), 1)
        self.assertEqual(history[0]["status"], "Failed")
        self.assertEqual(history[0]["results"], [])

    def test_does_not_mutate_asset_data(self):
        manifest = make_manifest()
        original_files = deepcopy(manifest["files"])
        original_versions = deepcopy(manifest["assetVersioning"])

        processor = FakeProcessor(results=[make_result()])
        executor = self.make_executor(processor)

        executor.execute(manifest, make_request(), [make_rule()])

        self.assertEqual(manifest["files"], original_files)
        self.assertEqual(manifest["assetVersioning"], original_versions)

    def test_rejects_invalid_manifest(self):
        processor = FakeProcessor()
        executor = self.make_executor(processor)

        with self.assertRaises(ValueError):
            executor.execute([], make_request(), [])

        self.assertEqual(processor.calls, [])

    def test_rejects_invalid_request(self):
        processor = FakeProcessor()
        executor = self.make_executor(processor)

        with self.assertRaises(ValueError):
            executor.execute(make_manifest(), {}, [])

        self.assertEqual(processor.calls, [])

    def test_rejects_invalid_rules_container(self):
        processor = FakeProcessor()
        executor = self.make_executor(processor)

        with self.assertRaises(ValueError):
            executor.execute(make_manifest(), make_request(), {})

        self.assertEqual(processor.calls, [])


if __name__ == "__main__":
    unittest.main()
