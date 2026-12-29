import unittest
from types import SimpleNamespace

from Pipeline.Processing.Geometry.GeometryProcessingRequest import (
    GeometryProcessingRequest,
)
from Pipeline.Processing.Geometry.GeometryProcessingResult import (
    GeometryProcessingResult,
)
from Pipeline.Processing.Geometry.GeometryProcessingHistoryRecorder import (
    GeometryProcessingHistoryError,
    GeometryProcessingHistoryRecorder,
)


def make_manifest():
    """Create a minimal manifest with registered input and output files."""

    return {
        "files": [
            {
                "fileId": "SRC_001",
                "role": "source",
                "path": "02_Source/source.obj",
                "format": "obj",
            },
            {
                "fileId": "OUT_001",
                "role": "processed",
                "path": "03_Working/processed.obj",
                "format": "obj",
            },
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


class TestGeometryProcessingHistoryRecorder(unittest.TestCase):

    def setUp(self):
        self.manifest = make_manifest()
        self.request = make_request()
        self.recorder = GeometryProcessingHistoryRecorder()

    def test_completed_result_creates_valid_record(self):
        record = self.recorder.record(
            self.manifest,
            self.request,
            result=make_result(),
        )

        self.assertEqual(record["status"], "Completed")
        self.assertEqual(record["operation"], "TriangulateMesh")
        self.assertEqual(record["processor"], "GeometryProcessor")

    def test_record_is_appended_to_processing_history(self):
        self.recorder.record(
            self.manifest,
            self.request,
            result=make_result(),
        )

        self.assertEqual(
            len(self.manifest["production"]["processingHistory"]),
            1,
        )

    def test_processing_id_is_generated_when_omitted(self):
        record = self.recorder.record(
            self.manifest,
            self.request,
            result=make_result(),
        )

        self.assertTrue(record["processingId"].startswith("PROC_"))
        self.assertGreater(len(record["processingId"]), 5)

    def test_generated_processing_ids_are_unique(self):
        first_record = self.recorder.record(
            self.manifest,
            self.request,
            result=make_result(),
        )

        second_record = self.recorder.record(
            self.manifest,
            self.request,
            result=make_result(),
        )

        self.assertNotEqual(
            first_record["processingId"],
            second_record["processingId"],
        )

    def test_caller_supplied_processing_id_is_preserved(self):
        record = self.recorder.record(
            self.manifest,
            self.request,
            result=make_result(),
            processing_id="PROC_CUSTOM_001",
        )

        self.assertEqual(
            record["processingId"],
            "PROC_CUSTOM_001",
        )

    def test_input_file_id_is_resolved_from_mesh(self):
        record = self.recorder.record(
            self.manifest,
            self.request,
            result=make_result(),
        )

        self.assertEqual(
            record["inputFileIds"],
            ["SRC_001"],
        )

    def test_output_file_ids_are_copied_from_result(self):
        record = self.recorder.record(
            self.manifest,
            self.request,
            result=make_result(),
        )

        self.assertEqual(
            record["outputFileIds"],
            ["OUT_001"],
        )

    def test_request_parameters_are_copied(self):
        self.request.parameters["quality"] = "high"

        record = self.recorder.record(
            self.manifest,
            self.request,
            result=make_result(),
        )

        self.assertEqual(
            record["parameters"],
            {"quality": "high"},
        )

        record["parameters"]["quality"] = "modified"

        self.assertEqual(
            self.request.parameters["quality"],
            "high",
        )

    def test_failure_can_be_recorded_without_result(self):
        record = self.recorder.record(
            self.manifest,
            self.request,
            status="Failed",
        )

        self.assertEqual(record["status"], "Failed")
        self.assertEqual(record["outputFileIds"], [])

    def test_skipped_result_is_recorded(self):
        record = self.recorder.record(
            self.manifest,
            self.request,
            result=make_result(
                status="Skipped",
                output_file_ids=[],
            ),
        )

        self.assertEqual(record["status"], "Skipped")
        self.assertEqual(record["outputFileIds"], [])

    def test_processor_name_must_be_non_empty(self):
        with self.assertRaises(ValueError):
            GeometryProcessingHistoryRecorder(" ")

    def test_custom_processor_name_is_preserved(self):
        recorder = GeometryProcessingHistoryRecorder(
            "CustomGeometryProcessor"
        )

        record = recorder.record(
            self.manifest,
            self.request,
            result=make_result(),
        )

        self.assertEqual(
            record["processor"],
            "CustomGeometryProcessor",
        )

    def test_missing_mesh_is_rejected(self):
        request = GeometryProcessingRequest(
            mesh_id="MSH_UNKNOWN",
            operation="TriangulateMesh",
            parameters={},
        )

        with self.assertRaises(GeometryProcessingHistoryError):
            self.recorder.record(
                self.manifest,
                request,
                result=make_result(),
            )

        self.assertEqual(
            self.manifest["production"]["processingHistory"],
            [],
        )

    def test_invalid_production_history_container_is_rejected(self):
        self.manifest["production"]["processingHistory"] = {}

        with self.assertRaises(GeometryProcessingHistoryError):
            self.recorder.record(
                self.manifest,
                self.request,
                result=make_result(),
            )

    def test_unregistered_output_file_is_rejected(self):
        with self.assertRaises(GeometryProcessingHistoryError):
            self.recorder.record(
                self.manifest,
                self.request,
                result=make_result(
                    output_file_ids=["OUT_UNKNOWN"],
                ),
            )

        self.assertEqual(
            self.manifest["production"]["processingHistory"],
            [],
        )

    def test_duplicate_output_file_ids_are_rejected(self):
        with self.assertRaises(GeometryProcessingHistoryError):
            self.recorder.record(
                self.manifest,
                self.request,
                result=make_result(
                    output_file_ids=["OUT_001", "OUT_001"],
                ),
            )

    def test_unregistered_input_file_is_rejected(self):
        self.manifest["files"] = [
            self.manifest["files"][1]
        ]

        with self.assertRaises(GeometryProcessingHistoryError):
            self.recorder.record(
                self.manifest,
                self.request,
                result=make_result(),
            )

    def test_duplicate_processing_id_is_rejected(self):
        self.recorder.record(
            self.manifest,
            self.request,
            result=make_result(),
            processing_id="PROC_DUPLICATE",
        )

        with self.assertRaises(GeometryProcessingHistoryError):
            self.recorder.record(
                self.manifest,
                self.request,
                result=make_result(),
                processing_id="PROC_DUPLICATE",
            )

        self.assertEqual(
            len(self.manifest["production"]["processingHistory"]),
            1,
        )

    def test_invalid_start_timestamp_is_rejected(self):
        with self.assertRaises(GeometryProcessingHistoryError):
            self.recorder.record(
                self.manifest,
                self.request,
                result=make_result(),
                started_at="not-a-timestamp",
            )

    def test_invalid_completion_timestamp_is_rejected(self):
        with self.assertRaises(GeometryProcessingHistoryError):
            self.recorder.record(
                self.manifest,
                self.request,
                result=make_result(),
                completed_at="not-a-timestamp",
            )

    def test_completion_before_start_is_rejected(self):
        with self.assertRaises(GeometryProcessingHistoryError):
            self.recorder.record(
                self.manifest,
                self.request,
                result=make_result(),
                started_at="2026-12-28T10:00:00+00:00",
                completed_at="2026-12-28T09:00:00+00:00",
            )

    def test_incompatible_timestamp_timezones_are_rejected(self):
        with self.assertRaises(GeometryProcessingHistoryError):
            self.recorder.record(
                self.manifest,
                self.request,
                result=make_result(),
                started_at="2026-12-28T10:00:00",
                completed_at="2026-12-28T10:01:00+00:00",
            )

    def test_invalid_result_type_is_rejected(self):
        with self.assertRaises(GeometryProcessingHistoryError):
            self.recorder.record(
                self.manifest,
                self.request,
                result={},
            )

    def test_invalid_processing_status_is_rejected(self):
        with self.assertRaises(GeometryProcessingHistoryError):
            self.recorder.record(
                self.manifest,
                self.request,
                result=make_result(status="Unknown"),
            )

    def test_result_identity_must_match_request(self):
        mismatched_result = GeometryProcessingResult(
            mesh_id="MSH_OTHER",
            operation="TriangulateMesh",
            status="Completed",
            output_file_ids=["OUT_001"],
            messages=[],
            error="",
        )

        with self.assertRaises(GeometryProcessingHistoryError):
            self.recorder.record(
                self.manifest,
                self.request,
                result=mismatched_result,
            )

    def test_request_parameters_must_be_an_object(self):
        request = SimpleNamespace(
            mesh_id="MSH_001",
            operation="TriangulateMesh",
            parameters=None,
        )

        with self.assertRaises(GeometryProcessingHistoryError):
            self.recorder.record(
                self.manifest,
                request,
                result=make_result(),
            )


if __name__ == "__main__":
    unittest.main()