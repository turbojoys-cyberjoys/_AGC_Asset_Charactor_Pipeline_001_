
"""End-to-end integration tests for Materials processing orchestration."""

import json
import tempfile
import unittest
from pathlib import Path

from Pipeline.Core.AssetDefinition import AssetDefinition
from Pipeline.Core.AssetJob import AssetJob
from Pipeline.Core.CharacterAssetInitializer import (
    initialize_character_asset,
)
from Pipeline.Core.ManifestIO import save_manifest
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
from Pipeline.Processing.Materials.MaterialProcessingExecutor import (
    MaterialProcessingExecutor,
)
from Pipeline.Processing.Materials.MaterialProcessingRequest import (
    MaterialProcessingRequest,
)
from Pipeline.Processing.Materials.MaterialProcessingResult import (
    MaterialProcessingResult,
)
from Pipeline.Processing.Materials.MaterialProcessor import (
    MaterialProcessor,
)


class TestMaterialProcessingOrchestrationIntegration(unittest.TestCase):
    """Verify real Materials processing through the pipeline orchestrator."""

    def setUp(self):
        # Use a valid immutable asset definition for each integration run.
        self.asset_definition = AssetDefinition(
            display_name="Material Integration Character",
            art_style="Stylized",
            description="Materials processing orchestration integration test.",
        )

        # Keep the material and processing identifiers stable.
        self.material_id = "MAT_INTEGRATION_TEST"
        self.operation = "IntegrationMaterialOperation"
        self.processing_id = "PROC_MATERIAL_INTEGRATION"

    def _create_job(self, asset_root):
        # Create a fresh pending job for the isolated integration run.
        return AssetJob(
            asset_definition=self.asset_definition,
            asset_root=asset_root,
        )

    def _initialize_asset_with_material(
        self,
        asset_root,
        asset_definition=None,
    ):
        # Delegate normal asset creation to the production initializer.
        manifest = initialize_character_asset(
            asset_root,
            asset_definition=asset_definition,
        )

        # Register a minimal material record for the real processor to resolve.
        manifest["materials"].append(
            {
                "materialId": self.material_id,
                "name": "IntegrationMaterial",
                "shader": "PBR",
                "customData": {
                    "integrationTest": True,
                },
            }
        )

        # Persist the fixture so the orchestrator loads it normally.
        save_manifest(
            Path(asset_root) / "CharacterManifest.json",
            manifest,
        )

        return manifest

    def _create_orchestrator(self, operation_handler):
        # Construct the real Materials processor and register a deterministic
        # operation handler for this integration test.
        processor = MaterialProcessor()
        processor.register_handler(
            self.operation,
            operation_handler,
        )

        # Use the production Materials executor for processing and history.
        executor = MaterialProcessingExecutor(processor)

        # Adapt the real executor to the common orchestration stage contract.
        material_stage = create_processing_stage(
            stage_id="MaterialProcessing",
            executor=executor,
            request_factory=lambda context: MaterialProcessingRequest(
                material_id=self.material_id,
                operation=self.operation,
                parameters={
                    "purpose": "orchestration-integration-test",
                },
            ),
            executor_kwargs_factory=lambda context, request: {
                "processing_id": self.processing_id,
            },
        )

        # Keep the existing initial version stage before processing.
        return PipelineOrchestrator(
            stages=[
                create_initial_version_stage(),
                material_stage,
            ],
            asset_initializer=self._initialize_asset_with_material,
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

    def test_orchestrator_executes_material_and_persists_processing_history(
        self,
    ):
        # Return a valid result from the real MaterialProcessor handler.
        def material_handler(request, material):
            self.assertEqual(request.material_id, self.material_id)
            self.assertEqual(material["materialId"], self.material_id)
            self.assertEqual(
                material["name"],
                "IntegrationMaterial",
            )

            return MaterialProcessingResult(
                material_id=request.material_id,
                operation=request.operation,
                status="Completed",
                output_file_ids=[],
                messages=["Material integration operation completed."],
            )

        with tempfile.TemporaryDirectory() as temporary_directory:
            # Give the orchestrator an isolated asset directory.
            asset_root = Path(temporary_directory) / "CharacterAsset"
            job = self._create_job(asset_root)

            orchestrator = self._create_orchestrator(material_handler)

            # Run initialization, versioning, and real Materials processing.
            completed_job = orchestrator.run(job)

            self.assertIs(completed_job, job)
            self.assertIs(job.state, PipelineState.SUCCEEDED)

            # Confirm the Materials stage returned its real processing result.
            self.assertIn("MaterialProcessing", job.result)

            processing_result = job.result["MaterialProcessing"]

            self.assertIsInstance(
                processing_result,
                MaterialProcessingResult,
            )
            self.assertEqual(processing_result.status, "Completed")
            self.assertTrue(processing_result.is_success)
            self.assertEqual(
                processing_result.material_id,
                self.material_id,
            )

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
                "MaterialProcessor",
            )
            self.assertEqual(
                history_record["operation"],
                self.operation,
            )
            self.assertEqual(history_record["status"], "Completed")
            self.assertEqual(history_record["inputFileIds"], [])
            self.assertEqual(history_record["outputFileIds"], [])

            # Confirm that the material and initial version remain persisted.
            registered_material_ids = [
                record["materialId"]
                for record in persisted_manifest["materials"]
            ]

            self.assertIn(
                self.material_id,
                registered_material_ids,
            )

            self.assertIsInstance(
                persisted_manifest["assetVersioning"]["currentVersionId"],
                str,
            )
            self.assertEqual(
                len(persisted_manifest["assetVersioning"]["versions"]),
                1,
            )

    def test_orchestrator_persists_failed_material_processing_history(self):
        # Simulate a deterministic operation failure inside the real processor.
        def failing_material_handler(request, material):
            raise RuntimeError("Simulated Material operation failure.")

        with tempfile.TemporaryDirectory() as temporary_directory:
            # Create a separate asset so the failure test is independent.
            asset_root = Path(temporary_directory) / "CharacterAsset"
            job = self._create_job(asset_root)

            orchestrator = self._create_orchestrator(
                failing_material_handler,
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
                "MaterialProcessor",
            )
            self.assertEqual(
                history_record["operation"],
                self.operation,
            )
            self.assertEqual(history_record["status"], "Failed")
            self.assertEqual(history_record["inputFileIds"], [])
            self.assertEqual(history_record["outputFileIds"], [])

            # Confirm that the material remains registered after failure.
            registered_material_ids = [
                record["materialId"]
                for record in persisted_manifest["materials"]
            ]

            self.assertIn(
                self.material_id,
                registered_material_ids,
            )


if __name__ == "__main__":
    unittest.main()
