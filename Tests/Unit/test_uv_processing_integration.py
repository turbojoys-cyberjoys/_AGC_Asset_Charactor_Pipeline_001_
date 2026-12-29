
"""Tests for UV processing history recording and execution."""

import unittest
from copy import deepcopy
from datetime import datetime, timezone

from Pipeline.Processing.UV.UVProcessingRequest import (
    UVProcessingRequest,
)
from Pipeline.Processing.UV.UVProcessingResult import (
    UVProcessingResult,
)
from Pipeline.Processing.UV.UVProcessor import (
    UVProcessor,
    UVProcessingError,
)
from Pipeline.Processing.UV.UVProcessingHistoryRecorder import (
    UVProcessingHistoryRecorder,
)
from Pipeline.Processing.UV.UVProcessingExecutor import (
    UVProcessingExecutor,
    UVProcessingExecutionError,
)


class TestUVProcessingHistoryRecorder(unittest.TestCase):
    """Verify UV processing history record creation and validation."""

    def setUp(self):
        # Provide a manifest with one registered mesh and source file.
        self.manifest = {
            "files": [
                {
                    "fileId": "SRC_001",
                    "role": "GeometrySource",
                    "path": "02_Source/body.fbx",
                    "format": "FBX",
                },
                {
                    "fileId": "UV_001",
                    "role": "UVData",
                    "path": "03_Working/body_uv.fbx",
                    "format": "FBX",
                },
            ],
            "geometry": {
                "meshes": [
                    {
                        "meshId": "MSH_001",
                        "sourceFileId": "SRC_001",
                    },
                ],
            },
            "production": {
                "processingHistory": [],
            },
        }

        self.request = UVProcessingRequest(
            "MSH_001",
            "UnwrapUVs",
            {"uvSetId": "UV0"},
        )

        self.result = UVProcessingResult(
            "MSH_001",
            "UnwrapUVs",
            status="Completed",
            output_file_ids=["UV_001"],
        )

        self.recorder = UVProcessingHistoryRecorder()

        self.started_at = "2026-12-28T08:00:00+00:00"
        self.completed_at = "2026-12-28T08:01:00+00:00"

    def test_record_completed_operation(self):
        # A valid completed operation should append one history record.
        record = self.recorder.record(
            self.manifest,
            self.request,
            self.result,
            started_at=self.started_at,
            completed_at=self.completed_at,
        )

        self.assertEqual(record["status"], "Completed")
        self.assertEqual(
            self.manifest["production"]["processingHistory"],
            [record],
        )

    def test_record_uses_configured_processor_name(self):
        # The configured processor identity should be retained in history.
        recorder = UVProcessingHistoryRecorder("CustomUVProcessor")

        record = recorder.record(
            self.manifest,
            self.request,
            self.result,
            started_at=self.started_at,
            completed_at=self.completed_at,
        )

        self.assertEqual(record["processor"], "CustomUVProcessor")

    def test_record_generates_processing_id(self):
        # Generated processing IDs should use the shared PROC_ prefix.
        record = self.recorder.record(
            self.manifest,
            self.request,
            self.result,
            started_at=self.started_at,
            completed_at=self.completed_at,
        )

        self.assertTrue(record["processingId"].startswith("PROC_"))

    def test_record_accepts_custom_processing_id(self):
        # Callers may provide a stable processing ID when coordinating
        # an operation across multiple pipeline components.
        record = self.recorder.record(
            self.manifest,
            self.request,
            self.result,
            started_at=self.started_at,
            completed_at=self.completed_at,
            processing_id="PROC_CUSTOM_001",
        )

        self.assertEqual(
            record["processingId"],
            "PROC_CUSTOM_001",
        )

    def test_record_resolves_mesh_source_file_as_input(self):
        # The mesh's registered source file should be recorded automatically.
        record = self.recorder.record(
            self.manifest,
            self.request,
            self.result,
            started_at=self.started_at,
            completed_at=self.completed_at,
        )

        self.assertEqual(record["inputFileIds"], ["SRC_001"])

    def test_record_preserves_output_file_ids(self):
        # The output file references should match the processor result.
        record = self.recorder.record(
            self.manifest,
            self.request,
            self.result,
            started_at=self.started_at,
            completed_at=self.completed_at,
        )

        self.assertEqual(record["outputFileIds"], ["UV_001"])

    def test_record_failed_operation_without_result(self):
        # Processor exceptions can still produce a failed history record.
        record = self.recorder.record(
            self.manifest,
            self.request,
            result=None,
            status="Failed",
            started_at=self.started_at,
            completed_at=self.completed_at,
        )

        self.assertEqual(record["status"], "Failed")
        self.assertEqual(record["outputFileIds"], [])

    def test_record_skipped_operation(self):
        # Skipped operations are valid terminal processing outcomes.
        skipped_result = UVProcessingResult(
            "MSH_001",
            "UnwrapUVs",
            status="Skipped",
        )

        record = self.recorder.record(
            self.manifest,
            self.request,
            skipped_result,
            started_at=self.started_at,
            completed_at=self.completed_at,
        )

        self.assertEqual(record["status"], "Skipped")

    def test_record_deep_copies_parameters(self):
        # Later request changes must not modify an existing history record.
        record = self.recorder.record(
            self.manifest,
            self.request,
            self.result,
            started_at=self.started_at,
            completed_at=self.completed_at,
        )

        self.request.parameters["uvSetId"] = "UV1"

        self.assertEqual(
            record["parameters"]["uvSetId"],
            "UV0",
        )

    def test_record_rejects_unknown_output_file(self):
        # History must not reference output files absent from the registry.
        result = UVProcessingResult(
            "MSH_001",
            "UnwrapUVs",
            output_file_ids=["UNKNOWN"],
        )

        with self.assertRaises(ValueError):
            self.recorder.record(
                self.manifest,
                self.request,
                result,
                started_at=self.started_at,
                completed_at=self.completed_at,
            )

        self.assertEqual(
            self.manifest["production"]["processingHistory"],
            [],
        )

    def test_record_rejects_unknown_mesh(self):
        # An unregistered mesh cannot produce a valid processing record.
        request = UVProcessingRequest("MSH_UNKNOWN", "UnwrapUVs")

        with self.assertRaises(ValueError):
            self.recorder.record(
                self.manifest,
                request,
                status="Failed",
                started_at=self.started_at,
                completed_at=self.completed_at,
            )

    def test_record_rejects_unknown_source_file(self):
        # A mesh must resolve to an existing central file registry entry.
        self.manifest["geometry"]["meshes"][0]["sourceFileId"] = "UNKNOWN"

        with self.assertRaises(ValueError):
            self.recorder.record(
                self.manifest,
                self.request,
                status="Failed",
                started_at=self.started_at,
                completed_at=self.completed_at,
            )

    def test_record_rejects_duplicate_mesh_ids(self):
        # Ambiguous mesh identity must not be accepted by the recorder.
        self.manifest["geometry"]["meshes"].append(
            deepcopy(self.manifest["geometry"]["meshes"][0])
        )

        with self.assertRaises(ValueError):
            self.recorder.record(
                self.manifest,
                self.request,
                status="Failed",
                started_at=self.started_at,
                completed_at=self.completed_at,
            )

    def test_record_rejects_invalid_status(self):
        # Only the three standard processing statuses are valid.
        with self.assertRaises(ValueError):
            self.recorder.record(
                self.manifest,
                self.request,
                status="Unknown",
                started_at=self.started_at,
                completed_at=self.completed_at,
            )

    def test_record_rejects_result_mesh_mismatch(self):
        # A result for another mesh must not be recorded against this request.
        result = UVProcessingResult(
            "MSH_OTHER",
            "UnwrapUVs",
        )

        with self.assertRaises(ValueError):
            self.recorder.record(
                self.manifest,
                self.request,
                result,
                started_at=self.started_at,
                completed_at=self.completed_at,
            )

    def test_record_rejects_result_operation_mismatch(self):
        # A result for another operation must not be recorded against
        # the submitted request.
        result = UVProcessingResult(
            "MSH_001",
            "PackUVIslands",
        )

        with self.assertRaises(ValueError):
            self.recorder.record(
                self.manifest,
                self.request,
                result,
                started_at=self.started_at,
                completed_at=self.completed_at,
            )

    def test_record_rejects_duplicate_output_ids(self):
        # Duplicate file references are invalid even if the file exists.
        result = UVProcessingResult(
            "MSH_001",
            "UnwrapUVs",
            output_file_ids=["UV_001", "UV_001"],
        )

        with self.assertRaises(ValueError):
            self.recorder.record(
                self.manifest,
                self.request,
                result,
                started_at=self.started_at,
                completed_at=self.completed_at,
            )

    def test_record_rejects_duplicate_processing_id(self):
        # Processing IDs must remain unique in the history.
        self.recorder.record(
            self.manifest,
            self.request,
            self.result,
            started_at=self.started_at,
            completed_at=self.completed_at,
            processing_id="PROC_DUPLICATE",
        )

        with self.assertRaises(ValueError):
            self.recorder.record(
                self.manifest,
                self.request,
                self.result,
                started_at=self.started_at,
                completed_at=self.completed_at,
                processing_id="PROC_DUPLICATE",
            )

    def test_record_rejects_invalid_started_timestamp(self):
        # Invalid ISO timestamps must not be appended to history.
        with self.assertRaises(ValueError):
            self.recorder.record(
                self.manifest,
                self.request,
                self.result,
                started_at="not-a-timestamp",
                completed_at=self.completed_at,
            )

    def test_record_rejects_timezone_naive_timestamp(self):
        # Timestamps without timezone information are ambiguous.
        with self.assertRaises(ValueError):
            self.recorder.record(
                self.manifest,
                self.request,
                self.result,
                started_at="2026-12-28T08:00:00",
                completed_at=self.completed_at,
            )

    def test_record_rejects_completion_before_start(self):
        # Completion must not precede the operation start.
        with self.assertRaises(ValueError):
            self.recorder.record(
                self.manifest,
                self.request,
                self.result,
                started_at=self.completed_at,
                completed_at=self.started_at,
            )

    def test_record_rejects_missing_processing_history(self):
        # The recorder requires the established manifest history container.
        del self.manifest["production"]["processingHistory"]

        with self.assertRaises(ValueError):
            self.recorder.record(
                self.manifest,
                self.request,
                self.result,
                started_at=self.started_at,
                completed_at=self.completed_at,
            )

    def test_record_does_not_append_after_validation_failure(self):
        # Failed validation must leave the existing history unchanged.
        original_history = [
            {
                "processingId": "PROC_EXISTING",
                "processor": "ExistingProcessor",
            }
        ]
        self.manifest["production"]["processingHistory"] = deepcopy(
            original_history
        )

        with self.assertRaises(ValueError):
            self.recorder.record(
                self.manifest,
                self.request,
                status="Invalid",
                started_at=self.started_at,
                completed_at=self.completed_at,
            )

        self.assertEqual(
            self.manifest["production"]["processingHistory"],
            original_history,
        )


class TestUVProcessingExecutor(unittest.TestCase):
    """Verify UV processing execution and manifest integration."""

    def setUp(self):
        # Provide the minimum established manifest structure required
        # by the UV processor and processing history recorder.
        self.manifest = {
            "metadata": {
                "assetId": "CHR_TEST_001",
            },
            "files": [
                {
                    "fileId": "SRC_001",
                    "role": "GeometrySource",
                    "path": "02_Source/body.fbx",
                    "format": "FBX",
                },
            ],
            "geometry": {
                "meshes": [
                    {
                        "meshId": "MSH_001",
                        "sourceFileId": "SRC_001",
                    },
                ],
            },
            "production": {
                "processingHistory": [],
            },
        }

        self.request = UVProcessingRequest(
            "MSH_001",
            "UnwrapUVs",
            {"uvSetId": "UV0"},
        )

        self.processor = UVProcessor()
        self.executor = UVProcessingExecutor(self.processor)

        # Register a predictable handler for normal execution tests.
        self.processor.register_handler(
            "UnwrapUVs",
            self._completed_handler,
        )

        self.output_record = {
            "fileId": "UV_001",
            "role": "UVData",
            "path": "03_Working/body_uv.fbx",
            "format": "FBX",
        }

    @staticmethod
    def _completed_handler(request, mesh, source_file):
        # Return one new file reference without modifying the supplied data.
        return UVProcessingResult(
            request.mesh_id,
            request.operation,
            status="Completed",
            output_file_ids=["UV_001"],
        )

    def test_executor_registers_new_output_file(self):
        # A new result output must be registered through the file manager.
        result = self.executor.process(
            self.manifest,
            self.request,
            output_file_records=[self.output_record],
        )

        self.assertTrue(result.is_success)
        self.assertIsNotNone(
            next(
                (
                    item
                    for item in self.manifest["files"]
                    if item["fileId"] == "UV_001"
                ),
                None,
            )
        )

    def test_executor_records_processing_history(self):
        # Successful execution must append one processing history record.
        self.executor.process(
            self.manifest,
            self.request,
            output_file_records=[self.output_record],
        )

        history = self.manifest["production"]["processingHistory"]

        self.assertEqual(len(history), 1)
        self.assertEqual(history[0]["operation"], "UnwrapUVs")
        self.assertEqual(history[0]["status"], "Completed")

    def test_executor_records_source_file_as_input(self):
        # The history recorder should resolve the mesh's source file.
        self.executor.process(
            self.manifest,
            self.request,
            output_file_records=[self.output_record],
        )

        history = self.manifest["production"]["processingHistory"]

        self.assertEqual(history[0]["inputFileIds"], ["SRC_001"])

    def test_executor_records_output_file_as_output(self):
        # The new output file must be referenced by the history record.
        self.executor.process(
            self.manifest,
            self.request,
            output_file_records=[self.output_record],
        )

        history = self.manifest["production"]["processingHistory"]

        self.assertEqual(history[0]["outputFileIds"], ["UV_001"])

    def test_executor_accepts_custom_processing_id(self):
        # The executor should pass the caller's ID to the history recorder.
        self.executor.process(
            self.manifest,
            self.request,
            output_file_records=[self.output_record],
            processing_id="PROC_UV_CUSTOM",
        )

        history = self.manifest["production"]["processingHistory"]

        self.assertEqual(
            history[0]["processingId"],
            "PROC_UV_CUSTOM",
        )

    def test_executor_accepts_already_registered_output(self):
        # Existing output files do not require another registration record.
        self.manifest["files"].append(deepcopy(self.output_record))

        self.executor.process(
            self.manifest,
            self.request,
        )

        self.assertEqual(
            len(
                [
                    item
                    for item in self.manifest["files"]
                    if item["fileId"] == "UV_001"
                ]
            ),
            1,
        )

    def test_executor_rejects_record_for_existing_output(self):
        # Supplying a second record for an existing ID is ambiguous.
        self.manifest["files"].append(deepcopy(self.output_record))

        with self.assertRaises(UVProcessingExecutionError):
            self.executor.process(
                self.manifest,
                self.request,
                output_file_records=[self.output_record],
            )

    def test_executor_accepts_result_without_output_files(self):
        # Operations that produce no separate file can still be recorded.
        processor = UVProcessor()
        processor.register_handler(
            "UnwrapUVs",
            lambda request, mesh, source_file: UVProcessingResult(
                request.mesh_id,
                request.operation,
                status="Completed",
            ),
        )

        executor = UVProcessingExecutor(processor)

        result = executor.process(
            self.manifest,
            self.request,
        )

        self.assertTrue(result.is_success)
        self.assertEqual(
            self.manifest["production"]["processingHistory"][0][
                "outputFileIds"
            ],
            [],
        )

    def test_executor_commits_failed_result_history(self):
        # A handler-reported failure is a valid result and should be recorded.
        processor = UVProcessor()
        processor.register_handler(
            "UnwrapUVs",
            lambda request, mesh, source_file: UVProcessingResult(
                request.mesh_id,
                request.operation,
                status="Failed",
                error="Unwrap failed.",
            ),
        )

        executor = UVProcessingExecutor(processor)

        result = executor.process(
            self.manifest,
            self.request,
        )

        self.assertEqual(result.status, "Failed")
        self.assertEqual(
            self.manifest["production"]["processingHistory"][0]["status"],
            "Failed",
        )

    def test_executor_commits_skipped_result_history(self):
        # A skipped result should also be retained in processing history.
        processor = UVProcessor()
        processor.register_handler(
            "UnwrapUVs",
            lambda request, mesh, source_file: UVProcessingResult(
                request.mesh_id,
                request.operation,
                status="Skipped",
            ),
        )

        executor = UVProcessingExecutor(processor)

        result = executor.process(
            self.manifest,
            self.request,
        )

        self.assertEqual(result.status, "Skipped")
        self.assertEqual(
            self.manifest["production"]["processingHistory"][0]["status"],
            "Skipped",
        )

    def test_executor_rejects_missing_new_output_record(self):
        # A new output ID must have a matching file record.
        with self.assertRaises(UVProcessingExecutionError):
            self.executor.process(self.manifest, self.request)

        # The failed integration must not leave the output file registered.
        self.assertIsNone(
            next(
                (
                    item
                    for item in self.manifest["files"]
                    if item["fileId"] == "UV_001"
                ),
                None,
            )
        )

        self.assertEqual(
            self.manifest["production"]["processingHistory"][0]["status"],
            "Failed",
        )

    def test_executor_rejects_unexpected_output_record(self):
        # Extra file records must not be silently registered.
        unexpected_record = {
            "fileId": "UV_UNUSED",
            "role": "UVData",
            "path": "03_Working/unused.fbx",
            "format": "FBX",
        }

        with self.assertRaises(UVProcessingExecutionError):
            self.executor.process(
                self.manifest,
                self.request,
                output_file_records=[
                    self.output_record,
                    unexpected_record,
                ],
            )

        self.assertFalse(
            any(
                item["fileId"] == "UV_001"
                or item["fileId"] == "UV_UNUSED"
                for item in self.manifest["files"]
            )
        )

    def test_executor_rejects_duplicate_output_records(self):
        # Duplicate file records must be rejected before manifest commit.
        with self.assertRaises(UVProcessingExecutionError):
            self.executor.process(
                self.manifest,
                self.request,
                output_file_records=[
                    self.output_record,
                    deepcopy(self.output_record),
                ],
            )

        self.assertEqual(
            len(self.manifest["files"]),
            1,
        )

    def test_executor_rejects_invalid_output_file_record(self):
        # The central file manager must reject incomplete file records.
        invalid_record = {
            "fileId": "UV_001",
            "role": "UVData",
        }

        with self.assertRaises(UVProcessingExecutionError):
            self.executor.process(
                self.manifest,
                self.request,
                output_file_records=[invalid_record],
            )

        self.assertEqual(
            len(self.manifest["files"]),
            1,
        )

    def test_executor_records_failure_when_processor_raises(self):
        # An exception from the processor must leave a Failed history record.
        processor = UVProcessor()

        def failing_handler(request, mesh, source_file):
            raise RuntimeError("Simulated UV failure.")

        processor.register_handler("UnwrapUVs", failing_handler)
        executor = UVProcessingExecutor(processor)

        with self.assertRaises(UVProcessingError):
            executor.process(self.manifest, self.request)

        history = self.manifest["production"]["processingHistory"]

        self.assertEqual(len(history), 1)
        self.assertEqual(history[0]["status"], "Failed")
        self.assertEqual(history[0]["outputFileIds"], [])

    def test_executor_preserves_original_processor_exception(self):
        # The processor's exception should not be replaced by a wrapper.
        processor = UVProcessor()

        def failing_handler(request, mesh, source_file):
            raise RuntimeError("Original failure.")

        processor.register_handler("UnwrapUVs", failing_handler)
        executor = UVProcessingExecutor(processor)

        with self.assertRaises(UVProcessingError) as context:
            executor.process(self.manifest, self.request)

        self.assertIn(
            "Original failure.",
            str(context.exception),
        )

    def test_executor_rolls_back_files_when_history_integration_fails(self):
        # A history failure must discard staged output file registrations.
        class FailingRecorder:
            def record(self, *args, **kwargs):
                raise ValueError("Simulated history failure.")

        executor = UVProcessingExecutor(
            self.processor,
            history_recorder=FailingRecorder(),
        )

        with self.assertRaises(UVProcessingExecutionError):
            executor.process(
                self.manifest,
                self.request,
                output_file_records=[self.output_record],
            )

        self.assertEqual(len(self.manifest["files"]), 1)

    def test_executor_retains_failure_history_after_integration_failure(self):
        # The original manifest should retain a failure record when
        # the staged integration fails.
        class FailingRecorder:
            def record(self, *args, **kwargs):
                if args[0] is not None and args[0] is not self.manifest:
                    raise ValueError("Simulated history failure.")

        # Use an explicit recorder that fails only for the staged manifest.
        original_manifest = self.manifest

        class StagedFailingRecorder:
            def record(inner_self, manifest, request, **kwargs):
                if manifest is not original_manifest:
                    raise ValueError("Simulated staged history failure.")

                return UVProcessingHistoryRecorder().record(
                    manifest,
                    request,
                    **kwargs
                )

        executor = UVProcessingExecutor(
            self.processor,
            history_recorder=StagedFailingRecorder(),
        )

        with self.assertRaises(UVProcessingExecutionError):
            executor.process(
                self.manifest,
                self.request,
                output_file_records=[self.output_record],
            )

        history = self.manifest["production"]["processingHistory"]

        self.assertEqual(len(history), 1)
        self.assertEqual(history[0]["status"], "Failed")
        self.assertEqual(len(self.manifest["files"]), 1)

    def test_executor_does_not_modify_unrelated_manifest_sections(self):
        # Only the file registry and processing history belong to this
        # executor's integration commit.
        original_metadata = deepcopy(self.manifest["metadata"])
        original_geometry = deepcopy(self.manifest["geometry"])

        self.executor.process(
            self.manifest,
            self.request,
            output_file_records=[self.output_record],
        )

        self.assertEqual(self.manifest["metadata"], original_metadata)
        self.assertEqual(self.manifest["geometry"], original_geometry)

    def test_executor_uses_staged_manifest_for_processor(self):
        # Handler mutations must not leak into unrelated original sections.
        def mutating_handler(request, mesh, source_file):
            mesh["unexpectedField"] = True
            source_file["unexpectedField"] = True

            return UVProcessingResult(
                request.mesh_id,
                request.operation,
                status="Completed",
            )

        processor = UVProcessor()
        processor.register_handler("UnwrapUVs", mutating_handler)
        executor = UVProcessingExecutor(processor)

        executor.process(self.manifest, self.request)

        self.assertNotIn(
            "unexpectedField",
            self.manifest["geometry"]["meshes"][0],
        )
        self.assertNotIn(
            "unexpectedField",
            self.manifest["files"][0],
        )

    def test_executor_rejects_invalid_manifest(self):
        # The executor must reject a non-object manifest before processing.
        with self.assertRaises(UVProcessingExecutionError):
            self.executor.process(None, self.request)

    def test_executor_rejects_invalid_processor(self):
        # A processor without a process method cannot be integrated.
        with self.assertRaises(ValueError):
            UVProcessingExecutor(object())

    def test_executor_generates_processing_id(self):
        # The default recorder should generate a processing identifier.
        self.executor.process(
            self.manifest,
            self.request,
            output_file_records=[self.output_record],
        )

        processing_id = (
            self.manifest["production"]["processingHistory"][0][
                "processingId"
            ]
        )

        self.assertTrue(processing_id.startswith("PROC_"))

    def test_executor_preserves_existing_history(self):
        # New operations must append without replacing earlier records.
        existing_record = {
            "processingId": "PROC_EXISTING",
            "processor": "ExistingProcessor",
            "operation": "ExistingOperation",
            "status": "Completed",
        }
        self.manifest["production"]["processingHistory"].append(
            deepcopy(existing_record)
        )

        self.executor.process(
            self.manifest,
            self.request,
            output_file_records=[self.output_record],
        )

        history = self.manifest["production"]["processingHistory"]

        self.assertEqual(len(history), 2)
        self.assertEqual(history[0], existing_record)

    def test_executor_failure_does_not_register_partial_outputs(self):
        # Processor exceptions must not commit any staged file changes.
        processor = UVProcessor()

        def failing_handler(request, mesh, source_file):
            raise RuntimeError("Processing failed.")

        processor.register_handler("UnwrapUVs", failing_handler)
        executor = UVProcessingExecutor(processor)

        original_files = deepcopy(self.manifest["files"])

        with self.assertRaises(UVProcessingError):
            executor.process(
                self.manifest,
                self.request,
                output_file_records=[self.output_record],
            )

        self.assertEqual(self.manifest["files"], original_files)


if __name__ == "__main__":
    unittest.main()
