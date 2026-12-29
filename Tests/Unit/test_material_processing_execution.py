import copy
import unittest

from Pipeline.Processing.Materials.MaterialProcessingRequest import (
    MaterialProcessingRequest,
)
from Pipeline.Processing.Materials.MaterialProcessingResult import (
    MaterialProcessingResult,
)
from Pipeline.Processing.Materials.MaterialProcessingHistoryRecorder import (
    MaterialProcessingHistoryError,
    MaterialProcessingHistoryRecorder,
)
from Pipeline.Processing.Materials.MaterialProcessingExecutor import (
    MaterialProcessingExecutionError,
    MaterialProcessingExecutor,
)


def make_manifest():
    return {
        "files": [
            {
                "fileId": "SRC_001",
                "role": "MaterialSource",
                "path": "02_Source/material.json",
                "format": "JSON",
            },
            {
                "fileId": "TEX_001",
                "role": "Texture",
                "path": "02_Source/basecolor.png",
                "format": "PNG",
            },
        ],
        "materials": [
            {
                "materialId": "MAT_001",
                "materialName": "BodyMaterial",
            },
        ],
        "textures": [],
        "production": {
            "processingHistory": [],
        },
        "customSection": {
            "preserve": True,
        },
    }


def make_request(parameters=None):
    return MaterialProcessingRequest(
        "MAT_001",
        "AssignTexture",
        parameters or {
            "textureId": "TEX_001",
            "textureSlot": "BaseColor",
        },
    )


def make_result(
    status="Completed",
    output_file_ids=None,
    material_id="MAT_001",
    operation="AssignTexture",
):
    return MaterialProcessingResult(
        material_id=material_id,
        operation=operation,
        status=status,
        output_file_ids=(
            [] if output_file_ids is None else output_file_ids
        ),
        messages=["Material operation finished."],
    )


def make_output_record(file_id="OUT_001"):
    return {
        "fileId": file_id,
        "role": "MaterialOutput",
        "path": "03_Working/material_output.json",
        "format": "JSON",
    }


class FakeMaterialProcessor:

    def __init__(self, result=None, error=None):
        self.result = result or make_result()
        self.error = error
        self.call_count = 0

    def process(self, manifest, request):
        self.call_count += 1

        if self.error is not None:
            raise self.error

        return self.result


class MaterialProcessingHistoryRecorderTests(unittest.TestCase):

    def setUp(self):
        self.manifest = make_manifest()
        self.request = make_request()
        self.recorder = MaterialProcessingHistoryRecorder()

    def test_records_completed_operation(self):
        record = self.recorder.record(
            self.manifest,
            self.request,
            result=make_result(),
        )

        self.assertEqual(record["status"], "Completed")
        self.assertEqual(
            len(self.manifest["production"]["processingHistory"]),
            1,
        )

    def test_records_processor_name(self):
        recorder = MaterialProcessingHistoryRecorder(
            processor_name="CustomMaterialProcessor"
        )

        record = recorder.record(
            self.manifest,
            self.request,
            result=make_result(),
        )

        self.assertEqual(
            record["processor"],
            "CustomMaterialProcessor",
        )

    def test_records_operation_name(self):
        record = self.recorder.record(
            self.manifest,
            self.request,
            result=make_result(),
        )

        self.assertEqual(record["operation"], "AssignTexture")

    def test_generates_processing_id(self):
        record = self.recorder.record(
            self.manifest,
            self.request,
            result=make_result(),
        )

        self.assertTrue(record["processingId"].startswith("PROC_"))

    def test_generates_unique_processing_ids(self):
        first = self.recorder.record(
            self.manifest,
            self.request,
            result=make_result(),
        )
        second = self.recorder.record(
            self.manifest,
            self.request,
            result=make_result(),
        )

        self.assertNotEqual(
            first["processingId"],
            second["processingId"],
        )

    def test_preserves_caller_processing_id(self):
        record = self.recorder.record(
            self.manifest,
            self.request,
            result=make_result(),
            processing_id="PROC_CUSTOM",
        )

        self.assertEqual(record["processingId"], "PROC_CUSTOM")

    def test_records_explicit_input_file_ids(self):
        record = self.recorder.record(
            self.manifest,
            self.request,
            result=make_result(),
            input_file_ids=["SRC_001", "TEX_001"],
        )

        self.assertEqual(
            record["inputFileIds"],
            ["SRC_001", "TEX_001"],
        )

    def test_records_output_file_ids(self):
        record = self.recorder.record(
            self.manifest,
            self.request,
            result=make_result(output_file_ids=["TEX_001"]),
        )

        self.assertEqual(
            record["outputFileIds"],
            ["TEX_001"],
        )

    def test_records_operation_parameters(self):
        record = self.recorder.record(
            self.manifest,
            self.request,
            result=make_result(),
        )

        self.assertEqual(
            record["parameters"],
            self.request.parameters,
        )

    def test_parameters_are_deep_copied(self):
        parameters = {
            "properties": {
                "metallic": 0.5,
            },
        }
        request = make_request(parameters)

        record = self.recorder.record(
            self.manifest,
            request,
            result=make_result(),
        )

        parameters["properties"]["metallic"] = 1.0

        self.assertEqual(
            record["parameters"]["properties"]["metallic"],
            0.5,
        )

    def test_records_timestamps(self):
        record = self.recorder.record(
            self.manifest,
            self.request,
            result=make_result(),
        )

        self.assertTrue(record["startedAt"])
        self.assertTrue(record["completedAt"])

    def test_accepts_explicit_timestamps(self):
        record = self.recorder.record(
            self.manifest,
            self.request,
            result=make_result(),
            started_at="2026-12-28T09:00:00Z",
            completed_at="2026-12-28T09:05:00Z",
        )

        self.assertEqual(
            record["startedAt"],
            "2026-12-28T09:00:00Z",
        )

    def test_records_failed_status(self):
        record = self.recorder.record(
            self.manifest,
            self.request,
            status="Failed",
        )

        self.assertEqual(record["status"], "Failed")
        self.assertEqual(record["outputFileIds"], [])

    def test_records_skipped_status(self):
        record = self.recorder.record(
            self.manifest,
            self.request,
            status="Skipped",
        )

        self.assertEqual(record["status"], "Skipped")

    def test_rejects_invalid_status(self):
        with self.assertRaises(MaterialProcessingHistoryError):
            self.recorder.record(
                self.manifest,
                self.request,
                status="Unknown",
            )

    def test_rejects_unknown_input_file_id(self):
        with self.assertRaises(MaterialProcessingHistoryError):
            self.recorder.record(
                self.manifest,
                self.request,
                status="Failed",
                input_file_ids=["MISSING"],
            )

    def test_rejects_unknown_output_file_id(self):
        with self.assertRaises(MaterialProcessingHistoryError):
            self.recorder.record(
                self.manifest,
                self.request,
                result=make_result(
                    output_file_ids=["MISSING"],
                ),
            )

    def test_rejects_duplicate_input_file_ids(self):
        with self.assertRaises(MaterialProcessingHistoryError):
            self.recorder.record(
                self.manifest,
                self.request,
                status="Failed",
                input_file_ids=["SRC_001", "SRC_001"],
            )

    def test_rejects_invalid_timestamp(self):
        with self.assertRaises(MaterialProcessingHistoryError):
            self.recorder.record(
                self.manifest,
                self.request,
                status="Failed",
                started_at="invalid",
            )

    def test_rejects_completion_before_start(self):
        with self.assertRaises(MaterialProcessingHistoryError):
            self.recorder.record(
                self.manifest,
                self.request,
                status="Failed",
                started_at="2026-12-28T10:00:00Z",
                completed_at="2026-12-28T09:00:00Z",
            )

    def test_rejects_duplicate_processing_id(self):
        self.recorder.record(
            self.manifest,
            self.request,
            result=make_result(),
            processing_id="PROC_001",
        )

        with self.assertRaises(MaterialProcessingHistoryError):
            self.recorder.record(
                self.manifest,
                self.request,
                result=make_result(),
                processing_id="PROC_001",
            )

    def test_rejects_result_with_wrong_material(self):
        with self.assertRaises(MaterialProcessingHistoryError):
            self.recorder.record(
                self.manifest,
                self.request,
                result=make_result(material_id="MAT_002"),
            )

    def test_rejects_result_with_wrong_operation(self):
        with self.assertRaises(MaterialProcessingHistoryError):
            self.recorder.record(
                self.manifest,
                self.request,
                result=make_result(operation="OtherOperation"),
            )

    def test_does_not_append_invalid_record(self):
        with self.assertRaises(MaterialProcessingHistoryError):
            self.recorder.record(
                self.manifest,
                self.request,
                status="Failed",
                input_file_ids=["MISSING"],
            )

        self.assertEqual(
            self.manifest["production"]["processingHistory"],
            [],
        )

    def test_invalid_processor_name_is_rejected(self):
        with self.assertRaises(ValueError):
            MaterialProcessingHistoryRecorder(processor_name=" ")


class MaterialProcessingExecutorTests(unittest.TestCase):

    def setUp(self):
        self.manifest = make_manifest()
        self.request = make_request()
        self.processor = FakeMaterialProcessor()
        self.executor = MaterialProcessingExecutor(self.processor)

    def test_successful_execution_returns_result(self):
        result = self.executor.process(
            self.manifest,
            self.request,
        )

        self.assertIs(result, self.processor.result)

    def test_successful_execution_calls_processor(self):
        self.executor.process(
            self.manifest,
            self.request,
        )

        self.assertEqual(self.processor.call_count, 1)

    def test_successful_execution_appends_history(self):
        self.executor.process(
            self.manifest,
            self.request,
        )

        history = self.manifest["production"]["processingHistory"]

        self.assertEqual(len(history), 1)
        self.assertEqual(history[0]["status"], "Completed")

    def test_successful_execution_records_input_file_ids(self):
        self.executor.process(
            self.manifest,
            self.request,
            input_file_ids=["SRC_001", "TEX_001"],
        )

        history = self.manifest["production"]["processingHistory"]

        self.assertEqual(
            history[0]["inputFileIds"],
            ["SRC_001", "TEX_001"],
        )

    def test_successful_execution_registers_output_file(self):
        self.processor.result = make_result(
            output_file_ids=["OUT_001"],
        )

        self.executor.process(
            self.manifest,
            self.request,
            output_file_records=[make_output_record()],
        )

        registered_ids = {
            record["fileId"]
            for record in self.manifest["files"]
        }

        self.assertIn("OUT_001", registered_ids)

    def test_history_references_registered_output(self):
        self.processor.result = make_result(
            output_file_ids=["OUT_001"],
        )

        self.executor.process(
            self.manifest,
            self.request,
            output_file_records=[make_output_record()],
        )

        history = self.manifest["production"]["processingHistory"]

        self.assertEqual(
            history[0]["outputFileIds"],
            ["OUT_001"],
        )

    def test_already_registered_output_needs_no_new_record(self):
        self.processor.result = make_result(
            output_file_ids=["TEX_001"],
        )

        self.executor.process(
            self.manifest,
            self.request,
        )

        self.assertEqual(len(self.manifest["files"]), 2)

    def test_execution_without_outputs_is_supported(self):
        self.processor.result = make_result()

        result = self.executor.process(
            self.manifest,
            self.request,
        )

        self.assertEqual(result.output_file_ids, [])

    def test_failed_result_is_recorded(self):
        self.processor.result = make_result(status="Failed")

        self.executor.process(
            self.manifest,
            self.request,
        )

        history = self.manifest["production"]["processingHistory"]

        self.assertEqual(history[0]["status"], "Failed")

    def test_skipped_result_is_recorded(self):
        self.processor.result = make_result(status="Skipped")

        self.executor.process(
            self.manifest,
            self.request,
        )

        history = self.manifest["production"]["processingHistory"]

        self.assertEqual(history[0]["status"], "Skipped")

    def test_processor_exception_is_propagated(self):
        self.processor.error = RuntimeError("Handler failed")

        with self.assertRaises(RuntimeError):
            self.executor.process(
                self.manifest,
                self.request,
            )

    def test_processor_exception_creates_failed_history(self):
        self.processor.error = RuntimeError("Handler failed")

        with self.assertRaises(RuntimeError):
            self.executor.process(
                self.manifest,
                self.request,
                input_file_ids=["SRC_001"],
            )

        history = self.manifest["production"]["processingHistory"]

        self.assertEqual(len(history), 1)
        self.assertEqual(history[0]["status"], "Failed")
        self.assertEqual(history[0]["inputFileIds"], ["SRC_001"])
        self.assertEqual(history[0]["outputFileIds"], [])

    def test_invalid_input_file_id_prevents_execution(self):
        with self.assertRaises(MaterialProcessingExecutionError):
            self.executor.process(
                self.manifest,
                self.request,
                input_file_ids=["MISSING"],
            )

        self.assertEqual(self.processor.call_count, 0)

    def test_duplicate_input_file_ids_are_rejected(self):
        with self.assertRaises(MaterialProcessingExecutionError):
            self.executor.process(
                self.manifest,
                self.request,
                input_file_ids=["SRC_001", "SRC_001"],
            )

        self.assertEqual(self.processor.call_count, 0)

    def test_missing_output_record_rejects_integration(self):
        self.processor.result = make_result(
            output_file_ids=["OUT_001"],
        )

        with self.assertRaises(MaterialProcessingExecutionError):
            self.executor.process(
                self.manifest,
                self.request,
            )

        history = self.manifest["production"]["processingHistory"]

        self.assertEqual(len(history), 1)
        self.assertEqual(history[0]["status"], "Failed")

    def test_failed_integration_does_not_register_partial_files(self):
        self.processor.result = make_result(
            output_file_ids=["OUT_001", "OUT_002"],
        )

        with self.assertRaises(MaterialProcessingExecutionError):
            self.executor.process(
                self.manifest,
                self.request,
                output_file_records=[make_output_record("OUT_001")],
            )

        registered_ids = {
            record["fileId"]
            for record in self.manifest["files"]
        }

        self.assertNotIn("OUT_001", registered_ids)
        self.assertNotIn("OUT_002", registered_ids)

    def test_unreferenced_output_record_is_rejected(self):
        with self.assertRaises(MaterialProcessingExecutionError):
            self.executor.process(
                self.manifest,
                self.request,
                output_file_records=[make_output_record()],
            )

        self.assertEqual(len(self.manifest["files"]), 2)

    def test_duplicate_output_records_are_rejected(self):
        self.processor.result = make_result(
            output_file_ids=["OUT_001"],
        )

        with self.assertRaises(MaterialProcessingExecutionError):
            self.executor.process(
                self.manifest,
                self.request,
                output_file_records=[
                    make_output_record(),
                    make_output_record(),
                ],
            )

    def test_output_record_missing_required_field_is_rejected(self):
        self.processor.result = make_result(
            output_file_ids=["OUT_001"],
        )

        invalid_record = make_output_record()
        del invalid_record["format"]

        with self.assertRaises(MaterialProcessingExecutionError):
            self.executor.process(
                self.manifest,
                self.request,
                output_file_records=[invalid_record],
            )

    def test_non_object_output_record_is_rejected(self):
        self.processor.result = make_result(
            output_file_ids=["OUT_001"],
        )

        with self.assertRaises(MaterialProcessingExecutionError):
            self.executor.process(
                self.manifest,
                self.request,
                output_file_records=["OUT_001"],
            )

    def test_caller_processing_id_is_preserved(self):
        self.executor.process(
            self.manifest,
            self.request,
            processing_id="PROC_CUSTOM",
        )

        history = self.manifest["production"]["processingHistory"]

        self.assertEqual(
            history[0]["processingId"],
            "PROC_CUSTOM",
        )

    def test_unrelated_manifest_sections_are_preserved(self):
        original_materials = copy.deepcopy(self.manifest["materials"])
        original_textures = copy.deepcopy(self.manifest["textures"])
        original_custom = copy.deepcopy(self.manifest["customSection"])

        self.executor.process(
            self.manifest,
            self.request,
        )

        self.assertEqual(self.manifest["materials"], original_materials)
        self.assertEqual(self.manifest["textures"], original_textures)
        self.assertEqual(self.manifest["customSection"], original_custom)

    def test_invalid_processor_is_rejected(self):
        with self.assertRaises(ValueError):
            MaterialProcessingExecutor(None)


if __name__ == "__main__":
    unittest.main()