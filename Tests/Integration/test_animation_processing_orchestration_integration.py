
"""End-to-end integration tests for Animation processing orchestration."""

import json
import tempfile
import unittest
from pathlib import Path

from Pipeline.Core.AssetDefinition import AssetDefinition
from Pipeline.Core.AssetJob import AssetJob
from Pipeline.Core.CharacterAssetInitializer import (
    initialize_character_asset,
)
from Pipeline.Core.ManifestAnimationManager import (
    register_manifest_animation,
)
from Pipeline.Core.ManifestFileManager import register_manifest_file
from Pipeline.Core.ManifestIO import save_manifest
from Pipeline.Core.ManifestSkeletonManager import (
    register_manifest_skeleton,
)
from Pipeline.Core.PipelineState import PipelineState

from Pipeline.Orchestration.PipelineOrchestrator import (
    PipelineOrchestrationError,
    PipelineOrchestrator,
)
from Pipeline.Orchestration.PipelineStageFactory import (
    create_initial_version_stage,
)
from Pipeline.Orchestration.ProcessingStageFactory import (
    create_processing_stage,
)

from Pipeline.Processing.Animation.AnimationProcessingExecutor import (
    AnimationProcessingExecutor,
)
from Pipeline.Processing.Animation.AnimationProcessingRequest import (
    AnimationProcessingRequest,
)
from Pipeline.Processing.Animation.AnimationProcessingResult import (
    AnimationProcessingResult,
)
from Pipeline.Processing.Animation.AnimationProcessor import (
    AnimationProcessor,
)


class TestAnimationProcessingOrchestrationIntegration(unittest.TestCase):
    """Verify real Animation processing through the pipeline orchestrator."""

    def setUp(self):
        # Use a valid immutable asset definition for each integration run.
        self.asset_definition = AssetDefinition(
            display_name="Animation Integration Character",
            art_style="Stylized",
            description="Animation processing orchestration integration test.",
        )

        # Keep animation, skeleton, and file identifiers stable.
        self.animation_id = "AN_INTEGRATION_TEST"
        self.skeleton_id = "SKL_ANIMATION_INTEGRATION"

        self.animation_file_id = "FILE_ANIMATION_SOURCE"
        self.skeleton_file_id = "FILE_ANIMATION_SKELETON"

        self.operation = "IntegrationAnimationOperation"
        self.processing_id = "PROC_ANIMATION_INTEGRATION"

        self.animation_relative_path = (
            "05_Animation/IntegrationAnimation.fbx"
        )
        self.skeleton_relative_path = (
            "04_Rigging/IntegrationSkeleton.fbx"
        )

    def _create_job(self, asset_root):
        # Create a fresh pending job for the isolated integration run.
        return AssetJob(
            asset_definition=self.asset_definition,
            asset_root=asset_root,
        )

    def _create_source_file(
        self,
        asset_root,
        relative_path,
        content,
    ):
        # Create a physical source file for production manifest validation.
        source_path = Path(asset_root) / relative_path

        source_path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

        source_path.write_text(
            content,
            encoding="utf-8",
        )

    def _initialize_asset_with_animation(
        self,
        asset_root,
        asset_definition=None,
    ):
        # Delegate normal asset creation to the production initializer.
        manifest = initialize_character_asset(
            asset_root,
            asset_definition=asset_definition,
        )

        # Create both source files before registering their manifest records.
        self._create_source_file(
            asset_root,
            self.skeleton_relative_path,
            "Animation integration skeleton source fixture.",
        )

        self._create_source_file(
            asset_root,
            self.animation_relative_path,
            "Animation integration animation source fixture.",
        )

        # Register the skeleton source file in the central file registry.
        register_manifest_file(
            manifest,
            {
                "fileId": self.skeleton_file_id,
                "role": "SkeletonSource",
                "path": self.skeleton_relative_path,
                "format": "FBX",
            },
        )

        # Register the animation source file in the central file registry.
        register_manifest_file(
            manifest,
            {
                "fileId": self.animation_file_id,
                "role": "AnimationSource",
                "path": self.animation_relative_path,
                "format": "FBX",
            },
        )

        # Register the skeleton using the established Core manager.
        register_manifest_skeleton(
            manifest,
            {
                "skeletonId": self.skeleton_id,
                "skeletonName": "AnimationIntegrationSkeleton",
                "skeletonType": "Humanoid",
                "sourceFileId": self.skeleton_file_id,
                "profileId": "Humanoid_2",
            },
        )

        # Register the animation and its skeleton relationship.
        register_manifest_animation(
            manifest,
            {
                "animationId": self.animation_id,
                "assetName": "AnimationIntegrationCharacter",
                "skeletonId": self.skeleton_id,
                "sourceFileId": self.animation_file_id,
            },
        )

        # Persist the fixture so the orchestrator loads it normally.
        save_manifest(
            Path(asset_root) / "CharacterManifest.json",
            manifest,
        )

        return manifest

    def _create_orchestrator(self, operation_handler):
        # Construct the real Animation processor and register a deterministic
        # operation handler for this integration test.
        processor = AnimationProcessor()

        processor.register_handler(
            self.operation,
            operation_handler,
        )

        # Use the production Animation executor for processing and history.
        executor = AnimationProcessingExecutor(processor)

        # Adapt the real executor to the common orchestration stage contract.
        animation_stage = create_processing_stage(
            stage_id="AnimationProcessing",
            executor=executor,
            request_factory=lambda context: AnimationProcessingRequest(
                animation_id=self.animation_id,
                operation=self.operation,
                parameters={
                    "purpose": "orchestration-integration-test",
                },
            ),
            executor_kwargs_factory=lambda context, request: {
                "processing_id": self.processing_id,
            },
        )

        # Keep the initial version stage before Animation processing.
        return PipelineOrchestrator(
            stages=[
                create_initial_version_stage(),
                animation_stage,
            ],
            asset_initializer=self._initialize_asset_with_animation,
        )

    def _read_persisted_manifest(self, asset_root):
        # Read the actual manifest written by PipelineOrchestrator.
        manifest_path = Path(asset_root) / "CharacterManifest.json"

        self.assertTrue(
            manifest_path.is_file(),
            "The orchestrator did not persist CharacterManifest.json.",
        )

        with manifest_path.open("r", encoding="utf-8") as manifest_file:
            return json.load(manifest_file)

    def test_orchestrator_executes_animation_and_persists_processing_history(
        self,
    ):
        # Return a valid result from the real AnimationProcessor handler.
        def animation_handler(
            request,
            animation,
            animation_source_file,
            skeleton,
            skeleton_source_file,
        ):
            self.assertEqual(
                request.animation_id,
                self.animation_id,
            )

            self.assertEqual(
                animation["animationId"],
                self.animation_id,
            )

            self.assertEqual(
                animation_source_file["fileId"],
                self.animation_file_id,
            )

            self.assertEqual(
                skeleton["skeletonId"],
                self.skeleton_id,
            )

            self.assertEqual(
                skeleton_source_file["fileId"],
                self.skeleton_file_id,
            )

            return AnimationProcessingResult(
                animation_id=request.animation_id,
                skeleton_id=skeleton["skeletonId"],
                operation=request.operation,
                status="Completed",
                output_file_ids=[],
                messages=[
                    "Animation integration operation completed.",
                ],
            )

        with tempfile.TemporaryDirectory() as temporary_directory:
            # Give the orchestrator an isolated asset directory.
            asset_root = Path(temporary_directory) / "CharacterAsset"
            job = self._create_job(asset_root)

            orchestrator = self._create_orchestrator(
                animation_handler,
            )

            # Run initialization, versioning, and real Animation processing.
            completed_job = orchestrator.run(job)

            self.assertIs(completed_job, job)
            self.assertIs(job.state, PipelineState.SUCCEEDED)

            # Confirm the Animation stage returned its real processing result.
            self.assertIn("AnimationProcessing", job.result)

            processing_result = job.result["AnimationProcessing"]

            self.assertIsInstance(
                processing_result,
                AnimationProcessingResult,
            )

            self.assertEqual(
                processing_result.animation_id,
                self.animation_id,
            )

            self.assertEqual(
                processing_result.skeleton_id,
                self.skeleton_id,
            )

            self.assertEqual(
                processing_result.operation,
                self.operation,
            )

            self.assertEqual(processing_result.status, "Completed")
            self.assertTrue(processing_result.is_success)

            # Inspect the manifest persisted by the orchestrator.
            persisted_manifest = self._read_persisted_manifest(asset_root)

            processing_history = (
                persisted_manifest["production"]["processingHistory"]
            )

            self.assertEqual(len(processing_history), 1)

            history_record = processing_history[0]

            self.assertEqual(
                history_record["processingId"],
                self.processing_id,
            )

            self.assertEqual(
                history_record["processor"],
                "AnimationProcessor",
            )

            self.assertEqual(
                history_record["operation"],
                self.operation,
            )

            self.assertEqual(
                history_record["status"],
                "Completed",
            )

            # Animation history must include both source file references.
            self.assertEqual(
                history_record["inputFileIds"],
                [
                    self.animation_file_id,
                    self.skeleton_file_id,
                ],
            )

            self.assertEqual(
                history_record["outputFileIds"],
                [],
            )

            # Confirm the animation and skeleton remain registered.
            registered_animation_ids = [
                record["animationId"]
                for record in persisted_manifest["animations"]
            ]

            registered_skeleton_ids = [
                record["skeletonId"]
                for record in persisted_manifest["rig"]["skeletons"]
            ]

            self.assertIn(
                self.animation_id,
                registered_animation_ids,
            )

            self.assertIn(
                self.skeleton_id,
                registered_skeleton_ids,
            )

            # Confirm the initial version and processing history coexist.
            self.assertIsInstance(
                persisted_manifest["assetVersioning"]["currentVersionId"],
                str,
            )

            self.assertEqual(
                len(persisted_manifest["assetVersioning"]["versions"]),
                1,
            )

    def test_orchestrator_persists_failed_animation_processing_history(self):
        # Simulate a deterministic operation failure inside the real processor.
        def failing_animation_handler(
            request,
            animation,
            animation_source_file,
            skeleton,
            skeleton_source_file,
        ):
            raise RuntimeError(
                "Simulated Animation operation failure."
            )

        with tempfile.TemporaryDirectory() as temporary_directory:
            # Create a separate asset so the failure test is independent.
            asset_root = Path(temporary_directory) / "CharacterAsset"
            job = self._create_job(asset_root)

            orchestrator = self._create_orchestrator(
                failing_animation_handler,
            )

            # The orchestrator should surface the processing failure.
            with self.assertRaises(PipelineOrchestrationError):
                orchestrator.run(job)

            self.assertIs(job.state, PipelineState.FAILED)

            # The orchestrator must persist the executor's failure history.
            persisted_manifest = self._read_persisted_manifest(asset_root)

            processing_history = (
                persisted_manifest["production"]["processingHistory"]
            )

            self.assertEqual(len(processing_history), 1)

            history_record = processing_history[0]

            self.assertEqual(
                history_record["processingId"],
                self.processing_id,
            )

            self.assertEqual(
                history_record["processor"],
                "AnimationProcessor",
            )

            self.assertEqual(
                history_record["operation"],
                self.operation,
            )

            self.assertEqual(
                history_record["status"],
                "Failed",
            )

            # Both animation and skeleton sources must remain in failure history.
            self.assertEqual(
                history_record["inputFileIds"],
                [
                    self.animation_file_id,
                    self.skeleton_file_id,
                ],
            )

            self.assertEqual(
                history_record["outputFileIds"],
                [],
            )

            # Confirm the animation and skeleton remain registered after failure.
            registered_animation_ids = [
                record["animationId"]
                for record in persisted_manifest["animations"]
            ]

            registered_skeleton_ids = [
                record["skeletonId"]
                for record in persisted_manifest["rig"]["skeletons"]
            ]

            self.assertIn(
                self.animation_id,
                registered_animation_ids,
            )

            self.assertIn(
                self.skeleton_id,
                registered_skeleton_ids,
            )


if __name__ == "__main__":
    unittest.main()
