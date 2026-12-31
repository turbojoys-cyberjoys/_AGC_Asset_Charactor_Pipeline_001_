
"""Integration tests for engine import stages inside pipeline orchestration."""

import tempfile
import unittest
from pathlib import Path

from EngineAdapters.EngineAdapterRegistry import EngineAdapterRegistry
from EngineAdapters.UnityAdapter import UnityAdapter
from EngineAdapters.UnrealAdapter import UnrealAdapter

from Pipeline.Core.AssetDefinition import AssetDefinition
from Pipeline.Core.AssetJob import AssetJob
from Pipeline.Core.ManifestExportManager import register_manifest_export
from Pipeline.Core.ManifestTargetManager import register_manifest_target
from Pipeline.Core.PipelineState import PipelineState
from Pipeline.Orchestration.EngineImportStageFactory import (
    create_engine_import_stage,
)
from Pipeline.Orchestration.PipelineOrchestrator import PipelineOrchestrator
from Pipeline.Orchestration.PipelineStage import PipelineStage
from Pipeline.Orchestration.PipelineStageFactory import (
    create_initial_version_stage,
)


class TestEngineImportStageIntegration(unittest.TestCase):
    """Verify engine deployment as part of an orchestrated pipeline run."""

    def setUp(self):
        # Create isolated asset and engine project directories.
        self.temp_directory = tempfile.TemporaryDirectory()
        self.test_root = Path(self.temp_directory.name)

        self.asset_root = self.test_root / "CharacterAsset"

        self.unity_project = self.test_root / "UnityProject"
        (self.unity_project / "Assets").mkdir(parents=True)

        self.unreal_project = self.test_root / "UnrealProject"
        (self.unreal_project / "Content").mkdir(parents=True)

        # Keep project roots available to the runtime stage context.
        self.project_roots = {
            "Unity": self.unity_project,
            "Unreal": self.unreal_project,
        }

        # Build a job using the shared asset definition contract.
        self.job = AssetJob(
            asset_definition=AssetDefinition(
                display_name="Engine Import Stage Character",
                art_style="Stylized",
                description="Engine import orchestration integration test.",
            ),
            asset_root=self.asset_root,
        )

    def tearDown(self):
        # Remove the complete isolated integration environment.
        self.temp_directory.cleanup()

    def _prepare_exports(self, context):
        # Resolve the current manifest and character asset root.
        manifest = context["manifest"]
        asset_root = Path(context["asset_root"])

        # Require the initial version stage to have completed first.
        version_id = manifest["assetVersioning"]["currentVersionId"]

        self.assertIsInstance(version_id, str)
        self.assertTrue(version_id)

        # Register one completed export and target for each engine.
        for engine in ("Unity", "Unreal"):
            export_directory = (
                asset_root / "06_Export" / engine
            )
            export_directory.mkdir(parents=True)

            fbx_name = "CHR_Stage_{}.fbx".format(engine)
            texture_name = "TEX_Stage_{}.png".format(engine)

            # Create the real FBX source file.
            fbx_path = export_directory / fbx_name
            fbx_path.write_bytes(
                "{} FBX stage integration data".format(engine).encode("utf-8")
            )

            # Create a nested texture source file.
            texture_directory = export_directory / "Textures"
            texture_directory.mkdir()

            texture_path = texture_directory / texture_name
            texture_path.write_bytes(
                "{} texture stage integration data".format(
                    engine
                ).encode("utf-8")
            )

            fbx_relative_path = (
                "06_Export/{}/{}".format(engine, fbx_name)
            )
            texture_relative_path = (
                "06_Export/{}/Textures/{}".format(
                    engine,
                    texture_name,
                )
            )

            fbx_file_id = "FILE_STAGE_{}_FBX".format(engine.upper())
            texture_file_id = "FILE_STAGE_{}_TEXTURE".format(
                engine.upper()
            )

            # Add both physical outputs to the manifest file registry.
            manifest["files"].extend([
                {
                    "fileId": fbx_file_id,
                    "role": "EngineExport",
                    "path": fbx_relative_path,
                    "format": "FBX",
                },
                {
                    "fileId": texture_file_id,
                    "role": "Texture",
                    "path": texture_relative_path,
                    "format": "PNG",
                },
            ])

            # Register the engine target using its actual profile identifier.
            register_manifest_target(
                manifest,
                engine,
                {
                    "enabled": True,
                    "exportProfile": engine,
                    "exportPath": "07_Engine/{}".format(engine),
                },
            )

            # Register the completed export against the current version.
            register_manifest_export(
                manifest,
                {
                    "exportId": "EXP_STAGE_{}".format(engine.upper()),
                    "engine": engine,
                    "exportProfile": engine,
                    "versionId": version_id,
                    "status": "Completed",
                    "files": [
                        {
                            "fileId": fbx_file_id,
                            "path": fbx_relative_path,
                        },
                        {
                            "fileId": texture_file_id,
                            "path": texture_relative_path,
                        },
                    ],
                },
            )

        return {
            "prepared": True,
            "version_id": version_id,
        }

    def _create_registry(self, context):
        # Bind both real adapters to the current pipeline asset root.
        asset_root = context["asset_root"]

        registry = EngineAdapterRegistry()

        registry.register(
            UnityAdapter(
                source_root=asset_root,
                destination_path="Assets/Characters/CHR_Stage",
            )
        )

        registry.register(
            UnrealAdapter(
                source_root=asset_root,
                destination_path="Content/Characters/CHR_Stage",
            )
        )

        return registry

    def _create_project_root_factory(self, engine):
        # Resolve the correct destination project from runtime context.
        def resolve_project_root(context, target_record):
            return context["project_roots"][engine]

        return resolve_project_root

    def test_orchestrator_deploys_to_unity_and_unreal(self):
        # Prepare the real export records after the initial version is created.
        prepare_stage = PipelineStage(
            "PrepareEngineExports",
            self._prepare_exports,
        )

        # Configure both engine imports as normal pipeline stages.
        unity_stage = create_engine_import_stage(
            engine="Unity",
            registry_factory=self._create_registry,
            export_id_factory=lambda context: "EXP_STAGE_UNITY",
            project_root_factory=self._create_project_root_factory("Unity"),
        )

        unreal_stage = create_engine_import_stage(
            engine="Unreal",
            registry_factory=self._create_registry,
            export_id_factory=lambda context: "EXP_STAGE_UNREAL",
            project_root_factory=self._create_project_root_factory("Unreal"),
        )

        # Run initialization, versioning, export preparation, and deployment.
        orchestrator = PipelineOrchestrator([
            create_initial_version_stage(),
            prepare_stage,
            unity_stage,
            unreal_stage,
        ])

        completed_job = orchestrator.run(
            self.job,
            context={
                "project_roots": self.project_roots,
            },
        )

        # Verify the orchestrator completed all configured stages.
        self.assertIs(completed_job, self.job)
        self.assertIs(self.job.state, PipelineState.SUCCEEDED)

        self.assertIn("InitialVersion", self.job.result)
        self.assertIn("PrepareEngineExports", self.job.result)
        self.assertIn("UnityImport", self.job.result)
        self.assertIn("UnrealImport", self.job.result)

        # Verify both stages returned successful shared results.
        unity_result = self.job.result["UnityImport"]
        unreal_result = self.job.result["UnrealImport"]

        self.assertEqual(unity_result.engine, "Unity")
        self.assertEqual(unity_result.status, "Completed")

        self.assertEqual(unreal_result.engine, "Unreal")
        self.assertEqual(unreal_result.status, "Completed")

        # Verify the Unity project received the Unity files.
        unity_destination = (
            self.unity_project
            / "Assets"
            / "Characters"
            / "CHR_Stage"
        )

        self.assertTrue(
            (unity_destination / "CHR_Stage_Unity.fbx").is_file()
        )
        self.assertTrue(
            (
                unity_destination
                / "Textures"
                / "TEX_Stage_Unity.png"
            ).is_file()
        )

        # Verify the Unreal project received the Unreal files.
        unreal_destination = (
            self.unreal_project
            / "Content"
            / "Characters"
            / "CHR_Stage"
        )

        self.assertTrue(
            (unreal_destination / "CHR_Stage_Unreal.fbx").is_file()
        )
        self.assertTrue(
            (
                unreal_destination
                / "Textures"
                / "TEX_Stage_Unreal.png"
            ).is_file()
        )

        # Confirm the two engines did not receive each other's FBX files.
        self.assertFalse(
            (unity_destination / "CHR_Stage_Unreal.fbx").exists()
        )
        self.assertFalse(
            (unreal_destination / "CHR_Stage_Unity.fbx").exists()
        )

    def test_orchestrator_fails_when_engine_project_is_unavailable(self):
        # Prepare exports and targets before the engine import stages execute.
        prepare_stage = PipelineStage(
            "PrepareEngineExports",
            self._prepare_exports,
        )

        # Point Unity at a missing project directory.
        missing_projects = {
            "Unity": self.test_root / "MissingUnityProject",
        }

        unity_stage = create_engine_import_stage(
            engine="Unity",
            registry_factory=self._create_registry,
            export_id_factory=lambda context: "EXP_STAGE_UNITY",
            project_root_factory=lambda context, target: (
                missing_projects["Unity"]
            ),
        )

        # The orchestrator must report the adapter's destination failure.
        orchestrator = PipelineOrchestrator([
            create_initial_version_stage(),
            prepare_stage,
            unity_stage,
        ])

        with self.assertRaises(Exception):
            orchestrator.run(
                self.job,
                context={
                    "project_roots": self.project_roots,
                },
            )

        self.assertIs(self.job.state, PipelineState.FAILED)

        # A failed deployment must not create a Unity destination folder.
        self.assertFalse(
            (
                self.unity_project
                / "Assets"
                / "Characters"
                / "CHR_Stage"
            ).exists()
        )


if __name__ == "__main__":
    unittest.main()
