
"""Unit tests for UnityAdapter and Unity Editor import integration."""

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from EngineAdapters.EngineAdapterResult import EngineAdapterResult
from EngineAdapters.Unity.UnityEditorImportRunner import (
    UnityEditorImportError,
)
from EngineAdapters.UnityAdapter import UnityAdapter


class TestUnityAdapterEditorIntegration(unittest.TestCase):

    def setUp(self):
        # Create an isolated character asset root and Unity project.
        self.temp_directory = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_directory.name)

        self.source_root = self.root / "CharacterAsset"
        self.export_root = (
            self.source_root / "06_Export" / "Unity"
        )
        self.texture_root = self.export_root / "Textures"

        self.texture_root.mkdir(parents=True)
        self.project_root = self.root / "UnityProject"

        (self.project_root / "Assets").mkdir(parents=True)
        (self.project_root / "ProjectSettings").mkdir()

        # Create representative FBX and texture export files.
        (self.export_root / "CHR_Test.fbx").write_bytes(
            b"test fbx data"
        )
        (self.texture_root / "TEX_Body_BaseColor.png").write_bytes(
            b"test texture data"
        )

        # Use the established manifest export structure.
        self.export_record = {
            "exportId": "EXP_UNITY_TEST",
            "engine": "Unity",
            "exportProfile": "Unity_Generic",
            "versionId": "VER_001",
            "status": "Completed",
            "files": [
                {
                    "fileId": "FILE_UNITY_FBX",
                    "path": "06_Export/Unity/CHR_Test.fbx",
                },
                {
                    "fileId": "FILE_UNITY_TEXTURE",
                    "path": (
                        "06_Export/Unity/Textures/"
                        "TEX_Body_BaseColor.png"
                    ),
                },
            ],
        }

        # Match the shared engine adapter target contract.
        self.target_record = {
            "enabled": True,
            "exportProfile": "Unity_Generic",
            "exportPath": "07_Engine/Unity",
        }

        self.editor_path = self.root / "Unity.exe"
        self.editor_path.write_bytes(b"test editor executable")

        self.destination = (
            self.project_root
            / "Assets"
            / "Characters"
        )

    def tearDown(self):
        # Remove the isolated test files and directories.
        self.temp_directory.cleanup()

    def _successful_editor_response(self):
        # Provide the response structure returned by the existing runner.
        return {
            "success": True,
            "unityVersion": "6000.0.10f1",
            "error": "",
            "importedAssets": [
                {
                    "assetPath": "Assets/Characters/CHR_Test.fbx",
                    "mainAssetName": "CHR_Test",
                    "mainAssetType": "UnityEngine.GameObject",
                    "subAssetNames": ["BodyMesh"],
                    "subAssetTypes": ["UnityEngine.Mesh"],
                }
            ],
        }

    def test_default_constructor_preserves_staging_only_mode(self):
        # Existing two-argument adapter construction remains supported.
        adapter = UnityAdapter(
            self.source_root,
            "Assets/Characters",
        )

        result = adapter.import_export(
            self.export_record,
            self.target_record,
            self.project_root,
        )

        self.assertIsInstance(result, EngineAdapterResult)
        self.assertEqual(result.status, "Completed")
        self.assertIsNone(adapter._editor_import_runner)
        self.assertTrue(
            (self.destination / "CHR_Test.fbx").is_file()
        )
        self.assertTrue(
            any(
                "Editor import was not run" in message
                for message in result.messages
            )
        )

    @patch("EngineAdapters.UnityAdapter.UnityEditorImportRunner")
    def test_constructor_forwards_editor_configuration(
        self,
        mock_runner_class,
    ):
        # Pass the adapter configuration through to the existing runner.
        UnityAdapter(
            source_root=self.source_root,
            editor_executable=self.editor_path,
            animation_type="Generic",
            unity_version="6000.0",
            import_timeout_seconds=900,
        )

        mock_runner_class.assert_called_once_with(
            editor_executable=str(self.editor_path),
            animation_type="Generic",
            expected_unity_version="6000.0",
            timeout_seconds=900,
        )

    @patch("EngineAdapters.UnityAdapter.UnityEditorImportRunner")
    def test_editor_import_receives_only_staged_fbx_paths(
        self,
        mock_runner_class,
    ):
        # Configure a successful mocked Unity Editor import.
        mock_runner = mock_runner_class.return_value
        mock_runner.import_assets.return_value = (
            self._successful_editor_response()
        )

        adapter = UnityAdapter(
            source_root=self.source_root,
            editor_executable=self.editor_path,
        )

        result = adapter.import_export(
            self.export_record,
            self.target_record,
            self.project_root,
        )

        # Confirm the adapter passes project-relative FBX paths only.
        mock_runner.import_assets.assert_called_once_with(
            self.project_root.resolve(),
            ["Assets/Characters/CHR_Test.fbx"],
        )

        self.assertEqual(result.status, "Completed")
        self.assertEqual(
            result.imported_file_paths,
            (
                "Assets/Characters/CHR_Test.fbx",
                "Assets/Characters/Textures/TEX_Body_BaseColor.png",
            ),
        )
        self.assertTrue(
            (self.destination / "CHR_Test.fbx").is_file()
        )
        self.assertTrue(
            (
                self.destination
                / "Textures"
                / "TEX_Body_BaseColor.png"
            ).is_file()
        )
        self.assertTrue(
            any(
                "6000.0.10f1" in message
                for message in result.messages
            )
        )

    @patch("EngineAdapters.UnityAdapter.UnityEditorImportRunner")
    def test_editor_import_failure_returns_failed_result(
        self,
        mock_runner_class,
    ):
        # Simulate a Unity Editor failure after successful filesystem staging.
        mock_runner = mock_runner_class.return_value
        mock_runner.import_assets.side_effect = UnityEditorImportError(
            "Unity Editor import failed: invalid FBX"
        )

        adapter = UnityAdapter(
            source_root=self.source_root,
            editor_executable=self.editor_path,
        )

        result = adapter.import_export(
            self.export_record,
            self.target_record,
            self.project_root,
        )

        self.assertEqual(result.status, "Failed")
        self.assertEqual(
            result.error,
            "Unity Editor import failed: invalid FBX",
        )
        self.assertEqual(len(result.imported_file_paths), 2)

        # Preserve staged files for diagnosis after an Editor failure.
        self.assertTrue(
            (self.destination / "CHR_Test.fbx").is_file()
        )
        self.assertTrue(
            (
                self.destination
                / "Textures"
                / "TEX_Body_BaseColor.png"
            ).is_file()
        )

    @patch("EngineAdapters.UnityAdapter.UnityEditorImportRunner")
    def test_missing_editor_executable_returns_failed_result(
        self,
        mock_runner_class,
    ):
        # Let the real runner report the missing executable at import time.
        from EngineAdapters.Unity.UnityEditorImportRunner import (
            UnityEditorImportRunner,
        )

        mock_runner_class.side_effect = None
        mock_runner_class.return_value = UnityEditorImportRunner(
            editor_executable=self.root / "MissingUnity.exe",
        )

        adapter = UnityAdapter(
            source_root=self.source_root,
            editor_executable=self.root / "MissingUnity.exe",
        )

        result = adapter.import_export(
            self.export_record,
            self.target_record,
            self.project_root,
        )

        self.assertEqual(result.status, "Failed")
        self.assertIn("does not exist", result.error)
        self.assertTrue(
            (self.destination / "CHR_Test.fbx").is_file()
        )

    def test_empty_editor_executable_is_rejected(self):
        # An explicitly empty Editor path must not silently enable staging-only mode.
        with self.assertRaises(ValueError):
            UnityAdapter(
                source_root=self.source_root,
                editor_executable="",
            )

    @patch("EngineAdapters.UnityAdapter.UnityEditorImportRunner")
    def test_invalid_animation_type_is_rejected(
        self,
        mock_runner_class,
    ):
        # The runner validates the configured Unity animation type.
        mock_runner_class.side_effect = ValueError(
            "Unsupported Unity animation type: Invalid"
        )

        with self.assertRaises(ValueError):
            UnityAdapter(
                source_root=self.source_root,
                editor_executable=self.editor_path,
                animation_type="Invalid",
            )

    @patch("EngineAdapters.UnityAdapter.UnityEditorImportRunner")
    def test_editor_runner_is_not_called_when_not_configured(
        self,
        mock_runner_class,
    ):
        # Staging-only mode must not construct or invoke the Editor runner.
        adapter = UnityAdapter(
            source_root=self.source_root,
        )

        result = adapter.import_export(
            self.export_record,
            self.target_record,
            self.project_root,
        )

        mock_runner_class.assert_not_called()
        self.assertEqual(result.status, "Completed")


if __name__ == "__main__":
    unittest.main()
