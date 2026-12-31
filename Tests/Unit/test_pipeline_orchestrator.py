
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from Pipeline.Core.AssetDefinition import AssetDefinition
from Pipeline.Core.AssetJob import AssetJob
from Pipeline.Core.PipelineState import PipelineState
from Pipeline.Orchestration.PipelineOrchestrator import (
    PipelineOrchestrationError,
    PipelineOrchestrator,
)
from Pipeline.Orchestration.PipelineStage import PipelineStage


class TestPipelineOrchestrator(unittest.TestCase):

    # Create a valid immutable asset definition for orchestration tests.
    def create_definition(self):
        return AssetDefinition(
            display_name="Orchestration Test",
            art_style="Stylized",
        )

    # Create a pending job rooted in a temporary test directory.
    def create_job(self, asset_root):
        return AssetJob(self.create_definition(), asset_root)

    # Build replaceable lifecycle functions and record their interactions.
    def create_orchestrator(self, stages, manifest=None):
        calls = {"initialized": [], "loaded": [], "saved": []}
        loaded_manifest = manifest if manifest is not None else {"events": []}

        def initializer(asset_root, asset_definition=None):
            calls["initialized"].append((asset_root, asset_definition))

        def loader(asset_root):
            calls["loaded"].append(asset_root)
            return loaded_manifest

        def saver(manifest_path, manifest_data):
            calls["saved"].append((manifest_path, manifest_data))

        orchestrator = PipelineOrchestrator(
            stages,
            asset_initializer=initializer,
            asset_loader=loader,
            manifest_saver=saver,
        )
        return orchestrator, calls, loaded_manifest

    # Verify stages execute in order and share the same manifest context.
    def test_executes_stages_in_declared_order(self):
        with TemporaryDirectory() as temp_dir:
            events = []

            def first(context):
                events.append("first")
                context["manifest"]["events"].append("first")
                return "first-result"

            def second(context):
                events.append("second")
                context["manifest"]["events"].append("second")
                return "second-result"

            stages = [
                PipelineStage("first", first),
                PipelineStage("second", second),
            ]
            orchestrator, calls, manifest = self.create_orchestrator(stages)
            job = self.create_job(Path(temp_dir) / "CHR_Test")

            returned_job = orchestrator.run(job)

            self.assertIs(returned_job, job)
            self.assertEqual(events, ["first", "second"])
            self.assertEqual(manifest["events"], ["first", "second"])
            self.assertEqual(job.state, PipelineState.SUCCEEDED)
            self.assertEqual(
                job.result,
                {"first": "first-result", "second": "second-result"},
            )
            self.assertEqual(len(calls["saved"]), 2)

    # Verify initialization uses the job's immutable asset definition.
    def test_initializes_asset_before_loading_manifest(self):
        with TemporaryDirectory() as temp_dir:
            orchestrator, calls, manifest = self.create_orchestrator([])
            job = self.create_job(Path(temp_dir) / "CHR_Test")

            orchestrator.run(job)

            self.assertEqual(len(calls["initialized"]), 1)
            self.assertEqual(
                calls["initialized"][0][0],
                job.asset_root,
            )
            self.assertIs(
                calls["initialized"][0][1],
                job.asset_definition,
            )
            self.assertEqual(calls["loaded"], [job.asset_root])
            self.assertEqual(job.state, PipelineState.SUCCEEDED)

    # Verify each stage receives the job, root, manifest, results, and extras.
    def test_provides_shared_pipeline_context(self):
        with TemporaryDirectory() as temp_dir:
            captured = {}

            def handler(context):
                captured.update(context)
                return "ok"

            orchestrator, calls, manifest = self.create_orchestrator(
                [PipelineStage("inspect", handler)]
            )
            job = self.create_job(Path(temp_dir) / "CHR_Test")

            orchestrator.run(job, context={"custom_option": "value"})

            self.assertIs(captured["job"], job)
            self.assertEqual(captured["asset_root"], job.asset_root)
            self.assertIs(captured["manifest"], manifest)
            self.assertEqual(captured["custom_option"], "value")
            self.assertEqual(captured["stage_results"], {"inspect": "ok"})

    # Verify stage results are stored under their stable stage identifiers.
    def test_collects_stage_results(self):
        with TemporaryDirectory() as temp_dir:
            stages = [
                PipelineStage("geometry", lambda context: 10),
                PipelineStage("rigging", lambda context: 20),
            ]
            orchestrator, calls, manifest = self.create_orchestrator(stages)
            job = self.create_job(Path(temp_dir) / "CHR_Test")

            orchestrator.run(job)

            self.assertEqual(
                job.result,
                {"geometry": 10, "rigging": 20},
            )

    # Verify the manifest is persisted after each successful stage.
    def test_saves_manifest_after_each_stage(self):
        with TemporaryDirectory() as temp_dir:
            stages = [
                PipelineStage("one", lambda context: None),
                PipelineStage("two", lambda context: None),
                PipelineStage("three", lambda context: None),
            ]
            orchestrator, calls, manifest = self.create_orchestrator(stages)
            job = self.create_job(Path(temp_dir) / "CHR_Test")

            orchestrator.run(job)

            self.assertEqual(len(calls["saved"]), 3)
            expected_path = job.asset_root / "CharacterManifest.json"
            self.assertTrue(
                all(path == expected_path for path, _ in calls["saved"])
            )

    # Verify an empty stage list supports initialization-only jobs.
    def test_allows_initialization_only_pipeline(self):
        with TemporaryDirectory() as temp_dir:
            orchestrator, calls, manifest = self.create_orchestrator([])
            job = self.create_job(Path(temp_dir) / "CHR_Test")
            orchestrator.run(job)
            self.assertEqual(job.state, PipelineState.SUCCEEDED)
            self.assertEqual(job.result, {})
            self.assertEqual(calls["saved"], [])

    # Verify cooperative cancellation stops execution before the next stage.
    def test_stops_after_stage_cancels_job(self):
        with TemporaryDirectory() as temp_dir:
            events = []

            def cancel_stage(context):
                events.append("cancel")
                context["job"].cancel("Requested by stage.")
                return "cancelled"

            def should_not_run(context):
                events.append("unexpected")

            orchestrator, calls, manifest = self.create_orchestrator([
                PipelineStage("cancel", cancel_stage),
                PipelineStage("later", should_not_run),
            ])
            job = self.create_job(Path(temp_dir) / "CHR_Test")

            orchestrator.run(job)

            self.assertEqual(events, ["cancel"])
            self.assertEqual(job.state, PipelineState.CANCELLED)
            self.assertEqual(job.cancellation_reason, "Requested by stage.")
            self.assertEqual(len(calls["saved"]), 1)

    # Verify a failed stage marks the job failed and preserves manifest changes.
    def test_marks_job_failed_when_stage_raises(self):
        with TemporaryDirectory() as temp_dir:
            def failing_stage(context):
                context["manifest"]["events"].append("failure recorded")
                raise RuntimeError("processing failed")

            orchestrator, calls, manifest = self.create_orchestrator([
                PipelineStage("processing", failing_stage)
            ])
            job = self.create_job(Path(temp_dir) / "CHR_Test")

            with self.assertRaises(PipelineOrchestrationError):
                orchestrator.run(job)

            self.assertEqual(job.state, PipelineState.FAILED)
            self.assertEqual(job.error, "processing failed")
            self.assertEqual(manifest["events"], ["failure recorded"])
            self.assertEqual(len(calls["saved"]), 1)

    # Verify a manifest-save failure marks the running job as failed.
    def test_marks_job_failed_when_manifest_save_fails(self):
        with TemporaryDirectory() as temp_dir:
            def saver(manifest_path, manifest_data):
                raise OSError("disk unavailable")

            orchestrator, calls, manifest = self.create_orchestrator([
                PipelineStage("processing", lambda context: "done")
            ])
            orchestrator._manifest_saver = saver
            job = self.create_job(Path(temp_dir) / "CHR_Test")

            with self.assertRaises(PipelineOrchestrationError):
                orchestrator.run(job)

            self.assertEqual(job.state, PipelineState.FAILED)
            self.assertIn("disk unavailable", job.error)

    # Verify initialization failures are captured on the job.
    def test_marks_job_failed_when_initialization_fails(self):
        with TemporaryDirectory() as temp_dir:
            orchestrator, calls, manifest = self.create_orchestrator([])

            def failing_initializer(asset_root, asset_definition=None):
                raise RuntimeError("initialization failed")

            orchestrator._asset_initializer = failing_initializer
            job = self.create_job(Path(temp_dir) / "CHR_Test")

            with self.assertRaises(PipelineOrchestrationError):
                orchestrator.run(job)

            self.assertEqual(job.state, PipelineState.FAILED)
            self.assertEqual(job.error, "initialization failed")
            self.assertEqual(calls["loaded"], [])

    # Verify a non-dictionary loader result is rejected.
    def test_rejects_invalid_loaded_manifest(self):
        with TemporaryDirectory() as temp_dir:
            orchestrator, calls, manifest = self.create_orchestrator([])
            orchestrator._asset_loader = lambda asset_root: []
            job = self.create_job(Path(temp_dir) / "CHR_Test")

            with self.assertRaises(PipelineOrchestrationError):
                orchestrator.run(job)

            self.assertEqual(job.state, PipelineState.FAILED)

    # Verify non-AssetJob inputs are rejected without running dependencies.
    def test_rejects_non_asset_job(self):
        orchestrator, calls, manifest = self.create_orchestrator([])
        with self.assertRaises(TypeError):
            orchestrator.run(object())
        self.assertEqual(calls["initialized"], [])

    # Verify only pending jobs can be orchestrated.
    def test_rejects_non_pending_job(self):
        with TemporaryDirectory() as temp_dir:
            orchestrator, calls, manifest = self.create_orchestrator([])
            job = self.create_job(Path(temp_dir) / "CHR_Test")
            job.queue()

            with self.assertRaises(ValueError):
                orchestrator.run(job)

            self.assertEqual(job.state, PipelineState.QUEUED)
            self.assertEqual(calls["initialized"], [])

    # Verify the optional caller context must be a dictionary.
    def test_rejects_non_dictionary_context(self):
        with TemporaryDirectory() as temp_dir:
            orchestrator, calls, manifest = self.create_orchestrator([])
            job = self.create_job(Path(temp_dir) / "CHR_Test")

            with self.assertRaises(TypeError):
                orchestrator.run(job, context=[])

            self.assertEqual(job.state, PipelineState.PENDING)
            self.assertEqual(calls["initialized"], [])

    # Verify caller context cannot overwrite orchestration-owned entries.
    def test_rejects_reserved_context_keys(self):
        with TemporaryDirectory() as temp_dir:
            orchestrator, calls, manifest = self.create_orchestrator([])
            job = self.create_job(Path(temp_dir) / "CHR_Test")

            with self.assertRaises(ValueError):
                orchestrator.run(job, context={"manifest": {}})

            self.assertEqual(job.state, PipelineState.PENDING)
            self.assertEqual(calls["initialized"], [])

    # Verify invalid stage collections are rejected.
    def test_rejects_non_collection_stages(self):
        with self.assertRaises(TypeError):
            PipelineOrchestrator(None)

    def test_rejects_invalid_stage_entry(self):
        with self.assertRaises(TypeError):
            PipelineOrchestrator([object()])

    # Verify duplicate stage identifiers are rejected.
    def test_rejects_duplicate_stage_ids(self):
        with self.assertRaises(ValueError):
            PipelineOrchestrator([
                PipelineStage("geometry", lambda context: None),
                PipelineStage("geometry", lambda context: None),
            ])

    # Verify injected dependencies must be callable.
    def test_rejects_non_callable_dependencies(self):
        with self.assertRaises(TypeError):
            PipelineOrchestrator([], asset_initializer=object())
        with self.assertRaises(TypeError):
            PipelineOrchestrator([], asset_loader=object())
        with self.assertRaises(TypeError):
            PipelineOrchestrator([], manifest_saver=object())

    # Verify configured stages are exposed as an immutable ordered tuple.
    def test_exposes_stages_in_execution_order(self):
        first = PipelineStage("one", lambda context: None)
        second = PipelineStage("two", lambda context: None)
        orchestrator = PipelineOrchestrator([first, second])
        self.assertEqual(orchestrator.stages, (first, second))


if __name__ == "__main__":
    unittest.main()
