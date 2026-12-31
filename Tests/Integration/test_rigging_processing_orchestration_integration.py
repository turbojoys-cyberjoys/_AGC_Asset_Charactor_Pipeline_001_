
"""End-to-end integration tests for Rigging processing orchestration."""

import json
import tempfile
import unittest
from pathlib import Path

from Pipeline.Core.AssetDefinition import AssetDefinition
from Pipeline.Core.AssetJob import AssetJob
from Pipeline.Core.CharacterAssetInitializer import (
    initialize_character_asset,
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
from Pipeline.Processing.Rigging.RiggingProcessingExecutor import (
    RiggingProcessingExecutor,
)
from Pipeline.Processing.Rigging.RiggingProcessingRequest import (
    RiggingProcessingRequest,
)
from Pipeline.Processing.Rigging.RiggingProcessingResult import (
    RiggingProcessingResult,
)
from Pipeline.Processing.Rigging.RiggingProcessor import (
    RiggingProcessor,
)


class TestRiggingProcessingOrchestrationIntegration(unittest.TestCase):
    """Verify real Rigging processing through the pipeline orchestrator."""

    def setUp(self):
        # Use a valid immutable asset definition for each integration run.
        self.asset_definition = AssetDefinition(
            display_name="Rigging Integration Character",
            art_style="Stylized",
            description="Rigging processing orchestration integration test.",
        )

        # Keep skeleton and processing identifiers stable.
        self.skeleton_id = "SKL_RIGGING_INTEGRATION"
        self.skeleton_file_id = "FILE_RIGGING_SOURCE"
        self.operation = "IntegrationSkeletonOperation"
        self.processing_id = "PROC_RIGGING_INTEGRATION"
        self.skeleton_relative_path = (
            "04_Rigging/IntegrationSkeleton.fbx"
        )

    def _create_job(self, asset_root):
        # Create a fresh pending job for the isolated integration run.
        return AssetJob(
            asset_definition=self.asset_definition,
            asset_root=asset_root,
        )

    def _initialize_asset_with_skeleton(
        self,
        asset_root,
        asset_definition=None,
    ):
        # Delegate normal asset creation to the production initializer.
        manifest = initialize_character_asset(
            asset_root,
            asset_definition=asset_definition,
        )

        # Create a physical skeleton source file so the production manifest
        # loader can validate its registered relative path.
        skeleton_path = (
            Path(asset_root) / self.skeleton_relative_path
        )
        skeleton_path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )
        skeleton_path.write_text(
            "Rigging orchestration integration fixture.",
            encoding="utf-8",
        )

        # Register the skeleton source through the central file registry.
        register_manifest_file(
            manifest,
            {
                "fileId": self.skeleton_file_id,
                "role": "SkeletonSource",
                "path": self.skeleton_relative_path,
                "format": "FBX",
            },
        )

        # Register the skeleton through the established skeleton manager.
        register_manifest_skeleton(
            manifest,
            {
                "skeletonId": self.skeleton_id,
                "skeletonName": "RiggingIntegrationSkeleton",
                "skeletonType": "Humanoid",
                "sourceFileId": self.skeleton_file_id,
                "profileId": "Humanoid_2",
            },
        )

        # Persist the fixture so the orchestrator loads it normally.
        save_manifest(
            Path(asset_root) / "CharacterManifest.json",
            manifest,
        )

        return manifest

    def _create_orchestrator(self, operation_handler):
        # Construct the real Rigging processor and register a deterministic
        # operation handler for this integration test.
        processor = RiggingProcessor()
        processor.register_handler(
            self.operation,
            operation_handler,
        )

        # Use the production Rigging executor for processing and history.
        executor = RiggingProcessingExecutor(processor)

        # Adapt the real executor to the common orchestration stage contract.
        rigging_stage = create_processing_stage(
            stage_id="RiggingProcessing",
            executor=executor,
            request_factory=lambda context: RiggingProcessingRequest(
                skeleton_id=self.skeleton_id,
                operation=self.operation,
                parameters={
                    "purpose": "orchestration-integration-test",
                },
            ),
            executor_kwargs_factory=lambda context, request: {
                "processing_id": self.processing_id,
            },
        )

        # Keep the existing initial version stage before Rigging processing.
        return PipelineOrchestrator(
            stages=[
                create_initial_version_stage(),
                rigging_stage,
            ],
            asset_initializer=self._initialize_asset_with_skeleton,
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

    def test_orchestrator_executes_rigging_and_persists_processing_history(
        self,
    ):
        # Return a valid result from the real RiggingProcessor handler.
        def rigging_handler(
            request,
            skeleton,
            skeleton_source_file,
            mesh,
            mesh_source_file,
        ):
            self.assertEqual(request.skeleton_id, self.skeleton_id)
            self.assertEqual(
                skeleton["skeletonId"],
                self.skeleton_id,
            )
            self.assertEqual(
                skeleton_source_file["fileId"],
                self.skeleton_file_id,
            )

            # This is a skeleton-level operation, so no mesh is required.
            self.assertIsNone(mesh)
            self.assertIsNone(mesh_source_file)

            return RiggingProcessingResult(
                skeleton_id=request.skeleton_id,
                operation=request.operation,
                mesh_id=request.mesh_id,
                status="Completed",
                output_file_ids=[],
                messages=["Rigging integration operation completed."],
            )

        with tempfile.TemporaryDirectory() as temporary_directory:
            # Give the orchestrator an isolated asset directory.
            asset_root = Path(temporary_directory) / "CharacterAsset"
            job = self._create_job(asset_root)

            orchestrator = self._create_orchestrator(rigging_handler)

            # Run initialization, versioning, and real Rigging processing.
            completed_job = orchestrator.run(job)

            self.assertIs(completed_job, job)
            self.assertIs(job.state, PipelineState.SUCCEEDED)

            # Confirm the Rigging stage returned its real processing result.
            self.assertIn("RiggingProcessing", job.result)

            processing_result = job.result["RiggingProcessing"]

            self.assertIsInstance(
                processing_result,
                RiggingProcessingResult,
            )
            self.assertEqual(processing_result.status, "Completed")
            self.assertTrue(processing_result.is_success)
            self.assertEqual(
                processing_result.skeleton_id,
                self.skeleton_id,
            )
            self.assertIsNone(processing_result.mesh_id)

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
                "RiggingProcessor",
            )
            self.assertEqual(
                history_record["operation"],
                self.operation,
            )
            self.assertEqual(history_record["status"], "Completed")

            # Rigging history resolves its input from the skeleton source.
            self.assertEqual(
                history_record["inputFileIds"],
                [self.skeleton_file_id],
            )
            self.assertEqual(history_record["outputFileIds"], [])

            # Confirm the skeleton and initial version remain persisted.
            registered_skeleton_ids = [
                record["skeletonId"]
                for record in persisted_manifest["rig"]["skeletons"]
            ]

            self.assertIn(
                self.skeleton_id,
                registered_skeleton_ids,
            )

            self.assertIsInstance(
                persisted_manifest["assetVersioning"]["currentVersionId"],
                str,
            )
            self.assertEqual(
                len(persisted_manifest["assetVersioning"]["versions"]),
                1,
            )

    def test_orchestrator_persists_failed_rigging_processing_history(self):
        # Simulate a deterministic operation failure inside the real processor.
        def failing_rigging_handler(
            request,
            skeleton,
            skeleton_source_file,
            mesh,
            mesh_source_file,
        ):
            raise RuntimeError("Simulated Rigging operation failure.")

        with tempfile.TemporaryDirectory() as temporary_directory:
            # Create a separate asset so the failure test is independent.
            asset_root = Path(temporary_directory) / "CharacterAsset"
            job = self._create_job(asset_root)

            orchestrator = self._create_orchestrator(
                failing_rigging_handler,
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
                "RiggingProcessor",
            )
            self.assertEqual(
                history_record["operation"],
                self.operation,
            )
            self.assertEqual(history_record["status"], "Failed")
            self.assertEqual(
                history_record["inputFileIds"],
                [self.skeleton_file_id],
            )
            self.assertEqual(history_record["outputFileIds"], [])

            # Confirm the skeleton remains registered after processing failure.
            registered_skeleton_ids = [
                record["skeletonId"]
                for record in persisted_manifest["rig"]["skeletons"]
            ]

            self.assertIn(
                self.skeleton_id,
                registered_skeleton_ids,
            )


if __name__ == "__main__":
    unittest.main()
