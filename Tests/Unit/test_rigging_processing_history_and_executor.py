
import unittest
from copy import deepcopy
from types import SimpleNamespace

from Pipeline.Processing.Rigging.RiggingProcessingHistoryRecorder import (
    RiggingProcessingHistoryError,
    RiggingProcessingHistoryRecorder,
)
from Pipeline.Processing.Rigging.RiggingProcessingExecutor import (
    RiggingProcessingExecutionError,
    RiggingProcessingExecutor,
)


def create_manifest():
    """Create a minimal manifest with one skeleton and one mesh."""

    return {
        "files": [
            {
                "fileId": "FILE_SKELETON",
                "role": "Skeleton",
                "path": "04_Rigging/skeleton.fbx",
                "format": "fbx",
            },
            {
                "fileId": "FILE_MESH",
                "role": "Mesh",
                "path": "03_Working/body.fbx",
                "format": "fbx",
            },
        ],
        "rig": {
            "skeletons": [
                {
                    "skeletonId": "SKL_HUMANOID",
                    "skeletonName": "Humanoid",
                    "skeletonType": "Humanoid_2",
                    "sourceFileId": "FILE_SKELETON",
                }
            ]
        },
        "geometry": {
            "meshes": [
                {
                    "meshId": "MSH_BODY",
                    "sourceFileId": "FILE_MESH",
                }
            ]
        },
        "production": {
            "processingHistory": [],
        },
    }


def create_request(mesh_id=None):
    """Create a minimal rigging request."""

    return SimpleNamespace(
        skeleton_id="SKL_HUMANOID",
        mesh_id=mesh_id,
        operation="ValidateSkeleton",
        parameters={"strict": True},
    )


def create_result(
    mesh_id=None,
    status="Completed",
    output_file_ids=None,
):
    """Create a minimal rigging result."""

    return SimpleNamespace(
        skeleton_id="SKL_HUMANOID",
        mesh_id=mesh_id,
        operation="ValidateSkeleton",
        status=status,
        output_file_ids=(
            [] if output_file_ids is None else output_file_ids
        ),
        messages=[],
        error=None,
    )


class FakeRiggingProcessor:
    """Processor double for executor integration tests."""

    def __init__(self, result=None, exception=None):
        self.result = result
        self.exception = exception
        self.called = False

    def process(self, manifest, request):
        self.called = True

        if self.exception is not None:
            raise self.exception

        return self.result


class TestRiggingProcessingHistoryRecorder(unittest.TestCase):

    def setUp(self):
        self.manifest = create_manifest()
        self.recorder = RiggingProcessingHistoryRecorder()

    def test_record_skeleton_only_operation(self):
        # A skeleton-only operation should reference the skeleton source file.
        record = self.recorder.record(
            self.manifest,
            create_request(),
            create_result(),
            processing_id="PROC_TEST_001",
        )

        self.assertEqual(
            record["inputFileIds"],
            ["FILE_SKELETON"],
        )
        self.assertEqual(
            record["outputFileIds"],
            [],
        )
        self.assertEqual(
            record["processingId"],
            "PROC_TEST_001",
        )

    def test_record_operation_with_mesh(self):
        # A mesh operation should include both skeleton and mesh source files.
        record = self.recorder.record(
            self.manifest,
            create_request(mesh_id="MSH_BODY"),
            create_result(mesh_id="MSH_BODY"),
        )

        self.assertEqual(
            record["inputFileIds"],
            ["FILE_SKELETON", "FILE_MESH"],
        )

    def test_record_deduplicates_input_file_ids(self):
        # Shared source files should appear only once in the history record.
        self.manifest["geometry"]["meshes"][0]["sourceFileId"] = (
            "FILE_SKELETON"
        )

        record = self.recorder.record(
            self.manifest,
            create_request(mesh_id="MSH_BODY"),
            create_result(mesh_id="MSH_BODY"),
        )

        self.assertEqual(
            record["inputFileIds"],
            ["FILE_SKELETON"],
        )

    def test_record_generates_processing_id(self):
        # A record without a supplied ID should receive a generated PROC ID.
        record = self.recorder.record(
            self.manifest,
            create_request(),
            create_result(),
        )

        self.assertTrue(record["processingId"].startswith("PROC_"))

    def test_record_uses_configured_processor_name(self):
        # The recorder should preserve its configured processor identity.
        recorder = RiggingProcessingHistoryRecorder(
            processor_name="CustomRiggingProcessor"
        )

        record = recorder.record(
            self.manifest,
            create_request(),
            create_result(),
        )

        self.assertEqual(
            record["processor"],
            "CustomRiggingProcessor",
        )

    def test_record_copies_request_parameters(self):
        # Later request mutations must not alter the recorded parameters.
        request = create_request()

        record = self.recorder.record(
            self.manifest,
            request,
            create_result(),
        )

        request.parameters["strict"] = False

        self.assertEqual(
            record["parameters"],
            {"strict": True},
        )

    def test_record_appends_to_processing_history(self):
        # A successfully validated record should be appended exactly once.
        self.recorder.record(
            self.manifest,
            create_request(),
            create_result(),
        )

        self.assertEqual(
            len(self.manifest["production"]["processingHistory"]),
            1,
        )

    def test_record_rejects_missing_skeleton(self):
        # An unknown skeleton cannot produce a valid input file reference.
        request = create_request()
        request.skeleton_id = "SKL_MISSING"

        with self.assertRaises(RiggingProcessingHistoryError):
            self.recorder.record(
                self.manifest,
                request,
                create_result(),
            )

    def test_record_rejects_missing_skeleton_source_file(self):
        # A skeleton without a source file cannot be recorded as an input.
        self.manifest["rig"]["skeletons"][0].pop("sourceFileId")

        with self.assertRaises(RiggingProcessingHistoryError):
            self.recorder.record(
                self.manifest,
                create_request(),
                create_result(),
            )

    def test_record_rejects_missing_mesh(self):
        # A requested mesh must resolve to exactly one manifest mesh record.
        with self.assertRaises(RiggingProcessingHistoryError):
            self.recorder.record(
                self.manifest,
                create_request(mesh_id="MSH_MISSING"),
                create_result(mesh_id="MSH_MISSING"),
            )

    def test_record_rejects_result_skeleton_mismatch(self):
        # Result identity must match the request identity.
        result = create_result()
        result.skeleton_id = "SKL_OTHER"

        with self.assertRaises(RiggingProcessingHistoryError):
            self.recorder.record(
                self.manifest,
                create_request(),
                result,
            )

    def test_record_rejects_result_mesh_mismatch(self):
        # Optional mesh identity must also match the request.
        result = create_result(mesh_id="MSH_OTHER")

        with self.assertRaises(RiggingProcessingHistoryError):
            self.recorder.record(
                self.manifest,
                create_request(mesh_id="MSH_BODY"),
                result,
            )

    def test_record_rejects_invalid_status(self):
        # Only the common processing status values are accepted.
        with self.assertRaises(RiggingProcessingHistoryError):
            self.recorder.record(
                self.manifest,
                create_request(),
                create_result(status="Unknown"),
            )

    def test_record_rejects_unregistered_output_file(self):
        # Every output file reference must resolve through the file registry.
        with self.assertRaises(RiggingProcessingHistoryError):
            self.recorder.record(
                self.manifest,
                create_request(),
                create_result(output_file_ids=["FILE_MISSING"]),
            )

    def test_record_does_not_append_invalid_record(self):
        # Failed validation must leave the original history unchanged.
        with self.assertRaises(RiggingProcessingHistoryError):
            self.recorder.record(
                self.manifest,
                create_request(),
                create_result(output_file_ids=["FILE_MISSING"]),
            )

        self.assertEqual(
            self.manifest["production"]["processingHistory"],
            [],
        )


class TestRiggingProcessingExecutor(unittest.TestCase):

    def setUp(self):
        self.manifest = create_manifest()

    def create_output_file_record(self):
        # Use a valid file record that can be registered by the file manager.
        return {
            "fileId": "FILE_RIGGED",
            "role": "Skeleton",
            "path": "04_Rigging/rigged.fbx",
            "format": "fbx",
        }

    def test_successful_processing_commits_output_and_history(self):
        # Successful processing should commit both registry and history changes.
        result = create_result(
            output_file_ids=["FILE_RIGGED"]
        )
        processor = FakeRiggingProcessor(result=result)
        executor = RiggingProcessingExecutor(processor)

        returned_result = executor.process(
            self.manifest,
            create_request(),
            output_file_records=[
                self.create_output_file_record()
            ],
        )

        self.assertIs(returned_result, result)
        self.assertTrue(processor.called)

        registered_ids = [
            record["fileId"]
            for record in self.manifest["files"]
        ]

        self.assertIn("FILE_RIGGED", registered_ids)
        self.assertEqual(
            len(self.manifest["production"]["processingHistory"]),
            1,
        )

    def test_successful_processing_can_use_existing_output_file(self):
        # An output already registered in the manifest needs no new file record.
        self.manifest["files"].append(
            self.create_output_file_record()
        )

        result = create_result(
            output_file_ids=["FILE_RIGGED"]
        )
        executor = RiggingProcessingExecutor(
            FakeRiggingProcessor(result=result)
        )

        executor.process(
            self.manifest,
            create_request(),
        )

        self.assertEqual(
            len(self.manifest["production"]["processingHistory"]),
            1,
        )

    def test_failed_result_is_recorded(self):
        # A processor-reported failure should be retained in processing history.
        result = create_result(status="Failed")
        executor = RiggingProcessingExecutor(
            FakeRiggingProcessor(result=result)
        )

        executor.process(
            self.manifest,
            create_request(),
        )

        history = self.manifest["production"]["processingHistory"]

        self.assertEqual(len(history), 1)
        self.assertEqual(history[0]["status"], "Failed")

    def test_skipped_result_is_recorded(self):
        # A skipped operation is still a valid processing-history event.
        result = create_result(status="Skipped")
        executor = RiggingProcessingExecutor(
            FakeRiggingProcessor(result=result)
        )

        executor.process(
            self.manifest,
            create_request(),
        )

        history = self.manifest["production"]["processingHistory"]

        self.assertEqual(len(history), 1)
        self.assertEqual(history[0]["status"], "Skipped")

    def test_processor_exception_records_failure_and_reraises(self):
        # Processor exceptions should retain failure history and propagate.
        processor_error = RuntimeError("Processor failed")
        executor = RiggingProcessingExecutor(
            FakeRiggingProcessor(exception=processor_error)
        )

        with self.assertRaisesRegex(RuntimeError, "Processor failed"):
            executor.process(
                self.manifest,
                create_request(),
            )

        history = self.manifest["production"]["processingHistory"]

        self.assertEqual(len(history), 1)
        self.assertEqual(history[0]["status"], "Failed")

    def test_integration_failure_rolls_back_output_registration(self):
        # Invalid output integration must not leave a partially registered file.
        result = create_result(
            output_file_ids=["FILE_RIGGED"]
        )
        executor = RiggingProcessingExecutor(
            FakeRiggingProcessor(result=result)
        )

        with self.assertRaises(RiggingProcessingExecutionError):
            executor.process(
                self.manifest,
                create_request(),
                output_file_records=[
                    {
                        "fileId": "FILE_RIGGED",
                        "role": "Skeleton",
                        "path": "",
                        "format": "fbx",
                    }
                ],
            )

        registered_ids = [
            record["fileId"]
            for record in self.manifest["files"]
        ]

        self.assertNotIn("FILE_RIGGED", registered_ids)

        history = self.manifest["production"]["processingHistory"]

        self.assertEqual(len(history), 1)
        self.assertEqual(history[0]["status"], "Failed")

    def test_missing_output_registration_rolls_back(self):
        # A declared output without a registered file must fail integration.
        result = create_result(
            output_file_ids=["FILE_MISSING"]
        )
        executor = RiggingProcessingExecutor(
            FakeRiggingProcessor(result=result)
        )

        with self.assertRaises(RiggingProcessingExecutionError):
            executor.process(
                self.manifest,
                create_request(),
            )

        history = self.manifest["production"]["processingHistory"]

        self.assertEqual(len(history), 1)
        self.assertEqual(history[0]["status"], "Failed")

    def test_failed_result_cannot_declare_output_files(self):
        # Failed operations must not publish output file references.
        result = create_result(
            status="Failed",
            output_file_ids=["FILE_MISSING"],
        )
        executor = RiggingProcessingExecutor(
            FakeRiggingProcessor(result=result)
        )

        with self.assertRaises(RiggingProcessingExecutionError):
            executor.process(
                self.manifest,
                create_request(),
            )

        history = self.manifest["production"]["processingHistory"]

        self.assertEqual(len(history), 1)
        self.assertEqual(history[0]["status"], "Failed")

    def test_invalid_output_record_rolls_back_all_changes(self):
        # Invalid file records must not change the original file registry.
        original_files = deepcopy(self.manifest["files"])

        result = create_result(
            output_file_ids=["FILE_RIGGED"]
        )
        executor = RiggingProcessingExecutor(
            FakeRiggingProcessor(result=result)
        )

        with self.assertRaises(RiggingProcessingExecutionError):
            executor.process(
                self.manifest,
                create_request(),
                output_file_records=[
                    {
                        "fileId": "FILE_RIGGED",
                        "role": "Skeleton",
                        "path": "04_Rigging/rigged.fbx",
                        "format": "fbx",
                    },
                    {
                        "fileId": "FILE_RIGGED",
                        "role": "Skeleton",
                        "path": "04_Rigging/duplicate.fbx",
                        "format": "fbx",
                    },
                ],
            )

        self.assertEqual(self.manifest["files"], original_files)

        history = self.manifest["production"]["processingHistory"]

        self.assertEqual(len(history), 1)
        self.assertEqual(history[0]["status"], "Failed")

    def test_executor_rejects_invalid_result(self):
        # A result without a supported status must not be integrated.
        result = create_result(status="Unknown")
        executor = RiggingProcessingExecutor(
            FakeRiggingProcessor(result=result)
        )

        with self.assertRaises(RiggingProcessingExecutionError):
            executor.process(
                self.manifest,
                create_request(),
            )

        self.assertEqual(
            self.manifest["production"]["processingHistory"],
            [],
        )

    def test_executor_rejects_invalid_output_record_collection(self):
        # Output records must be supplied as a list.
        executor = RiggingProcessingExecutor(
            FakeRiggingProcessor(result=create_result())
        )

        with self.assertRaises(RiggingProcessingExecutionError):
            executor.process(
                self.manifest,
                create_request(),
                output_file_records={},
            )

    def test_executor_does_not_mutate_rig_or_geometry_sections(self):
        # The executor owns only file registration and processing history.
        original_rig = deepcopy(self.manifest["rig"])
        original_geometry = deepcopy(self.manifest["geometry"])

        result = create_result()
        executor = RiggingProcessingExecutor(
            FakeRiggingProcessor(result=result)
        )

        executor.process(
            self.manifest,
            create_request(),
        )

        self.assertEqual(self.manifest["rig"], original_rig)
        self.assertEqual(
            self.manifest["geometry"],
            original_geometry,
        )


if __name__ == "__main__":
    unittest.main()
