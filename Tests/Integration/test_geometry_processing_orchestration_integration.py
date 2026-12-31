
"""End-to-end integration tests for Geometry processing orchestration."""

import json
import tempfile
import unittest
from pathlib import Path

from Pipeline.Core.AssetDefinition import AssetDefinition
from Pipeline.Core.AssetJob import AssetJob
from Pipeline.Core.ManifestFileManager import register_manifest_file
from Pipeline.Core.ManifestIO import save_manifest
from Pipeline.Core.CharacterAssetInitializer import (
    initialize_character_asset,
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
from Pipeline.Processing.Geometry.GeometryProcessingExecutor import (
    GeometryProcessingExecutor,
)
from Pipeline.Processing.Geometry.GeometryProcessingRequest import (
    GeometryProcessingRequest,
)
from Pipeline.Processing.Geometry.GeometryProcessingResult import (
    GeometryProcessingResult,
)
from Pipeline.Processing.Geometry.GeometryProcessor import (
    GeometryProcessor,
)


class TestGeometryProcessingOrchestrationIntegration(unittest.TestCase):
    """Verify real Geometry processing through the pipeline orchestrator."""

    def setUp(self):
        # Use a valid immutable asset definition for each integration run.
        self.asset_definition = AssetDefinition(
            display_name="Geometry Integration Character",
            art_style="Stylized",
            description="Geometry processing orchestration integration test.",
        )

        # Keep the geometry fixture identifiers stable and easy to inspect.
        self.source_file_id = "FILE_GEOMETRY_SOURCE"
        self.mesh_id = "MSH_INTEGRATION_TEST"
        self.operation = "IntegrationNoOp"
        self.source_relative_path = (
            "02_Source/Geometry/Source.obj"
        )

    def _create_job(self, asset_root):
        # Create a fresh pending job for the isolated integration run.
        return AssetJob(
            asset_definition=self.asset_definition,
            asset_root=asset_root,
        )

    def _initialize_asset_with_geometry(
        self,
        asset_root,
        asset_definition=None,
    ):
        # Delegate normal asset creation to the production initializer.
        manifest = initialize_character_asset(
            asset_root,
            asset_definition=asset_definition,
        )

        # Create a real, minimal OBJ source file so the production manifest
        # loader can validate the registered file path.
        source_path = (
            Path(asset_root) / self.source_relative_path
        )
        source_path.parent.mkdir(
            parents=True,
            exist_ok=True,
        )
        source_path.write_text(
            "\n".join([
                "o IntegrationMesh",
                "v 0 0 0",
                "v 1 0 0",
                "v 0 1 0",
                "f 1 2 3",
                "",
            ]),
            encoding="utf-8",
        )

        # Register the physical source file using the common file manager.
        register_manifest_file(
            manifest,
            {
                "fileId": self.source_file_id,
                "role": "GeometrySource",
                "path": self.source_relative_path,
                "format": "OBJ",
            },
        )

        # Add the logical mesh reference required by GeometryProcessor.
        manifest["geometry"]["meshes"].append(
            {
                "meshId": self.mesh_id,
                "sourceFileId": self.source_file_id,
            }
        )

        # Persist the fixture so the orchestrator loads it normally.
        save_manifest(
            Path(asset_root) / "CharacterManifest.json",
            manifest,
        )

        return manifest

    def _create_orchestrator(self, operation_handler):
        # Construct the real Geometry processor and register one deterministic
        # operation handler for this integration test.
        processor = GeometryProcessor()
        processor.register_handler(
            self.operation,
            operation_handler,
        )

        # Use the production Geometry executor for processing and history.
        executor = GeometryProcessingExecutor(processor)

        # Adapt the real executor to the common orchestration stage contract.
        geometry_stage = create_processing_stage(
            stage_id="GeometryProcessing",
            executor=executor,
            request_factory=lambda context: GeometryProcessingRequest(
                mesh_id=self.mesh_id,
                operation=self.operation,
                parameters={
                    "purpose": "orchestration-integration-test",
                },
            ),
            executor_kwargs_factory=lambda context, request: {
                "processing_id": "PROC_GEOMETRY_INTEGRATION",
            },
        )

        # Keep the existing initial version stage before processing.
        return PipelineOrchestrator(
            stages=[
                create_initial_version_stage(),
                geometry_stage,
            ],
            asset_initializer=self._initialize_asset_with_geometry,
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

    def test_orchestrator_executes_geometry_and_persists_processing_history(
        self,
    ):
        # Return a valid result from the real GeometryProcessor handler.
        def geometry_handler(
            request,
            mesh_record,
            source_file_record,
        ):
            self.assertEqual(request.mesh_id, self.mesh_id)
            self.assertEqual(mesh_record["meshId"], self.mesh_id)
            self.assertEqual(
                source_file_record["fileId"],
                self.source_file_id,
            )

            return GeometryProcessingResult(
                mesh_id=request.mesh_id,
                operation=request.operation,
                status="Completed",
                output_file_ids=[],
                messages=["Geometry integration operation completed."],
            )

        with tempfile.TemporaryDirectory() as temporary_directory:
            # Give the orchestrator an isolated asset directory.
            asset_root = Path(temporary_directory) / "CharacterAsset"
            job = self._create_job(asset_root)

            orchestrator = self._create_orchestrator(geometry_handler)

            # Run initialization, versioning, and real Geometry processing.
            completed_job = orchestrator.run(job)

            self.assertIs(completed_job, job)
            self.assertIs(job.state, PipelineState.SUCCEEDED)

            # Confirm the Geometry stage returned its real processing result.
            self.assertIn("GeometryProcessing", job.result)

            processing_result = job.result["GeometryProcessing"]

            self.assertIsInstance(
                processing_result,
                GeometryProcessingResult,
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
                "PROC_GEOMETRY_INTEGRATION",
            )
            self.assertEqual(
                history_record["operation"],
                self.operation,
            )
            self.assertEqual(history_record["status"], "Completed")
            self.assertEqual(
                history_record["inputFileIds"],
                [self.source_file_id],
            )
            self.assertEqual(history_record["outputFileIds"], [])

            # Confirm that the initial version and processing history coexist.
            self.assertIsInstance(
                persisted_manifest["assetVersioning"]["currentVersionId"],
                str,
            )
            self.assertEqual(
                len(persisted_manifest["assetVersioning"]["versions"]),
                1,
            )

    def test_orchestrator_persists_failed_geometry_processing_history(self):
        # Simulate a deterministic operation failure inside the real processor.
        def failing_geometry_handler(
            request,
            mesh_record,
            source_file_record,
        ):
            raise RuntimeError("Simulated Geometry operation failure.")

        with tempfile.TemporaryDirectory() as temporary_directory:
            # Create a separate asset so the failure test is independent.
            asset_root = Path(temporary_directory) / "CharacterAsset"
            job = self._create_job(asset_root)

            orchestrator = self._create_orchestrator(
                failing_geometry_handler,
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
                "PROC_GEOMETRY_INTEGRATION",
            )
            self.assertEqual(
                history_record["operation"],
                self.operation,
            )
            self.assertEqual(history_record["status"], "Failed")
            self.assertEqual(
                history_record["inputFileIds"],
                [self.source_file_id],
            )
            self.assertEqual(history_record["outputFileIds"], [])

            # The failed operation must not remove the registered source file.
            registered_file_ids = [
                record["fileId"]
                for record in persisted_manifest["files"]
            ]

            self.assertIn(
                self.source_file_id,
                registered_file_ids,
            )


if __name__ == "__main__":
    unittest.main()
