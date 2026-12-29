import unittest

from Pipeline.Processing.Geometry.GeometryProcessingRequest import (
    GeometryProcessingRequest,
)
from Pipeline.Processing.Geometry.GeometryProcessingResult import (
    GeometryProcessingResult,
)
from Pipeline.Processing.Geometry.GeometryProcessingExecutor import (
    GeometryProcessingExecutionError,
    GeometryProcessingExecutor,
)


def make_manifest():
    """Create a minimal manifest with one registered source file."""

    return {
        "files": [
            {
                "fileId": "SRC_001",
                "role": "source",
                "path": "02_Source/source.obj",
                "format": "obj",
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
        "production": {
            "processingHistory": [],
        },
    }


def make_request():
    """Create a standard geometry processing request."""

    return GeometryProcessingRequest(
        mesh_id="MSH_001",
        operation="TriangulateMesh",
        parameters={},
    )


def make_result(
    status="Completed",
    output_file_ids=None,
):
    """Create a standard geometry processing result."""

    if output_file_ids is None:
        output_file_ids = ["OUT_001"]

    return GeometryProcessingResult(
        mesh_id="MSH_001",
        operation="TriangulateMesh",
        status=status,
        output_file_ids=output_file_ids,
        messages=[],
        error="",
    )


def make_output_file_record(file_id="OUT_001"):
    """Create a valid output file registry record."""

    return {
        "fileId": file_id,
        "role": "processed",
        "path": "03_Working/processed.obj",
        "format": "obj",
    }


class FakeGeometryProcessor:
    """Provide a controllable processor for executor unit tests."""

    def __init__(self, result=None, error=None):
        self.result = result
        self.error = error
        self.called = False

    def process(self, manifest, request):
        self.called = True

        if self.error is not None:
            raise self.error

        return self.result


class TestGeometryProcessingExecutor(unittest.TestCase):

    def setUp(self):
        self.manifest = make_manifest()
        self.request = make_request()
        self.result = make_result()
        self.processor = FakeGeometryProcessor(
            result=self.result,
        )
        self.executor = GeometryProcessingExecutor(
            self.processor,
        )

    def test_successful_execution_returns_processing_result(self):
        result = self.executor.process(
            self.manifest,
            self.request,
            output_file_records=[
                make_output_file_record(),
            ],
        )

        self.assertIs(
            result,
            self.result,
        )

    def test_successful_execution_calls_processor(self):
        self.executor.process(
            self.manifest,
            self.request,
            output_file_records=[
                make_output_file_record(),
            ],
        )

        self.assertTrue(self.processor.called)

    def test_successful_execution_registers_output_file(self):
        self.executor.process(
            self.manifest,
            self.request,
            output_file_records=[
                make_output_file_record(),
            ],
        )

        registered_ids = {
            record["fileId"]
            for record in self.manifest["files"]
        }

        self.assertIn("OUT_001", registered_ids)

    def test_successful_execution_appends_processing_history(self):
        self.executor.process(
            self.manifest,
            self.request,
            output_file_records=[
                make_output_file_record(),
            ],
        )

        history = self.manifest["production"]["processingHistory"]

        self.assertEqual(len(history), 1)
        self.assertEqual(history[0]["status"], "Completed")

    def test_history_contains_registered_input_and_output_ids(self):
        self.executor.process(
            self.manifest,
            self.request,
            output_file_records=[
                make_output_file_record(),
            ],
        )

        record = self.manifest["production"]["processingHistory"][0]

        self.assertEqual(
            record["inputFileIds"],
            ["SRC_001"],
        )

        self.assertEqual(
            record["outputFileIds"],
            ["OUT_001"],
        )

    def test_history_contains_execution_timestamps(self):
        self.executor.process(
            self.manifest,
            self.request,
            output_file_records=[
                make_output_file_record(),
            ],
        )

        record = self.manifest["production"]["processingHistory"][0]

        self.assertTrue(record["startedAt"])
        self.assertTrue(record["completedAt"])

    def test_caller_supplied_processing_id_is_preserved(self):
        self.executor.process(
            self.manifest,
            self.request,
            output_file_records=[
                make_output_file_record(),
            ],
            processing_id="PROC_CUSTOM_001",
        )

        record = self.manifest["production"]["processingHistory"][0]

        self.assertEqual(
            record["processingId"],
            "PROC_CUSTOM_001",
        )

    def test_already_registered_output_needs_no_new_file_record(self):
        self.manifest["files"].append(
            make_output_file_record()
        )

        self.executor.process(
            self.manifest,
            self.request,
        )

        self.assertEqual(
            len(self.manifest["files"]),
            2,
        )

        self.assertEqual(
            self.manifest["production"]["processingHistory"][0][
                "outputFileIds"
            ],
            ["OUT_001"],
        )

    def test_execution_without_outputs_is_supported(self):
        self.processor.result = make_result(
            output_file_ids=[],
        )

        result = self.executor.process(
            self.manifest,
            self.request,
        )

        self.assertEqual(result.output_file_ids, [])

        self.assertEqual(
            self.manifest["production"]["processingHistory"][0][
                "outputFileIds"
            ],
            [],
        )

    def test_failed_result_is_recorded(self):
        self.processor.result = make_result(
            status="Failed",
            output_file_ids=[],
        )

        result = self.executor.process(
            self.manifest,
            self.request,
        )

        self.assertEqual(result.status, "Failed")

        self.assertEqual(
            self.manifest["production"]["processingHistory"][0]["status"],
            "Failed",
        )

    def test_skipped_result_is_recorded(self):
        self.processor.result = make_result(
            status="Skipped",
            output_file_ids=[],
        )

        self.executor.process(
            self.manifest,
            self.request,
        )

        self.assertEqual(
            self.manifest["production"]["processingHistory"][0]["status"],
            "Skipped",
        )

    def test_processor_exception_is_propagated(self):
        self.processor.error = RuntimeError("Geometry handler failed.")

        with self.assertRaisesRegex(
            RuntimeError,
            "Geometry handler failed",
        ):
            self.executor.process(
                self.manifest,
                self.request,
            )

    def test_processor_exception_creates_failed_history(self):
        self.processor.error = RuntimeError("Geometry handler failed.")

        with self.assertRaises(RuntimeError):
            self.executor.process(
                self.manifest,
                self.request,
            )

        history = self.manifest["production"]["processingHistory"]

        self.assertEqual(len(history), 1)
        self.assertEqual(history[0]["status"], "Failed")
        self.assertEqual(history[0]["outputFileIds"], [])

    def test_processor_exception_does_not_register_output_files(self):
        self.processor.error = RuntimeError("Geometry handler failed.")

        with self.assertRaises(RuntimeError):
            self.executor.process(
                self.manifest,
                self.request,
                output_file_records=[
                    make_output_file_record(),
                ],
            )

        self.assertEqual(
            len(self.manifest["files"]),
            1,
        )

    def test_missing_output_record_fails_manifest_integration(self):
        with self.assertRaises(GeometryProcessingExecutionError):
            self.executor.process(
                self.manifest,
                self.request,
            )

        history = self.manifest["production"]["processingHistory"]

        self.assertEqual(len(history), 1)
        self.assertEqual(history[0]["status"], "Failed")

    def test_missing_output_record_does_not_register_partial_files(self):
        second_result = make_result(
            output_file_ids=["OUT_001", "OUT_002"],
        )

        self.processor.result = second_result

        with self.assertRaises(GeometryProcessingExecutionError):
            self.executor.process(
                self.manifest,
                self.request,
                output_file_records=[
                    make_output_file_record("OUT_001"),
                ],
            )

        self.assertEqual(
            len(self.manifest["files"]),
            1,
        )

    def test_unreferenced_output_record_is_rejected(self):
        with self.assertRaises(GeometryProcessingExecutionError):
            self.executor.process(
                self.manifest,
                self.request,
                output_file_records=[
                    make_output_file_record("OUT_UNKNOWN"),
                ],
            )

        self.assertEqual(
            len(self.manifest["files"]),
            1,
        )

    def test_duplicate_output_records_are_rejected(self):
        with self.assertRaises(GeometryProcessingExecutionError):
            self.executor.process(
                self.manifest,
                self.request,
                output_file_records=[
                    make_output_file_record(),
                    make_output_file_record(),
                ],
            )

        self.assertEqual(
            len(self.manifest["files"]),
            1,
        )

    def test_output_file_record_with_missing_field_is_rejected(self):
        invalid_record = {
            "fileId": "OUT_001",
            "role": "processed",
            "path": "03_Working/processed.obj",
        }

        with self.assertRaises(GeometryProcessingExecutionError):
            self.executor.process(
                self.manifest,
                self.request,
                output_file_records=[
                    invalid_record,
                ],
            )

        self.assertEqual(
            len(self.manifest["files"]),
            1,
        )

    def test_output_file_record_must_be_an_object(self):
        with self.assertRaises(GeometryProcessingExecutionError):
            self.executor.process(
                self.manifest,
                self.request,
                output_file_records=[
                    "OUT_001",
                ],
            )

    def test_duplicate_output_ids_in_result_are_rejected(self):
        self.processor.result = make_result(
            output_file_ids=["OUT_001", "OUT_001"],
        )

        with self.assertRaises(GeometryProcessingExecutionError):
            self.executor.process(
                self.manifest,
                self.request,
                output_file_records=[
                    make_output_file_record(),
                ],
            )

    def test_non_list_output_records_are_rejected_before_execution(self):
        with self.assertRaises(GeometryProcessingExecutionError):
            self.executor.process(
                self.manifest,
                self.request,
                output_file_records={},
            )

        self.assertFalse(self.processor.called)

    def test_invalid_processor_is_rejected(self):
        with self.assertRaises(ValueError):
            GeometryProcessingExecutor(None)

    def test_unrelated_manifest_sections_are_preserved(self):
        self.manifest["metadata"] = {
            "assetName": "CHR_Test",
        }

        self.executor.process(
            self.manifest,
            self.request,
            output_file_records=[
                make_output_file_record(),
            ],
        )

        self.assertEqual(
            self.manifest["metadata"]["assetName"],
            "CHR_Test",
        )


if __name__ == "__main__":
    unittest.main()