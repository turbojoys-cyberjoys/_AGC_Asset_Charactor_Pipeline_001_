"""Unit tests for animation processing history recording and execution."""

import copy
import unittest
from unittest.mock import Mock, patch

from Pipeline.Processing.Animation.AnimationProcessingHistoryRecorder import (
    AnimationProcessingHistoryError,
    AnimationProcessingHistoryRecorder,
)
from Pipeline.Processing.Animation.AnimationProcessingExecutor import (
    AnimationProcessingExecutionError,
    AnimationProcessingExecutor,
)
from Pipeline.Processing.Animation.AnimationProcessingRequest import (
    AnimationProcessingRequest,
)
from Pipeline.Processing.Animation.AnimationProcessingResult import (
    AnimationProcessingResult,
)


class AnimationProcessingHistoryRecorderTests(unittest.TestCase):
    def setUp(self):
        self.manifest = {
            "files": [
                {"fileId": "FILE_ANIM", "role": "Animation", "path": "anim.fbx", "format": "fbx"},
                {"fileId": "FILE_SKEL", "role": "Skeleton", "path": "rig.fbx", "format": "fbx"},
                {"fileId": "FILE_OUT", "role": "Animation", "path": "out.fbx", "format": "fbx"},
            ],
            "animations": [
                {"animationId": "AN_WALK", "skeletonId": "SKL_HUM", "sourceFileId": "FILE_ANIM"}
            ],
            "rig": {
                "skeletons": [
                    {"skeletonId": "SKL_HUM", "sourceFileId": "FILE_SKEL"}
                ]
            },
            "production": {"processingHistory": []},
        }
        self.request = AnimationProcessingRequest(
            animation_id="AN_WALK",
            operation="ValidateAnimation",
            parameters={"strict": True},
        )
        self.result = AnimationProcessingResult(
            animation_id="AN_WALK",
            skeleton_id="SKL_HUM",
            operation="ValidateAnimation",
        )
        self.recorder = AnimationProcessingHistoryRecorder()

    def test_default_processor_name(self):
        self.assertEqual(self.recorder.processor_name, "AnimationProcessor")

    def test_records_completed_operation(self):
        record = self.recorder.record(self.manifest, self.request, self.result)
        self.assertEqual(record["status"], "Completed")
        self.assertEqual(len(self.manifest["production"]["processingHistory"]), 1)

    def test_derives_animation_and_skeleton_source_files(self):
        record = self.recorder.record(self.manifest, self.request, self.result)
        self.assertEqual(record["inputFileIds"], ["FILE_ANIM", "FILE_SKEL"])

    def test_deduplicates_shared_input_file(self):
        self.manifest["rig"]["skeletons"][0]["sourceFileId"] = "FILE_ANIM"
        record = self.recorder.record(self.manifest, self.request, self.result)
        self.assertEqual(record["inputFileIds"], ["FILE_ANIM"])

    def test_failed_record_without_result(self):
        record = self.recorder.record(
            self.manifest, self.request, result=None, status="Failed"
        )
        self.assertEqual(record["status"], "Failed")
        self.assertEqual(record["outputFileIds"], [])

    def test_rejects_missing_animation(self):
        self.request.animation_id = "AN_MISSING"
        with self.assertRaises(AnimationProcessingHistoryError):
            self.recorder.record(self.manifest, self.request, self.result)

    def test_rejects_missing_skeleton(self):
        self.manifest["animations"][0]["skeletonId"] = "SKL_MISSING"
        with self.assertRaises(AnimationProcessingHistoryError):
            self.recorder.record(self.manifest, self.request, self.result)

    def test_rejects_unregistered_animation_source(self):
        self.manifest["animations"][0]["sourceFileId"] = "FILE_MISSING"
        with self.assertRaises(AnimationProcessingHistoryError):
            self.recorder.record(self.manifest, self.request, self.result)

    def test_rejects_unregistered_skeleton_source(self):
        self.manifest["rig"]["skeletons"][0]["sourceFileId"] = "FILE_MISSING"
        with self.assertRaises(AnimationProcessingHistoryError):
            self.recorder.record(self.manifest, self.request, self.result)

    def test_rejects_unsupported_status(self):
        with self.assertRaises(AnimationProcessingHistoryError):
            self.recorder.record(
                self.manifest, self.request, self.result, status="Unknown"
            )

    def test_rejects_animation_identity_mismatch(self):
        self.result.animation_id = "AN_OTHER"
        with self.assertRaises(AnimationProcessingHistoryError):
            self.recorder.record(self.manifest, self.request, self.result)

    def test_rejects_skeleton_identity_mismatch(self):
        self.result.skeleton_id = "SKL_OTHER"
        with self.assertRaises(AnimationProcessingHistoryError):
            self.recorder.record(self.manifest, self.request, self.result)

    def test_rejects_operation_mismatch(self):
        self.result.operation = "RenameAnimation"
        with self.assertRaises(AnimationProcessingHistoryError):
            self.recorder.record(self.manifest, self.request, self.result)

    def test_failed_result_cannot_have_outputs(self):
        self.result.status = "Failed"
        self.result.output_file_ids = ["FILE_OUT"]
        with self.assertRaises(AnimationProcessingHistoryError):
            self.recorder.record(self.manifest, self.request, self.result)

    def test_rejects_unregistered_output_file(self):
        self.result.output_file_ids = ["FILE_UNKNOWN"]
        with self.assertRaises(AnimationProcessingHistoryError):
            self.recorder.record(self.manifest, self.request, self.result)

    def test_rejects_duplicate_processing_id(self):
        self.recorder.record(
            self.manifest, self.request, self.result, processing_id="PROC_FIXED"
        )
        with self.assertRaises(AnimationProcessingHistoryError):
            self.recorder.record(
                self.manifest, self.request, self.result, processing_id="PROC_FIXED"
            )

    def test_rejects_timezone_free_timestamp(self):
        with self.assertRaises(AnimationProcessingHistoryError):
            self.recorder.record(
                self.manifest, self.request, self.result,
                started_at="2026-12-28T10:00:00",
            )

    def test_rejects_completion_before_start(self):
        with self.assertRaises(AnimationProcessingHistoryError):
            self.recorder.record(
                self.manifest, self.request, self.result,
                started_at="2026-12-28T10:00:00+00:00",
                completed_at="2026-12-28T09:00:00+00:00",
            )

    def test_parameters_are_copied(self):
        self.recorder.record(self.manifest, self.request, self.result)
        self.request.parameters["strict"] = False
        self.assertTrue(
            self.manifest["production"]["processingHistory"][0]["parameters"]["strict"]
        )

    def test_validator_errors_prevent_append(self):
        with patch(
            "Pipeline.Processing.Animation.AnimationProcessingHistoryRecorder."
            "validate_manifest_processing",
            return_value=["invalid processing record"],
        ):
            with self.assertRaises(AnimationProcessingHistoryError):
                self.recorder.record(self.manifest, self.request, self.result)
        self.assertEqual(self.manifest["production"]["processingHistory"], [])


class AnimationProcessingExecutorTests(unittest.TestCase):
    def setUp(self):
        self.manifest = {
            "files": [
                {"fileId": "FILE_ANIM", "role": "Animation", "path": "anim.fbx", "format": "fbx"},
                {"fileId": "FILE_SKEL", "role": "Skeleton", "path": "rig.fbx", "format": "fbx"},
            ],
            "animations": [
                {"animationId": "AN_WALK", "skeletonId": "SKL_HUM", "sourceFileId": "FILE_ANIM"}
            ],
            "rig": {
                "skeletons": [
                    {"skeletonId": "SKL_HUM", "sourceFileId": "FILE_SKEL"}
                ]
            },
            "production": {"processingHistory": []},
            "metadata": {"preserve": True},
        }
        self.request = AnimationProcessingRequest(
            animation_id="AN_WALK", operation="ValidateAnimation"
        )
        self.result = AnimationProcessingResult(
            animation_id="AN_WALK", skeleton_id="SKL_HUM",
            operation="ValidateAnimation",
            output_file_ids=["FILE_OUT"],
        )
        self.processor = Mock()
        self.processor.process.return_value = self.result
        self.output_records = [
            {"fileId": "FILE_OUT", "role": "Animation", "path": "out.fbx", "format": "fbx"}
        ]
        self.executor = AnimationProcessingExecutor(self.processor)

    def test_success_registers_output_and_history(self):
        result = self.executor.process(
            self.manifest, self.request, self.output_records
        )
        self.assertIs(result, self.result)
        self.assertTrue(any(x["fileId"] == "FILE_OUT" for x in self.manifest["files"]))
        self.assertEqual(len(self.manifest["production"]["processingHistory"]), 1)

    def test_commits_only_files_and_processing_history(self):
        before = copy.deepcopy(self.manifest)
        self.executor.process(self.manifest, self.request, self.output_records)
        for key in before:
            if key not in ("files", "production"):
                self.assertEqual(self.manifest[key], before[key])
        self.assertEqual(self.manifest["production"].keys(), before["production"].keys())

    def test_registers_multiple_outputs(self):
        self.result.output_file_ids = ["FILE_OUT_A", "FILE_OUT_B"]
        records = [
            {"fileId": file_id, "role": "Animation", "path": file_id + ".fbx", "format": "fbx"}
            for file_id in self.result.output_file_ids
        ]
        self.executor.process(self.manifest, self.request, records)
        self.assertEqual(
            set(self.manifest["production"]["processingHistory"][0]["outputFileIds"]),
            {"FILE_OUT_A", "FILE_OUT_B"},
        )

    def test_processor_exception_records_failure_and_reraises(self):
        self.processor.process.side_effect = RuntimeError("handler failed")
        with self.assertRaisesRegex(RuntimeError, "handler failed"):
            self.executor.process(self.manifest, self.request)
        history = self.manifest["production"]["processingHistory"]
        self.assertEqual(len(history), 1)
        self.assertEqual(history[0]["status"], "Failed")
        self.assertEqual(history[0]["outputFileIds"], [])

    def test_integration_failure_does_not_commit_staged_file(self):
        with self.assertRaises(AnimationProcessingExecutionError):
            self.executor.process(self.manifest, self.request, [])
        self.assertFalse(any(x["fileId"] == "FILE_OUT" for x in self.manifest["files"]))
        self.assertEqual(
            self.manifest["production"]["processingHistory"][0]["status"], "Failed"
        )

    def test_rejects_failed_result_with_output_ids(self):
        self.result.status = "Failed"
        with self.assertRaises(AnimationProcessingExecutionError):
            self.executor.process(self.manifest, self.request, self.output_records)

    def test_rejects_duplicate_output_records(self):
        self.output_records.append(dict(self.output_records[0]))
        with self.assertRaises(AnimationProcessingExecutionError):
            self.executor.process(self.manifest, self.request, self.output_records)


if __name__ == "__main__":
    unittest.main()
