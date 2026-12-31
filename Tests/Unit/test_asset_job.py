
import unittest
from datetime import datetime, timezone
from pathlib import Path
from tempfile import TemporaryDirectory

from Pipeline.Core.AssetDefinition import AssetDefinition
from Pipeline.Core.AssetJob import AssetJob
from Pipeline.Core.PipelineState import PipelineState


class TestAssetJob(unittest.TestCase):

    # Create a valid immutable definition for job tests.
    def create_valid_definition(self):
        return AssetDefinition(
            display_name="Test Character",
            art_style="Stylized",
        )

    # Create a job using an isolated path that must remain untouched.
    def create_valid_job(self, asset_root, **overrides):
        arguments = {
            "asset_definition": self.create_valid_definition(),
            "asset_root": asset_root,
        }
        arguments.update(overrides)
        return AssetJob(**arguments)

    # Verify default job identity, inputs, and pending state.
    def test_initializes_pending_job(self):
        with TemporaryDirectory() as temp_dir:
            asset_root = Path(temp_dir) / "CHR_Test"
            job = self.create_valid_job(asset_root)

            self.assertTrue(job.job_id)
            self.assertEqual(job.asset_definition.display_name, "Test Character")
            self.assertEqual(job.asset_root, asset_root)
            self.assertEqual(job.state, PipelineState.PENDING)
            self.assertFalse(job.is_terminal)
            self.assertIsNone(job.started_at)
            self.assertIsNone(job.completed_at)
            self.assertIsNone(job.result)
            self.assertIsNone(job.error)
            self.assertIsNone(job.cancellation_reason)
            self.assertIsInstance(job.created_at, datetime)
            self.assertEqual(job.created_at.utcoffset().total_seconds(), 0)

    # Verify a caller can provide a stable job identifier.
    def test_accepts_explicit_job_id(self):
        with TemporaryDirectory() as temp_dir:
            job = self.create_valid_job(
                Path(temp_dir) / "CHR_Test",
                job_id="JOB_TEST_001",
            )
            self.assertEqual(job.job_id, "JOB_TEST_001")

    # Verify independently created jobs receive different identifiers.
    def test_generates_unique_job_ids(self):
        with TemporaryDirectory() as temp_dir:
            asset_root = Path(temp_dir) / "CHR_Test"
            first = self.create_valid_job(asset_root)
            second = self.create_valid_job(asset_root)
            self.assertNotEqual(first.job_id, second.job_id)

    # Verify string asset roots are normalized to Path objects.
    def test_normalizes_string_asset_root(self):
        with TemporaryDirectory() as temp_dir:
            asset_root = str(Path(temp_dir) / "CHR_Test")
            job = self.create_valid_job(asset_root)
            self.assertEqual(job.asset_root, Path(asset_root))
            self.assertIsInstance(job.asset_root, Path)

    # Verify creating a job does not create the asset directory.
    def test_does_not_create_asset_directories(self):
        with TemporaryDirectory() as temp_dir:
            asset_root = Path(temp_dir) / "CHR_NotCreated"
            self.create_valid_job(asset_root)
            self.assertFalse(asset_root.exists())

    # Verify pending jobs can be queued exactly through the state contract.
    def test_queue_moves_pending_job_to_queued(self):
        with TemporaryDirectory() as temp_dir:
            job = self.create_valid_job(Path(temp_dir) / "CHR_Test")
            self.assertIs(job.queue(), job)
            self.assertEqual(job.state, PipelineState.QUEUED)
            self.assertIsNone(job.started_at)
            self.assertIsNone(job.completed_at)

    # Verify queued jobs can start and receive a UTC start timestamp.
    def test_start_moves_queued_job_to_running(self):
        with TemporaryDirectory() as temp_dir:
            job = self.create_valid_job(Path(temp_dir) / "CHR_Test")
            job.queue().start()
            self.assertEqual(job.state, PipelineState.RUNNING)
            self.assertIsInstance(job.started_at, datetime)
            self.assertEqual(job.started_at.utcoffset().total_seconds(), 0)
            self.assertIsNone(job.completed_at)

    # Verify successful completion stores its result and completion time.
    def test_succeed_records_result(self):
        with TemporaryDirectory() as temp_dir:
            job = self.create_valid_job(Path(temp_dir) / "CHR_Test")
            result = {"asset_id": "CHR_TEST_001"}
            job.queue().start().succeed(result)

            self.assertEqual(job.state, PipelineState.SUCCEEDED)
            self.assertEqual(job.result, result)
            self.assertIsInstance(job.completed_at, datetime)
            self.assertTrue(job.is_terminal)
            self.assertIsNone(job.error)

    # Verify successful completion may omit a result value.
    def test_succeed_accepts_no_result(self):
        with TemporaryDirectory() as temp_dir:
            job = self.create_valid_job(Path(temp_dir) / "CHR_Test")
            job.queue().start().succeed()
            self.assertEqual(job.state, PipelineState.SUCCEEDED)
            self.assertIsNone(job.result)

    # Verify failed completion records a non-empty error description.
    def test_fail_records_error(self):
        with TemporaryDirectory() as temp_dir:
            job = self.create_valid_job(Path(temp_dir) / "CHR_Test")
            job.queue().start().fail("Generation service failed.")

            self.assertEqual(job.state, PipelineState.FAILED)
            self.assertEqual(job.error, "Generation service failed.")
            self.assertIsInstance(job.completed_at, datetime)
            self.assertTrue(job.is_terminal)
            self.assertIsNone(job.result)

    # Verify cancellation is supported before the job is queued.
    def test_cancel_pending_job(self):
        with TemporaryDirectory() as temp_dir:
            job = self.create_valid_job(Path(temp_dir) / "CHR_Test")
            job.cancel("No longer required.")
            self.assertEqual(job.state, PipelineState.CANCELLED)
            self.assertEqual(job.cancellation_reason, "No longer required.")
            self.assertIsInstance(job.completed_at, datetime)

    # Verify cancellation is supported while a job is queued or running.
    def test_cancel_queued_or_running_job(self):
        with TemporaryDirectory() as temp_dir:
            queued = self.create_valid_job(Path(temp_dir) / "Queued")
            queued.queue().cancel()
            self.assertEqual(queued.state, PipelineState.CANCELLED)
            self.assertIsNone(queued.cancellation_reason)

            running = self.create_valid_job(Path(temp_dir) / "Running")
            running.queue().start().cancel("Operator stopped job.")
            self.assertEqual(running.state, PipelineState.CANCELLED)
            self.assertEqual(
                running.cancellation_reason,
                "Operator stopped job.",
            )
            self.assertIsNotNone(running.started_at)

    # Verify invalid asset definition inputs are rejected.
    def test_rejects_invalid_asset_definition(self):
        with TemporaryDirectory() as temp_dir:
            with self.assertRaises(TypeError):
                AssetJob({}, Path(temp_dir) / "CHR_Test")

    # Verify invalid asset root inputs are rejected.
    def test_rejects_invalid_asset_root_type(self):
        with self.assertRaises(TypeError):
            AssetJob(self.create_valid_definition(), 123)

    def test_rejects_empty_asset_root(self):
        with self.assertRaises(ValueError):
            AssetJob(self.create_valid_definition(), "   ")

    # Verify invalid job identifiers are rejected.
    def test_rejects_invalid_job_id_type(self):
        with TemporaryDirectory() as temp_dir:
            with self.assertRaises(TypeError):
                self.create_valid_job(
                    Path(temp_dir) / "CHR_Test",
                    job_id=123,
                )

    def test_rejects_empty_job_id(self):
        with TemporaryDirectory() as temp_dir:
            with self.assertRaises(ValueError):
                self.create_valid_job(
                    Path(temp_dir) / "CHR_Test",
                    job_id="   ",
                )

    # Verify failure descriptions are validated before changing state.
    def test_rejects_invalid_failure_description(self):
        invalid_values = [123, "", "   "]
        for value in invalid_values:
            with self.subTest(value=value):
                with TemporaryDirectory() as temp_dir:
                    job = self.create_valid_job(
                        Path(temp_dir) / "CHR_Test"
                    )
                    job.queue().start()
                    expected_error = (
                        TypeError if not isinstance(value, str)
                        else ValueError
                    )
                    with self.assertRaises(expected_error):
                        job.fail(value)
                    self.assertEqual(job.state, PipelineState.RUNNING)
                    self.assertIsNone(job.completed_at)

    # Verify cancellation reasons are validated before changing state.
    def test_rejects_invalid_cancellation_reason(self):
        invalid_values = [123, "", "   "]
        for value in invalid_values:
            with self.subTest(value=value):
                with TemporaryDirectory() as temp_dir:
                    job = self.create_valid_job(
                        Path(temp_dir) / "CHR_Test"
                    )
                    expected_error = (
                        TypeError if not isinstance(value, str)
                        else ValueError
                    )
                    with self.assertRaises(expected_error):
                        job.cancel(value)
                    self.assertEqual(job.state, PipelineState.PENDING)
                    self.assertIsNone(job.completed_at)

    # Verify jobs cannot skip required execution states.
    def test_rejects_start_before_queue(self):
        with TemporaryDirectory() as temp_dir:
            job = self.create_valid_job(Path(temp_dir) / "CHR_Test")
            with self.assertRaises(ValueError):
                job.start()
            self.assertEqual(job.state, PipelineState.PENDING)
            self.assertIsNone(job.started_at)

    def test_rejects_completion_before_running(self):
        with TemporaryDirectory() as temp_dir:
            job = self.create_valid_job(Path(temp_dir) / "CHR_Test")
            with self.assertRaises(ValueError):
                job.succeed()
            with self.assertRaises(ValueError):
                job.fail("Failure")
            self.assertEqual(job.state, PipelineState.PENDING)
            self.assertIsNone(job.completed_at)

    # Verify terminal jobs cannot be restarted, completed, or cancelled again.
    def test_rejects_transitions_after_success(self):
        with TemporaryDirectory() as temp_dir:
            job = self.create_valid_job(Path(temp_dir) / "CHR_Test")
            job.queue().start().succeed()
            for action in (job.queue, job.start, job.cancel):
                with self.assertRaises(ValueError):
                    action()
            self.assertEqual(job.state, PipelineState.SUCCEEDED)

    def test_rejects_transitions_after_failure(self):
        with TemporaryDirectory() as temp_dir:
            job = self.create_valid_job(Path(temp_dir) / "CHR_Test")
            job.queue().start().fail("Failure")
            for action in (job.queue, job.start, job.succeed, job.cancel):
                with self.assertRaises(ValueError):
                    action()
            self.assertEqual(job.state, PipelineState.FAILED)

    def test_rejects_transitions_after_cancellation(self):
        with TemporaryDirectory() as temp_dir:
            job = self.create_valid_job(Path(temp_dir) / "CHR_Test")
            job.cancel()
            for action in (job.queue, job.start, job.succeed):
                with self.assertRaises(ValueError):
                    action()
            with self.assertRaises(ValueError):
                job.fail("Failure")
            self.assertEqual(job.state, PipelineState.CANCELLED)

    # Verify the model exposes state without allowing direct state assignment.
    def test_state_is_read_only(self):
        with TemporaryDirectory() as temp_dir:
            job = self.create_valid_job(Path(temp_dir) / "CHR_Test")
            with self.assertRaises(AttributeError):
                job.state = PipelineState.RUNNING

    # Verify all job timestamps use timezone-aware UTC values.
    def test_job_timestamps_are_utc(self):
        with TemporaryDirectory() as temp_dir:
            job = self.create_valid_job(Path(temp_dir) / "CHR_Test")
            job.queue().start().succeed()
            for timestamp in (
                job.created_at,
                job.started_at,
                job.completed_at,
            ):
                with self.subTest(timestamp=timestamp):
                    self.assertEqual(timestamp.tzinfo, timezone.utc)


if __name__ == "__main__":
    unittest.main()
