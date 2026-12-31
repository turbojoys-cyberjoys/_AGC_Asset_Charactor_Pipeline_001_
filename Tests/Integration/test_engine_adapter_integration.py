
"""Integration tests for Unity and Unreal engine adapter dispatch."""

import tempfile
import unittest
from pathlib import Path

from EngineAdapters.EngineAdapter import EngineAdapterError
from EngineAdapters.EngineAdapterRegistry import (
    EngineAdapterRegistry,
    EngineAdapterRegistryError,
)
from EngineAdapters.EngineAdapterResult import EngineAdapterResult
from EngineAdapters.UnityAdapter import UnityAdapter
from EngineAdapters.UnrealAdapter import UnrealAdapter

from Pipeline.Core.ManifestExportManager import (
    get_manifest_export,
    register_manifest_export,
)
from Pipeline.Core.ManifestFactory import create_manifest
from Pipeline.Core.ManifestTargetManager import (
    get_manifest_target,
    register_manifest_target,
)
from Pipeline.Core.ManifestVersionManager import create_manifest_version


class TestEngineAdapterIntegration(unittest.TestCase):
    """Verify real manifest records dispatch to both engine adapters."""

    def setUp(self):
        # Create an isolated character asset root for the integration workflow.
        self.temp_directory = tempfile.TemporaryDirectory()
        self.test_root = Path(self.temp_directory.name)

        self.asset_root = self.test_root / "CharacterAsset"
        self.asset_root.mkdir()

        # Create separate destination projects for the two supported engines.
        self.unity_project = self.test_root / "UnityProject"
        (self.unity_project / "Assets").mkdir(parents=True)

        self.unreal_project = self.test_root / "UnrealProject"
        (self.unreal_project / "Content").mkdir(parents=True)

        # Create the actual manifest structure used by the pipeline.
        self.manifest = create_manifest(
            asset_id="CHR_ENGINE_INTEGRATION",
            display_name="Engine Integration Character",
            art_style="Stylized",
            description="Cross-engine adapter integration test.",
        )

        # Create real source files and their manifest file registry entries.
        self.unity_files = self._create_engine_export_files("Unity")
        self.unreal_files = self._create_engine_export_files("Unreal")

        self.manifest["files"].extend(
            self.unity_files["manifest_files"]
        )
        self.manifest["files"].extend(
            self.unreal_files["manifest_files"]
        )

        # Create a real version so both export records reference valid history.
        self.version_record = create_manifest_version(
            self.manifest,
            "Initial",
            "Initial cross-engine integration version.",
        )

        # Register both engine targets using their actual profile identifiers.
        register_manifest_target(
            self.manifest,
            "Unity",
            {
                "enabled": True,
                "exportProfile": "Unity",
                "exportPath": "07_Engine/Unity",
            },
        )

        register_manifest_target(
            self.manifest,
            "Unreal",
            {
                "enabled": True,
                "exportProfile": "Unreal",
                "exportPath": "07_Engine/Unreal",
            },
        )

        # Register both completed exports against the same asset version.
        register_manifest_export(
            self.manifest,
            {
                "exportId": "EXP_ENGINE_UNITY",
                "engine": "Unity",
                "exportProfile": "Unity",
                "versionId": self.version_record["versionId"],
                "status": "Completed",
                "files": self.unity_files["export_files"],
            },
        )

        register_manifest_export(
            self.manifest,
            {
                "exportId": "EXP_ENGINE_UNREAL",
                "engine": "Unreal",
                "exportProfile": "Unreal",
                "versionId": self.version_record["versionId"],
                "status": "Completed",
                "files": self.unreal_files["export_files"],
            },
        )

        # Configure both adapters against the same character asset root.
        self.unity_adapter = UnityAdapter(
            source_root=self.asset_root,
            destination_path="Assets/Characters/CHR_Integration",
        )

        self.unreal_adapter = UnrealAdapter(
            source_root=self.asset_root,
            destination_path="Content/Characters/CHR_Integration",
        )

        # Register both real implementations for engine-based dispatch.
        self.registry = EngineAdapterRegistry()
        self.registry.register(self.unity_adapter)
        self.registry.register(self.unreal_adapter)

    def tearDown(self):
        # Remove all temporary character and engine project files.
        self.temp_directory.cleanup()

    def _create_engine_export_files(self, engine):
        # Create an engine-specific export directory under the character root.
        export_directory = (
            self.asset_root / "06_Export" / engine
        )
        export_directory.mkdir(parents=True)

        fbx_name = "CHR_Integration_{}.fbx".format(engine)
        texture_name = "TEX_Integration_{}.png".format(engine)

        # Create the FBX output for this engine.
        fbx_path = export_directory / fbx_name
        fbx_path.write_bytes(
            "{} FBX integration test data".format(engine).encode("utf-8")
        )

        # Create a nested texture output to verify directory preservation.
        texture_directory = export_directory / "Textures"
        texture_directory.mkdir()

        texture_path = texture_directory / texture_name
        texture_path.write_bytes(
            "{} texture integration test data".format(engine).encode("utf-8")
        )

        # Keep export paths relative to the character asset root.
        fbx_relative_path = (
            "06_Export/{}/{}".format(engine, fbx_name)
        )
        texture_relative_path = (
            "06_Export/{}/Textures/{}".format(engine, texture_name)
        )

        fbx_file_id = "FILE_{}_FBX".format(engine.upper())
        texture_file_id = "FILE_{}_TEXTURE".format(engine.upper())

        # Construct central manifest file registry entries.
        manifest_files = [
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
        ]

        # Construct the corresponding export record file references.
        export_files = [
            {
                "fileId": fbx_file_id,
                "path": fbx_relative_path,
            },
            {
                "fileId": texture_file_id,
                "path": texture_relative_path,
            },
        ]

        return {
            "fbx_path": fbx_path,
            "texture_path": texture_path,
            "manifest_files": manifest_files,
            "export_files": export_files,
        }

    def test_registry_deploys_one_character_to_both_engines(self):
        # Retrieve the registered target and export records from the manifest.
        unity_target = get_manifest_target(
            self.manifest,
            "Unity",
        )
        unreal_target = get_manifest_target(
            self.manifest,
            "Unreal",
        )

        unity_export = get_manifest_export(
            self.manifest,
            "EXP_ENGINE_UNITY",
        )
        unreal_export = get_manifest_export(
            self.manifest,
            "EXP_ENGINE_UNREAL",
        )

        self.assertIsNotNone(unity_target)
        self.assertIsNotNone(unreal_target)
        self.assertIsNotNone(unity_export)
        self.assertIsNotNone(unreal_export)

        # Confirm both exports reference the same immutable asset version.
        self.assertEqual(
            unity_export["versionId"],
            self.version_record["versionId"],
        )
        self.assertEqual(
            unreal_export["versionId"],
            self.version_record["versionId"],
        )

        # Dispatch each export through the real engine adapter registry.
        unity_result = self.registry.import_export(
            "Unity",
            unity_export,
            unity_target,
            self.unity_project,
        )

        unreal_result = self.registry.import_export(
            "Unreal",
            unreal_export,
            unreal_target,
            self.unreal_project,
        )

        # Verify both operations return the shared result contract.
        self.assertIsInstance(unity_result, EngineAdapterResult)
        self.assertIsInstance(unreal_result, EngineAdapterResult)

        self.assertEqual(unity_result.engine, "Unity")
        self.assertEqual(unreal_result.engine, "Unreal")

        self.assertEqual(
            unity_result.export_id,
            "EXP_ENGINE_UNITY",
        )
        self.assertEqual(
            unreal_result.export_id,
            "EXP_ENGINE_UNREAL",
        )

        self.assertEqual(unity_result.status, "Completed")
        self.assertEqual(unreal_result.status, "Completed")

        # Verify the Unity project received only the Unity export files.
        unity_destination = (
            self.unity_project
            / "Assets"
            / "Characters"
            / "CHR_Integration"
        )

        self.assertTrue(
            (
                unity_destination
                / "CHR_Integration_Unity.fbx"
            ).is_file()
        )
        self.assertTrue(
            (
                unity_destination
                / "Textures"
                / "TEX_Integration_Unity.png"
            ).is_file()
        )
        self.assertFalse(
            (
                unity_destination
                / "CHR_Integration_Unreal.fbx"
            ).exists()
        )

        # Verify the Unreal project received only the Unreal export files.
        unreal_destination = (
            self.unreal_project
            / "Content"
            / "Characters"
            / "CHR_Integration"
        )

        self.assertTrue(
            (
                unreal_destination
                / "CHR_Integration_Unreal.fbx"
            ).is_file()
        )
        self.assertTrue(
            (
                unreal_destination
                / "Textures"
                / "TEX_Integration_Unreal.png"
            ).is_file()
        )
        self.assertFalse(
            (
                unreal_destination
                / "CHR_Integration_Unity.fbx"
            ).exists()
        )

        # Confirm the registry contains exactly the two real adapters.
        self.assertEqual(
            self.registry.list_engines(),
            ("Unity", "Unreal"),
        )

    def test_registry_rejects_disabled_target_without_deployment(self):
        # Retrieve a valid Unity export and disable its target configuration.
        unity_export = get_manifest_export(
            self.manifest,
            "EXP_ENGINE_UNITY",
        )
        disabled_target = get_manifest_target(
            self.manifest,
            "Unity",
        )
        disabled_target["enabled"] = False

        # A disabled engine target must fail before creating destination files.
        with self.assertRaises(EngineAdapterError):
            self.registry.import_export(
                "Unity",
                unity_export,
                disabled_target,
                self.unity_project,
            )

        unity_destination = (
            self.unity_project
            / "Assets"
            / "Characters"
            / "CHR_Integration"
        )

        self.assertFalse(unity_destination.exists())

    def test_registry_rejects_cross_engine_export_routing(self):
        # Retrieve a Unity export but deliberately route it to the Unreal adapter.
        unity_export = get_manifest_export(
            self.manifest,
            "EXP_ENGINE_UNITY",
        )

        # Match the Unity profile so the engine identity check is reached.
        mismatched_target = get_manifest_target(
            self.manifest,
            "Unreal",
        )
        mismatched_target["exportProfile"] = "Unity"

        # The Unreal adapter must reject a Unity export.
        with self.assertRaises(EngineAdapterError):
            self.registry.import_export(
                "Unreal",
                unity_export,
                mismatched_target,
                self.unreal_project,
            )

        unreal_destination = (
            self.unreal_project
            / "Content"
            / "Characters"
            / "CHR_Integration"
        )

        self.assertFalse(unreal_destination.exists())

    def test_registry_rejects_unregistered_engine(self):
        # An unknown engine must not silently select another adapter.
        unity_export = get_manifest_export(
            self.manifest,
            "EXP_ENGINE_UNITY",
        )
        unity_target = get_manifest_target(
            self.manifest,
            "Unity",
        )

        with self.assertRaises(EngineAdapterRegistryError):
            self.registry.import_export(
                "UnknownEngine",
                unity_export,
                unity_target,
                self.unity_project,
            )


if __name__ == "__main__":
    unittest.main()
