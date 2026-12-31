
"""End-to-end integration tests for Export processing orchestration."""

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
from Pipeline.Core.ManifestTargetManager import register_manifest_target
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
from Pipeline.Processing.Export.ExportOperationContract import (
    ExportOperationContract,
)
from Pipeline.Processing.Export.ExportProcessingExecutor import (
    ExportProcessingExecutor,
)
from Pipeline.Processing.Export.ExportProcessingRequest import (
    ExportProcessingRequest,
)
from Pipeline.Processing.Export.ExportProcessingResult import (
    ExportProcessingResult,
)
from Pipeline.Processing.Export.ExportProcessor import ExportProcessor


class TestExportProcessingOrchestrationIntegration(unittest.TestCase):
    """Verify real Export processing through pipeline orchestration."""

    def setUp(self):
        # Use a valid immutable asset definition for each integration run.
        self.asset_definition = AssetDefinition(
            display_name="Export Integration Character",
            art_style="Stylized",
            description="Export processing orchestration integration test.",
        )

        # Keep the export target and processing identifiers stable.
        self.engine = "Unity"
        self.export_profile = "Unity_Generic"
        self.operation = "IntegrationExportOperation"
        self.processing_id = "PROC_EXPORT_INTEGRATION"
        self.output_file_id = "FILE_EXPORT_INTEGRATION"
        self.output_relative_path = (
            "07_Exports/Unity/IntegrationCharacter.fbx"
        )

    def _create_job(self, asset_root):
        # Create a fresh pending job for the isolated integration run.
        return AssetJob(
            asset_definition=self.asset_definition,
            asset_root=asset_root,
        )

    def _initialize_asset_with_export_target(
        self,
        asset_root,
        asset_definition=None,
    ):
        # Delegate normal asset creation to the production initializer.
        manifest = initialize_character_asset(
            asset_root,
            asset_definition=asset_definition,
        )

        # Register a valid, enabled export target for the requested engine.
        register_manifest_target(
            manifest,
            self.engine,
            {
                "enabled": True,
                "exportProfile": self.export_profile,
                "exportPath": "07_Exports/Unity",
            },
        )

        # Persist the configured target before orchestration loads the asset.
        save_manifest(
            Path(asset_root) / "CharacterManifest.json",
            manifest,
        )

        return manifest

    def _create_orchestrator(self, operation_handler):
        # Construct the real Export processor and register its operation.
        processor = ExportProcessor()
        processor.register_handler(
            self.operation,
            operation_handler,
            ExportOperationContract(
                operation=self.operation,
                optional_parameters={"purpose"},
            ),
        )

        # Use the production Export executor for output registration and history.
        executor = ExportProcessingExecutor(processor)

        # Resolve the version created by the preceding initial-version stage.
        def create_export_request(context):
            manifest = context["manifest"]
            version_id = manifest["assetVersioning"]["currentVersionId"]

            return ExportProcessingRequest(
                engine=self.engine,
                version_id=version_id,
                operation=self.operation,
                parameters={
                    "purpose": "orchestration-integration-test",
                },
            )

        # Supply the complete file record matching the handler's output.
        def create_executor_kwargs(context, request):
            return {
                "output_file_records": [
                    {
                        "fileId": self.output_file_id,
                        "role": "Export",
                        "path": self.output_relative_path,
                        "format": "FBX",
                    },
                ],
                "input_file_ids": [],
                "processing_id": self.processing_id,
            }

        # Adapt the real Export executor to the common orchestration contract.
        export_stage = create_processing_stage(
            stage_id="ExportProcessing",
            executor=executor,
            request_factory=create_export_request,
            executor_kwargs_factory=create_executor_kwargs,
        )

        # Keep initial version creation before Export processing.
        return PipelineOrchestrator(
            stages=[
                create_initial_version_stage(),
                export_stage,
            ],
            asset_initializer=self._initialize_asset_with_export_target,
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

    def test_orchestrator_executes_export_and_registers_output(self):
        # Return a valid output from the real ExportProcessor handler.
        def export_handler(request, manifest, target, version):
            self.assertEqual(request.engine, self.engine)
            self.assertEqual(request.operation, self.operation)
            self.assertEqual(
                request.version_id,
                version["versionId"],
            )

            self.assertEqual(target["exportProfile"], self.export_profile)
            self.assertTrue(target["enabled"])

            self.assertEqual(
                manifest["assetVersioning"]["currentVersionId"],
                request.version_id,
            )

            # Create a physical output file at the requested relative path.
            output_path = (
                asset_root / self.output_relative_path
            )
            output_path.parent.mkdir(
                parents=True,
                exist_ok=True,
            )
            output_path.write_text(
                "Export orchestration integration fixture.",
                encoding="utf-8",
            )

            return ExportProcessingResult(
                engine=request.engine,
                version_id=request.version_id,
                operation=request.operation,
                status="Completed",
                output_files=[
                    {
                        "fileId": self.output_file_id,
                        "path": self.output_relative_path,
                    },
                ],
                messages=["Export integration operation completed."],
            )

        with tempfile.TemporaryDirectory() as temporary_directory:
            # Give the orchestrator an isolated asset directory.
            asset_root = Path(temporary_directory) / "CharacterAsset"
            job = self._create_job(asset_root)

            orchestrator = self._create_orchestrator(export_handler)

            # Run initialization, versioning, and real Export processing.
            completed_job = orchestrator.run(job)

            self.assertIs(completed_job, job)
            self.assertIs(job.state, PipelineState.SUCCEEDED)

            # Confirm the Export stage returned its real processing result.
            self.assertIn("ExportProcessing", job.result)

            processing_result = job.result["ExportProcessing"]

            self.assertIsInstance(
                processing_result,
                ExportProcessingResult,
            )
            self.assertEqual(processing_result.status, "Completed")
            self.assertEqual(processing_result.engine, self.engine)
            self.assertEqual(
                processing_result.operation,
                self.operation,
            )
            self.assertEqual(
                processing_result.output_files,
                [
                    {
                        "fileId": self.output_file_id,
                        "path": self.output_relative_path,
                    },
                ],
            )

            # Inspect the manifest persisted by the orchestrator.
            persisted_manifest = self._read_persisted_manifest(asset_root)

            # Confirm the generated output exists physically.
            output_path = asset_root / self.output_relative_path
            self.assertTrue(output_path.is_file())

            # Confirm the output was committed to the central file registry.
            registered_outputs = [
                record
                for record in persisted_manifest["files"]
                if record.get("fileId") == self.output_file_id
            ]

            self.assertEqual(len(registered_outputs), 1)
            self.assertEqual(
                registered_outputs[0]["role"],
                "Export",
            )
            self.assertEqual(
                registered_outputs[0]["path"],
                self.output_relative_path,
            )
            self.assertEqual(
                registered_outputs[0]["format"],
                "FBX",
            )

            # Confirm the Export target remains configured.
            target = persisted_manifest["targets"][self.engine]
            self.assertTrue(target["enabled"])
            self.assertEqual(
                target["exportProfile"],
                self.export_profile,
            )

            # Verify the executor persisted completed processing history.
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
                "ExportProcessor",
            )
            self.assertEqual(
                history_record["operation"],
                self.operation,
            )
            self.assertEqual(history_record["status"], "Completed")
            self.assertEqual(history_record["inputFileIds"], [])
            self.assertEqual(
                history_record["outputFileIds"],
                [self.output_file_id],
            )

            # Confirm the initial version used by Export was persisted.
            self.assertIsInstance(
                persisted_manifest["assetVersioning"]["currentVersionId"],
                str,
            )
            self.assertEqual(
                len(persisted_manifest["assetVersioning"]["versions"]),
                1,
            )

    def test_orchestrator_persists_failed_export_processing_history(self):
        # Simulate a deterministic failure inside the real Export handler.
        def failing_export_handler(request, manifest, target, version):
            self.assertEqual(request.engine, self.engine)
            self.assertEqual(request.operation, self.operation)
            self.assertEqual(
                request.version_id,
                version["versionId"],
            )

            raise RuntimeError("Simulated Export operation failure.")

        with tempfile.TemporaryDirectory() as temporary_directory:
            # Create a separate asset so the failure test is independent.
            asset_root = Path(temporary_directory) / "CharacterAsset"
            job = self._create_job(asset_root)

            orchestrator = self._create_orchestrator(
                failing_export_handler,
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
                "ExportProcessor",
            )
            self.assertEqual(
                history_record["operation"],
                self.operation,
            )
            self.assertEqual(history_record["status"], "Failed")
            self.assertEqual(history_record["inputFileIds"], [])
            self.assertEqual(history_record["outputFileIds"], [])

            # A failed export must not register its proposed output file.
            registered_file_ids = [
                record["fileId"]
                for record in persisted_manifest["files"]
            ]

            self.assertNotIn(
                self.output_file_id,
                registered_file_ids,
            )

            # Confirm the configured target and initial version remain intact.
            self.assertIn(self.engine, persisted_manifest["targets"])
            self.assertIsInstance(
                persisted_manifest["assetVersioning"]["currentVersionId"],
                str,
            )


if __name__ == "__main__":
    unittest.main()
