
import copy
import unittest

from Pipeline.Processing.Export.ExportProcessingRequest import (
    ExportProcessingRequest
)
from Pipeline.Processing.Export.ExportProcessingResult import (
    ExportProcessingResult
)
from Pipeline.Processing.Export.ExportProcessingHistoryRecorder import (
    ExportProcessingHistoryRecorder,
    ExportProcessingHistoryRecorderError
)
from Pipeline.Processing.Export.ExportProcessingExecutor import (
    ExportProcessingExecutor,
    ExportProcessingExecutorError
)


def create_manifest():
    # Create a minimal manifest with one registered source file.
    return {
        "files": [
            {
                "fileId": "SRC_001",
                "role": "Source",
                "path": "02_Source/character.fbx",
                "format": "FBX"
            }
        ],
        "assetVersioning": {
            "currentVersionId": "VER_001",
            "versions": [
                {
                    "versionId": "VER_001",
                    "versionNumber": 1
                }
            ]
        },
        "targets": {
            "Unity": {
                "enabled": True,
                "exportProfile": "Unity_Generic",
                "exportPath": "06_Export/Unity"
            }
        },
        "exports": [],
        "production": {
            "processingHistory": []
        }
    }


def create_request():
    # Create a standard export request for the test manifest.
    return ExportProcessingRequest(
        engine="Unity",
        version_id="VER_001",
        operation="ExportGeometry",
        parameters={
            "includeLODs": True
        }
    )


def create_completed_result():
    # Create a completed result reporting one exported file.
    return ExportProcessingResult(
        engine="Unity",
        version_id="VER_001",
        operation="ExportGeometry",
        status="Completed",
        output_files=[
            {
                "fileId": "OUT_001",
                "path": "06_Export/Unity/character.fbx"
            }
        ],
        messages=["Export completed."]
    )


def create_output_file_records():
    # Provide the complete file-registry metadata for the reported output.
    return [
        {
            "fileId": "OUT_001",
            "role": "ExportedGeometry",
            "path": "06_Export/Unity/character.fbx",
            "format": "FBX"
        }
    ]


class FakeExportProcessor:
    """Test processor that returns a configured result or raises an error."""

    def __init__(self, result=None, error=None):
        self.result = result
        self.error = error
        self.call_count = 0

    def process(self, manifest, request):
        # Track invocation and simulate the configured processor behavior.
        self.call_count += 1

        if self.error is not None:
            raise self.error

        return self.result


class TestExportProcessingHistoryRecorder(unittest.TestCase):

    def setUp(self):
        # Prepare a manifest, request, recorder, and registered output file.
        self.manifest = create_manifest()
        self.request = create_request()
        self.recorder = ExportProcessingHistoryRecorder()

        self.manifest["files"].append(
            create_output_file_records()[0]
        )

    def test_record_completed_export(self):
        # Verify a completed export creates a valid processing-history record.
        record = self.recorder.record(
            self.manifest,
            self.request,
            result=create_completed_result(),
            input_file_ids=["SRC_001"]
        )

        self.assertEqual(record["processor"], "ExportProcessor")
        self.assertEqual(record["operation"], "ExportGeometry")
        self.assertEqual(record["status"], "Completed")
        self.assertEqual(record["inputFileIds"], ["SRC_001"])
        self.assertEqual(record["outputFileIds"], ["OUT_001"])
        self.assertEqual(
            self.manifest["production"]["processingHistory"],
            [record]
        )

    def test_record_generates_processing_id(self):
        # Verify generated processing IDs use the established PROC_ prefix.
        record = self.recorder.record(
            self.manifest,
            self.request,
            result=create_completed_result(),
            input_file_ids=["SRC_001"]
        )

        self.assertTrue(record["processingId"].startswith("PROC_"))

    def test_record_failed_export_without_result(self):
        # Verify failed operations can be recorded without a result object.
        record = self.recorder.record(
            self.manifest,
            self.request,
            status="Failed",
            input_file_ids=["SRC_001"]
        )

        self.assertEqual(record["status"], "Failed")
        self.assertEqual(record["outputFileIds"], [])

    def test_record_skipped_export_without_result(self):
        # Verify skipped operations can be recorded without output references.
        record = self.recorder.record(
            self.manifest,
            self.request,
            status="Skipped",
            input_file_ids=["SRC_001"]
        )

        self.assertEqual(record["status"], "Skipped")
        self.assertEqual(record["outputFileIds"], [])

    def test_record_copies_request_parameters(self):
        # Verify history parameters are independent of later request changes.
        record = self.recorder.record(
            self.manifest,
            self.request,
            status="Failed",
            input_file_ids=["SRC_001"]
        )

        self.request.parameters["includeLODs"] = False

        self.assertEqual(
            record["parameters"],
            {"includeLODs": True}
        )

        self.assertEqual(
            self.manifest["production"]["processingHistory"][0]["parameters"],
            {"includeLODs": True}
        )

    def test_record_returns_independent_copy(self):
        # Verify modifying the returned record does not change manifest history.
        record = self.recorder.record(
            self.manifest,
            self.request,
            status="Failed"
        )

        record["status"] = "Completed"

        self.assertEqual(
            self.manifest["production"]["processingHistory"][0]["status"],
            "Failed"
        )

    def test_record_rejects_non_dictionary_manifest(self):
        # Reject invalid manifest roots before accessing their sections.
        with self.assertRaises(ExportProcessingHistoryRecorderError):
            self.recorder.record(
                [],
                self.request,
                status="Failed"
            )

    def test_record_rejects_invalid_request(self):
        # Require the established export request model.
        with self.assertRaises(ExportProcessingHistoryRecorderError):
            self.recorder.record(
                self.manifest,
                {},
                status="Failed"
            )

    def test_record_rejects_invalid_status(self):
        # Reject statuses outside the shared processing status vocabulary.
        with self.assertRaises(ExportProcessingHistoryRecorderError):
            self.recorder.record(
                self.manifest,
                self.request,
                status="Unknown"
            )

    def test_record_rejects_duplicate_input_file_ids(self):
        # Ensure one source file cannot appear more than once in the record.
        with self.assertRaises(ExportProcessingHistoryRecorderError):
            self.recorder.record(
                self.manifest,
                self.request,
                status="Failed",
                input_file_ids=["SRC_001", "SRC_001"]
            )

    def test_record_rejects_unregistered_input_file(self):
        # Ensure every recorded input file exists in the manifest registry.
        with self.assertRaises(ExportProcessingHistoryRecorderError):
            self.recorder.record(
                self.manifest,
                self.request,
                status="Failed",
                input_file_ids=["MISSING_001"]
            )

    def test_record_rejects_duplicate_processing_id(self):
        # Ensure processing IDs remain unique within processing history.
        self.recorder.record(
            self.manifest,
            self.request,
            status="Failed",
            processing_id="PROC_TEST_001"
        )

        with self.assertRaises(ExportProcessingHistoryRecorderError):
            self.recorder.record(
                self.manifest,
                self.request,
                status="Failed",
                processing_id="PROC_TEST_001"
            )

    def test_record_rejects_unregistered_output_file(self):
        # Ensure completed output references already exist in the file registry.
        with self.assertRaises(ExportProcessingHistoryRecorderError):
            self.recorder.record(
                create_manifest(),
                self.request,
                result=create_completed_result()
            )

    def test_record_rejects_duplicate_output_file_ids(self):
        # Ensure duplicate output IDs cannot enter processing history.
        result = create_completed_result()
        result.output_files.append(
            copy.deepcopy(result.output_files[0])
        )

        with self.assertRaises(ExportProcessingHistoryRecorderError):
            self.recorder.record(
                self.manifest,
                self.request,
                result=result
            )

    def test_record_rejects_invalid_result_type(self):
        # Require the established export result model when a result is supplied.
        with self.assertRaises(ExportProcessingHistoryRecorderError):
            self.recorder.record(
                self.manifest,
                self.request,
                result={},
                status="Completed"
            )

    def test_record_rejects_invalid_timestamps(self):
        # Ensure shared processing validation rejects malformed timestamps.
        with self.assertRaises(ExportProcessingHistoryRecorderError):
            self.recorder.record(
                self.manifest,
                self.request,
                status="Failed",
                started_at="not-a-timestamp",
                completed_at="2026-12-28T10:00:00+00:00"
            )

    def test_record_rejects_missing_production_section(self):
        # Require the established production history location.
        manifest = create_manifest()
        del manifest["production"]

        with self.assertRaises(ExportProcessingHistoryRecorderError):
            self.recorder.record(
                manifest,
                self.request,
                status="Failed"
            )


class TestExportProcessingExecutor(unittest.TestCase):

    def setUp(self):
        # Prepare a fresh manifest and a processor with a completed result.
        self.manifest = create_manifest()
        self.request = create_request()
        self.result = create_completed_result()
        self.processor = FakeExportProcessor(result=self.result)

        self.executor = ExportProcessingExecutor(
            self.processor
        )

    def test_successful_export_commits_files_and_history(self):
        # Verify output registration and processing history commit together.
        result = self.executor.process(
            self.manifest,
            self.request,
            output_file_records=create_output_file_records(),
            input_file_ids=["SRC_001"]
        )

        self.assertIs(result, self.result)
        self.assertEqual(self.processor.call_count, 1)

        registered_file_ids = {
            record["fileId"]
            for record in self.manifest["files"]
        }

        self.assertIn("OUT_001", registered_file_ids)

        history = self.manifest["production"]["processingHistory"]

        self.assertEqual(len(history), 1)
        self.assertEqual(history[0]["status"], "Completed")
        self.assertEqual(history[0]["inputFileIds"], ["SRC_001"])
        self.assertEqual(history[0]["outputFileIds"], ["OUT_001"])

    def test_successful_export_without_outputs(self):
        # Allow operations that complete successfully without producing files.
        self.result.output_files = []

        result = self.executor.process(
            self.manifest,
            self.request,
            input_file_ids=["SRC_001"]
        )

        self.assertIs(result, self.result)
        self.assertEqual(len(self.manifest["files"]), 1)

        history = self.manifest["production"]["processingHistory"]

        self.assertEqual(len(history), 1)
        self.assertEqual(history[0]["outputFileIds"], [])

    def test_failed_result_records_history_without_registering_outputs(self):
        # Record a returned Failed status without committing output files.
        self.result.status = "Failed"
        self.result.output_files = []

        result = self.executor.process(
            self.manifest,
            self.request,
            input_file_ids=["SRC_001"]
        )

        self.assertIs(result, self.result)
        self.assertEqual(len(self.manifest["files"]), 1)

        history = self.manifest["production"]["processingHistory"]

        self.assertEqual(len(history), 1)
        self.assertEqual(history[0]["status"], "Failed")
        self.assertEqual(history[0]["outputFileIds"], [])

    def test_skipped_result_records_history_without_registering_outputs(self):
        # Record a skipped operation without changing the file registry.
        self.result.status = "Skipped"
        self.result.output_files = []

        result = self.executor.process(
            self.manifest,
            self.request,
            input_file_ids=["SRC_001"]
        )

        self.assertIs(result, self.result)
        self.assertEqual(len(self.manifest["files"]), 1)

        history = self.manifest["production"]["processingHistory"]

        self.assertEqual(len(history), 1)
        self.assertEqual(history[0]["status"], "Skipped")

    def test_processor_exception_records_failed_history(self):
        # Preserve a failed attempt when the processor raises an exception.
        self.processor.error = RuntimeError("Export failed.")

        with self.assertRaises(RuntimeError):
            self.executor.process(
                self.manifest,
                self.request,
                input_file_ids=["SRC_001"]
            )

        self.assertEqual(len(self.manifest["files"]), 1)

        history = self.manifest["production"]["processingHistory"]

        self.assertEqual(len(history), 1)
        self.assertEqual(history[0]["status"], "Failed")
        self.assertEqual(history[0]["outputFileIds"], [])

    def test_output_id_mismatch_does_not_commit_files(self):
        # Reject registry records that do not match handler-reported IDs.
        records = create_output_file_records()
        records[0]["fileId"] = "OUT_002"

        with self.assertRaises(ExportProcessingExecutorError):
            self.executor.process(
                self.manifest,
                self.request,
                output_file_records=records,
                input_file_ids=["SRC_001"]
            )

        self.assertEqual(len(self.manifest["files"]), 1)
        self.assertEqual(
            self.manifest["production"]["processingHistory"][0]["status"],
            "Failed"
        )

    def test_output_path_mismatch_does_not_commit_files(self):
        # Reject registry records whose paths differ from reported outputs.
        records = create_output_file_records()
        records[0]["path"] = "06_Export/Unity/other.fbx"

        with self.assertRaises(ExportProcessingExecutorError):
            self.executor.process(
                self.manifest,
                self.request,
                output_file_records=records,
                input_file_ids=["SRC_001"]
            )

        self.assertEqual(len(self.manifest["files"]), 1)

    def test_duplicate_output_records_are_rejected(self):
        # Reject duplicate output records before registering any files.
        records = create_output_file_records()
        records.append(copy.deepcopy(records[0]))

        with self.assertRaises(ExportProcessingExecutorError):
            self.executor.process(
                self.manifest,
                self.request,
                output_file_records=records,
                input_file_ids=["SRC_001"]
            )

        self.assertEqual(len(self.manifest["files"]), 1)

    def test_missing_output_file_metadata_is_rejected(self):
        # Require complete file-registry metadata for every reported output.
        records = create_output_file_records()
        del records[0]["format"]

        with self.assertRaises(ExportProcessingExecutorError):
            self.executor.process(
                self.manifest,
                self.request,
                output_file_records=records,
                input_file_ids=["SRC_001"]
            )

        self.assertEqual(len(self.manifest["files"]), 1)

    def test_invalid_processor_result_is_rejected(self):
        # Reject processors that return an object outside the result contract.
        self.processor.result = {}

        with self.assertRaises(ExportProcessingExecutorError):
            self.executor.process(
                self.manifest,
                self.request,
                input_file_ids=["SRC_001"]
            )

        self.assertEqual(len(self.manifest["files"]), 1)

    def test_unregistered_input_file_prevents_commit(self):
        # Ensure invalid source references cannot produce a completed history.
        with self.assertRaises(ExportProcessingHistoryRecorderError):
            self.executor.process(
                self.manifest,
                self.request,
                output_file_records=create_output_file_records(),
                input_file_ids=["MISSING_001"]
            )

        self.assertEqual(len(self.manifest["files"]), 1)
        self.assertEqual(
            self.manifest["production"]["processingHistory"],
            []
        )

    def test_executor_does_not_mutate_manifest_during_processor_execution(self):
        # Verify the processor receives the original manifest without executor
        # changes being committed before the operation has completed.
        original_manifest = copy.deepcopy(self.manifest)

        class InspectingProcessor:
            def process(inner_self, manifest, request):
                self.assertEqual(manifest, original_manifest)
                return create_completed_result()

        executor = ExportProcessingExecutor(InspectingProcessor())

        executor.process(
            self.manifest,
            self.request,
            output_file_records=create_output_file_records(),
            input_file_ids=["SRC_001"]
        )

        self.assertEqual(len(self.manifest["files"]), 2)
        self.assertEqual(
            len(self.manifest["production"]["processingHistory"]),
            1
        )


if __name__ == "__main__":
    unittest.main()
