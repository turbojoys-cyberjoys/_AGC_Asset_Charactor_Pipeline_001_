
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from EngineAdapters.Unity.UnityEditorImportRunner import (
    UnityEditorImportError,
    UnityEditorImportRunner,
)


class TestUnityEditorImportRunner(unittest.TestCase):

    def setUp(self):
        self.temporary_directory = tempfile.TemporaryDirectory()
        self.root = Path(self.temporary_directory.name)

        self.project_root = self.root / "UnityProject"
        (self.project_root / "Assets").mkdir(parents=True)
        (self.project_root / "ProjectSettings").mkdir()

        self.fbx_path = (
            self.project_root / "Assets" / "Characters" / "CHR_Test.fbx"
        )
        self.fbx_path.parent.mkdir(parents=True)
        self.fbx_path.write_bytes(b"test-fbx")

        self.editor_path = self.root / "Unity.exe"
        self.editor_path.write_bytes(b"test-editor")

        self.runner = UnityEditorImportRunner(
            editor_executable=self.editor_path,
        )

    def tearDown(self):
        self.temporary_directory.cleanup()

    def test_accepts_valid_project(self):
        self.runner._validate_project(self.project_root)

    def test_rejects_project_without_assets(self):
        invalid_project = self.root / "InvalidProject"
        invalid_project.mkdir()

        with self.assertRaises(UnityEditorImportError):
            self.runner._validate_project(invalid_project)

    def test_accepts_staged_fbx_path(self):
        paths = self.runner._validate_asset_paths(
            self.project_root,
            ["Assets/Characters/CHR_Test.fbx"],
        )

        self.assertEqual(
            paths,
            ["Assets/Characters/CHR_Test.fbx"],
        )

    def test_rejects_path_outside_assets(self):
        with self.assertRaises(UnityEditorImportError):
            self.runner._validate_asset_paths(
                self.project_root,
                ["ProjectSettings/ProjectVersion.txt"],
            )

    def test_rejects_missing_fbx(self):
        with self.assertRaises(UnityEditorImportError):
            self.runner._validate_asset_paths(
                self.project_root,
                ["Assets/Characters/Missing.fbx"],
            )

    def test_rejects_duplicate_fbx_paths(self):
        with self.assertRaises(UnityEditorImportError):
            self.runner._validate_asset_paths(
                self.project_root,
                [
                    "Assets/Characters/CHR_Test.fbx",
                    "Assets/Characters/CHR_Test.fbx",
                ],
            )

    def test_rejects_non_fbx_file(self):
        with self.assertRaises(UnityEditorImportError):
            self.runner._validate_asset_paths(
                self.project_root,
                ["Assets/Characters/Texture.png"],
            )

    def test_bridge_install_does_not_overwrite_conflict(self):
        source = self.root / "BridgeSource.cs"
        destination = self.root / "ProjectBridge.cs"

        source.write_text(
            "class ExpectedBridge {}",
            encoding="utf-8",
        )
        destination.write_text(
            "class DifferentBridge {}",
            encoding="utf-8",
        )

        with self.assertRaises(UnityEditorImportError):
            self.runner._install_bridge(source, destination)

        self.assertEqual(
            destination.read_text(encoding="utf-8"),
            "class DifferentBridge {}",
        )

    def test_bridge_install_accepts_identical_file(self):
        source = self.root / "BridgeSource.cs"
        destination = self.root / "ProjectBridge.cs"

        source.write_text(
            "class ExpectedBridge {}",
            encoding="utf-8",
        )
        destination.write_text(
            "class ExpectedBridge {}",
            encoding="utf-8",
        )

        self.runner._install_bridge(source, destination)

        self.assertEqual(
            source.read_text(encoding="utf-8"),
            destination.read_text(encoding="utf-8"),
        )

    @patch("EngineAdapters.Unity.UnityEditorImportRunner.subprocess.run")
    def test_successful_editor_response(self, mock_run):
        def fake_run(command, **kwargs):
            response_path = Path(
                kwargs["env"][
                    UnityEditorImportRunner.RESPONSE_ENV
                ]
            )

            response_path.write_text(
                json.dumps({
                    "success": True,
                    "unityVersion": "6000.0.10f1",
                    "error": "",
                    "importedAssets": [{
                        "assetPath": "Assets/Characters/CHR_Test.fbx",
                        "mainAssetName": "CHR_Test",
                        "mainAssetType": "UnityEngine.GameObject",
                        "subAssetNames": ["BodyMesh"],
                        "subAssetTypes": ["UnityEngine.Mesh"],
                    }],
                }),
                encoding="utf-8",
            )

            class Completed:
                returncode = 0
                stdout = ""
                stderr = ""

            return Completed()

        mock_run.side_effect = fake_run

        result = self.runner._run_editor(
            self.project_root,
            ["Assets/Characters/CHR_Test.fbx"],
        )

        self.assertTrue(result["success"])
        self.assertEqual(
            result["unityVersion"],
            "6000.0.10f1",
        )
        self.assertEqual(
            len(result["importedAssets"]),
            1,
        )

    @patch("EngineAdapters.Unity.UnityEditorImportRunner.subprocess.run")
    def test_rejects_unexpected_unity_version(self, mock_run):
        self.runner.expected_unity_version = "2022.3"

        def fake_run(command, **kwargs):
            response_path = Path(
                kwargs["env"][
                    UnityEditorImportRunner.RESPONSE_ENV
                ]
            )

            response_path.write_text(
                json.dumps({
                    "success": True,
                    "unityVersion": "6000.0.10f1",
                    "error": "",
                    "importedAssets": [{
                        "assetPath": "Assets/Characters/CHR_Test.fbx",
                    }],
                }),
                encoding="utf-8",
            )

            class Completed:
                returncode = 0
                stdout = ""
                stderr = ""

            return Completed()

        mock_run.side_effect = fake_run

        with self.assertRaises(UnityEditorImportError):
            self.runner._run_editor(
                self.project_root,
                ["Assets/Characters/CHR_Test.fbx"],
            )


if __name__ == "__main__":
    unittest.main()
